# ai-cross-mem: Shared Memory System

Shared memory across sessions and projects for Claude Code, Windsurf, OpenCode, GitHub Copilot in VS Code, Google Antigravity (IDE/app and CLI), Gemini CLI, Codex, Cursor, and Kiro. Integration-specific skills and instructions guide each agent to save and retrieve useful context without tying memories to one IDE.

## Problem It Solves

When working with AI across different sessions, the agent doesn't remember what you did in previous sessions. You have to:
- Repeat context every time
- Manually document everything important
- Search through your commit/PR history

**ai-cross-mem** solves this by automatically saving important information in a shared location that all IDEs can read.

## Features

- ✅ **Agent-guided memory** - Skills instruct the agent when and how to save plans, decisions, and problems
- ✅ **Smart search** - Agent finds relevant memories when you ask
- ✅ **Cross-project retrieval** - Relevant memories can be searched across all projects
- ✅ **Natural-language memory search** - Ranks by memory content and intent, not just title; handles conversational paraphrases, common Spanish/English wording, synonyms, GitHub/Git terminology, and smiley emojis/emoticons across all supported integrations
- ✅ **Recall retries** - Skills guide agents to extract the topic and action from casual requests, then retry with shorter terms, synonyms/translations, or separate topic/action queries before reporting no match
- ✅ **Cross-IDE** - Works in Claude Code, Windsurf, OpenCode, GitHub Copilot in VS Code, Antigravity, Gemini CLI, Codex, Cursor, and Kiro
- ✅ **Simple** - Just Markdown files, no database
- ✅ **Portable** - Share memories between machines by copying `~/Documents/ai-cross-mem/`

## Installation

### Install from GitHub Releases

The release workflow publishes a Python wheel and source distribution with
SHA256 checksums. The wheel bundles the standalone skills, hooks, configuration,
and installer resources, so users can install without cloning the repository.

Bootstrap the latest published release on macOS with:

```bash
curl -LsSf https://raw.githubusercontent.com/hugoafj/ai-cross-mem/main/install.sh | sh
```

On Windows PowerShell, run:

```powershell
Invoke-RestMethod https://raw.githubusercontent.com/hugoafj/ai-cross-mem/main/install.ps1 | Invoke-Expression
```

Both bootstrappers require `pipx`, Python 3 and network access. They download the
release wheel and its
`checksums.txt`, verify SHA256, then install the wheel. To pin a release, set
`AI_CROSS_MEM_VERSION` to its tag before running the bootstrapper.
Without a version pin, each bootstrapper queries GitHub's `/releases/latest`
endpoint every time, checks that the wheel version matches the returned release
tag, and installs that release's wheel.
The installed CLI's `update` command uses the same wheel-and-checksum release
assets, upgrades itself with `pipx`, then refreshes integrations already
recorded in its install manifest.
Note: the initial `v0.1.0` GitHub release was published before wheel packaging
was added and has no downloadable assets. The next release produced by the
release workflow will include the wheel, source archive, and checksums needed
by these bootstrap commands.
If an asset upload fails on a later packaged release, a maintainer can rerun
the **Release Please** workflow from GitHub Actions with that release tag to
rebuild and attach its wheel, source archive, and checksums. Do not use this
recovery path for `v0.1.0`, which predates the packaged source.

