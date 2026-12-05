# ai-cross-mem: Shared Memory System

OpenCode's ai-cross-mem skill is installed globally at
`~/.config/opencode/skills/ai-cross-mem/SKILL.md`. Use it to save important
completed plans, decisions, solved problems, and explicit user memory requests.
When a request refers to earlier work, saved preferences, or other potentially
remembered context, in any wording or language, search all shared projects
before answering. Extract the topic, entity, and action from casual phrasing;
if the first query finds nothing, retry with shorter terms, synonyms or
translations, and separate topic/action queries. Use the
`--all-projects` option unless the user specifically limits the search to one
project. Select memories by how their What/Why content matches the user's
intended action, not by title alone, and apply the best-matching saved
instruction.

Memories are shared with other integrations in `~/Documents/ai-cross-mem/`.
The OpenCode integration has independent instructions and scripts. It does not
depend on Claude Code or Windsurf. OpenCode hooks are not currently configured.
