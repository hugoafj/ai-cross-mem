---
name: ai-cross-mem
description: Save important decisions, completed plans, and solved problems to shared memory; search memory when asked about prior work.
---

# ai-cross-mem shared memory

Memories are shared across supported IDEs in `~/Documents/ai-cross-mem/<project>/`.
Use this skill when a user asks about prior work, completes a plan, makes an
important decision, solves a complex problem, or explicitly asks to remember
something. Do not save credentials, tokens, personal data, or other secrets.

## Save a memory

Write a temporary Markdown file with `## Brief description`, `## What`, and
`## Why` sections. Then run:

```sh
python ~/.config/opencode/skills/ai-cross-mem/scripts/save_memory.py \
  --type decision --title "descriptive-title" --content /path/to/memory.md
```

Choose `plan`, `decision`, `problem`, or `user-request` as the type. Confirm the
saved title and location to the user.

## Search memories

Search across all projects when a request refers to past work, a saved preference,
or another memory that may have been created in a different project. Do this
regardless of phrasing, language, or level of detail:

```sh
python ~/.config/opencode/skills/ai-cross-mem/scripts/search_memory.py \
  --all-projects --query "search terms"
```

Choose the result whose What/Why content best matches the action the user wants
to perform; do not require the query to match the memory title. Apply a relevant
saved instruction to the current request instead of merely describing the
memory. Use `--project <name>` only when the user specifically wants to limit
the search to one project. Retrieval is on demand, not preloaded into every
new conversation.

Users may paraphrase, use casual language, mention when something happened, or
ask in a different language than the memory. Extract topic, entity, and action
into concise search terms rather than relying only on the full sentence. If the
first search finds nothing, retry with shorter terms and likely synonyms or
translations; search topic and action separately when useful. Report no match
only after reasonable retries, and never invent a memory.

Hooks are not currently configured for OpenCode; memory review is instruction-
driven and on demand.
