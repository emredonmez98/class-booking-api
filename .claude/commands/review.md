Read CLAUDE.md and all .claude/rules/ files to load conventions and prohibitions.
Run: git diff
Run: git diff --staged

Review all changes against:
- Rules in .claude/rules/ (any violations?)
- Rule overrides: any `# RULE-OVERRIDE:` comments? Are the justifications sound?
- Security issues: exposed secrets, missing validation, broken auth
- Missing error handling, or an expected failure not raised as an AppError subclass
- Type gaps (`Any`, missing annotations): `uv run mypy app scripts tests` must pass
- Performance issues (N+1 queries, missing indexes, long transactions or locks)
- Test coverage gaps
- New dependencies: were they justified per .claude/rules/dependencies.md?

Present findings:
🔴 CRITICAL — must fix before commit
🟡 WARNING — should fix
🟢 SUGGESTION — optional
ℹ️ NOTE — rule overrides found (list them with justifications)

If clean: "No issues found — safe to commit."
