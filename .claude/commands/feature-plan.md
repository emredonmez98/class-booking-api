Read CLAUDE.md and all files in .claude/rules/ to understand conventions and constraints.
Use @docs/architecture.md for structural context if relevant to this feature.
The user will describe a feature. Research the codebase before planning.

Create a new plan file: plans/active/YYYY-MM-DD-[feature-name].md

The plan must include:
- Feature description and acceptance criteria
- Step-by-step implementation tasks (each with a checkbox [ ])
- Files to be created or modified
- Edge cases and error states to handle
- New dependencies required (if any) — with justification per .claude/rules/dependencies.md
- Verification step for each task
- Rollback notes: what to revert if this feature is abandoned mid-implementation

Do NOT write implementation code. Produce only the plan.
Confirm the plan path and summarize tasks when done.
Update plans/README.md with a link to the new plan.
