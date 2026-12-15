import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import unittest

from _support import run_checked


ROOT = Path(__file__).resolve().parents[1]


class InstallerTests(unittest.TestCase):
    def test_windsurf_package_is_self_contained(self):
        package = ROOT / "skills" / "windsurf" / "ai-cross-mem"
        for name in (
            "__init__.py",
            "utils.py",
            "save_memory.py",
            "search_memory.py",
            "update_memory.py",
        ):
            self.assertTrue((package / "scripts" / name).is_file())
        instructions = (package / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn(".codeium/windsurf/skills/ai-cross-mem/scripts", instructions)
        hook = json.loads((ROOT / "hooks" / "windsurf" / "hooks.json").read_text())
        self.assertIn("post_write_code", hook["hooks"])
        configured_hook = hook["hooks"]["post_write_code"][0]
        self.assertTrue(configured_hook["show_output"])
        self.assertIn("powershell", configured_hook)
        hook_script = (ROOT / "hooks" / "windsurf" / "check_memory.py").read_text()
        self.assertIn(".codeium", hook_script)
        self.assertNotIn(".claude", hook_script)

    def test_opencode_package_is_self_contained_and_uses_its_global_locations(self):
        package = ROOT / "skills" / "opencode" / "ai-cross-mem"
        for name in ("utils.py", "save_memory.py", "search_memory.py"):
            self.assertTrue((package / "scripts" / name).is_file())
        skill = (package / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("~/.config/opencode/skills/ai-cross-mem/scripts", skill)
        self.assertIn("ai-cross-mem", skill)
        self.assertIn("--all-projects --query", skill)
        self.assertNotIn("only when the user explicitly asks", skill)
        self.assertTrue((ROOT / "config" / "opencode" / "AGENTS.md").is_file())

    def test_installers_accept_an_explicit_integration_choice(self):
        powershell = (ROOT / "install-integrations.ps1").read_text(encoding="utf-8")
        shell = (ROOT / "install-integrations.sh").read_text(encoding="utf-8")
        self.assertIn(
            '[ValidateSet("Claude", "Windsurf", "OpenCode", "Copilot", "Antigravity", "GeminiCLI", "Codex", "Cursor", "Kiro")]',
            powershell,
        )
        self.assertIn('claude|windsurf|opencode|copilot|antigravity|gemini-cli|codex|cursor|kiro)', shell)

    @unittest.skipIf(os.name == "nt", "POSIX bootstrap test")
    def test_bootstrap_does_not_invoke_the_cli_unless_an_integration_is_explicit(self):
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            script = temp / "install.sh"
            shutil.copy2(ROOT / "install.sh", script)
            filename = "ai_cross_mem-1.2.3-py3-none-any.whl"
            wheel = b"mock release wheel"
            (temp / "wheel").write_bytes(wheel)
            (temp / "checksums").write_text(
                "{}  {}\n".format(hashlib.sha256(wheel).hexdigest(), filename), encoding="utf-8"
            )
            (temp / "release").write_text(json.dumps({
                "tag_name": "v1.2.3",
                "assets": [
                    {"name": filename, "browser_download_url": "https://example.test/wheel"},
                    {"name": "checksums.txt", "browser_download_url": "https://example.test/checksums"},
                ],
            }), encoding="utf-8")
            for name, body in {
                "curl": 'case "$2" in */releases/*) cat "$FIXTURES/release";; '
                        '*) cp "$FIXTURES/${2##*/}" "$4";; esac',
                "pipx": 'case "$1" in install) test -f "$3";; environment) echo "$FIXTURES";; esac',
                "ai-cross-mem": 'printf "%s\\n" "$*" >> "$FIXTURES/cli-calls"',
            }.items():
                stub = temp / name
                stub.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
                stub.chmod(0o755)
            env = dict(os.environ, FIXTURES=directory, AI_CROSS_MEM_VERSION="latest",
                       PATH=directory + os.pathsep + os.environ["PATH"])
            result = run_checked(["sh", str(script)], cwd=temp, env=env)
            self.assertIn("No IDE or CLI integrations were installed", result.stdout)
            self.assertIn("Save changes", result.stdout)
            self.assertFalse((temp / "cli-calls").exists())

            run_checked(["sh", str(script), "--integration", "codex"], cwd=temp, env=env)
            self.assertEqual((temp / "cli-calls").read_text(), "install --integration codex\n")

    @unittest.skipIf(os.name == "nt", "POSIX bootstrap test")
    def test_source_checkout_version_pins_take_priority_over_local_assets(self):
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            script = temp / "install.sh"
            shutil.copy2(ROOT / "install.sh", script)
            (temp / "skills").mkdir()
            (temp / "install-integrations.sh").write_text(
                'printf "local %s\\n" "$1" >> "$FIXTURES/calls"\n', encoding="utf-8"
            )
            filename = "ai_cross_mem-1.2.3-py3-none-any.whl"
            wheel = b"mock release wheel"
            (temp / "wheel").write_bytes(wheel)
            (temp / "checksums").write_text(
                "{}  {}\n".format(hashlib.sha256(wheel).hexdigest(), filename), encoding="utf-8"
            )
            (temp / "release").write_text(json.dumps({
                "tag_name": "v1.2.3",
                "assets": [
                    {"name": filename, "browser_download_url": "https://example.test/wheel"},
                    {"name": "checksums.txt", "browser_download_url": "https://example.test/checksums"},
                ],
            }), encoding="utf-8")
            for name, body in {
                "curl": 'case "$2" in */releases/*) echo "$2" >> "$FIXTURES/requests"; '
                        'cat "$FIXTURES/release";; *) cp "$FIXTURES/${2##*/}" "$4";; esac',
                "pipx": 'case "$1" in install) test -f "$3";; environment) echo "$FIXTURES";; esac',
                "ai-cross-mem": 'printf "release %s\\n" "$*" >> "$FIXTURES/calls"',
            }.items():
                stub = temp / name
                stub.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
                stub.chmod(0o755)
            env = dict(os.environ, FIXTURES=directory, PATH=directory + os.pathsep + os.environ["PATH"])
            env.pop("AI_CROSS_MEM_VERSION", None)
            run_checked(["sh", str(script), "codex"], cwd=temp, env=env)
            self.assertEqual((temp / "calls").read_text(), "local codex\n")
            self.assertFalse((temp / "requests").exists())

            run_checked(
                ["sh", str(script), "--version", "v1.2.3", "--integration", "codex"],
                cwd=temp, env=env,
            )
            env["AI_CROSS_MEM_VERSION"] = "v1.2.3"
            run_checked(["sh", str(script), "codex"], cwd=temp, env=env)
            env["AI_CROSS_MEM_VERSION"] = "v9.9.9"
            run_checked(
                ["sh", str(script), "--version", "v1.2.3", "--integration", "codex"],
                cwd=temp, env=env,
            )
            self.assertEqual((temp / "calls").read_text().splitlines(), [
                "local codex",
                "release install --integration codex",
                "release install --integration codex",
                "release install --integration codex",
            ])
            self.assertEqual((temp / "requests").read_text().splitlines(), [
                "https://api.github.com/repos/hugoafj/ai-cross-mem/releases/tags/v1.2.3",
                "https://api.github.com/repos/hugoafj/ai-cross-mem/releases/tags/v1.2.3",
                "https://api.github.com/repos/hugoafj/ai-cross-mem/releases/tags/v1.2.3",
            ])

    @unittest.skipUnless(os.name == "nt", "Windows PowerShell test")
    def test_windows_source_checkout_validates_pinned_version_before_local_install(self):
        powershell = Path(os.environ.get("WINDIR", r"C:\Windows")) / \
            "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, USERPROFILE=home, HOME=home)
            env.pop("AI_CROSS_MEM_VERSION", None)
            command = [
                str(powershell), "-NoProfile", "-ExecutionPolicy", "Bypass",
                "-File", str(ROOT / "install.ps1"), "-Integration", "Codex",
            ]
            for args, pinned_env in (
                (["-Version", "invalid-version"], {}),
                ([], {"AI_CROSS_MEM_VERSION": "invalid-version"}),
            ):
                with self.subTest(args=args, pinned_env=pinned_env):
                    result = subprocess.run(
                        command + args, cwd=ROOT, env={**env, **pinned_env},
                        capture_output=True, text=True,
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("Invalid release version", result.stderr)
                    self.assertFalse((Path(home) / ".agents").exists())

    def test_release_bootstrappers_download_wheel_verify_sha_and_use_pipx(self):
        powershell = (ROOT / "install.ps1").read_text(encoding="utf-8")
        shell = (ROOT / "install.sh").read_text(encoding="utf-8")
        for script in (powershell, shell):
            self.assertIn("checksums.txt", script)
            self.assertIn("SHA256", script)
            self.assertIn("pipx", script)
            self.assertIn("AI_CROSS_MEM_VERSION", script)
            self.assertIn("/releases/latest", script)
        self.assertIn("Get-FileHash", powershell)
        self.assertIn("pipx install --force", shell)
        self.assertIn('release.get("tag_name"', shell)
        self.assertIn("wheel_parts[1] != tag_version", shell)
        self.assertIn("$release.tag_name", powershell)
        self.assertIn("The release tag and wheel version do not match.", powershell)
        self.assertIn("installing its verified wheel", shell)
        self.assertIn("installing its verified wheel", powershell)

    def test_shell_bootstrapper_uses_the_wheel_matching_the_latest_release_tag(self):
        shell = (ROOT / "install.sh").read_text(encoding="utf-8")
        parser = shell.split(
            "python3 -c '\n", 1
        )[1].split("\n') || fail", 1)[0]
        release = {
            "tag_name": "v1.2.3",
            "assets": [
                {
                    "name": "ai_cross_mem-1.2.3-py3-none-any.whl",
                    "browser_download_url": "https://example.test/wheel",
                },
                {
                    "name": "checksums.txt",
                    "browser_download_url": "https://example.test/checksums",
                },
            ],
        }
        result = subprocess.run(
            [sys.executable, "-c", parser],
            input=json.dumps(release),
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(
            result.stdout.startswith(
                "v1.2.3\tai_cross_mem-1.2.3-py3-none-any.whl\t"
            )
        )

        release["assets"][0]["name"] = "ai_cross_mem-1.2.2-py3-none-any.whl"
        result = subprocess.run(
            [sys.executable, "-c", parser],
            input=json.dumps(release),
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("release tag and wheel version do not match", result.stderr)

    def test_copilot_package_is_self_contained_and_uses_personal_skill_location(self):
        package = ROOT / "skills" / "copilot" / "ai-cross-mem"
        for name in ("utils.py", "save_memory.py", "search_memory.py", "update_memory.py"):
            self.assertTrue((package / "scripts" / name).is_file())
        skill = (package / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("~/.copilot/skills/ai-cross-mem/scripts", skill)
        self.assertIn("--all-projects", skill)
        instructions = (
            ROOT / "config" / "copilot" / "ai-cross-mem.instructions.md"
        ).read_text(encoding="utf-8")
        self.assertIn('applyTo: "**"', instructions)
        self.assertIn("the shared memory across all projects before answering", instructions)

    def test_antigravity_package_is_standalone_for_ide_and_cli_locations(self):
        package = ROOT / "skills" / "antigravity" / "ai-cross-mem"
        for name in ("utils.py", "save_memory.py", "search_memory.py", "update_memory.py"):
            self.assertTrue((package / "scripts" / name).is_file())
        skill = (package / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("~/.gemini/config/skills/ai-cross-mem/scripts", skill)
        self.assertIn("--all-projects", skill)
        self.assertTrue((ROOT / "config" / "antigravity" / "AGENTS.md").is_file())

    def test_gemini_cli_package_uses_global_skill_and_context_locations(self):
        package = ROOT / "skills" / "gemini-cli" / "ai-cross-mem"
        for name in ("utils.py", "save_memory.py", "search_memory.py", "update_memory.py"):
            self.assertTrue((package / "scripts" / name).is_file())
        skill = (package / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("~/.gemini/skills/ai-cross-mem/scripts", skill)
        self.assertIn("--all-projects", skill)
        context = (ROOT / "config" / "gemini-cli" / "GEMINI.md").read_text(encoding="utf-8")
        self.assertIn("ai-cross-mem: Shared Memory System", context)
        self.assertIn("all shared projects", context)

    def test_codex_cursor_and_kiro_packages_use_global_skill_locations(self):
        expected = {
            "codex": ('$HOME/.agents/skills/ai-cross-mem/scripts', "config/codex/AGENTS.md"),
            "cursor": ("~/.cursor/skills/ai-cross-mem/scripts", None),
            "kiro": ("~/.kiro/skills/ai-cross-mem/scripts", "config/kiro/AGENTS.md"),
        }
        for integration, (path, context) in expected.items():
            with self.subTest(integration=integration):
                package = ROOT / "skills" / integration / "ai-cross-mem"
                for name in ("utils.py", "save_memory.py", "search_memory.py", "update_memory.py"):
                    self.assertTrue((package / "scripts" / name).is_file())
                skill = (package / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn(path, skill)
                self.assertIn("--all-projects", skill)
                if context is not None:
                    self.assertTrue((ROOT / context).is_file())

    def test_codex_recall_instructions_require_search_and_use_powershell_safe_commands(self):
        skill = (ROOT / "skills" / "codex" / "ai-cross-mem" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        context = (ROOT / "config" / "codex" / "AGENTS.md").read_text(encoding="utf-8")
        for text in (skill, context):
            self.assertIn("before answering", text)
            self.assertIn("--all-projects", text)
            self.assertIn("unless the search", text)
            self.assertNotIn(" \\\n", text)

    def test_windsurf_hook_configuration_preserves_other_hooks(self):
        with tempfile.TemporaryDirectory() as home:
            config_dir = Path(home) / ".codeium" / "windsurf"
            config_dir.mkdir(parents=True)
            config = config_dir / "hooks.json"
            config.write_text(
                json.dumps({"hooks": {"post_write_code": [
                    {"command": "python user_hook.py"}
                ]}}),
                encoding="utf-8",
            )
            env = os.environ.copy()
            env["USERPROFILE"] = home
            env["HOME"] = home
            run_checked(
                [os.environ.get("PYTHON", "python"), str(ROOT / "hooks" / "windsurf" / "configure.py")],
                cwd=ROOT,
                env=env,
            )
            result = json.loads(config.read_text(encoding="utf-8"))
            commands = [
                entry["command"]
                for entry in result["hooks"]["post_write_code"]
            ]
            self.assertIn("python user_hook.py", commands)
            self.assertTrue(any("ai-cross-mem" in command for command in commands))

    def test_windsurf_reminder_hook_emits_once_per_interval(self):
        with tempfile.TemporaryDirectory() as home:
            env = os.environ.copy()
            env["USERPROFILE"] = home
            env["HOME"] = home
            hook = str(ROOT / "hooks" / "windsurf" / "check_memory.py")
            payload = json.dumps({
                "agent_action_name": "post_write_code",
                "tool_info": {"file_path": "README.md"},
            })
            first = run_checked(
                [sys.executable, hook], input=payload, env=env,
            )
            second = run_checked(
                [sys.executable, hook], input=payload, env=env,
            )
            self.assertIn("ai-cross-mem", first.stdout)
            self.assertEqual(second.stdout, "")

    def test_macos_installer_has_valid_bash_syntax(self):
        msys_bash = Path(r"C:\msys64\usr\bin\bash.exe")
        bash = str(msys_bash) if os.name == "nt" and msys_bash.exists() else shutil.which("bash")
        if not bash or not Path(bash).exists():
            self.skipTest("Bash is not installed; run this test on macOS")
        for script in ("install.sh", "install-integrations.sh", "uninstall.sh"):
            script_path = str(ROOT / script)
            if os.name == "nt" and str(bash).lower().startswith(r"c:\msys64"):
                script_path = subprocess.check_output(
                    [r"C:\msys64\usr\bin\cygpath.exe", "-u", script_path], text=True
                ).strip()
            run_checked([str(bash), "-n", script_path])

    @unittest.skipUnless(platform.system() == "Darwin", "macOS integration test")
    def test_macos_installer_installs_into_isolated_home_idempotently(self):
        with tempfile.TemporaryDirectory() as home:
            home_path = Path(home)
            claude = home_path / ".claude"
            claude.mkdir()
            (claude / "AGENTS.md").write_text("# User rules\n", encoding="utf-8")
            (claude / "CLAUDE.md").write_text("# User Claude config\n", encoding="utf-8")
            settings = claude / "settings.json"
            settings.write_text('{"customSetting": true}\n', encoding="utf-8")

            env = os.environ.copy()
            env["HOME"] = home
            command = ["bash", str(ROOT / "install.sh"), "claude"]
            run_checked(command, cwd=ROOT, env=env)

            skill = claude / "skills" / "ai-cross-mem"
            self.assertTrue((home_path / "Documents" / "ai-cross-mem").is_dir())
            self.assertTrue((skill / "scripts" / "save_memory.py").is_file())
            self.assertTrue((skill / "hooks" / "check_memory.py").is_file())
            self.assertFalse(list(skill.rglob("__pycache__")))
            self.assertFalse(list(skill.rglob("*.pyc")))
            self.assertFalse(list(skill.rglob("__pycache__")))
            self.assertFalse(list(skill.rglob("*.pyc")))
            self.assertIn("User rules", (claude / "AGENTS.md").read_text(encoding="utf-8"))
            self.assertIn("ai-cross-mem", (claude / "AGENTS.md").read_text(encoding="utf-8"))
            installed_settings = json.loads(settings.read_text(encoding="utf-8"))
            self.assertTrue(installed_settings["customSetting"])
            self.assertIn("PostToolUse", installed_settings["hooks"])
            self.assertTrue(list(claude.glob("AGENTS.md.backup-*")))

            run_checked(command, cwd=ROOT, env=env)
            self.assertFalse((skill / "ai-cross-mem").exists())
            settings_after_second_run = json.loads(settings.read_text(encoding="utf-8"))
            hook_commands = [
                hook["hooks"][0]["command"]
                for hook in settings_after_second_run["hooks"]["PostToolUse"]
            ]
            self.assertEqual(sum("check_memory.py" in command for command in hook_commands), 1)

    def test_windows_installer_runs_idempotently_in_windows_powershell(self):
        powershell = os.environ.get("WINDIR", r"C:\Windows") + (
            r"\System32\WindowsPowerShell\v1.0\powershell.exe"
        )
        if not Path(powershell).exists():
            self.skipTest("Windows PowerShell 5.1 is unavailable")

        with tempfile.TemporaryDirectory() as home:
            env = os.environ.copy()
            env["USERPROFILE"] = home
            env["HOME"] = home
            env["LOCALAPPDATA"] = str(Path(home) / "AppData" / "Local")
            command = [
                powershell,
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(ROOT / "install.ps1"),
                "-Integration", "Claude",
            ]
            run_checked(command, cwd=ROOT, env=env)
            claude = Path(home) / ".claude"
            skill = claude / "skills" / "ai-cross-mem"
            self.assertTrue((skill / "scripts" / "save_memory.py").is_file())
            self.assertTrue((skill / "hooks" / "check_memory.py").is_file())
            self.assertTrue((Path(home) / "Documents" / "ai-cross-mem").is_dir())
            self.assertTrue(
                (Path(env["LOCALAPPDATA"]) / "ai-cross-mem" / "install-manifest.json").is_file()
            )

            run_checked(command, cwd=ROOT, env=env)
            self.assertFalse((skill / "ai-cross-mem").exists())
            self.assertIn("ai-cross-mem", (claude / "AGENTS.md").read_text(encoding="utf-8"))

    def test_windows_windsurf_only_does_not_create_claude_files(self):
        powershell = os.environ.get("WINDIR", r"C:\Windows") + (
            r"\System32\WindowsPowerShell\v1.0\powershell.exe"
        )
        if not Path(powershell).exists():
            self.skipTest("Windows PowerShell 5.1 is unavailable")
        with tempfile.TemporaryDirectory() as home:
            env = os.environ.copy()
            env["USERPROFILE"] = home
            env["HOME"] = home
            env["LOCALAPPDATA"] = str(Path(home) / "AppData" / "Local")
            stale_cache = (
                Path(home) / ".codeium" / "windsurf" / "skills" /
                "ai-cross-mem" / "scripts" / "__pycache__"
            )
            stale_cache.mkdir(parents=True)
            run_checked(
                [
                    powershell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                    str(ROOT / "install.ps1"), "-Integration", "Windsurf",
                ],
                cwd=ROOT, env=env,
            )
            windsurf = Path(home) / ".codeium" / "windsurf"
            self.assertTrue(
                (windsurf / "skills" / "ai-cross-mem" / "scripts" / "save_memory.py").is_file()
            )
            self.assertTrue((windsurf / "hooks.json").is_file())
            self.assertFalse(list((windsurf / "skills" / "ai-cross-mem").rglob("__pycache__")))
            self.assertFalse(list((windsurf / "skills" / "ai-cross-mem").rglob("*.pyc")))
            self.assertFalse((Path(home) / ".claude").exists())

    @unittest.skipUnless(platform.system() in ("Windows", "Darwin"), "Windows/macOS integration test")
    def test_opencode_only_installs_its_own_files_and_is_uninstalled_independently(self):
        from _support import run_checked
        import uninstall

        with tempfile.TemporaryDirectory() as home:
            home_path = Path(home)
            env = os.environ.copy()
            env["USERPROFILE"] = home
            env["HOME"] = home
            opencode_config = home_path / ".config" / "opencode"
            opencode_config.mkdir(parents=True)
            opencode_agents = opencode_config / "AGENTS.md"
            opencode_agents.write_text(
                "# User instructions\nkeep this\n\n"
                "<!-- BEGIN AI-CROSS-MEM MANAGED BLOCK -->\n"
                "# ai-cross-mem: Shared Memory System\nold managed text\n"
                "<!-- END AI-CROSS-MEM MANAGED BLOCK -->\n",
                encoding="utf-8",
            )
            if platform.system() == "Windows":
                env["LOCALAPPDATA"] = str(home_path / "AppData" / "Local")
                powershell = os.environ.get("WINDIR", r"C:\Windows") + (
                    r"\System32\WindowsPowerShell\v1.0\powershell.exe"
                )
                command = [
                    powershell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                    str(ROOT / "install.ps1"), "-Integration", "OpenCode",
                ]
            else:
                command = ["bash", str(ROOT / "install.sh"), "opencode"]
            run_checked(command, cwd=ROOT, env=env)

            opencode = home_path / ".config" / "opencode"
            self.assertTrue((opencode / "skills" / "ai-cross-mem" / "scripts" / "save_memory.py").is_file())
            self.assertTrue((opencode / "AGENTS.md").is_file())
            updated_agents = (opencode / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("# User instructions\nkeep this", updated_agents)
            self.assertIn("synonyms or", updated_agents)
            self.assertNotIn("old managed text", updated_agents)
            run_checked(command, cwd=ROOT, env=env)
            self.assertEqual(
                (opencode / "AGENTS.md").read_text(encoding="utf-8"), updated_agents
            )
            self.assertFalse((home_path / ".claude").exists())
            self.assertFalse((home_path / ".codeium").exists())
            self.assertTrue((home_path / "Documents" / "ai-cross-mem").is_dir())

            uninstall.install_state.home_directory = lambda: home_path
            uninstall.install_state.state_directory = lambda: (
                home_path / "AppData" / "Local" / "ai-cross-mem"
                if platform.system() == "Windows"
                else home_path / "Library" / "Application Support" / "ai-cross-mem"
            )
            uninstall.uninstall()
            self.assertFalse((opencode / "skills" / "ai-cross-mem" / "scripts" / "save_memory.py").exists())
            restored_agents = (opencode / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("# User instructions\nkeep this", restored_agents)
            self.assertTrue((home_path / "Documents" / "ai-cross-mem").is_dir())

    @unittest.skipUnless(platform.system() in ("Windows", "Darwin"), "Windows/macOS integration test")
    def test_copilot_only_installs_its_personal_skill_and_uninstalls_independently(self):
        import uninstall

        with tempfile.TemporaryDirectory() as home:
            home_path = Path(home)
            env = os.environ.copy()
            env["USERPROFILE"] = home
            env["HOME"] = home
            if platform.system() == "Windows":
                env["LOCALAPPDATA"] = str(home_path / "AppData" / "Local")
                powershell = os.environ.get("WINDIR", r"C:\Windows") + (
                    r"\System32\WindowsPowerShell\v1.0\powershell.exe"
                )
                command = [
                    powershell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                    str(ROOT / "install.ps1"), "-Integration", "Copilot",
                ]
            else:
                command = ["bash", str(ROOT / "install.sh"), "copilot"]
            run_checked(command, cwd=ROOT, env=env)

            skill = home_path / ".copilot" / "skills" / "ai-cross-mem"
            instructions = (
                home_path / ".copilot" / "instructions" /
                "ai-cross-mem.instructions.md"
            )
            self.assertTrue((skill / "SKILL.md").is_file())
            self.assertTrue((skill / "scripts" / "save_memory.py").is_file())
            self.assertTrue(instructions.is_file())
            self.assertFalse((home_path / ".claude").exists())
            self.assertFalse((home_path / ".config" / "opencode").exists())

            uninstall.install_state.home_directory = lambda: home_path
            uninstall.install_state.state_directory = lambda: (
                home_path / "AppData" / "Local" / "ai-cross-mem"
                if platform.system() == "Windows"
                else home_path / "Library" / "Application Support" / "ai-cross-mem"
            )
            uninstall.uninstall()
            self.assertFalse((skill / "scripts" / "save_memory.py").exists())
            self.assertFalse(instructions.exists())
            self.assertTrue((home_path / "Documents" / "ai-cross-mem").is_dir())

    @unittest.skipUnless(platform.system() in ("Windows", "Darwin"), "Windows/macOS integration test")
    def test_antigravity_only_installs_ide_and_cli_skills_and_uninstalls_independently(self):
        import uninstall

        with tempfile.TemporaryDirectory() as home:
            home_path = Path(home)
            env = os.environ.copy()
            env["USERPROFILE"] = home
            env["HOME"] = home
            if platform.system() == "Windows":
                env["LOCALAPPDATA"] = str(home_path / "AppData" / "Local")
                powershell = os.environ.get("WINDIR", r"C:\Windows") + (
                    r"\System32\WindowsPowerShell\v1.0\powershell.exe"
                )
                command = [
                    powershell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                    str(ROOT / "install.ps1"), "-Integration", "Antigravity",
                ]
            else:
                command = ["bash", str(ROOT / "install.sh"), "antigravity"]
            run_checked(command, cwd=ROOT, env=env)

            app_skill = (
                home_path / ".gemini" / "config" / "skills" / "ai-cross-mem"
            )
            cli_skill = (
                home_path / ".gemini" / "antigravity-cli" / "skills" / "ai-cross-mem"
            )
            agents = home_path / ".gemini" / "AGENTS.md"
            self.assertTrue((app_skill / "SKILL.md").is_file())
            self.assertTrue((cli_skill / "scripts" / "save_memory.py").is_file())
            self.assertTrue(agents.is_file())
            self.assertFalse((home_path / ".claude").exists())
            self.assertFalse((home_path / ".copilot").exists())

            uninstall.install_state.home_directory = lambda: home_path
            uninstall.install_state.state_directory = lambda: (
                home_path / "AppData" / "Local" / "ai-cross-mem"
                if platform.system() == "Windows"
                else home_path / "Library" / "Application Support" / "ai-cross-mem"
            )
            uninstall.uninstall()
            self.assertFalse((app_skill / "SKILL.md").exists())
            self.assertFalse((cli_skill / "scripts" / "save_memory.py").exists())
            self.assertFalse(agents.exists())
            self.assertTrue((home_path / "Documents" / "ai-cross-mem").is_dir())

    @unittest.skipUnless(platform.system() in ("Windows", "Darwin"), "Windows/macOS integration test")
    def test_gemini_cli_only_installs_its_skill_and_global_context_independently(self):
        import uninstall

        with tempfile.TemporaryDirectory() as home:
            home_path = Path(home)
            env = os.environ.copy()
            env["USERPROFILE"] = home
            env["HOME"] = home
            if platform.system() == "Windows":
                env["LOCALAPPDATA"] = str(home_path / "AppData" / "Local")
                powershell = os.environ.get("WINDIR", r"C:\Windows") + (
                    r"\System32\WindowsPowerShell\v1.0\powershell.exe"
                )
                command = [
                    powershell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                    str(ROOT / "install.ps1"), "-Integration", "GeminiCLI",
                ]
            else:
                command = ["bash", str(ROOT / "install.sh"), "gemini-cli"]
            run_checked(command, cwd=ROOT, env=env)

            skill = home_path / ".gemini" / "skills" / "ai-cross-mem"
            context = home_path / ".gemini" / "GEMINI.md"
            self.assertTrue((skill / "SKILL.md").is_file())
            self.assertTrue((skill / "scripts" / "search_memory.py").is_file())
            self.assertTrue(context.is_file())
            self.assertFalse((home_path / ".gemini" / "AGENTS.md").exists())
            self.assertFalse((home_path / ".claude").exists())

            uninstall.install_state.home_directory = lambda: home_path
            uninstall.install_state.state_directory = lambda: (
                home_path / "AppData" / "Local" / "ai-cross-mem"
                if platform.system() == "Windows"
                else home_path / "Library" / "Application Support" / "ai-cross-mem"
            )
            uninstall.uninstall()
            self.assertFalse((skill / "SKILL.md").exists())
            self.assertFalse(context.exists())
            self.assertTrue((home_path / "Documents" / "ai-cross-mem").is_dir())

    @unittest.skipUnless(platform.system() in ("Windows", "Darwin"), "Windows/macOS integration test")
    def test_codex_cursor_and_kiro_install_and_uninstall_independently(self):
        import uninstall

        destinations = {
            "Codex": (".agents/skills/ai-cross-mem", ".codex/AGENTS.md"),
            "Cursor": (".cursor/skills/ai-cross-mem", None),
            "Kiro": (".kiro/skills/ai-cross-mem", ".kiro/steering/AGENTS.md"),
        }
        for integration, (skill_relative, context_relative) in destinations.items():
            with self.subTest(integration=integration), tempfile.TemporaryDirectory() as home:
                home_path = Path(home)
                env = os.environ.copy()
                env["USERPROFILE"] = home
                env["HOME"] = home
                if platform.system() == "Windows":
                    env["LOCALAPPDATA"] = str(home_path / "AppData" / "Local")
                    powershell = os.environ.get("WINDIR", r"C:\Windows") + (
                        r"\System32\WindowsPowerShell\v1.0\powershell.exe"
                    )
                    command = [
                        powershell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                        str(ROOT / "install.ps1"), "-Integration", integration,
                    ]
                else:
                    command = ["bash", str(ROOT / "install.sh"), integration.lower()]
                run_checked(command, cwd=ROOT, env=env)

                skill = home_path / Path(skill_relative)
                context = home_path / Path(context_relative) if context_relative else None
                self.assertTrue((skill / "SKILL.md").is_file())
                self.assertTrue((skill / "scripts" / "search_memory.py").is_file())
                if context is not None:
                    self.assertTrue(context.is_file())
                self.assertFalse((home_path / ".claude").exists())

                uninstall.install_state.home_directory = lambda: home_path
                uninstall.install_state.state_directory = lambda: (
                    home_path / "AppData" / "Local" / "ai-cross-mem"
                    if platform.system() == "Windows"
                    else home_path / "Library" / "Application Support" / "ai-cross-mem"
                )
                uninstall.uninstall()
                self.assertFalse((skill / "SKILL.md").exists())
                if context is not None:
                    self.assertFalse(context.exists())
                self.assertTrue((home_path / "Documents" / "ai-cross-mem").is_dir())


if __name__ == "__main__":
    unittest.main()