The CLI entry points are `ai-cross-mem` and its short alias `ai-cm`. Running
either without arguments opens an interactive Textual interface with a
persistent section menu for integrations, projects, memory search, updates,
doctor, status, and uninstall. Use Up/Down to select a section or move between
its controls, Right to enter a section or move to the next control, and Left to
return to the menu. Press Space to toggle an integration and Enter to activate a focused
button; the footer lists shortcuts.
Arrow navigation skips controls inside hidden confirmation panels, and canceling
or completing a single-integration removal returns focus to its selector. Left
and Right move between neighboring buttons in an action row before returning to
the menu or continuing through the section.
Integrations are never preselected based on detection: choose the ones you want
to install, then review and confirm. Detected integrations are listed in a
separate selector when you want to remove one. The TUI uses the Mossy Meadow
palette (`#B3994D`, `#768948`, `#607744`, `#34623F`, `#1E2F23`) and a clean
text-only title without a terminal logo. The selected menu item uses a dark
green background with white text for clearer contrast, and checkbox indicators
show the focused integration name with a dark green highlight and bold white
text. The Home screen briefly explains how the app shares memories and helps
manage integrations, browsing, and search. Project memory lists include type, title,
date, and a preview; search runs across all projects. Memory files are read-only
in the TUI. Use the mouse wheel for manual scrolling in the integrations panel;
the arrow keys move focus through controls and bring the removal section into
view when reached. Installer output is captured and shown in the panel so it
does not overwrite the interactive screen.

```bash
ai-cross-mem install --integration codex
ai-cross-mem uninstall --integration codex
ai-cm search --query "release workflow" --all-projects
```

The TUI keeps long-running install/update/uninstall work in the background so
the interface remains responsive. Removing one integration without uninstalling
the others is supported by selecting it in the removal control or with the
`uninstall --integration <name>` command. The update section compares
installed and latest release versions. Doctor can run diagnostics and attempt
repairs; uninstall asks for confirmation and never removes saved memories.
The TUI layout uses the terminal's viewport width so the sidebar and workspace
remain visible in Windows PowerShell as well as in terminal test runs.

### Requirements

- Python 3.8.1+ installed
- At least one supported integration (choose which one(s) to install)
- Windows PowerShell 5.1+ (Windows) or Bash 3.2+ (macOS)

### Windows

```powershell
cd C:\AI_Projects\ai-cross-mem
.\install.ps1 -Integration Both
```

Use `-Integration Claude`, `-Integration Windsurf`, `-Integration OpenCode`,
`-Integration Copilot`, `-Integration Antigravity`, `-Integration GeminiCLI`,
`-Integration Codex`, `-Integration Cursor`, or `-Integration Kiro` to install
only one.
The default is `Both`. On macOS, use `bash install.sh claude`,
`bash install.sh windsurf`, `bash install.sh opencode`,
`bash install.sh copilot`, `bash install.sh antigravity`,
`bash install.sh gemini-cli`, `bash install.sh codex`, `bash install.sh cursor`,
or `bash install.sh kiro`. The default
`both` selection continues to install Claude and Windsurf.

### macOS

```bash
cd ~/ai_projects/ai-cross-mem
bash install.sh
```

