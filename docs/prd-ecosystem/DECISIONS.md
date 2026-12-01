# PRD ecosystem: decisions (Phase 1)

Public record of the decisions behind the Phase 1 work on the hook layer (the opt-in `runguard` plugin), the layering
conventions and the handoff contract. Working documents stay in the local `.sdlc/` folder (D10); this file keeps the
settled decisions in neutral English.

- Baseline: act `dev` at `17d69fb` (2.1.0-dev.13). Spike runtime: Claude Code CLI 2.1.331.
- Related: [LAYERING.md](LAYERING.md) (call rules, parallelism, models, depth), [HANDOFF.md](HANDOFF.md) (handoff
  contract), [ROADMAP.md](ROADMAP.md) (phases and selection table), schemas in [schemas/](schemas/).
- Decider for every decision below is the user. Timing is the design approval gate of the sdlc pipeline; "before the
  Phase 1 design" means right after the analysis was approved and before the design was written.

## Decisions D1 to D10

| ID | decision | basis | options | recommendation | blocked until decided | decider and timing | depends on Q | outcome |
|---|---|---|---|---|---|---|---|---|
| D1 | identity of the 0dep layer | Workflow scripts have no file, shell or mid-run input and live only inside one run; hooks run across the whole session; Stop blocks stop after 8 in a row | (a) hooks are the single source of truth (b) the JS orchestrator is 0dep (c) hybrid: hooks observe, guard and break loops for the session, JS runs steps and inner loops | (c); moving the deliver verdict into hooks (P3) is excluded because a workflow script cannot read state files | 1c implementation | user, before the Phase 1 design | Q-02 | adopted (c) |
| D2 | one level of nesting vs PRD REQ-02/12 | Workflow nesting throws at runtime; subagent nesting is documented; the session layer has no limit | (a) subagent path (Agent tool plus the depth variable) (b) sequential orchestration in the session layer (c) nested workflows | (a)+(b); keep one workflow level and the check_refs ERROR; (c) is excluded because the runtime throws | adding Agent to agent tools, changing check_refs | user, before the Phase 1 design | Q-05 | adopted (a)+(b), see the redefinition below |
| D3 | where state lives | core has no dependencies while sdlc depends on dev-toolkit; hooks writing into `.sdlc/` would mix ownership of sdlc artifacts | (a) new `.act/` directory (b) extend `.sdlc/` | (a), with `run.sdlcSlug` pointing to `.sdlc/<slug>/`; append-only JSONL events plus a snapshot | 1a implementation | user, before the Phase 1 design | none | adopted (a) |
| D4 | how to bring in testland | Cross-marketplace dependencies have a precedent; widening the allowlist widens the trust boundary of a public repository; pinned-SHA text internalization also has a precedent | (a) marketplace dependency (b) vendoring at a pinned SHA (c) selective copy and adaptation (d) install guide only | (a) first, (b) if the Q-04 spike fails; with (a), decide the allowlist entry and the ref pinning together | allowlist and dependency changes | user, before the Phase 2 design | Q-04, Q-07 | open; decision conditions in [ROADMAP.md](ROADMAP.md) |
| D5 | visual regression baselines | Target screens must not enter the public repository; hosted services need keys, cost and approval | (a) hosted service (b) Playwright snapshots committed in the target repository (c) CI artifacts | (b) by default, (a) opt-in; act keeps the method only | committing baseline files | user, before the Phase 2 design | none | open; decision conditions in [ROADMAP.md](ROADMAP.md) |
| D6 | hook placement and default | Changing core affects every core and allinone user | (a) add to core, disabled by default (b) separate opt-in plugin | (b); with (a), no-op without state plus an off switch | registering hooks.json | user, before the Phase 1 design | none | adopted (b): plugin `runguard`, not in allinone dependencies, core hooks unchanged |
| D7 | Stop blocking default and limits | The runtime stops after 8 consecutive Stop blocks and resets on a tool call | (a) observe by default (b) block by default | (a); act limits (at most 5 consecutive blocks, maxRetries 3) stay under 8; do not raise the runtime block cap | 1c block mode | user, before the Phase 1 design | Q-01 | adopted (a): `RUNGUARD_BREAKER=block` turns blocking on |
| D8 | scope of fail-closed | Existing hooks fail open; a missing script does not block by itself; `onFailure:"block"` exists | (a) only the safety hook fails closed (b) every hook fails closed | (a): the gate uses `onFailure:"block"` and denies on an internal exception; the recorder and the breaker pass on failure | 1b implementation | user, before the Phase 1 design | Q-09 | adopted (a) |
| D9 | reading of PRD REQ-04 | Per-call model choice already exists | (a) static plus per-call choice is enough (b) automatic choice by difficulty is required | (a); add a policy table only | nothing | user, before the Phase 1 design | none | adopted (a): table in [LAYERING.md](LAYERING.md) |
| D10 | where follow-up documents live | `.sdlc/` is excluded locally; a public decision record has a precedent in `docs/ecc-internalization/` | (a) local `.sdlc/` only (b) also an English public copy in `docs/prd-ecosystem/` | (b): working documents in `.sdlc/`, settled decisions and schemas in neutral English here; commits only on the user's instruction | adding files under `docs/` | user, before the Phase 1 design | none | adopted (b) |

