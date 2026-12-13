# runguard changelog

Per-version notes for the runguard plugin. The repository-wide release notes stay in the root `CHANGELOG.md`, one
section per marketplace version; this file keeps the runguard entries from 0.6.0 on. Design records are in
`docs/prd-ecosystem/DECISIONS.md`.

## 0.6.2

- Behaviour change (launcher): `hooks.json` runs every hook through `hooks/run-py.sh`, which takes the first of
  `python3`, `python`, `py -3` found on PATH and starts it at once (no `--version` probe per call). On Windows a
  candidate under a WindowsApps folder (the Microsoft Store alias) is passed over, and is used only when nothing else
  is found and its `--version` succeeds once. With no interpreter the gate blocks with `G0` (unless `RUNGUARD=off` or
  `RUNGUARD_GATE=off`) and the other hooks end quietly. The gate runs with `--fail-closed`: the launcher waits for the
  interpreter and checks its exit code; 0 and 2 pass through, any other code (a `python3` shim on PATH that does not
  run, `py -3` with no runtime, a crash) means the gate did not run, so the hook ends with exit 2 and the `G0` reason
  (ADR-047).
- Behaviour change (gate work bound): within one gate call the verdict of a nested text (substitution, `sh -c`,
  `parallel :::`, `xargs`, `find -exec` bodies) is remembered for the text, shell and depth it was judged with, so
  the same text is judged once however often it is repeated or copied, and no budget or cap makes a verdict weaker
  than judging the command in full. The nesting depth limits (`maxUnwrapDepth`, the runner budget) keep their earlier
  meaning (running out is `G8`). Only a pathological command whose distinct work stays past a limit sized for
  commands of several MB after this sharing fails closed with `G0` deny; ordinary commands never reach it (ADR-047).
- Behaviour change (gate): more spellings of the same rule are judged by that rule: `rm` and git long-option
  abbreviations, pathspec equivalents, registry key deletion, `robocopy /MIR`·`/PURGE`, disk and ACL takeover
  cmdlets, `git -c alias.*`, `xargs`·`find -exec`·`parallel` targets, and the wrappers `su -c`, `pkexec`, `builtin`,
  `watch`, `parallel :::` and Git Bash `cmd //c`. While freeze is active cmd `del`·`erase`·`rd` and link creation
  (`ln -s`, `mklink`, `New-Item -ItemType SymbolicLink|Junction|HardLink`, the link target too) are `G9s`.
- Behaviour change (store): the claims lock waits `store.lockTimeoutMs` like the session lock; the `.gitignore` hint
  and the hook error count are shown once per act directory; `delegation-pilot` may only delegate to `Explore`.
- `meta.writer` is now `runguard 0.6.2`.

## 0.6.1

- Docs only: README wording and licence-notice section; `meta.writer` is now `runguard 0.6.1`. No behaviour
  change.

## 0.6.0 (Phase 3)

- Behaviour change (StopFailure): a new `StopFailure` hook entry runs `record.py stopfail`. When a turn ends with an
  API error it writes one `StopFailure` event (summary `stopfail <error>`) and counts the error code in
  `stopFailure.counts` of the session state. Only the code, a counter and the character lengths of `error_details` and
  `last_assistant_message` are kept; their text is never stored. The hook does not retry, switch models or block the
  stop. `RUNGUARD_STOPFAIL=off` turns it off. Spike S3-01 was favorable on CLI 2.1.331; R19 was tolerant on 2.1.322
  and 2.1.331. See `docs/prd-ecosystem/FALLBACK.md`.
- Behaviour change (registry): at session start (`startup` only, act marker present) an opt-in
  `<act>/registry.json` is compared with the enabled plugins. Up to five lines report `missing`, `version` and, with
  `exhaustive: true`, `extra` plugins; nothing is written to disk. Only `plugin` entries are compared (ADR-033).
  `RUNGUARD_REGISTRY=off` or deleting the file turns it off.
- Behaviour change (freeze strict): new config key `freeze.strict` (default `false`). While freeze is active it turns
  the shell write ask (`G9s`) and the protected path ask (`G1p`) into deny; the exact unfreeze command
  `rm <act>/freeze.json` stays an ask. An untrusted config may only set `true`. Automatic non-interactive detection
  was not added (S3-02 deferred-conservative).
- Behaviour change (8.3 short names): a Windows path component in 8.3 short form (`CLAUDE~1`) is treated as an
  unknown target and asked: recursive deletes as `G1p`, shell writes under freeze as `G9s`, edits under freeze as
  `G9`. The gate does not resolve short names.
- Behaviour change (node backstop): `fs.rm`, `fs.promises.rm` and destructured `rm` from `fs` in inline node
  programs are recursive delete candidates.
- Behaviour change (masking): `curl -b` / `--cookie` values and quoted cookie values with spaces are masked.
- Behaviour change (config): `gate.escalateAskModes` values and chain ids must match in full; a value with a trailing
  newline is rejected with a warning. The untrusted-config session line now reads
  `{n} gate/signals/freeze/claims settings ignored`.
- Contracts: ADR-032 (event consumers must ignore unknown `event` and `action` values), ADR-033 (registry entry
  contract, `registry.v1.schema.json`), ADR-034 (HITL gate template and existing gates). `event.v2.schema.json` gains
  the `StopFailure` event value; `rg_events.VERSION` stays 2. `state.schema.json` declares `stopFailure`,
  `chain.agents[].caller` and the 0-or-2 item `workspace.plan`; state `schemaVersion` stays 2.
- Documents: README sections for the registry, strict mode and leaving strict mode, 8.3 limits and the minimum
  checked CLI; `docs/prd-ecosystem/FALLBACK.md` and `WORKTREE.md`; Phase 3 spike verdicts in `DECISIONS.md`.
- Version: runguard 0.5.0 → 0.6.0. `RUNGUARD=off` still turns every runguard hook off.
