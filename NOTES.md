# ai-cross-mem architecture and release notes

## Current architecture

- The acm-4 packaging foundation uses a `src/` Python package. The wheel build
  copies the existing `skills/`, `hooks/`, and `config/` trees into
  `ai_cross_mem/data/`, excluding Python bytecode, so management commands can
  load the same integration assets without cloning the repository.
- The `ai-cross-mem` and `ai-cm` console scripts share a Typer CLI with
  `install`, `update`, `uninstall`, `doctor`, `status`, and `search`
  subcommands. Running either command without arguments opens a Textual TUI
  organized around a persistent `OptionList` menu and one workspace panel.
  Mouse and arrow keys support navigation: Up/Down choose sections or move
  between controls, Right enters a section or advances to the next control, and
  Left moves to the previous sibling action or returns to the menu. Enter
  activates actions and Space toggles checkboxes. Install checkboxes always
  start empty; detected integrations populate a separate one-at-a-time removal
  selector. The installation action only installs the integrations explicitly
   checked by the user and never infers removals from unchecked boxes. Long
   installer/updater processes run in worker threads. The TUI color theme uses
   the supplied Mossy Meadow palette (B3994D, 768948, 607744, 34623F, 1E2F23)
   and a clean text-only home title. The selected menu entry uses dark green
   with white text for stronger contrast, and focused integration labels use a
   dark green highlight with bold white text; the attempted terminal brain art was removed
   because it rendered as an unclear face/circuit shape.
   The Home view also gives a brief explanation of shared project memories and
   the main integration, browse, and search actions.
  Selectively
  removing integrations invokes the ownership-aware uninstaller with an
  integration filter. The Projects view lists Markdown memories with metadata,
  and Browse memories delegates global searches to the bundled search script.
  Search and file opening validate paths remain inside the shared memories
  directory. The Update view checks GitHub Releases; Doctor provides diagnosis
  and repair; Status and Uninstall have dedicated views. Integration checkboxes render as compact
  one-line choices; focus uses bold text instead of Textual's default block-
   cursor label highlight, avoiding the appearance of selected text in Windows
   Terminal. The root horizontal layout uses viewport width (`100vw`); without
    it Textual's auto/percentage width can shrink the workspace to a few columns
    on real PowerShell terminals even when test widgets appear to mount. The
  integration view scrolls with the mouse wheel and gives the review block
  enough height to prevent lower install/removal controls from clipping or
  overlapping. Priority arrow bindings move focus through the controls instead
  of letting the scroll container consume navigation keys. Focus traversal
  excludes controls nested under hidden panels, and single-removal cancel or
  completion restores focus to the integration selector. Left/Right traverse
  neighboring controls in a horizontal action row before using the normal
  menu/section navigation.
  Installer subprocess output is captured and displayed in a read-only TUI area
  instead of being written over the active terminal screen.
- The Textual runtime dependency requires Python 3.8.1+, so package metadata
  and doctor diagnostics report that minimum version.
- Installer-test CI installs the editable package first so its Textual and
  Typer dependencies are available to the CLI/TUI smoke tests.
- The release bootstrappers (`install.sh` and `install.ps1`) retain source-tree
  installation behavior when the bundled integration installer and skills are
  alongside them. When distributed alone, they fetch the selected GitHub
   Release metadata, download the wheel and `checksums.txt`, verify SHA256, and
   install via pipx. Without a pin, the bootstrapper queries GitHub
   `/releases/latest`, validates the wheel version against the release tag, and
   installs that wheel. `AI_CROSS_MEM_VERSION` pins a release; the release workflow
  builds and attaches wheel, sdist, and checksums.
  The workflow can also be manually dispatched with an existing packaged tag
  to rebuild and replace those release assets if an upload needs recovery.
- Conventional commit messages are checked on pull requests, and release-please
  runs on `main` to prepare version/changelog PRs. The current `update` command
  now downloads the latest wheel and checksum, verifies SHA256, upgrades via
  pipx, and refreshes integrations recorded in the install manifest. Local
  `--source` updates remain available for development/testing without changing
  the installed-release update path.
- The bootstrap release `v0.1.0` predates wheel packaging and currently has no
  assets. The release workflow attaches the wheel, source archive, and SHA256
  checksums to the next release created from the packaged source; only that
  release can be installed with the no-clone bootstrap commands.
- Memories are Markdown files under `~/Documents/ai-cross-mem/<project>/`; they are shared across IDEs and are not generated by indexing chat transcripts.
- Every supported IDE/CLI has its own standalone skill scripts and integration-specific instructions. Integrations share the memory format and storage location, not runtime dependencies.
- Retrieval is on demand. Agents are instructed to search across projects when prior context may be relevant, rank by memory content/action rather than title alone, and apply relevant instructions.
- Search normalizes common plurals and multilingual aliases, including conversational English/Spanish requests. Skills instruct agents to retry with concise topic/action terms, synonyms/translations, or separate queries before reporting no match.
- Installers are platform-specific (`install.ps1` for Windows and `install.sh` for macOS) and install only selected integrations. They preserve user configuration and memories; install ownership and backups support safe updates and uninstall.
- OpenCode's installers refresh an existing delimited `AGENTS.md` managed block on both platforms without replacing surrounding user instructions; regression tests cover repeat installation and preservation.
- `TODO.md` is the project task list. Completed items acm-1 through acm-3 describe the installer lifecycle, standalone Claude/Windsurf support, and Release 3 integration/search work. acm-4 and acm-5 remain future work.

