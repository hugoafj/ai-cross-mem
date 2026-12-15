"""Keyboard- and mouse-friendly Textual interface for ai-cross-mem."""

from datetime import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import urllib.request
import webbrowser

from textual import events
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.widgets import (
    Button,
    Checkbox,
    DataTable,
    Input,
    OptionList,
    Static,
    TextArea,
)

from ai_cross_mem import __version__, cli


MENU_ITEMS = (
    ("home", "Home"),
    ("integrations", "IDEs / CLIs"),
    ("projects", "Projects"),
    ("browse", "Browse memories"),
    ("update", "Update"),
    ("doctor", "Doctor"),
    ("status", "Status"),
    ("uninstall", "Uninstall"),
)

REPOSITORY_URL = "https://github.com/hugoafj/ai-cross-mem"

NOTEBOOK_ART = (
    " .--------------.   /\\\n"
    " | o  ________  |  / /\n"
    " | o  ________  | / /\n"
    " | o  ________  |/ /\n"
    " | o  ________  / /\n"
    " | o           / /\n"
    " | o          /_/\n"
    " '-------------'"
)


class AiCrossMemApp(App):
    """Manage integrations and shared memories from one scalable menu."""

    TITLE = "ai-cross-mem"
    SUB_TITLE = "Shared memory across coding assistants"
    BINDINGS = [
        Binding("up", "focus_up", "Previous control", show=False, priority=True),
        Binding("down", "focus_down", "Next control", show=False, priority=True),
        Binding("left", "focus_menu", "Menu", show=False),
        Binding("right", "focus_workspace", "Open section", show=False),
        Binding("j", "menu_down", "Next", show=False),
        Binding("k", "menu_up", "Previous", show=False),
        Binding("q", "quit", "Quit", show=False),
        Binding("escape", "go_back", "Back", show=False),
    ]
    CSS = """
    Screen {
        background: #1E2F23;
        color: #FFFFFF;
    }
    #layout { width: 100vw; height: 1fr; padding: 1 2; }
    #sidebar {
        width: 27;
        min-width: 22;
        background: #1E2F23;
        color: #FFFFFF;
        border: round #768948;
        padding: 1;
        margin-right: 1;
    }
    #notebook-art { color: #B3994D; height: 8; }
    #logo { color: #B3994D; text-style: bold; height: 2; text-align: center; }
    #tagline { color: #FFFFFF; height: 2; text-align: center; }
    #main-menu { height: 1fr; margin-top: 1; }
    #workspace {
        width: 1fr;
        height: 1fr;
        background: #34623F;
        color: #FFFFFF;
        border: round #768948;
        padding: 1 2;
        overflow-y: auto;
    }
    #view-title { color: #B3994D; }
    #main-menu {
        background: #607744;
        color: #FFFFFF;
        border: none;
    }
    #main-menu > .option-list--option-highlighted {
        background: #1E2F23;
        color: #FFFFFF;
        text-style: bold;
    }
    #main-menu:focus {
        border: round #768948;
    }
    .view { height: 1fr; }
    #view-home { height: auto; }
    #view-integrations { height: 1fr; overflow-y: auto; }
    #integration-review { height: auto; min-height: 6; }
    .hidden { display: none; }
    .view-title { color: #B3994D; text-style: bold; margin-bottom: 1; }
    .view-description { color: #FFFFFF; margin-bottom: 1; }
    #integration-list { height: auto; margin: 1 0; }
    Checkbox { height: 1; border: none; padding: 0 1; background: transparent; }
    Checkbox:focus { text-style: bold; }
    Checkbox:focus > .toggle--label {
        color: #FFFFFF;
        background: #1E2F23;
        text-style: bold;
    }
    #integration-actions, #review-actions, #uninstall-actions, .actions {
        height: auto;
        margin-top: 1;
    }
    Button {
        margin-right: 1;
        background: #607744;
        color: #FFFFFF;
        border: tall #607744;
    }
    Button:hover, Button:focus { background: #B3994D; color: #1E2F23; }
    Button.-primary { background: #34623F; border: tall #34623F; }
    Button.-success { background: #607744; border: tall #607744; }
    Button.-error { background: #1E2F23; border: tall #B3994D; }
    Checkbox { color: #FFFFFF; }
    Checkbox:focus { color: #B3994D; text-style: bold; }
    DataTable { background: #34623F; color: #FFFFFF; }
    Input, TextArea {
        background: #34623F;
        color: #FFFFFF;
        border: round #768948;
    }
    Input:focus, TextArea:focus { border: round #B3994D; }
    #summary, #diagnostic-output, #status-output, #update-output {
        height: auto;
        min-height: 3;
        margin: 1 0;
    }
    #integration-output { height: 10; min-height: 5; margin: 1 0; }
    #star-prompt { height: auto; border: round #768948; padding: 0 1; margin-bottom: 1; }
    #star-title { color: #B3994D; text-style: bold; }
    #star-actions { height: auto; }
    DataTable { height: 1fr; min-height: 6; }
    #project-detail-content, #memory-detail-content { height: 1fr; margin-top: 1; }
    #memory-query { width: 1fr; }
    #help-line { height: auto; color: #B3994D; padding: 0 2; }
    """

    def __init__(self):
        super().__init__()
        self.installed_integrations = []
        self._install_state_error = None
        self._operation = None
        self.memory_projects = []
        self.memory_results = []
        self.current_view = "home"
        self.current_project = None
        self.current_memory_path = None
        self.version_latest = None
        self._star_prompt_eligible = False
        self._star_prompt_active = False

    def compose(self) -> ComposeResult:
        with Horizontal(id="layout"):
            with Vertical(id="sidebar"):
                yield Static(NOTEBOOK_ART, id="notebook-art", markup=False)
                yield Static("ai-cross-mem", id="logo")
                yield Static("Shared intelligence\nacross assistants", id="tagline")
                yield OptionList(
                    *(label for _, label in MENU_ITEMS),
                    id="main-menu",
                )
            with Vertical(id="workspace"):
                with Vertical(classes="view", id="view-home"):
                    yield Static(
                        "[bold #B3994D]MEMORY,[/] [bold #FFFFFF]CONNECTED.[/]",
                        classes="view-title",
                    )
                    yield Static(
                        "ai-cross-mem shares project memories across your coding "
                        "assistants. Install integrations, browse or search "
                        "memories, and manage everything from here.",
                        id="home-intro",
                        classes="view-description",
                    )
                    with Vertical(id="star-prompt", classes="hidden"):
                        yield Static("Enjoying ai-cross-mem?", id="star-title")
                        yield Static(
                            "A star helps others discover it.",
                            id="star-prompt-message",
                        )
                        with Horizontal(id="star-actions"):
                            yield Button("Star on GitHub", id="star-open")
                            yield Button("Dismiss", id="star-dismiss", variant="primary")
                    yield Static("", id="home-summary")
                    yield Static(
                        "Choose a section from the menu. Mouse and keyboard navigation are supported.",
                        classes="view-description",
                    )
                with Vertical(classes="view hidden", id="view-integrations"):
                    yield Static("IDEs / CLIs", classes="view-title")
                    yield Static(
                        "",
                        id="integration-description",
                        classes="view-description",
                    )
                    with Vertical(id="integration-list"):
                        for identifier, name in cli.INTEGRATIONS.items():
                            yield Checkbox(name, id="integration-" + identifier)
                    with Horizontal(id="integration-actions"):
                        yield Button("Save changes", id="review", variant="primary", disabled=True)
                    with Vertical(classes="hidden", id="integration-review"):
                        yield Static("", id="summary")
                        with Horizontal(classes="actions", id="review-actions"):
                            yield Button("Confirm changes", id="confirm", variant="success")
                            yield Button("Back", id="cancel-review")
                    yield TextArea(
                        "",
                        read_only=True,
                        id="integration-output",
                        classes="hidden",
                    )
                with Vertical(classes="view hidden", id="view-projects"):
                    yield Static("Projects", classes="view-title")
                    yield Static("Projects with saved Markdown memories.", classes="view-description")
                    yield DataTable(id="projects-table", cursor_type="row")
                    yield Button("Refresh projects", id="refresh-projects")
                with Vertical(classes="view hidden", id="view-project-detail"):
                    yield Static("", id="project-title", classes="view-title")
                    yield Static("", id="project-summary", classes="view-description")
                    yield DataTable(id="project-memories-table", cursor_type="row")
                    yield TextArea("", read_only=True, id="project-detail-content")
                    yield Button("Back to projects", id="back-projects")
                with Vertical(classes="view hidden", id="view-browse"):
                    yield Static("Browse memories", classes="view-title")
                    yield Static(
                        "Search all projects. Select a result to read the full memory.",
                        classes="view-description",
                    )
                    with Horizontal(classes="actions"):
                        yield Input(placeholder="Search all projects...", id="memory-query")
                        yield Button("Search", id="memory-search", variant="primary")
                    yield Static("", id="browse-summary")
                    yield DataTable(id="search-results-table", cursor_type="row")
                with Vertical(classes="view hidden", id="view-memory-detail"):
                    yield Static("", id="memory-detail-title", classes="view-title")
                    yield Static("", id="memory-detail-metadata", classes="view-description")
                    yield TextArea("", read_only=True, id="memory-detail-content")
                    yield Button("Back", id="back-memory-list")
                with Vertical(classes="view hidden", id="view-update"):
                    yield Static("Update", classes="view-title")
                    yield Static(
                        "Compare the installed version with the latest GitHub Release.",
                        classes="view-description",
                    )
                    yield Static("Installed version: {}".format(__version__), id="update-output")
                    with Horizontal(classes="actions"):
                        yield Button("Check for update", id="check-update")
                        yield Button(
                            "Update now",
                            id="update-now",
                            variant="primary",
                            classes="hidden",
                        )
                with Vertical(classes="view hidden", id="view-doctor"):
                    yield Static("Doctor", classes="view-title")
                    yield Static(
                        "Run the Typer CLI diagnostics or repair detected integrations.",
                        classes="view-description",
                    )
                    yield Static("Diagnostics have not been run yet.", id="diagnostic-output")
                    with Horizontal(classes="actions"):
                        yield Button("Run doctor", id="run-doctor")
                        yield Button("Repair detected integrations", id="repair", variant="primary")
                with Vertical(classes="view hidden", id="view-status"):
                    yield Static("Status", classes="view-title")
                    yield Static("", id="status-output")
                    yield Button("Refresh status", id="refresh-status")
                with Vertical(classes="view hidden", id="view-uninstall"):
                    yield Static("Uninstall ai-cross-mem", classes="view-title")
                    yield Static(
                        "This removes all installed integrations. Saved memories are kept.",
                        classes="view-description",
                    )
                    yield Static("Review this action before continuing.", id="uninstall-summary")
                    yield Static(
                        "The CLI remains installed; saved memories are preserved.",
                        id="uninstall-confirmation",
                        classes="hidden",
                    )
                    with Horizontal(id="uninstall-actions"):
                        yield Button("Review uninstall", id="review-uninstall", variant="error")
                        yield Button(
                            "Confirm uninstall",
                            id="confirm-uninstall",
                            variant="error",
                            classes="hidden",
                        )
                        yield Button("Cancel", id="cancel-uninstall")
        yield Static(
            "↑/↓ move  ·  → enter/next  ·  ← menu  ·  Tab next  ·  Space toggle  ·  Enter activate\n"
            "Esc back  ·  Ctrl+P command palette  ·  q quit  ·  v{}".format(__version__),
            id="help-line",
        )

    def on_mount(self) -> None:
        self._update_notebook_visibility(self.size.height)
        self._prepare_star_prompt()
        self._refresh_install_state()
        self._refresh_home()
        self._refresh_projects()
        self._refresh_status()
        self.query_one("#main-menu", OptionList).focus()

    def on_resize(self, event: events.Resize) -> None:
        self._update_notebook_visibility(event.size.height)
        self._maybe_show_star_prompt(event.size.width, event.size.height)

    def _update_notebook_visibility(self, height: int) -> None:
        for art in self.query("#notebook-art"):
            art.display = height >= 30

    def _prepare_star_prompt(self) -> None:
        try:
            state = cli._state_directory()
            state.mkdir(parents=True, exist_ok=True)
            try:
                (state / "star-prompt-ready").touch(exist_ok=False)
                return
            except FileExistsError:
                pass
            self._star_prompt_eligible = not (state / "star-prompt-shown").exists()
            self._maybe_show_star_prompt(self.size.width, self.size.height)
        except OSError:
            pass

    def _maybe_show_star_prompt(self, width: int, height: int) -> None:
        fits = width >= 80 and height >= 23
        if self._star_prompt_active:
            self.query_one("#star-prompt").set_class(not fits, "hidden")
            return
        if not self._star_prompt_eligible or not fits or self.current_view != "home":
            return
        try:
            (cli._state_directory() / "star-prompt-shown").touch(exist_ok=False)
        except OSError:
            self._star_prompt_eligible = False
            return
        self._star_prompt_eligible = False
        self._star_prompt_active = True
        self.query_one("#star-prompt").remove_class("hidden")

    def action_menu_down(self) -> None:
        self.query_one("#main-menu", OptionList).action_cursor_down()

    def action_menu_up(self) -> None:
        self.query_one("#main-menu", OptionList).action_cursor_up()

    def action_focus_up(self) -> None:
        self._move_control_focus(-1)

    def action_focus_down(self) -> None:
        self._move_control_focus(1)

    def action_focus_menu(self) -> None:
        focused = self.focused
        if self._move_action_focus(-1):
            return
        if focused is None or not isinstance(
            focused, (Input, TextArea, DataTable, OptionList)
        ):
            self.query_one("#main-menu", OptionList).focus()

    def action_focus_workspace(self) -> None:
        if isinstance(self.focused, OptionList) and self.focused.id == "main-menu":
            self._focus_section_control(first=True)
        elif self.focused is not None and not isinstance(
            self.focused, (Input, TextArea, DataTable, OptionList)
        ):
            if not self._move_action_focus(1):
                self._move_control_focus(1)

    def _section_controls(self):
        view = self.query_one("#view-" + self.current_view)
        return [
            widget
            for widget in view.query(
                "Button, Checkbox, Input, DataTable, TextArea"
            )
            if widget.can_focus and self._is_available(widget, view)
        ]

    @staticmethod
    def _is_available(widget, boundary) -> bool:
        current = widget
        while current is not None and current is not boundary:
            if not current.display or not current.visible:
                return False
            current = current.parent
        return current is boundary

    def _move_action_focus(self, direction: int) -> bool:
        focused = self.focused
        parent = focused.parent if focused is not None else None
        if not isinstance(parent, Horizontal):
            return False
        siblings = [
            child
            for child in parent.children
            if child.can_focus and self._is_available(child, parent)
        ]
        try:
            index = siblings.index(focused)
        except ValueError:
            return False
        next_index = index + direction
        if not 0 <= next_index < len(siblings):
            return False
        siblings[next_index].focus()
        return True

    def _focus_section_control(self, first: bool) -> None:
        controls = self._section_controls()
        if controls:
            controls[0 if first else -1].focus()

    def _move_control_focus(self, direction: int) -> None:
        focused = self.focused
        if focused is None:
            return
        if isinstance(focused, OptionList):
            if direction < 0:
                focused.action_cursor_up()
            else:
                focused.action_cursor_down()
            return
        if isinstance(focused, DataTable):
            if direction < 0:
                focused.action_cursor_up()
            else:
                focused.action_cursor_down()
            return
        if isinstance(focused, TextArea) and focused.id != "integration-output":
            if direction < 0:
                focused.action_cursor_up()
            else:
                focused.action_cursor_down()
            return
        controls = self._section_controls()
        if not controls:
            return
        try:
            index = controls.index(focused)
        except ValueError:
            index = -1 if direction > 0 else len(controls)
        next_index = max(0, min(len(controls) - 1, index + direction))
        controls[next_index].focus()

    def action_go_back(self) -> None:
        if self.current_view == "project-detail":
            self._show_view("projects")
        elif self.current_view == "memory-detail":
            self._show_view("browse")
        elif self.current_view != "home":
            self._show_view("home")

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        if event.option_list.id == "main-menu":
            index = event.option_index
            if index is not None and 0 <= index < len(MENU_ITEMS):
                self._show_view(MENU_ITEMS[index][0])

    def on_option_list_option_highlighted(
        self, event: OptionList.OptionHighlighted
    ) -> None:
        index = event.option_index
        if event.option_list.id == "main-menu" and index is not None and 0 <= index < len(MENU_ITEMS):
            self._show_view(MENU_ITEMS[index][0])

    def on_checkbox_changed(self, event: Checkbox.Changed) -> None:
        if event.checkbox.id and event.checkbox.id.startswith("integration-"):
            self._hide_integration_review()
            self._update_integration_actions()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        action = event.button.id
        if action == "star-dismiss":
            self._star_prompt_active = False
            self.query_one("#star-prompt").add_class("hidden")
            self.query_one("#main-menu", OptionList).focus()
        elif action == "star-open":
            try:
                opened = webbrowser.open(REPOSITORY_URL)
            except (OSError, webbrowser.Error):
                opened = False
            if opened:
                self._star_prompt_active = False
                self.query_one("#star-prompt").add_class("hidden")
                self.query_one("#main-menu", OptionList).focus()
            else:
                self.query_one("#star-prompt-message", Static).update(REPOSITORY_URL)
        elif action == "review":
            self._review_integration_changes()
        elif action == "cancel-review":
            self._hide_integration_review()
            self.query_one("#review", Button).focus()
        elif action == "confirm":
            self._apply_integration_changes()
        elif action == "refresh-projects":
            self._refresh_projects()
        elif action == "back-projects":
            self._show_view("projects")
        elif action == "memory-search":
            self._start_memory_search()
        elif action == "back-memory-list":
            self._show_view(getattr(self, "_memory_back_view", "browse"))
        elif action == "check-update":
            self._check_latest_release()
        elif action == "update-now":
            self._start_operation("update", "Updating from the latest release...")
        elif action == "run-doctor":
            self._start_operation("doctor", "Running ai-cross-mem doctor...")
        elif action == "repair":
            self._start_operation("repair", "Repairing detected integrations...")
        elif action == "refresh-status":
            self._refresh_status()
        elif action == "confirm-uninstall":
            self._start_operation("uninstall", "Uninstalling integrations...")
        elif action == "review-uninstall":
            self.query_one("#uninstall-summary", Static).update(
                "This removes all registered IDE/CLI integrations. Your memories stay untouched."
            )
            self.query_one("#uninstall-confirmation").remove_class("hidden")
            self.query_one("#confirm-uninstall").remove_class("hidden")
            event.button.add_class("hidden")
        elif action == "cancel-uninstall":
            self.query_one("#confirm-uninstall").add_class("hidden")
            self.query_one("#uninstall-confirmation").add_class("hidden")
            self.query_one("#review-uninstall").remove_class("hidden")
            self._show_view("home")

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        table_id = event.data_table.id
        key = event.row_key.value
        if table_id == "projects-table":
            self._show_project(str(key))
        elif table_id == "project-memories-table":
            index = int(key)
            if 0 <= index < len(self.memory_results):
                self._open_memory(self.memory_results[index], back_view="project-detail")
        elif table_id == "search-results-table":
            index = int(key)
            if 0 <= index < len(self.memory_results):
                self._open_memory(self.memory_results[index], back_view="browse")

    def _show_view(self, view: str) -> None:
        allowed = {name for name, _ in MENU_ITEMS} | {"project-detail", "memory-detail"}
        if view not in allowed:
            return
        for name in allowed:
            widget = self.query_one("#view-" + name)
            if name == view:
                widget.remove_class("hidden")
            else:
                widget.add_class("hidden")
        previous_view, self.current_view = self.current_view, view
        if view == "home":
            self._maybe_show_star_prompt(self.size.width, self.size.height)
        elif view == "projects":
            self._refresh_projects()
        elif view == "status":
            self._refresh_status()
        elif view == "integrations" and previous_view != view and self._operation is None:
            self._refresh_install_state()
        elif view == "update":
            self._render_version_status()

    def _refresh_install_state(self) -> None:
        try:
            self.installed_integrations = cli._detected_integrations(cli._manifest())
            self._install_state_error = None
        except RuntimeError as error:
            self.installed_integrations = []
            self._install_state_error = str(error)
        for integration in cli.INTEGRATIONS:
            self.query_one("#integration-" + integration, Checkbox).value = (
                integration in self.installed_integrations
            )
        self.query_one("#integration-description", Static).update(
            self._install_state_error or
            "Installed integrations are checked. Check to install, uncheck to remove."
        )
        self._hide_integration_review()
        self._update_integration_actions()

    def _refresh_home(self) -> None:
        current = ", ".join(self.installed_integrations) or "none detected"
        self.query_one("#home-summary", Static).update(
            "Installed integrations: {}\n"
            "Shared memories: {}\n"
            "Use the menu to manage integrations, projects, updates, or diagnostics.".format(
                current, self.memory_root
            )
        )

    @property
    def memory_root(self) -> Path:
        return cli._home_directory() / "Documents" / "ai-cross-mem"

    def _integration_changes(self):
        additions, removals = [], []
        for integration in cli.INTEGRATIONS:
            checked = self.query_one("#integration-" + integration, Checkbox).value
            installed = integration in self.installed_integrations
            if checked and not installed:
                additions.append(integration)
            elif installed and not checked:
                removals.append(integration)
        return additions, removals

    def _update_integration_actions(self) -> None:
        self.query_one("#review", Button).disabled = (
            self._operation is not None
            or self._install_state_error is not None
            or not any(self._integration_changes())
        )

    def _review_integration_changes(self) -> None:
        additions, removals = self._integration_changes()
        if not any((additions, removals)) or self.query_one("#review", Button).disabled:
            return
        summary = []
        if additions:
            summary.append("Install: " + ", ".join(cli.INTEGRATIONS[item] for item in additions))
        if removals:
            summary.append("Remove: " + ", ".join(cli.INTEGRATIONS[item] for item in removals))
        summary.append("Saved memories and unchanged integrations are kept.")
        self.query_one("#summary", Static).update("\n".join(summary))
        self.query_one("#integration-review").remove_class("hidden")
        self.query_one("#confirm", Button).focus()

    def _hide_integration_review(self) -> None:
        self.query_one("#integration-review").add_class("hidden")

    def _apply_integration_changes(self) -> None:
        changes = self._integration_changes()
        if not any(changes) or self.query_one("#review", Button).disabled:
            return
        self._hide_integration_review()
        self._start_operation("integrations", "Applying integration changes...", changes)

    def _refresh_projects(self) -> None:
        table = self.query_one("#projects-table", DataTable)
        table.clear(columns=True)
        table.add_columns("Project", "Memories", "Last updated")
        self.memory_projects = []
        if self.memory_root.is_dir():
            self.memory_projects = sorted(
                path for path in self.memory_root.iterdir()
                if path.is_dir() and not path.is_symlink()
            )
        for project in self.memory_projects:
            memories = [path for path in project.rglob("*.md") if path.is_file() and not path.is_symlink()]
            last_modified = max(
                (path.stat().st_mtime for path in memories),
                default=project.stat().st_mtime,
            )
            updated = datetime.fromtimestamp(last_modified).strftime("%Y-%m-%d %H:%M")
            table.add_row(project.name, str(len(memories)), updated, key=project.name)

    def _show_project(self, project_name: str) -> None:
        project = self.memory_root / project_name
        root = self.memory_root.resolve()
        resolved = project.resolve()
        try:
            if os.path.commonpath((str(root), str(resolved))) != str(root):
                raise ValueError("Project path is outside the shared memories directory.")
        except ValueError:
            return
        self.current_project = project_name
        memories = sorted(
            path for path in resolved.rglob("*.md")
            if path.is_file() and not path.is_symlink()
        )
        self.memory_results = []
        table = self.query_one("#project-memories-table", DataTable)
        table.clear(columns=True)
        table.add_columns("Memory", "Date", "Type", "Status")
        for index, path in enumerate(memories):
            metadata = self._memory_metadata(path)
            title = metadata.get("title") or self._memory_title(path)
            self.memory_results.append({
                "title": title,
                "date": metadata.get("date") or self._format_mtime(path),
                "type": metadata.get("type", ""),
                "status": metadata.get("status", ""),
                "project": project_name,
                "path": str(path),
            })
            table.add_row(
                title,
                self.memory_results[-1]["date"],
                self.memory_results[-1]["type"],
                self.memory_results[-1]["status"],
                key=str(index),
            )
        self.query_one("#project-title", Static).update(project_name)
        self.query_one("#project-summary", Static).update(
            "{} memories · Select a row to open it.".format(len(memories))
        )
        self.query_one("#project-detail-content", TextArea).text = (
            "Select a memory above to read its full contents."
        )
        self._show_view("project-detail")

    def _start_memory_search(self) -> None:
        query = self.query_one("#memory-query", Input).value.strip()
        if not query:
            self.query_one("#browse-summary", Static).update("Enter search terms first.")
            return
        self.query_one("#browse-summary", Static).update("Searching all projects...")
        self.run_worker(lambda: self._search_worker(query), thread=True, exclusive=True)

    def _search_worker(self, query: str) -> None:
        try:
            script = (
                cli._resource_root()
                / "skills" / "claude" / "ai-cross-mem" / "scripts" / "search_memory.py"
            )
            response = subprocess.run(
                [
                    sys.executable, str(script), "--all-projects",
                    "--query", query, "--limit", "100",
                ],
                cwd=str(self.memory_root),
                check=True,
                capture_output=True,
                text=True,
            )
            results = json.loads(response.stdout).get("results", [])
            self.call_from_thread(self._display_search_results, results)
        except Exception as error:
            self.call_from_thread(
                self.query_one("#browse-summary", Static).update,
                "Search failed: {}".format(error),
            )

    def _display_search_results(self, results) -> None:
        self.memory_results = results
        table = self.query_one("#search-results-table", DataTable)
        table.clear(columns=True)
        table.add_columns("Project", "Memory", "Date", "Type")
        for index, item in enumerate(results):
            table.add_row(
                item.get("project", ""),
                item.get("title", item.get("file", "Untitled")),
                item.get("date", ""),
                item.get("type", ""),
                key=str(index),
            )
        self.query_one("#browse-summary", Static).update(
            "{} matching memories.".format(len(results))
        )

    def _open_memory(self, item, back_view: str) -> None:
        path = Path(item["path"])
        resolved = path.resolve()
        root = self.memory_root.resolve()
        try:
            if path.is_symlink() or os.path.commonpath((str(root), str(resolved))) != str(root):
                raise ValueError("Memory path is outside the shared memories directory.")
            content = resolved.read_text(encoding="utf-8")
        except (OSError, UnicodeError, ValueError) as error:
            content = "Could not open memory: {}".format(error)
        metadata = self._memory_metadata(path)
        title = item.get("title") or metadata.get("title") or self._memory_title(path)
        self.query_one("#memory-detail-title", Static).update(title)
        self.query_one("#memory-detail-metadata", Static).update(
            "Project: {} · Date: {} · Type: {} · Status: {}".format(
                item.get("project", self.current_project or ""),
                item.get("date", metadata.get("date", self._format_mtime(path))),
                item.get("type", metadata.get("type", "")),
                item.get("status", metadata.get("status", "")),
            )
        )
        self.query_one("#memory-detail-content", TextArea).text = content
        self.current_memory_path = path
        self._memory_back_view = back_view
        self._show_view("memory-detail")

    def _memory_metadata(self, path: Path):
        metadata = {}
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError):
            return metadata
        if not lines or lines[0].strip() != "---":
            return metadata
        for line in lines[1:]:
            if line.strip() == "---":
                break
            if ":" in line:
                key, value = line.split(":", 1)
                metadata[key.strip().lower()] = value.strip()
        return metadata

    @staticmethod
    def _memory_title(path: Path) -> str:
        try:
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.startswith("# "):
                    return line[2:].strip()
        except (OSError, UnicodeError):
            pass
        return path.stem

    @staticmethod
    def _format_mtime(path: Path) -> str:
        try:
            return datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d")
        except OSError:
            return ""

    def _check_latest_release(self) -> None:
        self.query_one("#update-output", Static).update(
            "Installed version: {}\nChecking GitHub Releases...".format(__version__)
        )
        self.query_one("#update-now").add_class("hidden")
        self.run_worker(self._latest_release_worker, thread=True, exclusive=True)

    def _latest_release_worker(self) -> None:
        try:
            request = urllib.request.Request(
                "https://api.github.com/repos/hugoafj/ai-cross-mem/releases/latest",
                headers={"User-Agent": "ai-cross-mem-tui"},
            )
            with urllib.request.urlopen(request, timeout=20) as response:
                release = json.loads(response.read().decode("utf-8"))
            tag = release.get("tag_name")
            if not tag:
                raise ValueError("Latest release has no tag.")
            self.call_from_thread(self._show_latest_release, tag)
        except Exception as error:
            self.call_from_thread(
                self._latest_release_failed,
                "Could not check GitHub Releases: {}".format(error),
            )

    def _latest_release_failed(self, message: str) -> None:
        self.query_one("#update-output", Static).update(
            "Installed version: {}\n{}".format(__version__, message)
        )

    def _show_latest_release(self, tag: str) -> None:
        self.version_latest = tag
        newer = self._version_key(tag) > self._version_key(__version__)
        message = "Update available" if newer else "Up to date"
        if newer:
            self.query_one("#update-now").remove_class("hidden")
        else:
            self.query_one("#update-now").add_class("hidden")
        self.query_one("#update-output", Static).update(
            "Installed version: {}\nLatest release: {} · {}".format(
                __version__, tag, message
            )
        )

    def _render_version_status(self) -> None:
        tag = self.version_latest
        if tag:
            self._show_latest_release(tag)
        else:
            self.query_one("#update-output", Static).update(
                "Installed version: {}\nLatest release: not checked.".format(__version__)
            )

    @staticmethod
    def _version_key(version: str):
        parts = [int(part) for part in re.findall(r"\d+", version)[:3]]
        return tuple((parts + [0, 0, 0])[:3])

    def _refresh_status(self) -> None:
        try:
            manifest = cli._manifest()
            integrations = cli._detected_integrations(manifest)
            install_status = "installed" if integrations else "not detected"
            state = "valid" if manifest else "not found"
        except RuntimeError as error:
            integrations = []
            install_status = "error"
            state = str(error)
        memory_state = "present" if self.memory_root.is_dir() else "not created yet"
        self.query_one("#status-output", Static).update(
            "Installation: {}\n"
            "Integrations: {}\n"
            "Manifest: {}\n"
            "Memories: {}\n"
            "Platform: {}".format(
                install_status,
                ", ".join(integrations) or "none",
                state,
                memory_state,
                cli.platform.system(),
            )
        )

    def _start_operation(self, operation: str, message: str, changes=None) -> None:
        if self._operation is not None:
            return
        self._operation = operation
        self._update_integration_actions()
        target = {
            "doctor": "#diagnostic-output",
            "repair": "#diagnostic-output",
            "update": "#update-output",
            "uninstall": "#uninstall-summary",
            "integrations": "#integration-output",
        }[operation]
        if operation == "integrations":
            self.query_one("#integration-list").disabled = True
            output = self.query_one(target, TextArea)
            output.remove_class("hidden")
            output.text = message
        else:
            self.query_one(target, Static).update(message)
        self.run_worker(
            lambda: self._operation_worker(operation, changes),
            thread=True,
            exclusive=True,
        )

    def _operation_worker(self, operation: str, changes=None) -> None:
        outputs = []
        try:
            if operation == "integrations":
                additions, removals = changes
                for integration in additions:
                    result = cli._run_installer(integration, capture_output=True)
                    output = self._command_output(result)
                    outputs.append("\n".join(filter(None, ("Installed: " + integration, output))))
                for integration in removals:
                    result = cli._run_python_resource(
                        "uninstall.py", "--integration", integration, capture_output=True
                    )
                    output = self._command_output(result)
                    outputs.append("\n".join(filter(None, ("Removed: " + integration, output))))
                message = "Integration changes saved. Start a new session in your IDE or CLI."
            elif operation == "update":
                if cli.platform.system() == "Windows":
                    cli._start_windows_update()
                    self.call_from_thread(self.exit)
                    return
                result = cli._run_python_resource(
                    "update.py", "--yes", capture_output=True
                )
                output = self._command_output(result)
                if output:
                    outputs.append(output)
                message = "Update completed. Close and reopen ai-cm to use the new version."
            elif operation == "uninstall":
                result = cli._run_python_resource(
                    "uninstall.py", capture_output=True
                )
                output = self._command_output(result)
                if output:
                    outputs.append(output)
                message = "Uninstall completed. Saved memories were kept."
            elif operation == "doctor":
                result = self._run_cli_command("doctor")
                message = result.stdout or result.stderr or "Doctor completed."
            else:
                if not self.installed_integrations:
                    message = "No integrations are recorded to repair."
                else:
                    for integration in self.installed_integrations:
                        result = cli._run_installer(
                            integration, capture_output=True
                        )
                        output = self._command_output(result)
                        if output:
                            outputs.append(
                                "{} installer:\n{}".format(integration, output)
                            )
                    result = self._run_cli_command("doctor")
                    message = "Repair completed.\n" + (result.stdout or "Installers finished.")
            if outputs:
                message = message + "\n\n" + "\n\n".join(outputs)
            self.call_from_thread(self._operation_finished, operation, True, message)
        except Exception as error:
            error_output = self._exception_output(error)
            if error_output:
                outputs.append(error_output)
            message = "{} failed: {}".format(operation.title(), error)
            if outputs:
                message += "\n\n" + "\n\n".join(outputs)
            self.call_from_thread(
                self._operation_finished,
                operation,
                False,
                message,
            )

    @staticmethod
    def _command_output(result) -> str:
        if result is None:
            return ""
        parts = []
        for value in (getattr(result, "stdout", None), getattr(result, "stderr", None)):
            if isinstance(value, bytes):
                value = value.decode("utf-8", errors="replace")
            if isinstance(value, str) and value.strip():
                parts.append(value.strip())
        return "\n".join(parts)

    @classmethod
    def _exception_output(cls, error: Exception) -> str:
        return cls._command_output(error)

    @staticmethod
    def _run_cli_command(*arguments):
        return subprocess.run(
            [sys.executable, "-m", "ai_cross_mem.cli", *arguments],
            check=True,
            capture_output=True,
            text=True,
        )

    def _operation_finished(self, operation: str, success: bool, message: str) -> None:
        self._operation = None
        self._update_integration_actions()
        target = {
            "doctor": "#diagnostic-output",
            "repair": "#diagnostic-output",
            "update": "#update-output",
            "uninstall": "#uninstall-summary",
            "integrations": "#integration-output",
        }[operation]
        if operation == "integrations":
            self.query_one(target, TextArea).text = message
        else:
            self.query_one(target, Static).update(message)
        if operation in ("integrations", "update", "repair", "uninstall"):
            self._refresh_install_state()
            self._refresh_home()
            self._refresh_status()
            if operation == "integrations":
                self.query_one("#integration-list").disabled = False
                if self.current_view == "integrations":
                    self.call_after_refresh(self.query_one(target, TextArea).focus)
            if operation == "uninstall":
                self.query_one("#uninstall-actions").add_class("hidden")
        if operation == "update" and success:
            self.version_latest = None
            self.query_one("#update-now").add_class("hidden")

    def action_quit(self) -> None:
        self.exit()


def run() -> None:
    """Launch the interactive management interface."""
    AiCrossMemApp().run()
