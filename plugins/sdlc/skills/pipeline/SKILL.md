---
name: pipeline
description: >-
  SDLC pipeline protocol that chains analysis → design → implementation → test → review → completion report as sdlc dynamic workflow units.
  Analysis and design repeat judge-panel scoring and revision until the user-chosen quality level (target score, per-criterion floor, must-have items) is reached, then get user approval.
  After the design is approved, Claude invokes implementation, test, review, and report on its own according to the gate rules, without asking.
  Use for "from analysis to report", "SDLC pipeline", "/sdlc:pipeline", or carrying feature development through to the end as step-by-step workflows.
argument-hint: "<what to build or change> [quality: standard|high|strict|number]"
---

# SDLC pipeline

Invoking this skill is itself the **opt-in to running dynamic workflows**. Call the `Workflow` tool with
`name: "sdlc:<step>"` in the order below. Artifacts accumulate in `.sdlc/<slug>/` of the target repository.

```
[user gates]                          [Claude auto-chaining]
 analyze ⟲ ─approve─▶ design ⟲ ─approve─▶ implement ─▶ test ⟲ ─▶ review ─┬─▶ report
   ▲ re-run on low quality or feedback      ▲                      ▲         │ if unresolved
   └── user decides                         └─ (back to the user only for design defects) └─ re-cycle test(verify)·review
```

| Step | Workflow | Invoked by | Artifacts |
|---|---|---|---|
| 1 Analysis | `sdlc:analyze` | **User gate** — quality loop + approval | `01-analysis.md` (+ per-round `01-analysis.rN.md`) |
| 2 Design | `sdlc:design` | **User gate** — quality loop + approval | `02-design.md`, `02-tasks.json` |
| 3 Implementation | `sdlc:implement` | Claude, automatic | Code changes, `03-implementation.md` |
| 4 Test | `sdlc:test` | Claude, automatic | Test files, `04-test.md` |
| 5 Review | `sdlc:review` | Claude, automatic | Fixes, `05-review.md` |
| 6 Completion | `sdlc:report` | Claude, automatic | `REPORT.md` |

`sdlc:deliver` is an orchestrator that bundles steps 3–6 into one workflow (see "Run in one go" below).

## 0. Preparation

1. **Request**: confirm from the arguments what to build or change. If missing, ask in one sentence.
2. **Quality level** (shared by analysis and design; may be set differently per step): if not in the arguments, ask once with `AskUserQuestion`.

   | Level | Target (weighted mean) | Per-criterion floor |
   |---|---|---|
   | `standard` | 75 | 60 |
   | `high` (default) | 85 | 70 |
   | `strict` | 92 | 80 |
   | Custom | `target` | `floor` |

   Also accepted: `mustHave` (list of items that must be present — passes only if a majority of judges rule each one met),
   `criteria` (replaces the default scoring criteria, `[{key, desc, weight}]`), `judges` (number of judges 1–5, default 3),
   `maxRounds` (default 5), `patience` (consecutive rounds allowed without score improvement, default 2).
   Pass the quality to the workflows as an object: `{ level: "standard" }`, or `{ target: 80, floor: 65, mustHave: [...] }` for a custom level.
   A bare string such as `"standard"` is read as `{ level: "standard" }`. An unknown level falls back to `high`; the workflow logs it
   and its result carries `notes: ["unknown quality level '<x>', using high"]` — tell the user.
3. **Working directory**: `slug` = a kebab-case summary of the request. `dir = .sdlc/<slug>`.
4. **Baseline**: if `git status --porcelain` is not empty, tell the user (it would mix into the review scope). Record `baseRef = git rev-parse HEAD`.
5. Write `.sdlc/<slug>/state.json`: `{ request, dir, baseRef, quality:{analysis, design}, stage:"analysis", history:[] }`.
   If it already exists, **continue**: resume from the step after `stage`.
6. **Router preflight** (only when the router is on — see "Is the router on?" below): run the core route skill's `route.py list` once,
   before the analysis step. The pipeline uses slots of every role plugin (research, arch, build, qa, review, docs). If any `role` line
   says `missing` or `partial`, show those lines with the install commands they print, add "a new session is needed after installing"
   (a plugin installed now is not loaded into this session), and ask the user with `AskUserQuestion` whether to continue. Continuing means
   the slots of those roles run degraded (a generic agent, listed in `degraded`). Never install anything yourself. When every role line
   says `installed`, say nothing and go on.

## 1. Analysis (user gate)

```
Workflow({ name: "sdlc:analyze", args: { request, dir, quality: { level: "high" } } })
```

