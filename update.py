#!/usr/bin/env python3
"""Update ai-cross-mem from the latest GitHub release."""

import argparse
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request


REPOSITORY = "hugoafj/ai-cross-mem"
API_URL = "https://api.github.com/repos/{}/releases/latest".format(REPOSITORY)
USER_AGENT = "ai-cross-mem-updater"
TARGETS = {
    "claude_skill": Path.home() / ".claude" / "skills" / "ai-cross-mem",
    "windsurf_skill": Path.home() / ".codeium" / "windsurf" / "skills" / "ai-cross-mem",
    "opencode_skill": Path.home() / ".config" / "opencode" / "skills" / "ai-cross-mem",
    "copilot_skill": Path.home() / ".copilot" / "skills" / "ai-cross-mem",
    "antigravity_app_skill": Path.home() / ".gemini" / "config" / "skills" / "ai-cross-mem",
    "antigravity_cli_skill": Path.home() / ".gemini" / "antigravity-cli" / "skills" / "ai-cross-mem",
    "gemini_cli_skill": Path.home() / ".gemini" / "skills" / "ai-cross-mem",
    "codex_skill": Path.home() / ".agents" / "skills" / "ai-cross-mem",
    "cursor_skill": Path.home() / ".cursor" / "skills" / "ai-cross-mem",
    "kiro_skill": Path.home() / ".kiro" / "skills" / "ai-cross-mem",
    "claude_hooks": Path.home() / ".claude" / "skills" / "ai-cross-mem" / "hooks",
}


class UpdateError(Exception):
    """An expected update failure with a user-facing message."""


def _request(url):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        if url == API_URL and error.code == 404:
            raise UpdateError("No published GitHub release was found yet.")
        raise UpdateError("GitHub request failed with HTTP {} for {}.".format(error.code, url))
    except (urllib.error.URLError, OSError) as error:
        raise UpdateError("Could not download {}: {}".format(url, error))