## Redefinition of PRD REQ-02 and REQ-12

- PRD REQ-02 = (1) workflow to workflow is **leaf only, one level** (the runtime throws; the `check_refs.py` ERROR for
  calling an orchestrator stays); (2) the subagent Agent path allows N levels with N at most
  `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` (runtime default 3, recommended 3); (3) the session layer orchestrates
  sequentially. Nested workflows are excluded because the runtime throws.
- PRD REQ-12 = depth is met by the two runtime limits (one workflow level, the subagent depth variable). Cycle
  detection (A to B to A) is Phase 2 (REQ-015).

## Architecture decision records

All records below have the status **adopted**.

### ADR-001 Plugin structure: three entry points, pure core, thin storage adapters

- Context: D6 (b) asks for a separate opt-in plugin and D8 for a fail-closed gate only. A gate that depends on storage
  code would block every shell command when that code breaks.
- Decision: entry points `record.py`, `gate.py`, `breaker.py`; pure modules `rg_shparse`, `rg_gate`, `rg_breaker`,
  `rg_signals`, `rg_mask`, `rg_runs`; storage `rg_store` (state and events) and `rg_log` (error log, write only);
  `rg_core` for switches, config, root detection, effective mode and templates (no writes); `rg_caps` for spike
  constants. The gate imports only `rg_core`, `rg_log`, `rg_shparse` and `rg_gate` (checked by AST).
- Alternatives rejected: an event-sourcing reducer with a migration registry (too much for the Phase 1 event set),
  base64 decode-and-reparse in the gate (larger attack surface; such input is sent to ask instead), extending core
  hooks.json (affects all core and allinone users), a jsonschema dependency (stdlib only), sqlite (file locking on
  Windows, readability).
- Consequences: 13 runtime Python files (3 entry points, 10 modules). Phase 2 and 3 add subcommands and matchers to the
  same entry points.

### ADR-002 Concurrent writes: OS byte lock, "replace state, then append event", per-process spill on failure

- Context: hooks run in parallel. On Windows `O_APPEND` is emulated and not atomic across processes. A lock file with
  stale-lock recovery has a race in which two processes both enter the critical section.
- Decision: an exclusive OS lock on byte 0 of `<act>/sessions/<sk>/.lock` (`msvcrt.locking` on Windows, `fcntl.flock`
  elsewhere), non-blocking with backoff up to `store.lockTimeoutMs`. Inside the lock: read state, assign
  `seq = lastSeq + 1`, atomically replace state, then append one event line. A failed replace writes the event to a
  spill file with `seq: null`; a failed append spills with the assigned seq. The global `<act>/.lock` is tried once,
  non-blocking, only for retention cleanup.
- `state.json` is the source of truth for decisions; events are the audit trail. Spill is not merged back.
- Alternatives rejected: dropping events, waiting forever (hook timeout), token-based stale recovery, rebuilding state
  from events.
- Consequences: no lost lines and no duplicate non-null seq under 10 processes x 100 writes in one session.

### ADR-003 Completion requires the required signals

- Context: "every signal that has a value passes" lets a single passing `check_skills` run complete a run.
- Decision: met = every signal in `breaker.requiredSignals` (default `["testsPass"]`) has a value and passes, and every
  other signal with a value passes.
- Alternatives rejected: all six signals required (sessions outside sdlc never finish), nothing required (false
  completion).
- Consequences: the required set is a config key.

### ADR-004 Fault injection replaces modules in a temporary copy

