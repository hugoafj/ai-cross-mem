import json
import hashlib
import os
from pathlib import Path
import platform
import shutil
import sys
import tempfile
import unittest
from unittest import mock

import update
from _support import run_checked


ROOT = Path(__file__).resolve().parents[1]


def make_update_source(destination, legacy_manifest):
    destination = Path(destination)
    for name in ("config", "hooks", "skills"):
        shutil.copytree(ROOT / name, destination / name)
    for name in (
        "install.ps1",
        "install.sh",
        "install-integrations.ps1",
        "install-integrations.sh",
        "install_state.py",
    ):
        shutil.copy2(ROOT / name, destination / name)
    (destination / "legacy-files.json").write_text(
        json.dumps({"version": 1, "files": legacy_manifest}), encoding="utf-8"
    )
    return destination


class UpdateTests(unittest.TestCase):
    def test_release_wheel_verifies_checksum_without_requesting_source_archive(self):
        wheel = b"wheel bytes for verification"
        filename = "ai_cross_mem-1.2.3-py3-none-any.whl"
        digest = hashlib.sha256(wheel).hexdigest()
        release = {
            "tag_name": "v1.2.3",
            "assets": [
                {"name": filename, "browser_download_url": "https://example.test/wheel"},
                {"name": "checksums.txt", "browser_download_url": "https://example.test/checksums"},
            ],
        }

        def request(url):
            if url == update.API_URL:
                return json.dumps(release).encode("utf-8")
            if url.endswith("/wheel"):
                return wheel
            return "{}  {}\n".format(digest, filename).encode("utf-8")

        with mock.patch.object(update, "_request", side_effect=request):
            self.assertEqual(update._release_wheel(), ("v1.2.3", filename, wheel))

    def test_release_wheel_rejects_checksum_mismatch(self):
        filename = "ai_cross_mem-1.2.3-py3-none-any.whl"
        release = {
            "tag_name": "v1.2.3",
            "assets": [
                {"name": filename, "browser_download_url": "https://example.test/wheel"},
                {"name": "checksums.txt", "browser_download_url": "https://example.test/checksums"},
            ],
        }

        def request(url):
            if url == update.API_URL:
                return json.dumps(release).encode("utf-8")
            if url.endswith("/wheel"):
                return b"tampered wheel"
            return "{}  {}\n".format("0" * 64, filename).encode("utf-8")

        with mock.patch.object(update, "_request", side_effect=request):
            with self.assertRaisesRegex(update.UpdateError, "SHA256 verification failed"):
                update._release_wheel()

    def test_update_selection_matches_manifest_integrations(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "manifest.json"
            manifest.write_text(
                json.dumps({"items": {
                    "C:/Users/example/.codeium/windsurf/hooks.json": {},
                    "C:/Users/example/.codeium/windsurf/skills/ai-cross-mem/SKILL.md": {},
                }}),
                encoding="utf-8",
            )
            with mock.patch.object(update, "install_manifest_path", return_value=manifest):
                self.assertEqual(update._installed_integrations(), "windsurf")

    def test_update_selection_includes_opencode_and_multiple_integrations(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "manifest.json"
            manifest.write_text(
                json.dumps({"items": {
                    "C:/Users/example/.config/opencode/AGENTS.md": {},
                    "C:/Users/example/.claude/skills/ai-cross-mem/SKILL.md": {},
                }}),
                encoding="utf-8",
            )
            with mock.patch.object(update, "install_manifest_path", return_value=manifest):
                self.assertEqual(update._installed_integrations(), "claude,opencode")

    def test_update_selection_detects_copilot_personal_skill(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "manifest.json"
            manifest.write_text(
                json.dumps({"items": {
                    "C:/Users/example/.copilot/skills/ai-cross-mem/SKILL.md": {},
                }}),
                encoding="utf-8",
            )
            with mock.patch.object(update, "install_manifest_path", return_value=manifest):
                self.assertEqual(update._installed_integrations(), "copilot")

    def test_update_selection_detects_antigravity_app_and_cli_skills(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "manifest.json"
            manifest.write_text(
                json.dumps({"items": {
                    "C:/Users/example/.gemini/config/skills/ai-cross-mem/SKILL.md": {},
                    "C:/Users/example/.gemini/antigravity-cli/skills/ai-cross-mem/SKILL.md": {},
                }}),
                encoding="utf-8",
            )
            with mock.patch.object(update, "install_manifest_path", return_value=manifest):
                self.assertEqual(update._installed_integrations(), "antigravity")

    def test_update_selection_detects_gemini_cli_skill(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "manifest.json"
            manifest.write_text(
                json.dumps({"items": {
                    "C:/Users/example/.gemini/skills/ai-cross-mem/SKILL.md": {},
                    "C:/Users/example/.gemini/GEMINI.md": {},
                }}),
                encoding="utf-8",
            )
            with mock.patch.object(update, "install_manifest_path", return_value=manifest):
                self.assertEqual(update._installed_integrations(), "gemini-cli")

    def test_update_selection_detects_codex_cursor_and_kiro_skills(self):
        for integration, entries in {
            "codex": ["C:/Users/example/.agents/skills/ai-cross-mem/SKILL.md"],
            "cursor": ["C:/Users/example/.cursor/skills/ai-cross-mem/SKILL.md"],
            "kiro": ["C:/Users/example/.kiro/skills/ai-cross-mem/SKILL.md"],
        }.items():
            with self.subTest(integration=integration), tempfile.TemporaryDirectory() as directory:
                manifest = Path(directory) / "manifest.json"
                manifest.write_text(
                    json.dumps({"items": {path: {} for path in entries}}),
                    encoding="utf-8",
                )
                with mock.patch.object(update, "install_manifest_path", return_value=manifest):
                    self.assertEqual(update._installed_integrations(), integration)

    def test_update_runs_installer_for_each_selected_integration(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory)
            with mock.patch.object(update.platform, "system", return_value="Darwin"), \
                    mock.patch.object(update.subprocess, "run") as run:
                update._run_installer(source, "claude,opencode")
            self.assertEqual(run.call_count, 2)
            self.assertEqual(run.call_args_list[0].args[0][-1], "claude")
            self.assertEqual(run.call_args_list[1].args[0][-1], "opencode")

    def test_windows_updater_uses_valid_gemini_cli_integration_name(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory)
            with mock.patch.object(update.platform, "system", return_value="Windows"), \
                    mock.patch.object(update.subprocess, "run") as run:
                update._run_installer(source, "gemini-cli")
            self.assertEqual(run.call_count, 1)
            self.assertEqual(run.call_args.args[0][-1], "GeminiCLI")

    def test_legacy_manifest_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory)
            (source / "legacy-files.json").write_text(
                json.dumps({
                    "version": 1,
                    "files": [{"target": "claude_skill", "path": "../outside.txt"}],
                }),
                encoding="utf-8",
            )
            with self.assertRaises(update.UpdateError):
                update._load_legacy_files(source)

    @unittest.skipUnless(platform.system() in ("Windows", "Darwin"), "Windows/macOS integration test")
    def test_local_update_reinstalls_and_removes_only_manifest_files(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            home = base / "home"
            home.mkdir()
            source = make_update_source(
                base / "release",
                [{"target": "claude_skill", "path": "scripts/obsolete.py"}],
            )
            obsolete = home / ".claude" / "skills" / "ai-cross-mem" / "scripts" / "obsolete.py"
            obsolete.parent.mkdir(parents=True)
            obsolete.write_text("deprecated", encoding="utf-8")
            memory = home / "Documents" / "ai-cross-mem" / "demo" / "saved.md"
            memory.parent.mkdir(parents=True)
            memory.write_text("keep this memory", encoding="utf-8")

            env = os.environ.copy()
            env["HOME"] = str(home)
            env["USERPROFILE"] = str(home)
            env["LOCALAPPDATA"] = str(home / "AppData" / "Local")
            command = [
                sys.executable,
                str(ROOT / "update.py"),
                "--source",
                str(source),
                "--yes",
            ]
            run_checked(command, cwd=ROOT, env=env)

            self.assertFalse(obsolete.exists())
            self.assertTrue(memory.is_file())
            self.assertEqual(memory.read_text(encoding="utf-8"), "keep this memory")
            self.assertTrue(
                (home / ".claude" / "skills" / "ai-cross-mem" / "scripts" / "save_memory.py").is_file()
            )


if __name__ == "__main__":
    unittest.main()
