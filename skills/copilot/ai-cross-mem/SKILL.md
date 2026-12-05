---
name: ai-cross-mem
description: Search shared memories whenever the user recalls, paraphrases, or asks about past work, decisions, preferences, workflows, or things discussed before in any language; also save important decisions and solved problems.
---

# ai-cross-mem shared memory

Memories are shared across supported IDEs in `~/Documents/ai-cross-mem/<project>/`.
Use this skill when the user asks about previous work, mentions a saved
preference, completes an important plan, makes a decision, solves a complex
problem, or explicitly asks to remember something. Never save credentials,
tokens, personal data, or other secrets.

## Save a memory

Create a Markdown file with `## Brief description`, `## What`, and `## Why`
sections, then run:

```sh
python ~/.copilot/skills/ai-cross-mem/scripts/save_memory.py \
  --type decision --title "descriptive-title" --content /path/to/memory.md
```

Choose `plan`, `decision`, `problem`, or `user-request`. Confirm the saved title
and location to the user.

## Search memories

When prior context or a saved preference may be relevant, search across all
projects:

```sh
python ~/.copilot/skills/ai-cross-mem/scripts/search_memory.py \
  --all-projects --query "search terms"
```

Choose the result whose What/Why content best matches the action the user wants
to perform; do not require the query to match the memory title. Apply a relevant
saved instruction to the current request instead of merely describing the
memory. Use `--project <name>` only if the user specifically wants a
project-limited search. Memories are retrieved on demand, not preloaded into
every new chat.

Use this skill whenever the user asks to remember, recall, or be reminded of
previous work, decisions, preferences, or workflows, regardless of phrasing,
language, or level of detail. Search before answering; do not claim no memory
exists unless the search completed successfully and returned no results.

Users may paraphrase, use casual language, mention when something happened, or
ask in a different language than the memory. Extract the topic, entity, and
action into concise search terms rather than relying only on the full sentence.
If the first search finds nothing, retry with shorter terms and synonyms or
translations; search topic and action separately when useful. Report no match
only after reasonable retries, and never invent a memory.