- Context: an environment switch inside the production gate could be misused to deny everything or to turn recording
  off.
- Decision: production hooks have no test branch. The test harness copies `plugins/runguard/hooks/` into a case
  directory, overwrites the chosen module with a stub, and runs the copy.
- Consequences: the hook sources contain no test switch string (static check).

### ADR-005 Gate decisions: deny for fatal paths, ask for the rest, tuning by config

- Context: denying every recursive delete outside the project root also blocks normal work such as a scratch folder in
  the temp directory.
- Decision: G1 and G2 deny only fatal paths; other paths outside the root ask (G1o, G2o). Temp directories in
  `gate.allowPaths` count as inside the root. Path class priority is fixed: fatal ancestor, allowPaths, inside root,
  system directory, outside. G0 to G3 cannot be weakened by config (only `RUNGUARD_GATE=off` turns the gate off); G1o,
  G2o and G4 to G8 take `deny`, `ask` or `off` through `gate.ruleActions`. False positives of the rules that cannot be
  weakened are handled by parser rules (heredoc bodies, comments, commit messages), not by config.
- Consequences: only G0 to G3 deny.

### ADR-006 Command name `/runguard:enable`

- Context: `init` collides with the built-in `/init`, and `check_skills.py` lists `init` as built in.
- Decision: the command file is `plugins/runguard/commands/enable.md`. No external reference list contains `enable`,
  `delegation-pilot` or `runguard`, so the reference checks do not change.

### ADR-007 Spike results live in one constants file and in per-function branches, reducing scope only

- Decision: `plugins/runguard/hooks/rg_caps.py` holds the observed values. Functions that branch on them take a `caps`
  dict argument, so tests run both values through real code paths. A value can only narrow behaviour (for example
  demote block to observe), never widen it.

### ADR-008 Cycle counters count within the current turn; the turn boundary comes from the spike

- Context: counters accumulated over the whole run gave false escalations after many turns. Resetting on every
  `UserPromptSubmit` is only safe if continuation turns inside a block chain do not fire that event.
- Decision: the boundary is `rg_caps.TURN_BOUNDARY`. With `"prompt"` (observed) a user prompt resets the turn
  (`retryCount`, `noProgressCount`, `consecutiveBlocks` to 0, `turnStartSeq` to the event seq, escalation cleared). A
  background task notification (prompt starting with `<task-notification>`) is not a boundary and is recorded as
  `action: "notify"`. The alternative `"chain"` boundary (a Stop with `stop_hook_active=false` starts a chain) is
  implemented for the case where the observation had been unfavourable. If both had been unfavourable, block mode would
  be demoted to observe.
- Consequences: observe mode has at most one Stop decision per turn, so false escalation cannot happen there. The
  runtime limit of 8 consecutive Stop blocks remains the last line of defence.
- Alternatives rejected: time-window reset, no reset, telling queued notifications apart by a field (none confirmed).

### ADR-009 Contract-first task boundaries

- Decision: module signatures, return values, exceptions and the config dict shape are fixed in the design before
  parallel tasks start; each owning task has a contract test case. The test harness is split into a core runner, text
  kinds and extension kinds.
- Consequences: no file is shared between parallel tasks.

### ADR-010 Only signals updated in the current turn count

- Context: a failing `testsPass` left over from an earlier turn made an unrelated turn without edits look unmet, and
  block mode would block it.
- Decision: the recorder stores the event seq with every signal update (`exitCriteriaSeq`, agent `signalsSeq`).
  `decide` uses only signals stamped after `turnStartSeq`. With no fresh signal and an old value present the action is
  `stale`; otherwise an incomplete verdict is `unknown`. Neither counts, blocks or escalates. Error signatures are
  stored as seq lists and counted from `turnStartSeq`.
- Trade-off: a turn that edits without re-running checks is not blocked by an old failure (only `stale` is recorded).
  The breaker stops runaway loops; it does not force checks.

### ADR-011 State is split per session

- Context: one `state.json` per repository let a second concurrent session close the first session's run and mix
  events.
- Decision: `sk = sha1(session_id)[:16]`; state, lock and run events live in `<act>/sessions/<sk>/`. Without a string
  `session_id` the recorder and the breaker write nothing and log one `NoSessionId` line. Other sessions' files are
  neither read nor written, except by retention cleanup. Marker, config and error log stay at the act root.
