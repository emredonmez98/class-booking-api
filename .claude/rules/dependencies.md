# Dependency Management
- Before adding a package, check whether the standard library or the current stack already covers it.
- Pin exact versions: `uv add --bounds exact <package>`. `uv.lock` pins everything else.
- Run `uv audit --preview-features audit-command` after adding or upgrading a dependency.
- Document why each non-obvious dependency was chosen in docs/architecture.md.
- Prefer well-maintained packages: check last release date, open issues and downloads.
- Use `httpx2`, not `httpx`, for the test client. Starlette 1.x deprecates `httpx` there.
- Frontend: pin exact versions with `npm install --save-exact`, commit `package-lock.json`, run `npm audit`.
- Keep `typescript` on 6.x until `vue-tsc` supports 7: with TypeScript 7, `vue-tsc` fails with `ERR_PACKAGE_PATH_NOT_EXPORTED`.
