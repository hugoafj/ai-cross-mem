import sys
import json
from pathlib import Path
import tempfile
import unittest
import types
from unittest import mock

from textual.widgets import Checkbox, DataTable, Input, Static, TextArea


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ai_cross_mem.tui import AiCrossMemApp, MENU_ITEMS  # noqa: E402


class TuiTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.state = tempfile.TemporaryDirectory()
        self.addCleanup(self.state.cleanup)
        patcher = mock.patch(
            "ai_cross_mem.tui.cli._state_directory", return_value=Path(self.state.name)
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    async def test_star_prompt_appears_once_after_first_opening(self):
        with mock.patch("ai_cross_mem.tui.cli._manifest", return_value=None), \
                mock.patch("ai_cross_mem.tui.webbrowser.open") as open_browser:
            first = AiCrossMemApp()
            async with first.run_test(size=(80, 23)):
                self.assertFalse(first.query_one("#star-prompt").display)

            second = AiCrossMemApp()
            async with second.run_test(size=(80, 23)) as pilot:
                prompt = second.query_one("#star-prompt")
                self.assertTrue(prompt.display)
                self.assertLessEqual(prompt.region.bottom, second.query_one("#workspace").content_region.bottom)
                await pilot.click("#star-dismiss")
                self.assertFalse(prompt.display)
                open_browser.assert_not_called()

            third = AiCrossMemApp()
            async with third.run_test(size=(80, 23)):
                self.assertFalse(third.query_one("#star-prompt").display)

    async def test_star_link_opens_only_after_explicit_choice(self):
        with mock.patch("ai_cross_mem.tui.cli._manifest", return_value=None), \
                mock.patch("ai_cross_mem.tui.webbrowser.open", return_value=True) as open_browser:
            first = AiCrossMemApp()
            async with first.run_test(size=(120, 40)):
                pass
            second = AiCrossMemApp()
            async with second.run_test(size=(120, 40)) as pilot:
                open_browser.assert_not_called()
                await pilot.click("#star-open")
                open_browser.assert_called_once_with("https://github.com/hugoafj/ai-cross-mem")
                self.assertFalse(second.query_one("#star-prompt").display)

    async def test_star_prompt_waits_for_enough_space(self):
        with mock.patch("ai_cross_mem.tui.cli._manifest", return_value=None):
            first = AiCrossMemApp()
            async with first.run_test(size=(80, 23)):
                pass
            second = AiCrossMemApp()
            async with second.run_test(size=(80, 15)) as pilot:
                self.assertFalse(second.query_one("#star-prompt").display)
                await pilot.resize_terminal(70, 23)
                await pilot.pause()
                self.assertFalse(second.query_one("#star-prompt").display)
                await pilot.resize_terminal(80, 23)
                await pilot.pause()
                self.assertTrue(second.query_one("#star-prompt").display)
                await pilot.resize_terminal(80, 15)
                await pilot.pause()
                self.assertFalse(second.query_one("#star-prompt").display)
                await pilot.resize_terminal(80, 23)
                await pilot.pause()
                self.assertTrue(second.query_one("#star-prompt").display)

    async def test_star_prompt_is_not_consumed_when_home_is_hidden(self):
        with mock.patch("ai_cross_mem.tui.cli._manifest", return_value=None):
            first = AiCrossMemApp()
            async with first.run_test(size=(80, 23)):
                pass
            second = AiCrossMemApp()
            async with second.run_test(size=(80, 15)) as pilot:
                second._show_view("status")
                await pilot.resize_terminal(80, 23)
                await pilot.pause()
                self.assertFalse(second.query_one("#star-prompt").display)
                second._show_view("home")
                self.assertTrue(second.query_one("#star-prompt").display)
            third = AiCrossMemApp()
            async with third.run_test(size=(80, 23)):
                self.assertFalse(third.query_one("#star-prompt").display)

    async def test_star_prompt_handles_unavailable_local_state(self):
        state_file = Path(self.state.name) / "not-a-directory"
        state_file.write_text("keep", encoding="utf-8")
        with mock.patch("ai_cross_mem.tui.cli._state_directory", return_value=state_file), \
                mock.patch("ai_cross_mem.tui.cli._manifest", return_value=None):
            app = AiCrossMemApp()
            async with app.run_test(size=(80, 23)):
                self.assertFalse(app.query_one("#star-prompt").display)
        self.assertEqual(state_file.read_text(encoding="utf-8"), "keep")

    async def test_star_link_displays_url_when_browser_is_unavailable(self):
        with mock.patch("ai_cross_mem.tui.cli._manifest", return_value=None), \
                mock.patch("ai_cross_mem.tui.webbrowser.open", return_value=False):
            first = AiCrossMemApp()
            async with first.run_test(size=(120, 40)):
                pass
            second = AiCrossMemApp()
            async with second.run_test(size=(120, 40)) as pilot:
                await pilot.click("#star-open")
                self.assertTrue(second.query_one("#star-prompt").display)
                self.assertIn("https://github.com/hugoafj/ai-cross-mem",
                              str(second.query_one("#star-prompt-message", Static).renderable))

    async def test_notebook_logo_adapts_to_terminal_height(self):
        app = AiCrossMemApp()
        with mock.patch("ai_cross_mem.tui.cli._manifest", return_value=None):
            async with app.run_test(size=(120, 40)) as pilot:
                art = app.query_one("#notebook-art", Static)
                title = app.query_one("#logo", Static)
                self.assertTrue(art.display)
                self.assertIn(".--------------.", str(art.renderable))
                self.assertLessEqual(art.region.bottom, title.region.y)
                await pilot.resize_terminal(80, 30)
                await pilot.pause()
                self.assertTrue(art.display)
                await pilot.press(*(["down"] * (len(MENU_ITEMS) - 1)))
                self.assertEqual(app.query_one("#main-menu").highlighted, len(MENU_ITEMS) - 1)
                await pilot.resize_terminal(80, 23)
                await pilot.pause()
                self.assertFalse(art.display)
                app.query_one("#main-menu").highlighted = 0
                await pilot.press("down", "enter")
                self.assertEqual(app.current_view, "integrations")
                await pilot.resize_terminal(120, 40)
                await pilot.pause()
                self.assertTrue(art.display)

    async def test_windows_update_starts_external_updater_and_exits(self):
        app = AiCrossMemApp()
        with mock.patch("ai_cross_mem.tui.cli._manifest", return_value=None), \
                mock.patch("ai_cross_mem.tui.cli.platform.system", return_value="Windows"), \
                mock.patch("ai_cross_mem.tui.cli._start_windows_update") as start, \
                mock.patch("ai_cross_mem.tui.cli._run_python_resource") as run, \
                mock.patch.object(app, "exit") as exit_app:
            async with app.run_test(size=(120, 40)):
                app._start_operation("update", "Updating...")
                await app.workers.wait_for_complete()
                start.assert_called_once_with()
                run.assert_not_called()
                exit_app.assert_called_once_with()

    async def test_windows_update_launch_failure_keeps_tui_open(self):
        app = AiCrossMemApp()
        with mock.patch("ai_cross_mem.tui.cli._manifest", return_value=None), \
                mock.patch("ai_cross_mem.tui.cli.platform.system", return_value="Windows"), \
                mock.patch("ai_cross_mem.tui.cli._start_windows_update",
                           side_effect=OSError("launch failed")), \
                mock.patch.object(app, "exit") as exit_app:
            async with app.run_test(size=(120, 40)):
                app._start_operation("update", "Updating...")
                await app.workers.wait_for_complete()
                output = str(app.query_one("#update-output", Static).renderable)
                self.assertIn("launch failed", output)
                exit_app.assert_not_called()

    async def test_update_success_keeps_restart_instructions_visible(self):
        app = AiCrossMemApp()
        result = types.SimpleNamespace(stdout="Updated ai-cross-mem.", stderr="")
        with mock.patch("ai_cross_mem.tui.cli._manifest", return_value=None), \
                mock.patch("ai_cross_mem.tui.cli.platform.system", return_value="Darwin"), \
                mock.patch("ai_cross_mem.tui.cli._run_python_resource", return_value=result), \
                mock.patch.object(app, "_check_latest_release") as check:
            async with app.run_test(size=(120, 40)) as pilot:
                app._show_view("update")
                app._start_operation("update", "Updating...")
                await app.workers.wait_for_complete()
                output = str(app.query_one("#update-output", Static).renderable)
                self.assertIn("Close and reopen ai-cm", output)
                self.assertIn("Updated ai-cross-mem", output)
                check.assert_not_called()

    async def test_scalable_menu_keyboard_navigation_and_mouse_selection(self):
        app = AiCrossMemApp()
        with mock.patch("ai_cross_mem.tui.cli._manifest", return_value=None):
            async with app.run_test(size=(120, 40)) as pilot:
                menu = app.query_one("#main-menu")
                self.assertEqual(len(menu._options), len(MENU_ITEMS))
                self.assertGreater(app.query_one("#layout").region.width, 100)
                self.assertGreater(app.query_one("#workspace").region.width, 60)
                self.assertGreater(app.query_one("#view-home").region.width, 50)
                for color in (
                    "#B3994D",
                    "#768948",
                    "#607744",
                    "#34623F",
                    "#1E2F23",
                ):
                    self.assertIn(color, AiCrossMemApp.CSS)
                self.assertIn(
                    "background: #1E2F23;\n        color: #FFFFFF;\n        text-style: bold;",
                    AiCrossMemApp.CSS,
                )
                self.assertIn(
                    "Checkbox:focus > .toggle--label {\n"
                    "        color: #FFFFFF;\n"
                    "        background: #1E2F23;\n"
                    "        text-style: bold;",
                    AiCrossMemApp.CSS,
                )
                self.assertNotIn("#E88AAE", AiCrossMemApp.CSS)
                self.assertNotIn("#brain-art", AiCrossMemApp.CSS)
                self.assertEqual(len(app.query("#brain-art")), 0)
                self.assertIn("MEMORY,", str(app.query_one("#view-home .view-title").renderable))
                home_intro = str(app.query_one("#home-intro").renderable)
                self.assertIn("shares project memories", home_intro)
                self.assertIn("browse or search memories", home_intro)
                await pilot.press("down", "enter")
                self.assertEqual(app.current_view, MENU_ITEMS[1][0])
                await pilot.press("right")
                self.assertEqual(app.focused.id, "integration-claude")
                await pilot.press("down")
                self.assertEqual(app.focused.id, "integration-windsurf")
                await pilot.press("left")
                self.assertEqual(app.focused.id, "main-menu")
                await pilot.click("#main-menu", offset=(3, 1))
                help_line = str(app.query_one("#help-line").renderable)
                self.assertIn("Space toggle", help_line)
                self.assertIn("Ctrl+P command palette", help_line)
                await pilot.press("ctrl+p")
                self.assertEqual(type(app.screen).__name__, "CommandPalette")

    async def test_save_changes_only_applies_the_difference_and_reloads_installed_state(self):
        app = AiCrossMemApp()
        claude = "/home/example/.claude/AGENTS.md"
        windsurf = "/home/example/.codeium/windsurf/AGENTS.md"
        opencode = "/home/example/.config/opencode/AGENTS.md"
        codex = "/home/example/.agents/skills/ai-cross-mem/SKILL.md"
        items = {claude: {}, windsurf: {}, opencode: {}}

        def install(integration, capture_output):
            items[codex] = {}
            return types.SimpleNamespace(stdout="Created integration files.", stderr="")

        def uninstall(*args, **kwargs):
            paths = {"claude": claude, "windsurf": windsurf}
            items.pop(paths[args[-1]])

        with mock.patch("ai_cross_mem.tui.cli._manifest", return_value={"items": items}), \
                mock.patch("ai_cross_mem.tui.cli._run_installer", side_effect=install) as installer, \
                mock.patch("ai_cross_mem.tui.cli._run_python_resource", side_effect=uninstall) as remove:
            async with app.run_test(size=(120, 40)) as pilot:
                await pilot.press("down", "right")
                review = app.query_one("#review")
                self.assertTrue(review.disabled)
                for name in ("claude", "windsurf", "opencode"):
                    self.assertTrue(app.query_one("#integration-" + name, Checkbox).value)
                self.assertFalse(app.query_one("#integration-codex", Checkbox).value)

                await pilot.press("space", "down", "space")
                app.query_one("#integration-codex", Checkbox).focus()
                await pilot.press("space")
                await pilot.click("#review")
                summary = str(app.query_one("#summary", Static).renderable)
                self.assertIn("Install: Codex", summary)
                self.assertIn("Remove: Claude, Windsurf", summary)
                self.assertNotIn("OpenCode", summary)
                installer.assert_not_called()
                remove.assert_not_called()

                await pilot.press("enter")
                await app.workers.wait_for_complete()
                installer.assert_called_once_with("codex", capture_output=True)
                self.assertEqual(remove.call_args_list, [
                    mock.call("uninstall.py", "--integration", "claude", capture_output=True),
                    mock.call("uninstall.py", "--integration", "windsurf", capture_output=True),
                ])
                self.assertTrue(app.query_one("#integration-opencode", Checkbox).value)
                self.assertTrue(app.query_one("#integration-codex", Checkbox).value)
                self.assertFalse(app.query_one("#integration-claude", Checkbox).value)
                self.assertFalse(app.query_one("#integration-windsurf", Checkbox).value)
                self.assertTrue(review.disabled)
                output = app.query_one("#integration-output", TextArea).text
                self.assertIn("Created integration files.", output)
                self.assertIn("Removed: claude", output)

    async def test_unchecking_the_last_integration_can_be_saved(self):
        app = AiCrossMemApp()
        items = {"/home/example/.claude/AGENTS.md": {}}
        with mock.patch("ai_cross_mem.tui.cli._manifest", return_value={"items": items}), \
                mock.patch("ai_cross_mem.tui.cli._run_installer") as installer, \
                mock.patch("ai_cross_mem.tui.cli._run_python_resource",
                           side_effect=lambda *args, **kwargs: items.clear()) as remove:
            async with app.run_test(size=(120, 40)) as pilot:
                await pilot.press("down", "right", "space")
                await pilot.click("#review")
                await pilot.press("enter")
                await app.workers.wait_for_complete()
                remove.assert_called_once_with(
                    "uninstall.py", "--integration", "claude", capture_output=True,
                )
                installer.assert_not_called()
                self.assertFalse(app.query_one("#integration-claude", Checkbox).value)
                self.assertTrue(app.query_one("#review").disabled)

    async def test_arrows_reach_save_and_confirmation_in_a_short_terminal(self):
        app = AiCrossMemApp()
        with mock.patch("ai_cross_mem.tui.cli._manifest", return_value=None):
            async with app.run_test(size=(80, 23)) as pilot:
                await pilot.press("down", "right", "space")
                self.assertEqual(app.focused.id, "integration-claude")
                await pilot.press(*(["down"] * 9))
                self.assertEqual(app.focused.id, "review")
                self.assertEqual(str(app.query_one("#review").label), "Save changes")
                await pilot.press("enter", "right")
                self.assertEqual(app.focused.id, "cancel-review")
                self.assertLessEqual(
                    app.focused.region.bottom, app.query_one("#view-integrations").region.bottom
                )
                await pilot.press("enter")
                self.assertEqual(app.focused.id, "review")
                self.assertFalse(app.query_one("#integration-review").display)

    async def test_projects_show_memory_metadata_and_open_full_content(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            project = home / "Documents" / "ai-cross-mem" / "sample-project"
            project.mkdir(parents=True)
            memory = project / "decision.md"
            memory.write_text(
                "---\ntitle: Release decision\ntype: architecture\ndate: 2026-01-02\n---\n"
                "# Release decision\n\nKeep the wheel verified.\n",
                encoding="utf-8",
            )
            app = AiCrossMemApp()
            with mock.patch("ai_cross_mem.tui.cli._manifest", return_value=None), \
                    mock.patch("ai_cross_mem.tui.cli._home_directory", return_value=home):
                async with app.run_test(size=(120, 40)):
                    app._refresh_projects()
                    self.assertEqual(app.memory_projects[0].name, "sample-project")
                    app._show_project("sample-project")
                    self.assertEqual(app.memory_results[0]["type"], "architecture")
                    app._open_memory(app.memory_results[0], "project-detail")
                    self.assertIn(
                        "Keep the wheel verified.",
                        app.query_one("#memory-detail-content", TextArea).text,
                    )

    async def test_memory_search_is_global_and_search_field_is_available(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            project = home / "Documents" / "ai-cross-mem" / "sample-project"
            project.mkdir(parents=True)
            memory = project / "release.md"
            memory.write_text("# Release workflow\n\nVerify checksums.\n", encoding="utf-8")
            app = AiCrossMemApp()
            result = {"title": "Release workflow", "project": "sample-project", "path": str(memory)}
            response = types.SimpleNamespace(stdout=json.dumps({"results": [result]}))
            with mock.patch("ai_cross_mem.tui.cli._manifest", return_value=None), \
                    mock.patch("ai_cross_mem.tui.cli._home_directory", return_value=home), \
                    mock.patch("ai_cross_mem.tui.cli._resource_root", return_value=Path(directory)), \
                    mock.patch("ai_cross_mem.tui.subprocess.run", return_value=response) as run_search, \
                    mock.patch.object(
                        app, "call_from_thread",
                        side_effect=lambda callback, *args: callback(*args),
                    ):
                async with app.run_test(size=(120, 40)):
                    app.query_one("#memory-query", Input).value = "release checksum"
                    app._search_worker("release checksum")
                    self.assertEqual(app.memory_results[0]["title"], "Release workflow")
                    self.assertIn("--all-projects", run_search.call_args.args[0])
                    self.assertIn("release checksum", run_search.call_args.args[0])
                    self.assertIsInstance(app.query_one("#search-results-table"), DataTable)

    async def test_version_comparison_handles_short_semver(self):
        self.assertGreater(AiCrossMemApp._version_key("v1.2.1"), AiCrossMemApp._version_key("0.9"))
        self.assertEqual(AiCrossMemApp._version_key("v1.2"), (1, 2, 0))


if __name__ == "__main__":
    unittest.main()
