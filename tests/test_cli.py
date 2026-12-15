import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
CLI_PATH = ROOT / "src" / "ai_cross_mem" / "cli.py"


class CliExit(Exception):
    def __init__(self, code=0):
        self.code = code


class FakeTyperApp:
    def __init__(self, **kwargs):
        self.commands = {}

    def command(self, *args, **kwargs):
        def register(function):
            self.commands[function.__name__] = function
            return function
        return register

    def __call__(self):
        return None


def load_cli():
    messages = []
    fake_typer = types.ModuleType("typer")
    fake_typer.Typer = FakeTyperApp
    fake_typer.Option = lambda default=None, *args, **kwargs: default
    fake_typer.BadParameter = ValueError
    fake_typer.Exit = CliExit
    fake_typer.echo = lambda message, err=False: messages.append((message, err))
    fake_typer.prompt = lambda message, default=None: default
    spec = importlib.util.spec_from_file_location("_ai_cross_mem_cli_test", CLI_PATH)
    module = importlib.util.module_from_spec(spec)
    with mock.patch.dict(sys.modules, {"typer": fake_typer}):
        spec.loader.exec_module(module)
    return module, messages


class CliTests(unittest.TestCase):
    def test_windows_update_launches_external_updater_and_returns(self):
        cli, messages = load_cli()
        with mock.patch.object(cli.platform, "system", return_value="Windows"), \
                mock.patch.object(cli, "_start_windows_update") as start, \
                mock.patch.object(cli, "_run_python_resource") as run:
            cli.update(yes=True)
        start.assert_called_once_with()
        run.assert_not_called()
        self.assertTrue(any("window" in message.lower() for message, _ in messages))

    def test_windows_updater_runs_copy_with_base_python_and_waits_for_parent(self):
        cli, _ = load_cli()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            resources = root / "resources"
            resources.mkdir()
            (resources / "update.py").write_text("# updater", encoding="utf-8")
            stage = root / "stage"
            stage.mkdir()
            python = root / "python.exe"
            python.touch()
            with mock.patch.object(cli, "_resource_root", return_value=resources), \
                    mock.patch.object(cli.sys, "_base_executable", str(python)), \
                    mock.patch("tempfile.mkdtemp", return_value=str(stage)), \
                    mock.patch.object(cli.subprocess, "Popen") as popen:
                cli._start_windows_update()
            self.assertEqual((stage / "update.py").read_text(encoding="utf-8"), "# updater")
            args = popen.call_args.args[0]
            self.assertEqual(args[:2], [str(python.resolve()), str(stage / "update.py")])
            self.assertEqual(args[2:], ["--wait-for-pid", str(os.getpid())])
            self.assertNotEqual(popen.call_args.kwargs["cwd"], str(resources))
            self.assertNotEqual(popen.call_args.kwargs["creationflags"], 0)
            self.assertNotIn("PYTHONPATH", popen.call_args.kwargs["env"])
            self.assertNotIn("VIRTUAL_ENV", popen.call_args.kwargs["env"])

    def test_macos_update_remains_synchronous(self):
        cli, _ = load_cli()
        with mock.patch.object(cli.platform, "system", return_value="Darwin"), \
                mock.patch.object(cli, "_run_python_resource") as run:
            cli.update(yes=True)
        run.assert_called_once_with("update.py", "--yes")

    def test_windows_launch_failure_is_reported(self):
        cli, messages = load_cli()
        with mock.patch.object(cli.platform, "system", return_value="Windows"), \
                mock.patch.object(cli, "_start_windows_update", side_effect=OSError("launch failed")):
            with self.assertRaises(CliExit):
                cli.update(yes=True)
        self.assertTrue(any("launch failed" in message and err for message, err in messages))

    def test_status_reports_integrations_from_install_manifest(self):
        cli, messages = load_cli()
        manifest = {
            "items": {
                "C:/Users/example/.config/opencode/AGENTS.md": {},
                "C:/Users/example/.agents/skills/ai-cross-mem/SKILL.md": {},
            }
        }
        with mock.patch.object(cli, "_manifest", return_value=manifest):
            cli.status()
        self.assertIn(("Integrations: codex, opencode", False), messages)

    def test_install_runs_existing_windows_installer_for_selected_integration(self):
        cli, _ = load_cli()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "install-integrations.ps1").touch()
            with mock.patch.object(cli, "_resource_root", return_value=root), \
                    mock.patch.object(cli.platform, "system", return_value="Windows"), \
                    mock.patch.object(cli.subprocess, "run") as run:
                cli._run_installer("gemini-cli")
        command = run.call_args.args[0]
        self.assertEqual(command[-1], "GeminiCLI")
        self.assertTrue(command[5].endswith("install-integrations.ps1"))

    def test_installer_can_capture_output_for_the_interactive_tui(self):
        cli, _ = load_cli()
        with mock.patch.object(cli, "_resource_root", return_value=Path("resources")), \
                mock.patch.object(cli.platform, "system", return_value="Windows"), \
                mock.patch.object(cli.subprocess, "run") as run:
            cli._run_installer("codex", capture_output=True)
        self.assertTrue(run.call_args.kwargs["capture_output"])
        self.assertTrue(run.call_args.kwargs["text"])

    def test_install_without_an_integration_only_shows_setup_directions(self):
        cli, messages = load_cli()
        with mock.patch.object(cli.typer, "prompt") as prompt, \
                mock.patch.object(cli, "_run_installer") as run_installer:
            cli.install()
        prompt.assert_not_called()
        run_installer.assert_not_called()
        self.assertTrue(any("ai-cm" in message and "Save changes" in message for message, _ in messages))

    def test_legacy_both_does_not_install_any_integration(self):
        cli, messages = load_cli()
        with mock.patch.object(cli.subprocess, "run") as run:
            cli.install("both")
        run.assert_not_called()
        self.assertNotIn("both", cli.INTEGRATIONS)
        self.assertTrue(any("No integrations were changed" in message for message, _ in messages))

    def test_legacy_updater_command_succeeds_without_writing_integrations(self):
        with tempfile.TemporaryDirectory() as directory:
            env = os.environ.copy()
            env.update({
                "HOME": directory,
                "USERPROFILE": directory,
                "LOCALAPPDATA": str(Path(directory) / "AppData" / "Local"),
                "PYTHONPATH": str(ROOT / "src"),
            })
            result = subprocess.run(
                [sys.executable, "-m", "ai_cross_mem.cli", "install", "--integration", "both"],
                env=env, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("No integrations were changed", result.stdout)
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_search_runs_bundled_searcher_and_displays_results(self):
        cli, messages = load_cli()
        response = {
            "results": [{
                "project": "demo",
                "title": "A saved decision",
                "date": "2026-12-06",
                "type": "decision",
                "snippet": "We chose a safe approach.",
                "path": "C:/memories/saved.md",
            }]
        }
        with mock.patch.object(cli, "_resource_root", return_value=Path("package")), \
                mock.patch.object(
                    cli.subprocess,
                    "run",
                    return_value=types.SimpleNamespace(stdout=json.dumps(response)),
                ) as run:
            cli.search("safe", all_projects=True)
        normalized = run.call_args.args[0][1].replace("\\", "/")
        self.assertIn("skills/claude/ai-cross-mem/scripts/search_memory.py", normalized)
        self.assertTrue(any("A saved decision" in message for message, _ in messages))

    def test_installed_commands_include_all_requested_operations(self):
        cli, _ = load_cli()
        self.assertEqual(
            set(cli.app.commands),
            {"install", "update", "uninstall", "status", "doctor", "search"},
        )

    def test_main_launches_tui_when_no_arguments_are_given(self):
        cli, _ = load_cli()
        fake_tui = types.ModuleType("ai_cross_mem.tui")
        fake_tui.run = mock.Mock()
        with mock.patch.object(cli.sys, "argv", ["ai-cross-mem"]), \
                mock.patch.dict(sys.modules, {"ai_cross_mem.tui": fake_tui}):
            cli.main()
        fake_tui.run.assert_called_once_with()

    def test_main_keeps_explicit_commands_on_typer_cli(self):
        cli, _ = load_cli()
        with mock.patch.object(cli.sys, "argv", ["ai-cross-mem", "status"]), \
                mock.patch.object(type(cli.app), "__call__") as run_cli:
            cli.main()
        run_cli.assert_called_once_with()

    def test_uninstall_can_target_one_integration(self):
        cli, _ = load_cli()
        with mock.patch.object(cli, "_run_python_resource") as run_resource:
            cli.uninstall(integration="Codex")
        run_resource.assert_called_once_with("uninstall.py", "--integration", "codex")

    def test_doctor_fix_reruns_installers_for_detected_integrations(self):
        cli, messages = load_cli()
        manifest = {
            "items": {
                "C:/Users/example/.config/opencode/AGENTS.md": {},
                "C:/Users/example/.agents/skills/ai-cross-mem/SKILL.md": {},
            }
        }
        with mock.patch.object(cli.platform, "system", return_value="Windows"), \
                mock.patch.object(cli, "_home_directory", return_value=Path(tempfile.gettempdir())), \
                mock.patch.object(cli, "_manifest", return_value=manifest), \
                mock.patch.object(cli, "_run_installer") as run_installer:
            cli.doctor(fix=True)
        self.assertEqual(
            run_installer.call_args_list,
            [mock.call("codex"), mock.call("opencode")],
        )
        self.assertTrue(any("Repair completed." in message for message, _ in messages))


if __name__ == "__main__":
    unittest.main()