`quality` is the analysis quality from step 0 in object form (`{ level }` or `{ target, floor, ... }`).

Inside the workflow, `write → judge-panel scoring → revise starting from the weakest criterion` repeats until
**score ≥ target + every criterion ≥ floor + must-have items met**. Stop conditions: `passed` (reached) · `stagnated` (no improvement for patience consecutive rounds) · `maxRounds` · `error`.

Show the result to the user: score/target, per-criterion scores, round history (`history`), remaining findings (summary of `gaps`), document path.
Then get a decision with `AskUserQuestion`.
Gate questions follow `hitl-gate.md` in this skill folder.

- **Passed (`passed`)**: approve / rewrite incorporating feedback / raise the bar and re-run
- **Below target (`stagnated`·`maxRounds`)**: run more rounds / answer the open questions and re-run with them as feedback / adjust the criteria / approve at the current level
- **Error (`error`)**: this is not a quality shortfall. Show the result's `error` (cause of the write failure, missing evaluation target file, etc.) as-is, and re-run only after the cause is resolved (do not retry under the same conditions). Do not offer an approve option.

When re-running, pass `args.previous = "<dir>/01-analysis.md"` and the user's answers and instructions as `args.feedback`
(with feedback, it starts from that document and writes the revised version first; without it, it scores the existing document first). **Repeat until the user approves.**
Once approved, record the score and rounds in `state.json` as `history` and set `stage:"design"`.

## 2. Design (user gate)

```
Workflow({ name: "sdlc:design", args: { dir, quality: { level: "high" } } })
```

Runs the same quality loop as analysis (criteria: traceability, structural soundness, implementability, testability, risk), and on finalization
extracts `02-tasks.json` (task ID, target files, prerequisite tasks, covered AC, build/test commands). Presenting results, deciding, and re-running work as in step 1.
If `taskCount` is 0, tell the user before approval. Once approved, set `stage:"implement"`.

## 3–6. Automatic segment (do not ask the user)

After the design is approved, **do not ask for confirmation between steps**; call the next workflow right away. Read each result and decide
the next call with the gate rules below. At each step update `stage`·`history` in `state.json`, and report progress in one line only.

Start with implementation:

```
Workflow({ name: "sdlc:implement", args: { dir, checkpointCmd: <testCmd from 02-tasks.json> } })
```

`checkpointCmd` is the full regression command the workflow runs once at each wave boundary (a failed checkpoint stops the later waves).
By default pass the design's `testCmd` from `02-tasks.json`; leave it out only when the suite is very slow. Without it the workflow returns
`checkpoints[]` with `ran: false`: run their `command` once yourself right after implement returns and report the result in the progress line.

| Previous result | Next call |
|---|---|
| implement: `failed` empty and `buildOk` | test `{ dir, mode:"full", testCmd }` |
| implement: `failed` present (first time) | implement `{ dir, only: failed }` retry |
| implement: still `!buildOk` after the retry | end with report `{ outcome:{status:"blocked", blocker} }` |
| test: failed, `stopReason:"env"` | report (blocked) — state the environment problem in the report (and the writer errors if `writeFailed`) |
| test: `planFailed` or `writeFailed` (no new tests written), even when `passed` | run review, then re-cycle with test `{ mode:"full" }` (never `verify`) until a full run writes tests; after 2 cycles, report `partial` and name the cause (the writer errors from `writeErrors` for `writeFailed`, "test planning failed" for `planFailed`) |
| test: `passed` (and `planFailed`, `writeFailed` both false) | review `{ dir, baseRef, testCmd }` |
| test: failed (cycle < 2) | run review first, then re-cycle with test `{ mode:"verify" }` |
| review: `unresolvedHigh == 0` and tests pass | report |
| review: `unresolvedHigh > 0` or `testsPass == false` (cycle < 2) | test `{ mode:"verify" }` → review re-cycle |
| still unresolved after 2 cycles | report `{ outcome:{status:"partial", blocker} }` |

A cycle counts as clean only after a `full` test run has actually written new tests (`planFailed` and `writeFailed` both false): until then
every re-cycle uses `{ mode:"full" }`, never `verify`, so a verify-only run of the old suite cannot end the pipeline as completed.
If that full run returned `partialWrite:true` (some planned units were not written), do not re-cycle for it, but end with
report `{ outcome:{status:"partial", blocker} }` even when the cycle is otherwise clean, and name the units from `writeErrors` in the blocker.

