import json
import os
from pathlib import Path
import platform
import sys
import tempfile
import unittest
from unittest import mock

import uninstall
from _support import run_checked


ROOT = Path(__file__).resolve().parents[1]
BEGIN_MARKER = "<!-- BEGIN AI-CROSS-MEM MANAGED BLOCK -->"


class UninstallerTests(unittest.TestCase):
    @unittest.skipUnless(
        platform.system() in ("Windows", "Darwin"), "Windows/macOS integration test"
    )
    def test_non_claude_removal_preserves_hook_ownership_for_later_uninstall(self):
        for final_target in ("claude", None):
            with self.subTest(final_target=final_target), tempfile.TemporaryDirectory() as directory:
                home = Path(directory)
                env = dict(os.environ, HOME=directory, USERPROFILE=directory)
                env["LOCALAPPDATA"] = str(home / "AppData" / "Local")
                claude = home / ".claude"
                claude.mkdir()
                settings = claude / "settings.json"
                user_hook = {"hooks": [{"type": "command", "command": "python user_hook.py"}]}
                settings.write_text(
                    json.dumps({"customSetting": "keep", "hooks": {"PostToolUse": [user_hook]}}),
                    encoding="utf-8",
                )
                if platform.system() == "Windows":
                    powershell = Path(os.environ.get("WINDIR", r"C:\Windows")) / \
                        "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
                    base = [
                        str(powershell), "-NoProfile", "-ExecutionPolicy", "Bypass",
                        "-File", str(ROOT / "install-integrations.ps1"), "-Integration",
                    ]
                    installers = [base + ["Claude"], base + ["Codex"]]
                    state = Path(env["LOCALAPPDATA"]) / "ai-cross-mem"
                else:
                    installers = [
                        ["bash", str(ROOT / "install-integrations.sh"), target]
                        for target in ("claude", "codex")
                    ]
                    state = home / "Library" / "Application Support" / "ai-cross-mem"
                for command in installers:
                    run_checked(command, cwd=ROOT, env=env)

                memories = home / "Documents" / "ai-cross-mem" / "demo" / "saved.md"
                memories.parent.mkdir(parents=True, exist_ok=True)
                memories.write_text("keep memory", encoding="utf-8")
                manifest = state / "install-manifest.json"
                hooks = json.loads(manifest.read_text(encoding="utf-8"))["hooks"]
                self.assertTrue(hooks)

                uninstaller = [sys.executable, str(ROOT / "uninstall.py")]
                run_checked(uninstaller + ["--integration", "codex"], cwd=ROOT, env=env)
                remaining = json.loads(manifest.read_text(encoding="utf-8"))
                self.assertEqual(remaining["hooks"], hooks)
                self.assertTrue((claude / "skills" / "ai-cross-mem" / "SKILL.md").is_file())
                self.assertFalse((home / ".agents" / "skills" / "ai-cross-mem" / "SKILL.md").exists())

                final_command = uninstaller + (["--integration", final_target] if final_target else [])
                run_checked(final_command, cwd=ROOT, env=env)
                self.assertFalse((claude / "skills" / "ai-cross-mem" / "SKILL.md").exists())
                self.assertEqual(memories.read_text(encoding="utf-8"), "keep memory")
                remaining_settings = json.loads(settings.read_text(encoding="utf-8-sig"))
                self.assertEqual(remaining_settings["customSetting"], "keep")
                self.assertEqual(remaining_settings["hooks"]["PostToolUse"], [user_hook])

    def test_selective_uninstall_removes_only_one_integration_and_keeps_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            state = home / ".local" / "state" / "ai-cross-mem"
            state.mkdir(parents=True)
            codex_skill = home / ".agents" / "skills" / "ai-cross-mem" / "SKILL.md"
            codex_skill.parent.mkdir(parents=True)
            codex_skill.write_text("codex skill", encoding="utf-8")
            codex_config = home / ".codex" / "AGENTS.md"
            codex_config.parent.mkdir(parents=True)
            codex_config.write_text("codex instructions", encoding="utf-8")
            opencode_skill = (
                home / ".config" / "opencode" / "skills" / "ai-cross-mem" / "SKILL.md"
            )
            opencode_skill.parent.mkdir(parents=True)
            opencode_skill.write_text("opencode skill", encoding="utf-8")
            opencode_config = home / ".config" / "opencode" / "AGENTS.md"
            opencode_config.write_text("opencode instructions", encoding="utf-8")
            memories = home / "Documents" / "ai-cross-mem" / "demo" / "saved.md"
            memories.parent.mkdir(parents=True)
            memories.write_text("keep memory", encoding="utf-8")

            items = {}
            for path in (codex_skill, codex_config, opencode_skill, opencode_config):
                items[str(path)] = {"installed_sha256": uninstall.file_hash(path)}
            manifest_path = state / "install-manifest.json"
            manifest_path.write_text(
                json.dumps({
                    "schema_version": uninstall.install_state.SCHEMA_VERSION,
                    "items": items,
                    "hooks": [],
                }),
                encoding="utf-8",
            )

            with mock.patch.object(
                uninstall.install_state, "home_directory", return_value=home
            ), mock.patch.object(
                uninstall.install_state, "state_directory", return_value=state
            ), mock.patch.object(
                uninstall.platform, "system", return_value="Windows"
            ):
                uninstall.uninstall(integration="codex")

            self.assertFalse(codex_skill.exists())
            self.assertFalse(codex_config.exists())
            self.assertTrue(opencode_skill.is_file())
            self.assertTrue(opencode_config.is_file())
            self.assertEqual(memories.read_text(encoding="utf-8"), "keep memory")
            remaining = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(set(remaining["items"]), {str(opencode_skill), str(opencode_config)})

    def test_uninstaller_preserves_user_data_and_removes_only_registered_changes(self):
        system = platform.system()
        if system not in ("Windows", "Darwin"):
            self.skipTest("Windows/macOS integration test")

        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            claude = home / ".claude"
            claude.mkdir()
            agents = claude / "AGENTS.md"
            agents.write_text("# User's existing Claude rules\n", encoding="utf-8")
            claude_md = claude / "CLAUDE.md"
            claude_md.write_text("# User Claude config\n", encoding="utf-8")
            preexisting_skill_file = (
                claude / "skills" / "ai-cross-mem" / "scripts" / "utils.py"
            )
            preexisting_skill_file.parent.mkdir(parents=True)
            preexisting_skill_file.write_text("pre-install custom content", encoding="utf-8")
            settings = claude / "settings.json"
            other_hook = {
                "hooks": [
                    {"type": "command", "command": "python other_tool.py"}
                ]
            }
            settings.write_text(
                json.dumps({"customSetting": "keep", "hooks": {"PostToolUse": [other_hook]}}),
                encoding="utf-8",
            )

            env = os.environ.copy()
            env["HOME"] = str(home)
            env["USERPROFILE"] = str(home)
            if system == "Windows":
                env["LOCALAPPDATA"] = str(home / "AppData" / "Local")
                powershell = os.environ.get("WINDIR", r"C:\Windows") + (
                    r"\System32\WindowsPowerShell\v1.0\powershell.exe"
                )
                install = [
                    powershell, "-NoProfile", "-ExecutionPolicy", "Bypass",
                    "-File", str(ROOT / "install.ps1"), "-Integration", "Claude",
                ]
                uninstall = [
                    powershell, "-NoProfile", "-ExecutionPolicy", "Bypass",
                    "-File", str(ROOT / "uninstall.ps1"),
                ]
            else:
                install = ["bash", str(ROOT / "install.sh"), "claude"]
                uninstall = ["bash", str(ROOT / "uninstall.sh")]

            run_checked(install, cwd=ROOT, env=env)
            skill = claude / "skills" / "ai-cross-mem"
            personal_file = skill / "my-notes.md"
            personal_file.write_text("keep this custom file", encoding="utf-8")
            modified_app_file = skill / "scripts" / "search_memory.py"
            modified_app_file.write_text("user-edited app file", encoding="utf-8")
            agents.write_text(
                agents.read_text(encoding="utf-8") + "\n# My newer unrelated rule\n",
                encoding="utf-8",
            )
            memories = home / "Documents" / "ai-cross-mem" / "demo" / "saved.md"
            memories.parent.mkdir(parents=True)
            memories.write_text("keep this memory", encoding="utf-8")

            run_checked(uninstall, cwd=ROOT, env=env)

            self.assertFalse((skill / "scripts" / "save_memory.py").exists())
            self.assertTrue(personal_file.is_file())
            self.assertEqual(personal_file.read_text(encoding="utf-8"), "keep this custom file")
            self.assertEqual(
                modified_app_file.read_text(encoding="utf-8"), "user-edited app file"
            )
            self.assertEqual(
                preexisting_skill_file.read_text(encoding="utf-8"),
                "pre-install custom content",
            )
            self.assertIn("User's existing Claude rules", agents.read_text(encoding="utf-8"))
            self.assertIn("My newer unrelated rule", agents.read_text(encoding="utf-8"))
            self.assertNotIn(BEGIN_MARKER, agents.read_text(encoding="utf-8"))
            self.assertEqual(claude_md.read_text(encoding="utf-8"), "# User Claude config\n")
            self.assertEqual(memories.read_text(encoding="utf-8"), "keep this memory")

            after_settings = json.loads(settings.read_text(encoding="utf-8"))
            self.assertEqual(after_settings["customSetting"], "keep")
            self.assertEqual(after_settings["hooks"]["PostToolUse"], [other_hook])

    def test_manifest_does_not_remove_a_preexisting_ai_cross_mem_hook(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = Path(directory) / "settings.json"
            hook = {
                "hooks": [
                    {
                        "type": "command",
                        "command": 'python "~/.claude/skills/ai-cross-mem/hooks/check_memory.py"',
                    }
                ]
            }
            settings.write_text(
                json.dumps({"hooks": {"PostToolUse": [hook]}}), encoding="utf-8"
            )

            uninstall.remove_hooks(settings, [], allow_legacy=False)

            result = json.loads(settings.read_text(encoding="utf-8"))
            self.assertEqual(result["hooks"]["PostToolUse"], [hook])

    def test_removing_recorded_hook_preserves_other_hooks_in_the_same_group(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = Path(directory) / "settings.json"
            app_hook = {
                "type": "command",
                "command": 'python "~/.claude/skills/ai-cross-mem/hooks/check_memory.py"',
            }
            other_hook = {"type": "command", "command": "python other_tool.py"}
            group = {"hooks": [app_hook, other_hook]}
            settings.write_text(
                json.dumps({"hooks": {"PostToolUse": [group]}}), encoding="utf-8"
            )

            uninstall.remove_hooks(
                settings,
                [{"event": "PostToolUse", "group": group}],
            )

            result = json.loads(settings.read_text(encoding="utf-8"))
            self.assertEqual(
                result["hooks"]["PostToolUse"][0]["hooks"], [other_hook]
            )

    @unittest.skipUnless(platform.system() in ("Windows", "Darwin"), "Windows/macOS integration test")
    def test_uninstaller_removes_global_files_created_by_installer_but_keeps_memories(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            env = os.environ.copy()
            env["HOME"] = str(home)
            env["USERPROFILE"] = str(home)
            if platform.system() == "Windows":
                env["LOCALAPPDATA"] = str(home / "AppData" / "Local")
                powershell = os.environ.get("WINDIR", r"C:\Windows") + (
                    r"\System32\WindowsPowerShell\v1.0\powershell.exe"
                )
                install = [
                    powershell, "-NoProfile", "-ExecutionPolicy", "Bypass",
                    "-File", str(ROOT / "install.ps1"), "-Integration", "Claude",
                ]
                uninstall_command = [
                    powershell, "-NoProfile", "-ExecutionPolicy", "Bypass",
                    "-File", str(ROOT / "uninstall.ps1"),
                ]
            else:
                install = ["bash", str(ROOT / "install.sh"), "claude"]
                uninstall_command = ["bash", str(ROOT / "uninstall.sh")]

            run_checked(install, cwd=ROOT, env=env)
            claude = home / ".claude"
            self.assertTrue((claude / "AGENTS.md").is_file())
            self.assertTrue((claude / "CLAUDE.md").is_file())
            memories = home / "Documents" / "ai-cross-mem"
            memories.mkdir(parents=True, exist_ok=True)
            memory = memories / "must-survive.md"
            memory.write_text("keep me", encoding="utf-8")

            run_checked(
                uninstall_command, cwd=ROOT, env=env
            )

            self.assertFalse((claude / "AGENTS.md").exists())
            self.assertFalse((claude / "CLAUDE.md").exists())
            self.assertFalse((claude / "settings.json").exists())
            self.assertTrue(memory.is_file())
            self.assertEqual(memory.read_text(encoding="utf-8"), "keep me")


if __name__ == "__main__":
    unittest.main()