- Trade-off: a resume that receives a new session id starts a new run. The spike observed that resume keeps the id.

## Configuration keys

Priority: environment variable, then `<act>/config.json`, then `rg_core.DEFAULTS`. Missing, broken or out-of-range
config falls back to the default or the clamped value and logs one ConfigWarning line per key and config content.

| key | default | allowed (clamped) | reason | set in |
|---|---|---|---|---|
| `RUNGUARD` | on | on, off | kill switch for the whole plugin | env |
| `RUNGUARD_GATE` | on | on, off | bypass for the gate alone | env |
| `RUNGUARD_BREAKER` / `breaker.mode` | observe | off, observe, block | observe by default (D7) | env, then config |
| `RUNGUARD_DIR` | `.act` | a plain directory name | avoid clashes with an existing `.act/` | env |
| `breaker.maxRetries` | 3 | 1 to 7 | one more than the default deliver cycle count of 2; 7 stays under the runtime 8 | config |
| `breaker.sameErrorThreshold` | 3 | 2 to 7 | same as maxRetries so repeated errors are not caught later than exhausted retries | config |
| `breaker.noProgressCycles` | 2 | 1 to 5 | the baseline is the run start, so the second Stop without edits reaches it | config |
| `breaker.maxConsecutiveBlocks` | 5 | 1 to 7 | runtime Stop limit 8 minus 3 for other Stop hooks; above 7 is clamped | config |
| `breaker.requiredSignals` | `["testsPass"]` | a subset of the 6 signals, 1 to 6 items | ADR-003 | config |
| `breaker.maxAgents` | 50 | 1 to 200 | snapshot size limit; 2.5 times the concurrent subagent limit of 20 | config |
| `record.summaryMaxChars` | 200 | 40 to 200 | event schema `maxLength` 200 is the ceiling; only lowering is allowed | config |
| `record.summaryMode` | masked | masked, verb | option for unknown positional secrets | config |
| `record.eventsMaxBytes` | 5242880 | 1024 to 52428800 | rotation size; about 12,000 events at 0.4 KB per line | config |
| `record.keepRuns` | 20 | 1 to 200 | runs kept per session | config |
| `record.keepSessions` | 20 | 1 to 200 | only session folders idle for more than 24 hours and outside the newest N are removed | config |
| `record.maxUnits` | 200 | 10 to 500 | snapshot size limit (about 80 KB with 200 units, 200 fingerprints, 50 agents; load plus dump about 1 ms) | config |
| `store.lockTimeoutMs` | 3000 | 100 to 6000 | fits in the 10 s hook timeout; on timeout the event spills, nothing is lost | config |
| `signals.buildCommands` / `signals.lintCommands` | `[]` | up to 10 regex strings of up to 200 characters; invalid ones are ignored with a warning | wiring user build and lint commands | config |
| `gate.maxUnwrapDepth` | 2 | 1 to 3 | wrapper unwrapping depth; deeper input asks (G8) | config |
| `gate.allowPaths` | OS temp directories (`tempfile.gettempdir()`, `/tmp`, `/private/tmp`, `$TMPDIR`) | up to 20 absolute paths, added to the defaults; fatal or system directories are dropped with a warning | ADR-005 | config |
| `gate.ruleActions` | `{}` | keys G1o, G2o, G4 to G8; values deny, ask, off | ADR-005; G0 to G3 are not accepted | config |
| hook timeout | 10 s | - | same as core hooks | hooks.json |
| performance | per hook, (median - B) at most max(150 ms, 3 x (C - B)); (p95 - B) at most 400 ms as a warning | - | B = `python -c pass` start-up, C = start-up importing the allowed stdlib modules, both measured in the same run; 20 runs after 3 warm-up runs | test case file only |
| event line limit | 4096 bytes | fixed | one write | code constant |
| hook-errors.log limit | 1 MB | fixed | disk protection | code constant |

Performance criteria change only with the user's approval after a re-measurement on the failing machine; such a change
is recorded in this file as a design change.

### Project config trust boundary

`<act>/config.json` lives inside the project, so a cloned repository can ship one. Keys that can weaken the gate or
forge success signals are applied only when the user, outside the project, trusts that exact config content:
`gate.ruleActions`, `gate.allowPaths`, `signals.buildCommands` and `signals.lintCommands`. Other keys apply without trust.

