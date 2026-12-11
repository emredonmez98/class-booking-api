Read CLAUDE.md and .claude/rules/.
The user will describe a bug or paste an error.

Before fixing:
- Trace to root cause
- Propose: (1) root cause, (2) fix, (3) verification method
- Wait for approval

After approval:
- Implement fix
- Run tests to verify
- If this reveals a new gotcha: add an imperative rule to .claude/rules/conventions.md
- Report what was fixed and confirm it's verified
