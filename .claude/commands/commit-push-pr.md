Run: git status
Run: git diff --staged

Generate a conventional commit message:
  type(scope): short description
  
  [optional body: key changes and why]
  [optional footer: breaking changes, issue refs]

Types: feat, fix, refactor, chore, docs, test, perf

Show the message and wait for confirmation before running:
  git commit -m "[message]"

After commit, report the hash. Do NOT push automatically — ask first.