- Trust sources: `RUNGUARD_TRUST_PROJECT_CONFIG=1` (any project config, this session), the config's sha256 in
  `RUNGUARD_TRUSTED_CONFIG`, or the sha256 on its own line in `~/.config/act/runguard-trusted.txt`.
- An untrusted config keeps its other keys; each dropped key is logged once as `untrusted.<key>` in `hook-errors.log`,
  and SessionStart shows one fixed line (`T_SESSION_UNTRUSTED`) with the count.
- Editing the config changes its sha256, so trust has to be given again.
- Reason: added during review (security lane) so that a repository cannot switch off gate rules or allow-list paths for
  whoever opens it. Implemented in `rg_core.config_trusted` and `rg_core.load_config`.

## Signal wiring

Signals are overwritten with the latest value inside a run; a new run starts with all six at null.

| signal | source | extraction rule | Phase 1 default |
|---|---|---|---|
| testsPass | `sdlc:test` return `passed`, `sdlc:review` return `testsPass`, `sdlc:deliver` return `test.passed` | from a structured Workflow response: phase test gives `bool(passed)`, phase review with `testsPass` false gives false, the deliver shape gives `test.passed` | wired in code; inactive while Workflow responses are not structured (see the spike results) |
| unresolvedHigh | `sdlc:review` return `unresolvedHigh`, `sdlc:deliver` return `review.unresolvedHigh` | integer values only | same as testsPass |
| buildOk | `sdlc:implement` return `buildOk`, `sdlc:deliver` return `implementation.buildOk`, or a shell command matching `signals.buildCommands` | Workflow: boolean values; shell: PostToolUse gives true, PostToolUseFailure gives false | shell wiring when configured |
| lintOk | a shell command matching `signals.lintCommands` | same shell rule as buildOk | only when configured |
| checkRefs | `check_refs.py` without `--self-test` | last `[refcheck] ERROR n` in stdout (or in the error text on failure): 0 gives true, otherwise false; no match on PostToolUse leaves it unchanged, on failure gives false | wired |
| checkSkills | `check_skills.py` | same rule with `[skillcheck] ERROR n` | wired |

## Spike results

Observed with a throw-away probe plugin outside the repository (CLI 2.1.331, Windows). Each constant lives in
`plugins/runguard/hooks/rg_caps.py`; values change shipped defaults and wording only, and tests pin caps explicitly.

| constant | value | question | observation | effect |
|---|---|---|---|---|
| `SUBAGENT_BLOCK_SUPPORTED` | `True` | Q-01 | a SubagentStop block reaches the subagent; the 8-in-a-row limit also applies to SubagentStop | breaker blocks on SubagentStop in block mode |
| `BLOCK_MODE_SHIPPABLE` | `True` | Q-01, Q-02, Q-15 | none of the demotion conditions held; the Stop chain stopped after 8 blocks | block mode is available behind `RUNGUARD_BREAKER=block` |
| `PARENT_ID_FIELD` | `None` | Q-12 | SubagentStart has no parent field; the caller `agent_id` appears on `PreToolUse:Agent` of a delegating subagent | parentId and depth are null in Phase 1 |
| `PLUGIN_ONFAILURE` | `True` | Q-09 | `claude plugin validate` accepts `onFailure:"block"` and a failing gate command blocks | the gate entry carries `"onFailure":"block"` |
| `WORKFLOW_AGENTS_FIRE_HOOKS` | `True` | Q-02 | `agent()` inside a workflow fires SubagentStart and Pre/PostToolUse | the gate also covers shell commands of workflow agents |
| `BASH_FAILURE_EVENT` | `"PostToolUseFailure"` | Q-13 | a non-zero shell exit arrives as PostToolUseFailure with `error` "Exit code N" | both events use the same extraction rule |
| `WORKFLOW_RESPONSE_STRUCTURED` | `False` | Q-14 | PostToolUse for Workflow carries only the launch receipt (`async_launched`, task and run ids); results come later in a notification turn | Workflow units are recorded as launched; sdlc workflow signals are not wired in Phase 1 |
| `TOOLS_OMITTED_INCLUDES_AGENT` | `True` | Q-05 | an agent without `tools` called the Agent tool | handling of the six agents in [LAYERING.md](LAYERING.md) |
| `STOP_HOOKS_COMBINE` | `"any_block_continues"` | Q-11 | with one blocking and one silent Stop hook the turn continues | see Block mode below |
| `TURN_BOUNDARY` | `"prompt"` | Q-15 | no UserPromptSubmit between chained Stops; notification turns do fire it | prompt boundary, notification prompts excluded |
| `RESUME_KEEPS_SESSION_ID` | `True` | Q-16 | resume gives SessionStart `source` resume with the same session id | resume continues the previous run |
| `WORKTREE_INHERITS_PROJECT_DIR` | `True` | Q-17 | a worktree subagent hook sees `CLAUDE_PROJECT_DIR` of the main repository | worktree subagents record into the main repository |

