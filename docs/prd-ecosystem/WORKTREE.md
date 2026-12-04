# Worktree option for the implement workflow (design note)

This note describes how a future `worktree` option of the sdlc `implement` workflow
(`plugins/sdlc/workflows/implement.js`) would behave. It is a design note only: Phase 2 does not change
`implement.js` (its diff against the Phase 2 start commit stays empty), does not register a `WorktreeCreate` hook, and
does not add the option. What runguard does for subagents that already run in a worktree (relative paths resolved
against the hook `cwd`, protected paths, the worktree record and the rollback plan) is described in the runguard
README and in [DECISIONS.md](DECISIONS.md); this note covers only the workflow side.

Today every task agent of a wave edits the same checkout. Tasks in one wave are chosen so that their target files do
not overlap, and the orchestrator (the main session) runs the build and the checkpoints between waves.

## Option contract

- Name and default: `args.worktree`, boolean, default `false`. With `false` (or the key absent) the workflow behaves
  exactly as today; nothing in this note applies.
- With `true`, each task agent of a wave runs in its own git worktree under `<root>/.claude/worktrees/<name>`, one
  worktree per task, created from the commit the wave starts from. `<name>` matches `[A-Za-z0-9._-]{1,64}` and is
  derived from the task id.
- The option is passed to the runtime only if the runtime offers a per-agent worktree setting for `agent()` calls.
  Whether it does is the open question of spike S2-11 (last section). Until that spike reports, the assumption is
  "no option": the workflow does not create worktrees itself with shell commands, because a workflow script has no
  file system or shell access of its own.
- The task prompt, the result schema (`status`, `changedFiles`, `notes`, `deviations`) and the wave order do not
  change. `changedFiles` stays relative to the worktree root, which is the same relative path as in the main
  checkout.
- The runguard gate already treats a hook `cwd` inside `.claude/worktrees/<name>` as the base for relative paths, so
  deleting inside the own worktree is allowed and deleting the container, another worktree or the root is not. The
  option relies on that and adds no gate rule.

## Merge responsibility

- The orchestrator merges, never a task agent. Task agents are told not to commit (unchanged rule), so a worktree
  holds uncommitted changes when the agent returns.
- After a wave, the orchestrator brings each `done` task's changes into the main checkout in task id order, then runs
  the build step once for the wave. Because tasks in a wave have disjoint target files, a clean wave merges without
  conflicts; a conflict therefore means a task edited outside its targets, and the orchestrator stops and reports it
  instead of resolving it automatically.
- runguard does not merge, commit or remove anything. Its part is limited to recording which worktree an agent ran
  in and showing the rollback plan as text.
- A merged worktree is removed by the orchestrator after the merge, with the same non-forced commands the rollback
  plan lists. A worktree with changes that were not merged is kept.

## Failure handling

- Failure propagation stays as in the current workflow (see "Fault isolation" in [LAYERING.md](LAYERING.md)): a task
  whose `dependsOn` prerequisite failed is not started, an agent that returns nothing is `failed`, and other tasks in
  the same wave continue.
- A `failed` or `partial` task's worktree is not merged and not removed. It stays for inspection; its path is in the
  runguard record of that agent.
- Rollback of a task means discarding its worktree, nothing more. `/runguard:rollback` shows the stored plan: first
  `git -C <path> status --porcelain` to look at what would be lost, then `git worktree remove <path>`. The plan never
  contains `--force`, `reset --hard` or `clean -f`, and a path outside `.claude/worktrees/` one level down yields an
  empty plan. A person runs the commands; the command itself only reads.
- If worktree creation fails for a task, the task is reported `failed` with the reason in `notes`, and the wave goes
  on like any other task failure. The workflow does not fall back to editing the main checkout for that task.

## Automatic rollback (definition)

Automatic rollback means discarding an isolated worktree through a plan that a person runs. "Automatic" covers only
the plan: runguard writes it when the agent's worktree is recorded and `/runguard:rollback` shows it. Nothing runs
the plan by itself, no hook or workflow removes a worktree, and no command resets or cleans the main checkout. Phase 3
keeps this definition without code changes: `implement.js`, the worktree record and `hooks.json` stay as they are,
and the roadmap row for worktree rollback stays partial until spikes S2-01 and S2-11 report.

## Spike S2-11

| item | value |
|---|---|
| question | does the Workflow runtime accept a per-agent worktree setting in `agent()` calls |
| status | `deferred-conservative` |
| assumption while deferred | "no option": `args.worktree` is not implemented and `implement.js` is not changed |
| related spike | S2-01 (`WorktreeCreate`/`WorktreeRemove` hook contract), also deferred; runguard registers no `WorktreeCreate` hook |
| what a run would check | one `agent()` call with the setting: the agent's hook `cwd` is under `.claude/worktrees/`, `CLAUDE_PROJECT_DIR` is the main checkout, and the worktree is left in place after the call |
| decision rule | if the setting exists and the three checks hold, the option above can be implemented in a later phase as a separate change with its own tests; otherwise this note stays a note |
