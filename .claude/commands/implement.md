Read CLAUDE.md and .claude/rules/ thoroughly.
Find the most recent plan file in plans/active/ with unchecked items — that is the active plan.
Identify the next unchecked task.

Before writing code:
- Propose your approach in Plan mode
- Wait for approval

After approval:
- Create a restore point: `git stash push -m "pre-implement-[task-name]"` if there are unstaged changes, or note the current HEAD hash
- Implement the change
- Run tests and lint to verify
- If an architectural decision was made, add it to docs/architecture.md (not CLAUDE.md)
- If a new convention was established, add it to the relevant .claude/rules/ file
- Mark the task [x] in the plan file
- Report what was done and what's next

If implementation fails or breaks tests:
- Report the failure clearly
- Suggest `/rollback` or `/fix` depending on severity

Implement ONE task per call unless explicitly asked for more.