Corrections taken into the design after the spike (patch P1):

- A background task notification fires `UserPromptSubmit` with a prompt that starts with `<task-notification>`; it is
  recorded as `notify` and does not reset the turn. A `prompt_id`-based boundary is a Phase 2 review item.
- Workflow results do not arrive in PostToolUse. Reading the notification's output file to extract signals is Phase 2.
- `python <missing file>` exits with 2, which the hook protocol treats as a block. The fail-open commands (recorder and
  breaker) end with ` || true`; the gate does not, so a missing gate script still fails closed.
- Phase 2 parentId: pair the caller `agent_id` of a `PreToolUse:Agent` with the next SubagentStart.

## Block mode

Block mode ships as an opt-in (`RUNGUARD_BREAKER=block`); observe stays the default (D7). `BLOCK_MODE_SHIPPABLE` is
`True`, so block requests are not demoted. If a later spike sets it to `False`, every block request is recorded as
`demoted` and this section states that block shipping is postponed.

A block from any other Stop hook also counts toward the runtime limit of 8 consecutive Stop blocks.

act keeps its own limit at 5 consecutive blocks (`breaker.maxConsecutiveBlocks`) so that 3 remain for other Stop
hooks, and never reads or raises the runtime block cap.

## Redefined acceptance criteria

Acceptance criteria from the analysis that the design judges by a narrower or more precise rule.

| AC | problem | rule used |
|---|---|---|
| AC-025-3 | absolute timings depend on machine and Python version | relative to start-up B and import start-up C of the same run (see Configuration keys) |
| AC-008-6 | SubagentStop block might not reach the subagent | the decision rules apply as is; block output only when `SUBAGENT_BLOCK_SUPPORTED`, otherwise `demoted` |
| AC-010-1 | "deny outside the project root" blocks normal work | fatal paths deny (G1, G2), other outside paths ask (G1o, G2o); ADR-005 |
| AC-008-3 | counter scope was undefined | counters cover the current turn only; ADR-008 |
| AC-008-2 | an old failed signal blocked unrelated turns | block only on fresh unmet signals; ADR-010 |
| AC-014-2 | no task resolved Q-05 | the spike observed Q-05; [LAYERING.md](LAYERING.md) records the six agents |
| AC-029-2 | groups spread over several tasks | each task owns its group; the final task checks that all groups exist and pass |
| AC-031-2 | "this PC" is machine specific | the harness passes on the running OS and prints `os=` and `python=`; other OSes are Phase 2 |
| AC-020-2 | a private term list inside the repository could leak | the list lives outside the repository; the final check requires it |
| AC-026-1 | the gate is a safety feature | no-op without `.act/` applies to the recorder and the breaker; the gate works once installed |
| AC-026-2 | switch name undecided | `RUNGUARD=off` |
| AC-010-2 | `onFailure` support unconfirmed | follows `PLUGIN_ONFAILURE`; internal exceptions always deny |
| AC-014-1 | a manual session depends on model behaviour | a deterministic recorder case decides; the live observation is reported separately |
| AC-007-2 | state is per session | deterministic tests use the same session id; resume behaviour comes from Q-16 |
| AC-009-2 | "every signal with a value passes" is too lenient | required signals plus all other valued signals pass; ADR-003 |
| AC-027-1 | events may go to spill instead of being dropped | events plus spill lines total 1,000, all JSON, no duplicate non-null seq |

## Follow-ups (Phase 2)

- Cycle detection and parentId pairing (REQ-015).
- Signal extraction from workflow notification output files.
- `prompt_id`-based turn boundary review.
- Lowering the recommended subagent depth to 2 if the pilot shows a cost problem.
- Explicit `tools` for the six agents without a declaration if delegation is observed.
- Decisions D4 and D5 before the Phase 2 design.
