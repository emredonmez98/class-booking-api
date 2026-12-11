# Knowledge Base Changelog

Track of all changes to CLAUDE.md, .claude/rules/, and docs/ made during /compound sessions.

---

## 2026-12-11 — Project set up
- Created CLAUDE.md, rules (conventions, security, testing, dependencies), commands, docs.
- conventions.md: keep READ COMMITTED (REPEATABLE READ overbooked in a mutation test).
- dependencies.md: use httpx2 for the test client (Starlette 1.x deprecation).
- CLAUDE.md gotcha: mounted `.sh` init scripts fail on Docker Desktop; use `.sql`.

## 2026-12-11 — Frontend
- CLAUDE.md: frontend stack, commands and folder map.
- dependencies.md: exact npm pins; TypeScript 7 breaks `vue-tsc`, stay on 6.x.
