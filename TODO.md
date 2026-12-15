# TODO

Release 3 objectives are complete. Keep the remaining follow-up items visible for Hugo to review and update.

## High Priority

## Medium Priority
- [ ] acm-5: make sure we have a mechanism to update memories, if an already created memory changes, it needs to be updated
- [ ] acm-6: every 15 minutes, if there isn't an update on the agent memories, the agent should ask itself if there's something that it should save as a memory update

## Low Priority

## In Progress

## Completed
- [x] acm-1: add installer compatibility with macOS and windows
  - [x] acm-1.1: create an update script for new releases with a mechanism to delete legacy(deprecated) files
  - [x] acm-1.2: create uninstall script
- [x] acm-2: make sure/complete that claude and windsurf contains their own files to work as a standalone
  - [x] acm-2.1: make sure that the user is able to choose which IDE/CLI to install
- [x] acm-3: add support to more IDEs and CLIs (opencode, copilot/vscode, antigravity(IDE and CLI), gemini, codex, cursor, kiro)
  - [x] acm-3.1: add an independent OpenCode skill, installer/updater/uninstaller support, and tests
  - [x] acm-3.2: add a GitHub Copilot in VS Code personal skill and global retrieval instructions, installer/updater/uninstaller support, and tests
  - [x] acm-3.3: rank shared-memory retrieval by relevant action/content rather than requiring title matches; normalize plurals and smiley symbols
  - [x] acm-3.4: add independent Google Antigravity IDE/app and CLI skills, installer/updater/uninstaller support, and tests
  - [x] acm-3.5: add independent Gemini CLI skill and global context, installer/updater/uninstaller support, and shared-memory retrieval tests
  - [x] acm-3.6: add independent Codex skill and global instructions, installer/updater/uninstaller support, and shared-memory retrieval tests
  - [x] acm-3.7: add independent Cursor skill, installer/updater/uninstaller support, and shared-memory retrieval tests
  - [x] acm-3.8: add independent Kiro skill and global steering instructions, installer/updater/uninstaller support, and shared-memory retrieval tests
  - [x] acm-3.9: make Codex recall instructions mandatory and use PowerShell-compatible commands
  - [x] acm-3.10: match natural Spanish GitHub-workflow recall queries against saved Git workflow memories across all IDE skills
  - [x] acm-3.11: enable and test multilingual conversational memory recall, retries, and correct ranking across all integrations
  - [x] acm-3.12: keep OpenCode managed instructions up to date on Windows and macOS without replacing user configuration
- [x] acm-4: build a zero-clone installer and Textual TUI for ai-cross-mem, distributed through GitHub Releases (no PyPI)
  - [x] establish the `src/` package layout
  - [x] add `ai-cross-mem` and `ai-cm` console entry points
  - [x] Typer CLI commands: install, update, uninstall, doctor, status, search
  - [x] no arguments launches the Textual TUI
  - [x] Textual TUI first-run flow: select integrations, review changes, confirm, and see completion
  - [x] TUI management actions: update, show status/diagnostics, uninstall all integrations
  - [x] remove a single integration without uninstalling the others
  - [x] TUI: browse projects and memories, and search saved memories
  - [x] keep focused integration labels from appearing text-selected
  - [x] TUI: reorganize around a scalable menu with keyboard and mouse navigation
  - [x] TUI: show project memory metadata and support global memory search
  - [x] TUI: add release-version status, dedicated status/doctor views, and uninstall confirmation
  - [x] fix TUI workspace collapsing in PowerShell by setting the root layout width
  - [x] make arrow keys navigate menu and section controls, and label installation actions clearly
  - [x] show detected integrations as selected and let users review changes before installing or removing them
  - [x] remove the unclear terminal logo and keep the home title clean
  - [x] make integrations use mouse-wheel scrolling while arrows navigate controls
  - [x] capture installer output so it does not corrupt the active TUI
  - [x] apply the Mossy Meadow color palette to the TUI
  - [x] improve selected menu item contrast with dark green and white text
  - [x] improve focused integration label contrast
  - [x] add a short explanation of ai-cross-mem to the Home screen
  - [x] configure GitHub Releases to attach the wheel, source archive, and checksums
  - [x] add a manual workflow path to rebuild assets for a packaged release tag
  - [x] make terminal bootstrappers resolve latest release and verify its wheel version
  - [x] fix arrow navigation through hidden install/removal confirmations
  - [x] use Left/Right to navigate neighboring actions in confirmation rows
  - [x] install.sh / install.ps1 bootstrappers: SHA256 verification, version pinning, then pipx install of the release wheel
  - [x] release workflow: release-please version/changelog PRs and GitHub Release assets (wheel, sdist, checksums.txt)
  - [x] publish the first wheel-backed release after the packaged changes reach main (v0.2.0)
  - [x] enforce conventional commit messages on pull requests
  - [x] update the installed CLI from the release wheel instead of downloading the source ZIP
  - [x] bundle skills/, hooks/ and config/ as package data

## Notes

- Keep each task small and actionable.
- Use `- [ ]` for pending tasks and `- [x]` for completed tasks.
