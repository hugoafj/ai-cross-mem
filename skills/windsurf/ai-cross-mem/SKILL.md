---
name: ai-cross-mem
description: Shared memory system across sessions for Windsurf/Devin. Activates when user asks about previous work in current project, completes a plan, makes an important decision, or explicitly asks to save to memory. Searches and loads relevant memories from current project. Only searches other projects when user explicitly requests it.
---

# ai-cross-mem: Shared Memory System

System for retaining important information across Devin/Windsurf sessions. Memories are saved in `~/Documents/ai-cross-mem/[project]/` and are accessible from any session and IDE.

## When to Use

### Save Memory

Saves automatically when:
- You complete or close a plan
- You make an important technical decision
- You solve a complex problem
- User says: "save this to memory", "remember this"

### Search Memory

Searches when the user asks to remember, recall, or be reminded of past work,
decisions, preferences, or workflows, regardless of phrasing or language.
Searches when:
- User asks about previous work in current project
- User says: "search memory", "what did we do with X"
- **Only search in other projects** when user explicitly says "search in other projects"

Users may paraphrase, use casual language, or mention when something happened.
Extract the topic, entity, and action into concise search terms. If the first
search finds nothing, retry with shorter terms and likely synonyms or
translations; search topic and action separately when useful. Report no match
only after reasonable retries, and never invent a memory.

## Commands

### Save

```bash
# 1. Create temp file with content (without frontmatter)
# 2. Execute script
python ~/.codeium/windsurf/skills/ai-cross-mem/scripts/save_memory.py \
  --project [name] \
  --type [plan|decision|problem|user-request] \
  --title "descriptive-title" \
  --content [temp-file]
```

### Search

```bash
# Current project (default)
python ~/.codeium/windsurf/skills/ai-cross-mem/scripts/search_memory.py \
  --project [name] \
  --query "text"

# All projects (only when user requests it)
python ~/.codeium/windsurf/skills/ai-cross-mem/scripts/search_memory.py \
  --all-projects \
  --query "text"
```

## Memory Format

```markdown
## Brief description
[1-2 lines]

## What
[What was done - specific with files/lines]

## Why
**Context**: [Situation]
**Key decisions**: [List]
**Trade-offs**: [Pros and cons]
```

## Notes

- Search all shared projects when prior context or a saved preference may be relevant.
- Choose memories by relevance of their What/Why action and content, not title alone; apply the best-matching instruction to the user's request.
- Always show user what was found/saved
- Don't save sensitive information

