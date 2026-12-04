---
description: Show how to discard a subagent's worktree (reads the recorded rollback plan; runs nothing)
argument-hint: "[path to state.json] [unit id]"
allowed-tools: Read
---
Show the rollback plan runguard recorded for subagents that ran in a git worktree. Rolling back means discarding that worktree; the main checkout is never touched. This command only reads and explains: use only the Read tool, never run a command, never edit or delete a file. The user runs the commands themselves if they decide to.

The arguments are whatever the user typed after the command name.

1. **Find the state file.** The project root is the current working directory. The act directory is `.act` under the root, unless the user has told you that `RUNGUARD_DIR` names another relative directory. Session state lives in `<act>/sessions/<key>/state.json`, where `<key>` is the first 16 hex characters of the SHA-1 of the session id. If the arguments name a `state.json` path, read that file. Otherwise ask the user for the path of the session's `state.json` (it is the session directory whose `state.json` was changed last), and stop until they give it.
2. **Read it.** Read the state file. If it is missing or is not valid JSON, tell the user and stop.
3. **Pick the units.** Take the entries of `units` that have a `workspace` object with `"kind": "worktree"`. If the arguments name a unit id, keep only the unit whose `unitId` is that id. If none are left, tell the user that no worktree run was recorded (subagents that did not run in a worktree have nothing to discard) and stop.
4. **Check each record.** For each unit, `workspace.rel` must match the regular expression `^\.claude/worktrees/[A-Za-z0-9._-]{1,64}$` and must not end in `.` or `..` alone. `workspace.plan` must be empty or hold exactly two argument lists: `git -C <path> status --porcelain` and `git worktree remove <path>`, both with the same `<path>` ending in that `rel`. If a record fails any check, or a list holds any other option, show it as "not usable" and give no commands for it.
5. **Show the plan.** For each usable unit, show the unit id, the agent id, `rel`, and the two commands from `plan`, each on its own line in a code block, quoting the path. Say that the first command lists the changes that would be lost and the second removes the worktree. `git worktree remove` refuses a worktree with uncommitted or untracked changes: in that case the user should look at the status output and keep or commit what they need first. Do not suggest forcing the removal, resetting, or cleaning. An empty `plan` means runguard could not build a safe command; say so and show only `rel`.
6. **Report.** Tell the user in one or two lines, in the user's language, how many worktree runs were found and that nothing has been run.
