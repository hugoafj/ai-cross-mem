"""Typer entry point for the ai-cross-mem management CLI."""

import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
from typing import Optional

import typer


app = typer.Typer(
    add_completion=False,
    help="Manage ai-cross-mem integrations and shared memories.",
    no_args_is_help=True,
)
INTEGRATIONS = {
    "claude": "Claude",
    "windsurf": "Windsurf",
    "opencode": "OpenCode",
    "copilot": "Copilot",
    "antigravity": "Antigravity",
    "gemini-cli": "GeminiCLI",
    "codex": "Codex",
    "cursor": "Cursor",
    "kiro": "Kiro",
}
MANIFEST_NAME = "install-manifest.json"


def _resource_root():
    """Find packaged resources, or the repository root while developing."""
    bundled = Path(__file__).resolve().parent / "data"
    if (bundled / "install_state.py").is_file():
        return bundled
    source_root = Path(__file__).resolve().parents[2]
    if (source_root / "install_state.py").is_file():
        return source_root
    raise RuntimeError("ai-cross-mem's installation resources are missing.")


def _home_directory():
    if os.name == "nt":
        return Path(os.environ.get("USERPROFILE", str(Path.home())))
    return Path.home()


def _state_directory():
    home = _home_directory()
    if os.name == "nt":
        root = Path(os.environ.get("LOCALAPPDATA", str(home / "AppData" / "Local")))
    elif platform.system() == "Darwin":
        root = home / "Library" / "Application Support"
    else:
        root = Path(os.environ.get("XDG_STATE_HOME", str(home / ".local" / "state")))
    return root / "ai-cross-mem"


def _manifest():
    path = _state_directory() / MANIFEST_NAME
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError("Cannot read the ai-cross-mem install manifest: {}".format(error))
    if not isinstance(value, dict) or not isinstance(value.get("items"), dict):
        raise RuntimeError("The ai-cross-mem install manifest has an invalid structure.")
    return value


def _detected_integrations(manifest):
    if manifest is None:
        return []
    integrations = set()
    for path in manifest["items"]:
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
    return sorted(integrations)


def _run_installer(integration, capture_output=False):
    normalized = integration.lower()
    if normalized not in INTEGRATIONS:
        raise typer.BadParameter(
            "Choose one integration: {}".format(", ".join(INTEGRATIONS))
        )
    system = platform.system()
    root = _resource_root()
    if system == "Windows":
        command = [
            "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
            "-File", str(root / "install-integrations.ps1"), "-Integration",
            INTEGRATIONS[normalized],
        ]
    elif system == "Darwin":
        command = ["bash", str(root / "install-integrations.sh"), normalized]
    else:
        raise RuntimeError("Installation is currently supported on Windows and macOS.")
    return subprocess.run(
        command,
        cwd=str(root),
        check=True,
        capture_output=capture_output,
        text=capture_output,
    )


def _run_python_resource(filename, *arguments, capture_output=False):
    root = _resource_root()
    return subprocess.run(
        [sys.executable, str(root / filename), *arguments],
        cwd=str(root),
        check=True,
        capture_output=capture_output,
        text=capture_output,
    )


def _start_windows_update():
    """Start a separate updater that waits for this process to exit."""
    python = Path(getattr(sys, "_base_executable", sys.executable)).resolve()
    prefix = Path(sys.prefix).resolve()
    try:
        inside_venv = os.path.commonpath((str(prefix), str(python))) == str(prefix)
    except ValueError:
        inside_venv = False
    if not python.is_file() or ((prefix / "pyvenv.cfg").is_file() and inside_venv):
        raise RuntimeError("Could not locate a Python interpreter outside the installed environment.")

    directory = Path(tempfile.mkdtemp(prefix="ai-cross-mem-updater-"))
    try:
        script = directory / "update.py"
        shutil.copy2(_resource_root() / "update.py", script)
        environment = os.environ.copy()
        for name in ("PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV"):
            environment.pop(name, None)
        subprocess.Popen(
            [str(python), str(script), "--wait-for-pid", str(os.getpid())],
            cwd=tempfile.gettempdir(),
            env=environment,
            creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0x10),
        )
    except Exception:
        shutil.rmtree(directory)
        raise


@app.command()
def install(
    integration: Optional[str] = typer.Option(
        None,
        "--integration",
        "-i",
        help="Integration to install: {}".format(", ".join(INTEGRATIONS)),
    ),
):
    """Install one integration, or use ai-cm to manage several interactively."""
    if integration is None:
        typer.echo("Run ai-cm, open IDEs / CLIs, choose your tools, and select Save changes.")
        return
    if integration.lower() == "both":
        # The v0.2.1 updater sends this when it cannot detect any integrations.
        typer.echo(
            "No integrations were changed. Run ai-cm to select the tools you use."
        )
        return
    try:
        _run_installer(integration)
    except (OSError, subprocess.CalledProcessError, RuntimeError) as error:
        typer.echo("Installation failed: {}".format(error), err=True)
        raise typer.Exit(code=1)


@app.command()
def update(
    yes: bool = typer.Option(
        False,
        "--yes",
        "-y",
        help="Update without prompting for any required confirmations.",
    ),
):
    """Update installed integrations from the latest GitHub release."""
    arguments = ["--yes"] if yes else []
    try:
        if platform.system() == "Windows":
            _start_windows_update()
            typer.echo("Update started in a new window; this process must exit before installation.")
        else:
            _run_python_resource("update.py", *arguments)
    except (OSError, subprocess.CalledProcessError, RuntimeError) as error:
        typer.echo("Update failed: {}".format(error), err=True)
        raise typer.Exit(code=1)


