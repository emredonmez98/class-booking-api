Read CLAUDE.md and .claude/rules/.
Run: git log --oneline -20
Run: git diff HEAD~5

Identify learnings from this session:
1. Architectural decisions made and WHY → update docs/architecture.md
2. New conventions established → add imperative rules to .claude/rules/conventions.md
3. Bugs and their root causes → add to .claude/rules/conventions.md as "NEVER do X"
4. Security or performance gotchas → add to relevant .claude/rules/ file
5. Dependency decisions → update .claude/rules/dependencies.md if patterns emerged
6. Anything in CLAUDE.md that is now stale or wrong → correct it

Rules for updating:
- CLAUDE.md stays under 150 lines — move detail to docs/ or rules/
- Write rules as imperatives: "Never use X", "Always validate Y"
- Never delete existing rules — only add, refine, or move to rules/
- Auto memory is running too — focus compound on structural/team-relevant knowledge

Plan lifecycle:
- If all tasks in a plan are [x], move it from plans/active/ to plans/archive/
- Update plans/README.md accordingly

Log the compound:
- Append a dated entry to docs/changelog.md: what rules were added/changed and why.
  Format: `## YYYY-MM-DD — [brief summary]` followed by bullet list of changes.

Confirm what was updated and where.
