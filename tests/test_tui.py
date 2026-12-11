import sys
import json
from pathlib import Path
import tempfile
import unittest
import types
from unittest import mock

from textual.widgets import Checkbox, DataTable, Input, Select, Static, TextArea


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ai_cross_mem.tui import AiCrossMemApp, MENU_ITEMS  # noqa: E402


class TuiTests(unittest.IsolatedAsyncioTestCase):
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
                await pilot.click("#main-menu", offset=(3, 1))
                self.assertIn("enter/next", str(app.query_one("#help-line").renderable))

    async def test_install_picker_starts_empty_and_does_not_remove_detected_integrations(self):
        app = AiCrossMemApp()
        manifest = {"items": {"C:/Users/example/.config/opencode/AGENTS.md": {}}}
        with mock.patch("ai_cross_mem.tui.cli._manifest", return_value=manifest):
            async with app.run_test(size=(120, 40)) as pilot:
                review = app.query_one("#review")
                self.assertFalse(review.display)
                self.assertFalse(app.query_one("#integration-opencode", Checkbox).value)
                self.assertEqual(app.query_one("#remove-integration-select", Select).value, Select.BLANK)
                app.query_one("#integration-opencode", Checkbox).value = True
                app.query_one("#integration-codex", Checkbox).value = True
                app._update_integration_actions()
                self.assertTrue(review.display)
                app._review_install()
                summary = str(app.query_one("#summary", Static).renderable)
                self.assertIn("Install or refresh these integrations: opencode, codex", summary)
                self.assertIn("No other detected integrations will be removed.", summary)
                self.assertEqual(app.selected_integrations, ["opencode", "codex"])
                self.assertEqual(str(app.query_one("#confirm").label), "Confirm installation")
                self.assertEqual(str(app.query_one("#review").label), "Install selected (2)")
                self.assertIn(
                    ("OpenCode", "opencode"),
                    app.query_one("#remove-integration-select", Select)._options,
                )

    async def test_install_operation_only_runs_installers_for_user_selection(self):
        app = AiCrossMemApp()
        installer_result = types.SimpleNamespace(
            stdout="Created integration files.", stderr=""
        )
        with mock.patch("ai_cross_mem.tui.cli._manifest", return_value=None), \
                mock.patch(
                    "ai_cross_mem.tui.cli._run_installer",
                    return_value=installer_result,
                ) as installer, \
                mock.patch("ai_cross_mem.tui.cli._run_python_resource") as remove, \
                mock.patch.object(
                    app, "call_from_thread",
                    side_effect=lambda callback, *args: callback(*args),
                ):
            async with app.run_test(size=(120, 40)) as pilot:
                app.installed_integrations = ["opencode"]
                app.selected_integrations = ["codex"]
                app._show_view("integrations")
                app._operation_worker("integrations")
                await pilot.pause()
                installer.assert_called_once_with("codex", capture_output=True)
                remove.assert_not_called()
                output = app.query_one("#integration-output", TextArea).text
                self.assertIn("Created integration files.", output)
                self.assertIn("Installed / refreshed: codex.", output)
                self.assertEqual(app.focused.id, "integration-output")
                await pilot.press("down")
                self.assertEqual(app.focused.id, "remove-integration-select")
                await pilot.press("up")
                self.assertEqual(app.focused.id, "integration-output")

    async def test_removal_selector_only_uninstalls_the_chosen_integration(self):
        app = AiCrossMemApp()
        with mock.patch("ai_cross_mem.tui.cli._manifest", return_value={}), \
                mock.patch(
                    "ai_cross_mem.tui.cli._detected_integrations",
                    return_value=["opencode", "codex"],
                ):
            async with app.run_test(size=(120, 40)):
                selector = app.query_one("#remove-integration-select", Select)
                selector.value = "codex"
                app._review_single_removal()
                self.assertIn(
                    "Remove codex?",
                    str(app.query_one("#single-removal-summary").renderable),
                )
                with mock.patch("ai_cross_mem.tui.cli._run_python_resource") as remove, \
                        mock.patch.object(app, "call_from_thread"):
                    app._operation_worker("remove-one")
                remove.assert_called_once_with(
                    "uninstall.py", "--integration", "codex",
                    capture_output=True,
                )

    async def test_arrows_reach_install_and_confirmation_actions(self):
        app = AiCrossMemApp()
        with mock.patch("ai_cross_mem.tui.cli._manifest", return_value=None):
            async with app.run_test(size=(120, 40)) as pilot:
                await pilot.press("down", "right", "space")
                self.assertEqual(app.focused.id, "integration-claude")
                for _ in range(9):
                    await pilot.press("down")
                self.assertEqual(app.focused.id, "review")
                self.assertEqual(str(app.query_one("#review").label), "Install selected (1)")
                await pilot.press("enter")
                await pilot.press("down")
                self.assertEqual(app.focused.id, "confirm")

    async def test_integration_confirmation_and_removal_controls_scroll_into_view(self):
        app = AiCrossMemApp()
        with mock.patch("ai_cross_mem.tui.cli._manifest", return_value=None), \
                mock.patch(
                    "ai_cross_mem.tui.cli._detected_integrations",
                    return_value=["codex"],
                ):
            async with app.run_test(size=(110, 35)) as pilot:
                await pilot.press("down", "right", "space")
                for _ in range(9):
                    await pilot.press("down")
                await pilot.press("enter", "down", "down", "down")
                selector = app.query_one("#remove-integration-select", Select)
                self.assertEqual(app.focused, selector)
                await pilot.press("enter", "down", "enter")
                await pilot.press("right")
                self.assertEqual(app.focused.id, "review-single-removal")
                view = app.query_one("#view-integrations")
                self.assertGreater(view.max_scroll_y, 0)
                self.assertGreater(view.scroll_y, 0)
                self.assertLessEqual(
                    app.query_one("#review-single-removal").region.bottom,
                    view.region.bottom,
                )

    async def test_arrow_navigation_skips_hidden_actions_and_cancel_returns_to_removal_picker(self):
        app = AiCrossMemApp()
        with mock.patch("ai_cross_mem.tui.cli._manifest", return_value={}), \
                mock.patch(
                    "ai_cross_mem.tui.cli._detected_integrations",
                    return_value=["codex"],
                ):
            async with app.run_test(size=(120, 40)) as pilot:
                app._show_view("integrations")
                controls = [widget.id for widget in app._section_controls()]
                self.assertNotIn("confirm", controls)
                self.assertNotIn("cancel-review", controls)
                self.assertNotIn("confirm-single-removal", controls)
                self.assertNotIn("cancel-single-removal", controls)

                selector = app.query_one("#remove-integration-select", Select)
                selector.focus()
                await pilot.press("enter", "down", "enter")
                self.assertEqual(selector.value, "codex")
                await pilot.press("down")
                self.assertEqual(app.focused.id, "review-single-removal")
                await pilot.press("enter")
                await pilot.press("down")
                self.assertEqual(app.focused.id, "confirm-single-removal")
                await pilot.press("down")
                self.assertEqual(app.focused.id, "cancel-single-removal")
                await pilot.press("left")
                self.assertEqual(app.focused.id, "confirm-single-removal")
                await pilot.press("down")
                self.assertEqual(app.focused.id, "cancel-single-removal")
                await pilot.press("enter")
                self.assertEqual(app.focused.id, "remove-integration-select")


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
