Read CLAUDE.md and .claude/rules/.
The user will describe what to refactor (performance, structure, readability, tech debt).

Before refactoring:
- Identify all files affected
- Confirm current tests pass (run test suite first)
- Propose the refactoring plan: what changes, what stays, what the measurable improvement is
- Wait for approval

After approval:
- Create a restore point: note current HEAD hash
- Implement refactoring in logical steps
- Run tests after EACH step — if any test fails, stop and report
- Verify behavior is unchanged (same inputs → same outputs)
- If new patterns were established, add them to .claude/rules/conventions.md
- Report: what changed, performance/readability improvement, tests still green

Key constraint: refactoring must NOT change external behavior. If behavior changes are needed, that's a feature — use /feature-plan instead.
