---
applyTo: "**"
---

# ai-cross-mem shared memory

When the user refers to something they asked you to remember, asks what you
remember, or mentions a saved preference or past conversation in any wording or
language, do not guess from
the current chat alone. Use the personal `ai-cross-mem` Agent Skill and search
the shared memory across all projects before answering. Choose a memory by how
well its What/Why content matches the action the user wants, not by title alone.
If a relevant instruction is found, apply it and answer directly; do not merely
report the memory. If the first query returns nothing, retry with concise
topic/action terms, synonyms or translations, or search topic and action
separately. If no match is found after reasonable retries, say so rather than
inventing one.

When the user explicitly asks you to remember a preference or important
information, use the skill to save it to the shared memory directory so it can
be retrieved in other projects and sessions. Never save credentials, tokens,
personal data, or other secrets.