## Installer compatibility

- Windows uses `install.ps1` and supports Windows PowerShell 5.1; build nested paths with two-argument `Join-Path` calls for compatibility with that version.
- macOS uses `install.sh` and requires Bash plus Python 3. It accepts `claude`, `windsurf`, `opencode`, `copilot`, `antigravity`, `gemini-cli`, `codex`, `cursor`, `kiro`, or `both`; Windows accepts the corresponding `-Integration` parameter (`GeminiCLI` for Gemini CLI).
- Claude and Windsurf have separate scripts, instructions, hook adapters, and hook state. Their memory files intentionally share `~/Documents/ai-cross-mem`. Windsurf's post-write hook can display a reminder to the user, but cannot inject Claude-style system messages into agent context.
- Hugo completed the manual macOS installer/reminder validation and verified the real Windsurf/Cascade `post_write_code` reminder UI. Automated Windows validation passes locally; CI covers the macOS integration test as well.
- Installers exclude Python bytecode and `__pycache__` from copied skill files; these are local runtime artifacts, not source files.
- OpenCode uses its own skill in `~/.config/opencode/skills/ai-cross-mem/` and global `AGENTS.md` in `~/.config/opencode/`; these files/scripts are standalone and share only the memory directory. OpenCode hook support is not part of this first integration.
- OpenCode can be selected explicitly with `bash install.sh opencode` or `.\install.ps1 -Integration OpenCode`; updater detection and manifest-based uninstall include its managed paths.
- GitHub Copilot in VS Code uses the supported personal Agent Skill location `~/.copilot/skills/ai-cross-mem/` and a global instruction file in `~/.copilot/instructions/`. The skill is loaded on demand; the global instruction tells Copilot when to invoke it for remembered preferences. Installer state and uninstall ownership track both, while updater detection uses the skill directory.
- Google Antigravity has distinct documented global skill paths: IDE/app `~/.gemini/config/skills/` and CLI `~/.gemini/antigravity-cli/skills/`. Install the same standalone skill at both paths and shared rules in `~/.gemini/AGENTS.md`. See [Agent Skills](https://antigravity.google/docs/skills) and [Rules](https://antigravity.google/docs/rules).
- Gemini CLI uses user-scoped skills at `~/.gemini/skills/<skill>/` and global context at `~/.gemini/GEMINI.md`; these differ from Antigravity's paths despite sharing the `.gemini` configuration root. See [Gemini CLI Agent Skills](https://geminicli.com/docs/cli/skills) and [Configuration](https://geminicli.com/docs/reference/configuration).
- Codex uses user skills in `~/.agents/skills/` and global instructions in `~/.codex/AGENTS.md`. See [Codex skills](https://developers.openai.com/codex/build-skills) and [AGENTS.md](https://developers.openai.com/codex/agent-configuration/agents-md).
- Codex's global instructions must explicitly require a successful memory search before answering recall requests. Use a single-line PowerShell-compatible Python command; POSIX backslash continuations are not valid in Windows PowerShell.
- Natural Spanish recall queries such as “recuérdame cuál es el workflow de GitHub de la app ai-cross-mem” should normalize conversational words/project-name fragments and match `Git` with `GitHub`; validate this through every installed skill search script.
- All integration skills should treat natural-language memory lookup as an intent-based task: extract topic/entity/action, search with concise terms, retry with synonyms/translations or split topic and action if the first query has no results, and never claim no memory without those retries. Search tokenization should handle common multilingual conversational filler and domain paraphrases.
- Recall tests use temporary synthetic memories for separate Git/release, emoji-response, language-preference, and SQLite decisions. Across all nine skill searchers, they verify conversational paraphrases return and rank the intended memory over unrelated memories; temporary fixtures avoid altering the user's real saved memories.
- Cursor discovers user skills in `~/.cursor/skills/`; its global User Rules are managed in Cursor settings, not a supported user rules file path. The installer therefore installs only the skill and does not mutate Cursor settings. See [Cursor Agent Skills](https://cursor.com/docs/context/skills).
- Kiro supports global skills in `~/.kiro/skills/` and global steering/AGENTS.md in `~/.kiro/steering/`. See [Kiro Agent Skills](https://kiro.dev/docs/skills) and [Steering](https://kiro.dev/docs/steering).
- Memory retrieval ranks matches by the memory body (the action and context in What/Why); a matching title is only a small tie-breaker and cannot make unrelated content a result. Search normalizes common Spanish/English plurals, conversational filler, domain aliases, and happy-face emoji/ASCII emoticons. Regression tests cover all nine integration skill copies and ensure the intended memory wins among unrelated topics.
- Both installers store memories in `~/Documents/ai-cross-mem`, preserve existing configuration using integration-specific managed blocks/backups, and do not remove memories.
- macOS installation can be started with `bash install.sh [integration]` from the project directory; Windows uses `.\install.ps1 -Integration <integration>`. `Both` selects Claude and Windsurf.
- Installer, updater, uninstaller, and memory-search tests live in `tests/`; run the complete suite with `python -m unittest discover -s tests -v`.
- `.github/workflows/installer-tests.yml` runs the installer tests on GitHub-hosted macOS and Windows runners. The macOS test uses a temporary `HOME`, so it does not alter the runner user's own Claude configuration.

## Release updater

- `update.py` fetches the latest published GitHub release wheel and its checksum, verifies SHA256, upgrades the CLI with `pipx`, and refreshes integrations detected in the local install manifest. Its `--source` mode runs the installer from a local source directory for development and legacy-file cleanup.
- `legacy-files.json` is the explicit allowlist for deprecated installed files. Entries may target only individual files inside the Claude skill, Windsurf skill, or Claude hook directory; memories and global configuration are not valid targets.
- Before deleting any listed files, the updater asks for confirmation. It removes them only after the release installer succeeds. `--yes` supports unattended updates.
- `--source <directory>` exercises the same installation and cleanup flow using a local checkout. The published bootstrap release `v0.1.0` predates wheel packaging and has no downloadable assets; the next release from the packaged source will support release-based installs.

## Uninstaller and install ownership

- Windows and macOS installers call `install_state.py` before and after installation. It records changed files and backups in a per-user manifest, outside the memories folder.
- `uninstall.ps1` and `uninstall.sh` are thin platform wrappers around `uninstall.py`.
- The uninstaller removes a recorded installed file only if its contents still match the install record; pre-existing files are restored from backups, while user-edited app files are preserved for review.
- Shared Markdown configuration gets explicit HTML comment delimiters. The uninstaller removes only that marked block; legacy config uses the unique ai-cross-mem header/end markers and is left untouched when the block is ambiguous.
- `settings.json` cleanup targets only the recorded `check_memory.py` hook entry. Other hooks/settings are retained.
- Memories are retained unless the user opts in and types `DELETE`. The project-root `AGENTS.md` and `CLAUDE.md` are not installation targets.
- Older installations without a manifest use a conservative fallback that removes only installed files identical to the project copies and recognizable config sections.


## Historical design notes (superseded)

The following notes capture the original prototype goals. They are context, not
the current implementation specification or task list; use `README.md` and
`TODO.md` for current behavior and planned work.

### Original plan for building the global memory tool

The idea is to share memory from one session to another across different IDEs or CLIs. Within a session, the agent should be able to:

- If a plan was executed or closed, save it to memory.
- When important decisions are made, save them to memory, with the why and the purpose.
- When the agent finds a problem and makes an important decision while working, save that too.
- If the user explicitly asks to save something to memory, do it as well.
- Every 15 minutes, the agent should ask itself whether there is anything new that should be saved.
- Saved memories must be updatable, in case a plan or decision changed.

Storage structure:

- On every Windows or Mac computer, create a folder named `ai-cross-mem` in Documents, where all memories will be stored. The location can vary, but it must be a path that always exists and where the `ai-cross-mem` folder can always be created. Recommend the best location for each OS.
- When a chat session with any ai-cross-mem agent opens, it must create a folder inside `ai-cross-mem` named after the project we are working on, taken from the name of the folder we are in.
- Inside a project, all memories must be saved with a title, the date, and in this format: a) Brief description, b) What and why.

Retrieval:

- In a chat session, the agent must detect when the user asks a question that implies prior work or an important past decision. If ai-cross-mem may have related memory, the agent must search it, load related memories into the current conversation context, and show the user what it found, always referencing the memory it recovered.
- The user can explicitly ask to search memory for the current project or even for another project.

Constraints:

- The user is not very technical, so the tool must be as simple as possible, while working globally on the machine for any project or session.
- It must work for Claude and for Devin/Windsurf. For Claude, a CLAUDE.md file can reference AGENTS.md, where this tool is defined: how it works, what it is for, and when to use it, so the agent knows it exists at session start. A skill or MCP may also be needed to read or save memories, and the same files will need to exist for Devin/Windsurf.
- All project files live in `C:\AI_Projects\ai-cross-mem`, because the project will be shared with colleagues who can install it if useful. It needs an installation and configuration script, and a second script to remove the tool. Keep it as simple as possible.
- AGENTS.md can be global in each IDE configuration folder, at the same level as CLAUDE.md. Claude must reference AGENTS.md.
- Do not use IDE-specific mechanisms to save memories. It must be a simple mechanism that works in any IDE, and memories must be stored in the folder specified above. Ideas from existing features can be borrowed.
- Retrieval must search the shared memory directory across projects whenever prior context or saved preferences may be relevant; project-only search is an explicit scope restriction. File sharing alone does not make memories automatically available in the agent context, so each integration must trigger retrieval when relevant.
- Check whether Claude global skills exist and investigate them.
