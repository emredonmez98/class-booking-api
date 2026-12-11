# Dependency Management
- Before adding a package, check whether the standard library or the current stack already covers it.
- Pin exact versions: `uv add --bounds exact <package>`. `uv.lock` pins everything else.
- Run `uv audit --preview-features audit-command` after adding or upgrading a dependency.
- Document why each non-obvious dependency was chosen in docs/architecture.md.
- Prefer well-maintained packages: check last release date, open issues and downloads.
- Use `httpx2`, not `httpx`, for the test client. Starlette 1.x deprecates `httpx` there.