The macOS installer requires Python 3. Each integration has its own skill and instructions; select one or more when installing. Commands are `claude`, `windsurf`, `opencode`, `copilot`, `antigravity`, `gemini-cli`, `codex`, `cursor`, and `kiro` for `install.sh`, and `Claude`, `Windsurf`, `OpenCode`, `Copilot`, `Antigravity`, `GeminiCLI`, `Codex`, `Cursor`, and `Kiro` for `install.ps1 -Integration`. `Both` selects Claude and Windsurf. All integrations share `~/Documents/ai-cross-mem`; their skill and global-instruction locations are described below under [What It Installs](#what-it-installs).

**Release 3 validation:** The installer, updater, uninstaller, and memory-search test suite passes on Windows. The macOS integration checks and the real Windsurf/Cascade `post_write_code` reminder were also completed manually by Hugo. CI runs the automated platform tests on Windows and macOS.

## Updating

The updater downloads the latest published release from `hugoafj/ai-cross-mem`, then reruns the installer for integrations recorded in the local install manifest:

```powershell
# Windows
python update.py
```

```bash
# macOS
python3 update.py
```

If a release declares deprecated files in `legacy-files.json`, the updater lists them and asks for confirmation before installation. It removes only those individual files from the supported skill directories, and only after the new installer succeeds; it never targets memories or global configuration. Use `--yes` to skip that confirmation in automation.

To test an update from a local project copy instead of downloading a release:

```bash
python update.py --source . --yes
```

The updater requires a published GitHub release. If no release has been published yet, it reports that clearly; local-source mode remains available for testing.

## What It Installs

The installation script creates the shared memory directory and then installs
only the selected integration(s):

1. Creates `~/Documents/ai-cross-mem/` for shared memories.
2. Claude installs its skill, Claude configuration, and Claude hook under Claude's own paths.
3. Windsurf installs its skill, Windsurf configuration, and Cascade hook under Windsurf's own paths.
4. OpenCode installs its own global skill and `AGENTS.md` under `~/.config/opencode/`.
5. GitHub Copilot installs its personal Agent Skill under `~/.copilot/skills/ai-cross-mem/` and global instructions under `~/.copilot/instructions/`, so memory lookup guidance is available across VS Code workspaces.
6. Antigravity installs global skills for its IDE/app and CLI separately, and adds shared rules to `~/.gemini/AGENTS.md`.
7. Gemini CLI installs a user skill under `~/.gemini/skills/ai-cross-mem/` and global instructions in `~/.gemini/GEMINI.md`.
8. Codex installs a user skill in `~/.agents/skills/ai-cross-mem/` and global guidance in `~/.codex/AGENTS.md`. For recall requests, these instructions require a successful all-project search before answering; use the one-line command format so it works in Windows PowerShell.
9. Cursor installs a user skill in `~/.cursor/skills/ai-cross-mem/`. Cursor's global User Rules live in Cursor settings, so the installer leaves them untouched.
10. Kiro installs a user skill in `~/.kiro/skills/ai-cross-mem/` and global guidance in `~/.kiro/steering/AGENTS.md`.
11. Choosing one integration does not install or configure the others. OpenCode currently has no configured hook.

**Important**: Installers preserve user configuration and update only ai-cross-mem-managed sections where supported. OpenCode's Windows and macOS installers refresh the managed instructions on repeat installs. They exclude Python bytecode/cache artifacts from copied skills and never delete or overwrite saved memories.

## Usage

### Automatic

The system works automatically:

**The agent is instructed to save memory when**:
- You complete a plan
- You make an important technical decision
- You solve a complex problem
- You say: "save this to memory"

**The agent is instructed to search shared memories across all projects when**:
- You ask: "what did we do with X", "why did we decide Y"
- You refer to something from previous sessions, even indirectly or conversationally (for example, "how did we settle on doing this last time?")
- You mention a saved preference or another remembered detail
- You phrase the request naturally, such as "¿cómo habíamos quedado para subir los cambios?" or "what language did I want answers in?"

The skills direct agents to extract the topic, entity, and action from casual
requests, then retry searches with shorter terms, synonyms/translations, or
separate topic and action queries if the first attempt finds nothing. Search is
based on memory content and relevance, not title matching alone. Retrieval is
on demand; memories are not loaded automatically at session startup.

### Manual

The command examples below use Claude's installed skill path. For another
integration, use its skill path from [What It Installs](#what-it-installs);
each integration has standalone scripts for the same memory format.

#### Save a memory

```bash
# 1. Create file with content
cat > /tmp/memory.md << 'EOF'
## Brief description
OAuth authentication implementation

## What
- Implemented OAuth 2.0 with Google and Microsoft
- Files: src/auth/oauth.py
- Endpoints: /auth/login, /auth/callback

## Why
Client requires corporate SSO for security
EOF

# 2. Save
python ~/.claude/skills/ai-cross-mem/scripts/save_memory.py \
  --type decision \
  --title "OAuth Implementation" \
  --content /tmp/memory.md
```

#### Search memories

```bash
# Search across all projects (default for contextual memory lookups)
python ~/.claude/skills/ai-cross-mem/scripts/search_memory.py \
  --all-projects \
  --query "oauth"

# Limit search to one project
python ~/.claude/skills/ai-cross-mem/scripts/search_memory.py \
  --project api-backend \
  --query "authentication"
```

## Memory Structure

Memories are saved in: `~/Documents/ai-cross-mem/[project]/`

Each memory is a Markdown file:

```markdown
---
title: oauth-implementation
date: 2026-11-05
project: api-backend
type: decision
status: completed
tags: ["auth", "oauth", "security"]
---

## Brief description
OAuth 2.0 implementation with Google and Microsoft

## What
Implemented OAuth 2.0 flow:
- Files: src/auth/oauth.py:45-120
- Endpoints: /auth/login, /auth/callback, /auth/logout
- Providers: Google, Microsoft

## Why
**Context**: Client requires SSO for security policy

**Key decisions**:
1. authlib over python-oauth2 - better PKCE support
2. Redis for tokens - automatic TTL

**Trade-offs**:
- More complex but required by policy
```

## Memory Types

- **plan**: Executed or closed plans
- **decision**: Important technical decisions
- **problem**: Solved problems with their solution
- **user-request**: Anything you explicitly ask to save

## Examples

### Example 1: Question about previous work

**You**: "Why did we use Redis for OAuth tokens?"

**Claude**:
```
Found decision in memory:

📝 OAuth Implementation (2026-11-05)

We decided to use Redis for tokens because:
1. Automatic TTL - expires in 7 days without manual logic
2. Low volume - less than 10k users
3. Simple and reliable

The alternative was using the main DB, but Redis eliminates complexity with automatic TTL.
```

### Example 2: Search across projects

**You**: "Search in other projects for how we handled rate limiting"

**Claude**:
```
Found 2 memories in other projects:

1. api-gateway: "Rate Limiting with Redis" (2026-10-15)
   - Sliding window algorithm
   - 100 req/min per user

2. webhooks-service: "Rate Limiting Webhooks" (2026-09-20)
   - Token bucket algorithm
   - Different limits per tier

Want me to read any in detail?
```

## Verification

Test that installation worked:

```bash
# 1. Verify scripts installed
python ~/.claude/skills/ai-cross-mem/scripts/save_memory.py --help

# 2. Save test memory
echo "## Brief description
ai-cross-mem test

## What
Installed shared memory system

## Why
To test it works" > /tmp/test.md

python ~/.claude/skills/ai-cross-mem/scripts/save_memory.py \
  --project test \
  --type user-request \
  --title "Test" \
  --content /tmp/test.md

# 3. Search for memory
python ~/.claude/skills/ai-cross-mem/scripts/search_memory.py \
  --project test \
  --query "test"

# 4. Verify saved file
ls ~/Documents/ai-cross-mem/test/
```

### Installer tests

Run the installer checks from the repository's `ai-cross-mem` directory:

```bash
python -m unittest discover -s tests -v
```

On Windows, this runs the installer twice in an isolated temporary user folder and checks that it does not nest duplicate skill directories. On macOS, it runs the installer twice with an isolated temporary `HOME` and checks installed files, preserved settings, backups, and duplicate hook prevention. Uninstaller tests verify that tracked app files are removed while memories, unrelated settings, and user-added files are preserved. The workflow in `.github/workflows/installer-tests.yml` runs this suite on both Windows and macOS for pushes and pull requests.

## Uninstallation

```powershell
# Windows
.\uninstall.ps1

# Also remove saved memories (requires typing DELETE at the prompt)
.\uninstall.ps1 -DeleteMemories
```

```bash
# macOS
bash uninstall.sh

# Also remove saved memories (requires typing DELETE at the prompt)
bash uninstall.sh --delete-memories
```

The installer records its changes in an install manifest under the user's application-state directory (`%LOCALAPPDATA%\ai-cross-mem\install-manifest.json` on Windows; `~/Library/Application Support/ai-cross-mem/install-manifest.json` on macOS). The uninstaller removes only unchanged files recorded as installed, restores overwritten app files from backups, removes only marked ai-cross-mem sections from shared configuration, and removes only the recorded review hook. If a managed file was edited after installation, it is kept for manual review. Older installations without a manifest use a conservative cleanup that removes only recognizable files/sections.

Saved memories in `~/Documents/ai-cross-mem/` are always kept by default. `-DeleteMemories` / `--delete-memories` requires an additional exact `DELETE` confirmation before removing them.

## Troubleshooting

### Script doesn't find Python

```bash
# Verify Python installed
python --version  # or python3 --version

# Install Python if missing
# Windows: https://www.python.org/downloads/
# Mac: brew install python3
# Linux: sudo apt install python3
```

### Skill doesn't activate in Claude

1. Verify skill is installed:
   ```bash
   ls ~/.claude/skills/ai-cross-mem/
   ```

2. Verify CLAUDE.md references AGENTS.md:
   ```bash
   cat ~/.claude/CLAUDE.md
   ```

3. Restart Claude Code

### Doesn't find memories

- Verify correct project: project name is current folder name
- Verify exists: `ls ~/Documents/ai-cross-mem/[project]/`
- For cross-project lookups, use `--all-projects`
- Memory retrieval is on demand; files are shared, but not injected automatically at session startup

## Project Structure

```
ai-cross-mem/
├── README.md                       # This file
├── NOTES.md                        # Architecture and integration notes
├── TODO.md                         # Completed and planned project work
├── install.ps1                     # Windows installer
├── install.sh                      # macOS installer
├── update.py                       # Cross-platform release updater
├── legacy-files.json               # Explicit list of deprecated installed files
├── uninstall.ps1                   # Windows uninstaller
├── uninstall.sh                    # macOS uninstaller
├── uninstall.py                    # Shared safe-uninstall implementation
├── install_state.py                # Records installer-owned changes
├── tests/                           # Installer, updater, uninstaller, and search tests
├── .github/workflows/               # Windows and macOS CI
│
├── skills/                         # Standalone skill and scripts per integration
│   ├── claude/                     # Claude Code
│   ├── windsurf/                   # Windsurf/Cascade
│   ├── opencode/
│   ├── copilot/
│   ├── antigravity/
│   ├── gemini-cli/
│   ├── codex/
│   ├── cursor/
│   └── kiro/
│
├── config/                         # Integration-specific global instructions
│   ├── claude/
│   ├── windsurf/
│   ├── opencode/
│   ├── copilot/
│   ├── antigravity/
│   ├── gemini-cli/
│   ├── codex/
│   └── kiro/
│
├── hooks/                          # Integration-specific hooks
│   ├── claude/
│   │   └── hooks.json
│   ├── scripts/check_memory.py      # Claude hook script
│   └── windsurf/                    # Cascade hook and configuration
│
└── templates/
    └── memory_template.md          # Template
```

## Roadmap

- [x] Basic Python scripts
- [x] Claude skill
- [x] Claude global configuration
- [x] Windows installation script
- [x] update_memory.py script
- [x] Windsurf skill
- [x] 15-minute memory review hook for Claude; Windsurf displays a user-facing reminder through its Cascade hook
- [x] macOS installer
- [x] Windows and macOS uninstallation scripts
- [x] Automated installer/updater/uninstaller tests
- [x] Standalone skills and installation lifecycle for OpenCode, Copilot, Antigravity, Gemini CLI, Codex, Cursor, and Kiro
- [x] Content-ranked, multilingual conversational memory search and retry guidance across all integrations

---

**Version**: 1.0.0  
**Last updated**: 2026-12-05
**Author**: Hugo Flores (https://github.com/hugoafj)
**Co-Author**: Mauricio Silis (https://github.com/mauriish)