**The only exception that returns to the user**: when the cause of a failure is judged to be not the implementation but a **defect in the design itself**
(conflicting requirements, an impossible interface, etc.). Then stop and ask, with evidence, "whether to go back to the design step" (design is a user gate). Handle every other error or failure by the rules above.

When calling report, pass `args = { dir, baseRef, outcome, history: state.history }`. When it finishes, briefly convey the result summary from `REPORT.md`,
the unmet items in the requirement traceability matrix, and the remaining risks, and give the path. Set `stage:"done"`.

Optional: run the retrospective skill (`/sdlc:retro`) after the report; it never runs by itself.

**When the report file was not written**: depending on the environment, agents inside a workflow are denied writing the report file ("Subagents should
return findings as text…" etc.). In that case report returns `path: null`·`error`·`report` (the body), and deliver returns `reportPath: null`·
`reportError`·`report`. Claude then saves the `report` body to `<dir>/REPORT.md` itself and says so.
`recordError` from `implement`·`test`·`review` means the same thing (record file 03·04·05 not written) — it does not affect the gate decisions.

### Run in one go

Right after design approval you may run 3–6 as one (the gate rules above are implemented in the script):

```
Workflow({ name: "sdlc:deliver", args: { dir, baseRef, maxCycles: 2, history, checkpointCmd: <testCmd from 02-tasks.json> } })
```

`checkpointCmd` defaults to the plan's `testCmd` even when left out (deliver asks implement to use the `testCmd` of `02-tasks.json`), so
implement runs a regression checkpoint at every wave boundary. Pass `checkpointCmd: false` to turn the checkpoints off for a very slow suite;
then implement's `checkpoints[]` come back with `ran: false` and are not run inside deliver — run their `command` once yourself after deliver returns.

Step-by-step calls are recommended by default because Claude can read the results and judge whether there is a design defect; `deliver` is for unattended runs.

### dev-toolkit augmentation chaining (optional)

The sdlc leaves already use specialist **agents** from the role plugins (reviewers, architect, test-automator, etc.). You can go further and chain complete **workflows**, but the **one-level nesting limit** (if a child workflow launched by another workflow calls workflow() again, the runtime throws — nesting goes one level deep) decides which layer they go in.

Specialists are named here only by **slot id** (`<stage>.<name>/<kind>`, kind `agent`, `workflow` or `skill`). Which element fills a slot is decided at run time: the core route skill resolves each slot against the installed plugins, and the slot's default binding lives in `plugins/core/data/roster.json`. Do not write a fixed plugin-prefixed name in its place.

| Stage | Slots | Gate impact | Where it runs |
|---|---|---|---|
| analyze | `analyze.impact/workflow`, `analyze.codemap/workflow`, `analyze.explore/agent` | advisory | Session layer, before or after the analyze step. `analyze.impact/workflow` also runs in the deliver augment phase. |
| design | `design.approaches/agent`, `design.compare/workflow`, `design.writer/agent` | advisory | `design.approaches/agent` and `design.writer/agent` inside the design workflow; `design.compare/workflow` from the session layer. |
| implement | `implement.build-fix/agent` (stack children `implement.build-fix.<stack>/agent`), `implement.writer/agent` | blocks | Inside the implement workflow. |
| test | `test.writer/agent`, `test.coverage/workflow` | blocks | `test.writer/agent` inside the test workflow; `test.coverage/workflow` only in the deliver augment phase with `coverage: true`. |
| review | `review.generic/agent`, `review.lang/agent` (stack lanes `review.lang.<stack>/agent`), `review.security/agent`, `review.db/workflow`, `review.migration/workflow`, `review.changes/workflow`, `review.premerge/workflow` | blocks | Agent slots inside the review workflow. `review.db/workflow` and `review.migration/workflow` in the deliver augment phase or the session layer; `review.changes/workflow` and `review.premerge/workflow` (orchestrators) from the session layer only. |
| report | `report.writer/agent`, `report.docs/agent`, `report.retro/skill` | none | `report.writer/agent` inside the report workflow; `report.docs/agent` on request; `report.retro/skill` is only suggested to the user, never run by itself. |

"Gate impact" is the strongest value among the stage's slots:

- `blocks`: the slot's result feeds the stage's structured return and so the gate rules above. A slot with no installed candidate runs as a generic agent and is listed in `degraded`; a blocking security slot with no candidate carries `coverageGap: true` and its gate must never be reported as passed.
- `advisory`: the result is shown to the user or added to the report's "Augmented analysis" section. It never changes a cycle decision.
- `none`: no effect on any gate.

**Is the router on?** Run the core route skill's `route.py enabled` (it prints `on` or `off`; `ACT_ROUTE=on|off` in the environment wins, otherwise `defaultEnabled` in `roster.json`, which ships as `false`).

- `off`: call every step workflow **without** `args.roster`. The workflows use their built-in defaults and report `rosterSource: "builtin"`. This is the same behavior as before slots existed.
- `on`: follow the core route skill **once per request**, not once per step. Build the registry (once per session), then run `route.py plan --text "<request>" --to report` with the stacks of the change: the entry stage is the classified one and `--to report` plans every stage from there through report, so one `roster` covers all the steps. On exit code 3 (`needsSessionClassification`), decide the entry stage with the size reasoning of the orch-pipeline skill and call `plan` again with `--stage <stage> --classified-by session --to report`. Keep that plan for the whole request and pass only its `roster` object as `args.roster` to the step workflows that consume it (the results then report `rosterSource: "args"`), plus the plan's `untrusted` list as `args.untrusted` when the plan has one. Do not pass the registry or the whole plan. If `route.py` ends with any other non-zero code, or the plan has no valid `roster`, continue without `args.roster`.
- Steps that consume `args.roster`: design, implement, test, review, report and deliver (deliver hands it down to every step it calls). The analyze step ignores `args.roster`: the analyze-stage slots (`analyze.codemap/workflow`, `analyze.impact/workflow`) are advisory and are called by the session when needed (see "Layers" below), with the workflow bound in the plan's `roster`.
- In both cases, tell the user in one line which slots came back in a result's `degraded` list, and name any `coverageGap` slot.

**Layers.**

- **Session/skill layer (here)** — no nesting limit. If needed, call the workflow bound to a slot directly with `Workflow` before or after each step and read the result (Markdown) to relay it to the user or pass it as context to the next step. The bound workflow is `roster[<slot id>]` of the route plan when the router is on, otherwise the slot's default in `roster.json`. **Orchestrators can be called too**:
  - Before analysis (large modules, onboarding): `analyze.codemap/workflow` with `args: { target: <path> }` → structure map as reference for the analysis document.
  - Change impact before design: `analyze.impact/workflow` → affected callers, data and contracts.
  - Comparing design options: `design.compare/workflow` → scored approaches as input to the design step.
  - Migration work: `review.migration/workflow` → verification of the migration.
  - Overall verdict before merge: `review.premerge/workflow` → GO/NO-GO. (It is an orchestrator, so it cannot be called inside `deliver` — only from the session layer.)
- **deliver layer (augment phase)** — with `augment: true` in the `deliver` args, after test↔review converges it calls the **leaf workflows bound to** `analyze.impact/workflow`, `review.db/workflow` (if the change touches SQL/mappers) and `review.migration/workflow` (for migrations) once as one-level siblings and includes them as the **report's "Augmented analysis" section**. With `coverage: true`, also `test.coverage/workflow` (test generation). **Not reflected in the gate** — autonomous cycle decisions use only the structured returns of the sdlc leaves (preserves determinism). Use the "Run in one go" call above with `augment: true` added to its args, plus `roster` when the router is on.
- Augmentation is expensive, so it is **off by default (opt-in)**. Keep its scope narrow.

**Saving a step's artifact from the session.** Every step workflow returns a wf-result.v1 object with `report`, `written`, `path` and `reason`. When `written` is `false` (the workflow's own write was refused), save the result object to a file in the scratchpad and run this skill folder's `save_artifact.py`:

```
python "<this skill's base directory>/save_artifact.py" --dir <dir> --stage <stage> --result <result file> [--name REPORT.md]
```

It writes the body to `<dir>/<name>` and appends `{stage, savedBy: "session", reason}` to `state.json` `history`, with `reason` kept verbatim. When the workflow already wrote the file it only records `savedBy: "workflow"`. Exit code 1 means there was no body to save: say so and keep the result's `reason`. Tell the user that the session saved the file.

## Rules

- No step does **git commit or push**. Commits and PRs only when the user asks after the report.
- Do not pass analysis or design documents to the next step without user approval. Conversely, do not ask for approval in the steps after implementation.
- Do not invent scores or pass/fail results that are not in the workflow results. Report failures and shortfalls as they are.
- Workflow size: a leaf step is a few to a few dozen agents; `deliver` adds them up. Dynamic workflow size in `/config` is only a recommendation for when Claude writes new workflows, not a cap, so it does not change the run size of the saved `sdlc:*` workflows. The `Large workflow` warning appears above the default 25 agents (or the agent count the user picked) or an estimated 1.5M tokens, and does not block the run.
