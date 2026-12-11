Read CLAUDE.md.
The user wants to undo recent changes. Determine the scope:

**Option A — Undo uncommitted changes (most common):**
- Run: `git status` and `git diff --stat` to show what would be lost
- Confirm with user before proceeding
- Run: `git checkout -- .` to discard all uncommitted changes
- Or: `git stash push -m "rollback-[date]-[reason]"` to save changes for later

**Option B — Undo last commit(s):**
- Run: `git log --oneline -5` to show recent commits
- Ask which commit(s) to undo
- Run: `git reset --soft HEAD~N` (keeps changes staged) or `git reset --hard HEAD~N` (discards changes)
- ALWAYS prefer --soft unless user explicitly wants to discard

**Option C — Recover from stash:**
- Run: `git stash list` to show available stashes
- Run: `git stash pop stash@{N}` to restore

After rollback:
- Run tests to confirm stable state
- Report what was undone and current HEAD
- If a plan task was marked [x] but is now rolled back, uncheck it

NEVER force-push or rewrite shared history without explicit confirmation.