@app.command()
def uninstall(
    delete_memories: bool = typer.Option(
        False,
        "--delete-memories",
        help="Also ask for explicit confirmation before deleting saved memories.",
    ),
    integration: Optional[str] = typer.Option(
        None,
        "--integration",
        "-i",
        help="Remove only this integration, keeping others installed.",
    ),
):
    """Remove installed integrations while keeping saved memories by default."""
    arguments = ["--delete-memories"] if delete_memories else []
    if integration:
        arguments.extend(["--integration", integration.lower()])
    try:
        _run_python_resource("uninstall.py", *arguments)
    except (OSError, subprocess.CalledProcessError, RuntimeError) as error:
        typer.echo("Uninstall failed: {}".format(error), err=True)
        raise typer.Exit(code=1)


@app.command()
def status():
    """Show installed integrations and the shared memories location."""
    try:
        manifest = _manifest()
    except RuntimeError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=1)
    integrations = _detected_integrations(manifest)
    typer.echo("Installation: {}".format("installed" if integrations else "not detected"))
    typer.echo(
        "Integrations: {}".format(", ".join(integrations) if integrations else "none")
    )
    typer.echo("Memories: {}".format(_home_directory() / "Documents" / "ai-cross-mem"))


@app.command()
def doctor(
    fix: bool = typer.Option(
        False,
        "--fix",
        help="Re-run installers for integrations recorded in the install manifest.",
    ),
):
    """Check platform support and optionally repair detected integrations."""
    issues = []
    supported = platform.system() in ("Windows", "Darwin")
    typer.echo("Platform: {}{}".format(
        platform.system(), " (supported)" if supported else " (limited installer support)"
    ))
    if sys.version_info < (3, 8, 1):
        issues.append("Python 3.8.1 or newer is required.")
    typer.echo("Python: {}".format(platform.python_version()))
    memory_dir = _home_directory() / "Documents" / "ai-cross-mem"
    typer.echo("Memories directory: {}".format(
        "present" if memory_dir.is_dir() else "not created yet"
    ))
    try:
        manifest = _manifest()
        integrations = _detected_integrations(manifest)
        typer.echo("Install manifest: {}".format("valid" if manifest else "not found"))
        typer.echo("Installed integrations: {}".format(
            ", ".join(integrations) if integrations else "none detected"
        ))
    except RuntimeError as error:
        issues.append(str(error))
        integrations = []
    if fix:
        if not supported:
            issues.append("Cannot repair integrations on this platform.")
        elif integrations:
            typer.echo("Re-running installers for: {}".format(", ".join(integrations)))
            try:
                for integration in integrations:
                    _run_installer(integration)
                typer.echo("Repair completed.")
            except (OSError, subprocess.CalledProcessError, RuntimeError) as error:
                issues.append("Repair failed: {}".format(error))
        else:
            typer.echo("No detected integrations to repair.")
    if not supported:
        issues.append("Installing integrations is supported on Windows and macOS.")
    if issues:
        for issue in issues:
            typer.echo("Problem: {}".format(issue), err=True)
        raise typer.Exit(code=1)
    typer.echo("No problems detected.")


@app.command()
def search(
    query: str = typer.Option(..., "--query", "-q", help="Terms to search for."),
    project: Optional[str] = typer.Option(
        None, "--project", "-p", help="Limit search to one project."
    ),
    all_projects: bool = typer.Option(
        False, "--all-projects", help="Search every project in shared memory."
    ),
    limit: int = typer.Option(5, "--limit", min=1, help="Maximum number of results."),
    memory_type: Optional[str] = typer.Option(
        None, "--type", help="Filter by plan, decision, problem, or user-request."
    ),
):
    """Search saved memories using the bundled integration searcher."""
    if project and all_projects:
        typer.echo("Use either --project or --all-projects, not both.", err=True)
        raise typer.Exit(code=2)
    arguments = ["--query", query, "--limit", str(limit)]
    if all_projects:
        arguments.append("--all-projects")
    if project:
        arguments.extend(["--project", project])
    if memory_type:
        arguments.extend(["--type", memory_type])
    try:
        result = subprocess.run(
            [
                sys.executable,
                str(_resource_root() / "skills" / "claude" / "ai-cross-mem" /
                    "scripts" / "search_memory.py"),
                *arguments,
            ],
            cwd=os.getcwd(),
            check=True,
            capture_output=True,
            text=True,
        )
        response = json.loads(result.stdout)
    except (OSError, subprocess.CalledProcessError, RuntimeError, json.JSONDecodeError) as error:
        typer.echo("Search failed: {}".format(error), err=True)
        raise typer.Exit(code=1)
    results = response.get("results", [])
    if not results:
        typer.echo("No matching memories found.")
        return
    for item in results:
        typer.echo(
            "[{project}] {title} ({date}, {type})\n{snippet}\n{path}".format(
                project=item.get("project", ""),
                title=item.get("title", item.get("file", "")),
                date=item.get("date", ""),
                type=item.get("type", ""),
                snippet=item.get("snippet", ""),
                path=item.get("path", ""),
            )
        )


def main():
    """Launch the TUI by default, or dispatch an explicit CLI command."""
    if len(sys.argv) == 1:
        from ai_cross_mem.tui import run

        run()
    else:
        app()


if __name__ == "__main__":
    main()