def _release_wheel():
    """Fetch a release wheel and its checksum without downloading repository source."""
    try:
        release = json.loads(_request(API_URL).decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise UpdateError("GitHub returned invalid release metadata: {}".format(error))
    assets = release.get("assets", [])
    wheels = [
        asset for asset in assets
        if re.fullmatch(r"ai_cross_mem-[A-Za-z0-9_.+-]+\.whl", asset.get("name", ""))
    ]
    checksums = [asset for asset in assets if asset.get("name") == "checksums.txt"]
    if len(wheels) != 1 or len(checksums) != 1:
        raise UpdateError("The GitHub release does not contain one wheel and checksums.txt.")
    wheel_name = wheels[0]["name"]
    wheel_bytes = _request(wheels[0]["browser_download_url"])
    checksum_text = _request(checksums[0]["browser_download_url"]).decode("utf-8")
    expected = None
    for line in checksum_text.splitlines():
        fields = line.split()
        if len(fields) >= 2 and fields[-1].lstrip("*") == wheel_name:
            expected = fields[0].lower()
            break
    if not expected or not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise UpdateError("No valid SHA256 checksum was found for the release wheel.")
    import hashlib
    actual = hashlib.sha256(wheel_bytes).hexdigest()
    if actual != expected:
        raise UpdateError("SHA256 verification failed; refusing to install the release wheel.")
    return release.get("tag_name", "latest"), wheel_name, wheel_bytes


def _update_pipx_package(assume_yes=False):
    """Upgrade the CLI from a verified wheel, then refresh detected integrations."""
    pipx = shutil.which("pipx")
    if not pipx:
        raise UpdateError("pipx is required to update the release installation.")
    if platform.system() not in ("Windows", "Darwin"):
        raise UpdateError("Updates are supported on Windows and macOS only.")
    integrations = [name for name in _installed_integrations().split(",") if name]

    temporary = tempfile.TemporaryDirectory(prefix="ai-cross-mem-update-")
    try:
        tag, wheel_name, wheel_bytes = _release_wheel()
        wheel_path = Path(temporary.name) / wheel_name
        wheel_path.write_bytes(wheel_bytes)
        command = [pipx, "install", "--force", str(wheel_path)]
        try:
            subprocess.run(command, check=True)
        except (OSError, subprocess.CalledProcessError) as error:
            raise UpdateError("pipx could not install the release wheel: {}".format(error))

        bin_directory = None
        try:
            result = subprocess.run(
                [pipx, "environment", "--value", "PIPX_BIN_DIR"],
                check=True, capture_output=True, text=True,
            )
            bin_directory = result.stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            pass
        executable = Path(bin_directory or "") / (
            "ai-cross-mem.exe" if os.name == "nt" else "ai-cross-mem"
        )
        if not executable.is_file():
            discovered = shutil.which("ai-cross-mem")
            if discovered:
                executable = Path(discovered)
        if not executable.is_file():
            raise UpdateError("The release wheel was installed, but ai-cross-mem was not found on PATH.")
        for integration in integrations:
            try:
                subprocess.run(
                    [str(executable), "install", "--integration", integration],
                    check=True,
                )
            except (OSError, subprocess.CalledProcessError) as error:
                raise UpdateError("Could not refresh integration {}: {}".format(integration, error))
        print("Updated ai-cross-mem to release {}.".format(tag))
        return True
    finally:
        temporary.cleanup()


def _load_legacy_files(source):
    manifest = source / "legacy-files.json"
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise UpdateError("Cannot read legacy-files.json: {}".format(error))
    if not isinstance(data, dict) or data.get("version") != 1 or not isinstance(
        data.get("files"), list
    ):
        raise UpdateError("legacy-files.json must have version 1 and a files list.")

    deletions = []
    seen = set()
    for entry in data["files"]:
        if not isinstance(entry, dict) or set(entry) != {"target", "path"}:
            raise UpdateError("Each legacy file entry must contain only target and path.")
        target_name, relative_name = entry["target"], entry["path"]
        if target_name not in TARGETS or not isinstance(relative_name, str) or "\\" in relative_name:
            raise UpdateError("Legacy file entry has an invalid target or path.")
        relative = PurePosixPath(relative_name)
        if relative.is_absolute() or not relative.parts or any(
            part in ("", ".", "..") for part in relative.parts
        ):
            raise UpdateError("Legacy file path must stay inside its installation directory.")
        target = TARGETS[target_name]
        candidate = target.joinpath(*relative.parts)
        resolved_target = target.resolve()
        resolved_candidate = candidate.resolve()
        if os.path.commonpath((str(resolved_target), str(resolved_candidate))) != str(
            resolved_target
        ):
            raise UpdateError("Legacy file path escapes its installation directory.")
        if candidate.is_symlink():
            raise UpdateError("Refusing to delete a symbolic link: {}".format(candidate))
        if candidate.exists() and not candidate.is_file():
            raise UpdateError("Only individual legacy files can be removed: {}".format(candidate))
        key = str(candidate).casefold()
        if key in seen:
            raise UpdateError("Duplicate legacy file entry: {}".format(candidate))
        seen.add(key)
        deletions.append(candidate)
    return deletions


def _installed_integrations():
    manifest_path = install_manifest_path()
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        paths = manifest.get("items", {}).keys()
    except (OSError, json.JSONDecodeError, AttributeError):
        return ""
    integrations = set()
    for path in paths:
        normalized = str(path).replace("\\", "/").lower()
        if "/.claude/" in normalized:
            integrations.add("claude")
        if "/.codeium/windsurf/" in normalized:
            integrations.add("windsurf")
        if "/.config/opencode/" in normalized:
            integrations.add("opencode")
        if "/.copilot/skills/ai-cross-mem/" in normalized:
            integrations.add("copilot")
        if "/.gemini/config/skills/ai-cross-mem/" in normalized or \
                "/.gemini/antigravity-cli/skills/ai-cross-mem/" in normalized:
            integrations.add("antigravity")
        if "/.gemini/skills/ai-cross-mem/" in normalized:
            integrations.add("gemini-cli")
        if "/.agents/skills/ai-cross-mem/" in normalized:
            integrations.add("codex")
        if "/.cursor/skills/ai-cross-mem/" in normalized:
            integrations.add("cursor")
        if "/.kiro/skills/ai-cross-mem/" in normalized:
            integrations.add("kiro")
    return ",".join(sorted(integrations))


def install_manifest_path():
    home = Path(os.environ.get("USERPROFILE", str(Path.home()))) if os.name == "nt" else Path.home()
    if os.name == "nt":
        root = Path(os.environ.get("LOCALAPPDATA", str(home / "AppData" / "Local")))
    elif platform.system() == "Darwin":
        root = home / "Library" / "Application Support"
    else:
        root = Path(os.environ.get("XDG_STATE_HOME", str(home / ".local" / "state")))
    return root / "ai-cross-mem" / "install-manifest.json"


def _run_installer(source, integrations):
    if not integrations:
        return
    system = platform.system()
    if system not in ("Windows", "Darwin"):
        raise UpdateError("Updates are supported on Windows and macOS only.")
    for integration in integrations.split(","):
        if system == "Windows":
            windows_integration = {
                "gemini-cli": "GeminiCLI",
            }.get(integration, integration.capitalize())
            command = [
                "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                "-File", str(source / "install-integrations.ps1"), "-Integration",
                windows_integration,
            ]
        else:
            command = ["bash", str(source / "install-integrations.sh"), integration]
        try:
            subprocess.run(command, cwd=str(source), check=True)
        except FileNotFoundError as error:
            raise UpdateError("Could not start the platform installer: {}".format(error))
        except subprocess.CalledProcessError as error:
            raise UpdateError("The platform installer failed with exit code {}.".format(error.returncode))


def update(source=None, assume_yes=False):
    if source is None:
        return _update_pipx_package(assume_yes=assume_yes)
    temporary = None
    tag = None
    try:
        source = Path(source).expanduser().resolve()
        if not source.is_dir():
            raise UpdateError("Local update source is not a directory: {}".format(source))

        deletions = _load_legacy_files(source)
        existing = [path for path in deletions if path.is_file()]
        if existing and not assume_yes:
            print("The update will remove these deprecated files:")
            for path in existing:
                print("  - {}".format(path))
            answer = input("Continue with the update? [y/N] ").strip().lower()
            if answer not in ("y", "yes"):
                print("Update cancelled.")
                return False

        _run_installer(source, _installed_integrations())
        for path in existing:
            path.unlink()
            print("Removed deprecated file: {}".format(path))
        if tag:
            print("Updated ai-cross-mem to release {}.".format(tag))
        else:
            print("Updated ai-cross-mem from local source.")
        return True
    finally:
        if temporary is not None:
            temporary.cleanup()


def _wait_for_windows_process(pid):
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    kernel32.WaitForSingleObject.restype = wintypes.DWORD
    kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
    handle = kernel32.OpenProcess(0x00100000, False, pid)
    if not handle:
        error = ctypes.get_last_error()
        if error == 87:
            return
        raise UpdateError("Cannot wait for the application to exit (Windows error {}).".format(error))
    try:
        if kernel32.WaitForSingleObject(handle, 0xFFFFFFFF) != 0:
            raise UpdateError("Could not wait for the application to exit.")
    finally:
        kernel32.CloseHandle(handle)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Update ai-cross-mem on Windows or macOS.")
    parser.add_argument(
        "--source",
        help="Use a local project directory instead of downloading the latest GitHub release.",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Do not ask for confirmation before deleting files in the release manifest.",
    )
    parser.add_argument("--wait-for-pid", type=int, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    try:
        if args.wait_for_pid is not None:
            if os.name != "nt" or args.wait_for_pid <= 0 or args.source:
                raise UpdateError("Invalid external update request.")
            print("Waiting for ai-cross-mem to close before updating...", flush=True)
            _wait_for_windows_process(args.wait_for_pid)
        update(source=args.source, assume_yes=args.yes)
    except UpdateError as error:
        print("Update failed: {}".format(error), file=sys.stderr)
        return 1
    finally:
        if args.wait_for_pid is not None and os.name == "nt":
            script = Path(__file__).resolve()
            if (script.parent.parent == Path(tempfile.gettempdir()).resolve() and
                    script.parent.name.startswith("ai-cross-mem-updater-")):
                try:
                    script.unlink()
                    script.parent.rmdir()
                except OSError:
                    pass
            input("Press Enter to close this window.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
