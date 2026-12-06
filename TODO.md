# TODO

Release 3 objectives are complete. Keep the remaining follow-up items visible for Hugo to review and update.

## High Priority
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
- [ ] acm-4: build a zero-clone installer and Textual TUI for ai-cross-mem, distributed through GitHub Releases (no PyPI)
  - pyproject.toml (src layout) with `ai-cross-mem` and `ai-cm` entry points
  - Typer CLI: install, update, uninstall, doctor, status, search; no arguments launches the TUI
  - Textual TUI: add/remove IDEs, list projects, open a project's memories, list and search memories
  - install.sh / install.ps1 bootstrappers: `curl -LsSf ... | sh`, SHA256 verification, version pinning, then pipx install of the release wheel
  - release workflow: use **release-please** for automated versioning, conventional commits enforcement, changelog generation, and GitHub Release creation with wheel/sdist/checksums.txt assets
  - bundle skills/, hooks/ and config/ as package data
- [ ] acm-5: make sure we have a mechanism to update memories, if an already created memory changes, it needs to be updated
- [ ] acm-6: every 15 minutes, if there isn't an update on the agent memories, the agent should ask itself if there's something that it should save as a memory update

## Medium Priority

## Low Priority

## In Progress

## Notes

- Keep each task small and actionable.
- Use `- [ ]` for pending tasks and `- [x]` for completed tasks.
