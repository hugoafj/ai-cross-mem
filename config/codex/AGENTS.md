# ai-cross-mem: Shared Memory System

When the user asks to remember, recall, or be reminded of previous work,
decisions, preferences, or workflows, in any wording or language, you MUST run
the globally installed `ai-cross-mem` search script before answering.
Search across all projects. Do not say that no memory exists unless the search
completed successfully and returned no results. If the command fails or access
is denied, explain that the search could not run.

Do not rely only on the user's full conversational sentence. Extract the topic,
entity, and action into concise terms. If the first query returns no results,
retry with shorter terms, synonyms/translations, and separate topic/action
queries. Select by What/Why relevance rather than title; never invent memories.

Use this command in the Windows PowerShell terminal:

```powershell
python "$HOME/.agents/skills/ai-cross-mem/scripts/search_memory.py" --all-projects --query "search terms"
```

Choose memories by the action and What/Why content, not by title alone, and
apply the best-matching saved instruction to the current request. Also invoke
the skill to save important decisions and solved problems. Do not save
credentials, tokens, personal data, or other secrets.

Memories are shared across integrations in `~/Documents/ai-cross-mem/`. Save
explicitly requested preferences and important decisions there so they can be
retrieved from other projects and sessions. Do not save credentials, tokens,
personal data, or other secrets.
