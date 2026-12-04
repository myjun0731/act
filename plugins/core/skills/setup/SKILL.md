---
name: setup
description: Initial setup for the core plugin. Merges into ~/.claude the things a plugin cannot ship — the permission allowlist, status line, env, rules files, and settings fragments contributed by other plugins — and turns on auto-update. Use for requests like "set up core", "apply the initial setup", or "/core:setup".
disable-model-invocation: true
---

# core:setup

Run `setup.py` in this skill folder to merge settings into `~/.claude/settings.json` and related files.

1. First run a preview. It changes nothing.
   ```
   python "<this skill's base directory>/setup.py"
   ```
2. Show the user the printed list of changes as-is, and ask whether to apply it.
   - If the output has a `statusLine:` note saying a different status line is already in use and was left alone (it ends with a `--force-statusline` hint), ask separately whether to replace it. If the user says yes, add `--force-statusline`.
3. If the user agrees, run it again with `--apply`.
4. Report the printed backup path and the result in a line or two. Also tell the user that the changes take effect from the next session.

Notes
- Never run `--apply` without the user's consent.
- If `python` is not available, run it with `py`.
- The preview can also list rules to remove from `permissions.allow`: the exact entries in `settings/base.json` `retiredAllow` (`Bash(git branch:*)` and `Bash(git remote:*)`), which an earlier setup added and no longer ships because they pre-approved destructive subcommands such as `git branch -D`. Nothing else in the allowlist is removed, but an identical rule the user added themselves is removed too. Each rule is removed only once: `--apply` records it in `managed/core/applied.json` (`retired`) and never removes it again, so a rule the user re-adds after applying stays on later runs. Point this out to the user before applying.
- If everything is already applied, the script prints a `[core:setup vX.Y.Z]` line saying everything is already applied (plus any notes) and exits. It is safe to run repeatedly.
- If `settings.json` is not valid JSON or has an unexpected shape, the script names the problem and exits without changing anything. If writing fails during `--apply`, it prints the backup path; fix the cause and run `--apply` again.
