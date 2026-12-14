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
| D4 | how to bring in testland | Cross-marketplace dependencies have a precedent; widening the allowlist widens the trust boundary of a public repository; pinned-SHA text copies also have a precedent | (a) marketplace dependency (b) vendoring at a pinned SHA (c) selective copy and adaptation (d) install guide only | (a) first, (b) if the Q-04 spike fails; with (a), decide the allowlist entry and the ref pinning together | allowlist and dependency changes | user, before the Phase 2 design | Q-04, Q-07 | decided: (d) install guide; deferred: (a) after S2-05 + user approval |
| D5 | visual regression baselines | Target screens must not enter the public repository; hosted services need keys, cost and approval | (a) hosted service (b) Playwright snapshots committed in the target repository (c) CI artifacts | (b) by default, (a) opt-in; act keeps the method only | committing baseline files | user, before the Phase 2 design | none | decided: (b) target-repo snapshots by default; (c) CI artifacts when available; (a) hosted only with user approval; act holds no image baselines |
| D6 | hook placement and default | Changing core affects every core and allinone user | (a) add to core, disabled by default (b) separate opt-in plugin | (b); with (a), no-op without state plus an off switch | registering hooks.json | user, before the Phase 1 design | none | adopted (b): plugin `runguard`, not in allinone dependencies, core hooks unchanged |
| D7 | Stop blocking default and limits | The runtime stops after 8 consecutive Stop blocks and resets on a tool call | (a) observe by default (b) block by default | (a); act limits (at most 5 consecutive blocks, maxRetries 3) stay under 8; do not raise the runtime block cap | 1c block mode | user, before the Phase 1 design | Q-01 | adopted (a): `RUNGUARD_BREAKER=block` turns blocking on |
| D8 | scope of fail-closed | Existing hooks fail open; a missing script does not block by itself; `onFailure:"block"` exists | (a) only the safety hook fails closed (b) every hook fails closed | (a): the gate uses `onFailure:"block"` and denies on an internal exception; the recorder and the breaker pass on failure | 1b implementation | user, before the Phase 1 design | Q-09 | adopted (a) |
| D9 | reading of PRD REQ-04 | Per-call model choice already exists | (a) static plus per-call choice is enough (b) automatic choice by difficulty is required | (a); add a policy table only | nothing | user, before the Phase 1 design | none | adopted (a): table in [LAYERING.md](LAYERING.md) |
| D10 | where follow-up documents live | `.sdlc/` is excluded locally; a public decision record has a precedent in `docs/skill-intake/` | (a) local `.sdlc/` only (b) also an English public copy in `docs/prd-ecosystem/` | (b): working documents in `.sdlc/`, settled decisions and schemas in neutral English here; commits only on the user's instruction | adding files under `docs/` | user, before the Phase 1 design | none | adopted (b) |

## Redefinition of PRD REQ-02 and REQ-12

- PRD REQ-02 = (1) workflow to workflow is leaf only, one level (the runtime throws; the `check_refs.py` ERROR for
  calling an orchestrator stays); (2) the subagent Agent path allows N levels with N at most
  `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` (runtime default 3, recommended 3); (3) the session layer orchestrates
  sequentially. Nested workflows are excluded because the runtime throws.
- PRD REQ-12 = depth is met by the two runtime limits (one workflow level, the subagent depth variable). Cycle
  detection (A to B to A) is Phase 2 (REQ-015).

## Architecture decision records

ADR-001 to ADR-011 (Phase 1) have the status adopted. ADR-012 to ADR-015 (Phase 2a, runguard 0.2.0) and ADR-016
to ADR-022 (Phase 2b, runguard 0.3.0) give their status on a `Status:` line.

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
  G2o and G4 to G7 take `deny`, `ask` or `off` through `gate.ruleActions`, and since runguard 0.2.0 G8 takes `deny` or
  `ask` only (ADR-014). False positives of the rules that cannot be weakened are handled by parser rules (heredoc
  bodies, comments, commit messages), not by config.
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

### ADR-012 Gate threat model

- Status: accepted (runguard 0.2.0).
- Context: seven security reviews kept finding parser bypasses of the same class (program source and option parsing of
  piped interpreters). Without a stated goal every bypass looked like a release blocker, and the README promised
  nothing beyond "defence in depth, not a sandbox".
- Decision: the gate is judged against four threat classes.

  | Class | Threat | Goal | Gate response |
  |---|---|---|---|
  | T1 | a well-meaning agent runs a destructive command by mistake | primary goal | G1 to G7 deny and ask |
  | T2 | an agent following untrusted input runs a simple indirect command | best effort | G8 (deny or ask, ADR-014), inline program backstop, interpreter option parsing |
  | T3 | an adversary deliberately searching for parser gaps | out of scope | known limits pinned as xfail cases; sandbox and permission settings recommended |
  | T4 | errors or resource exhaustion in the gate itself | in scope | G0 deny for unparsable input and internal errors, linear time in the input length (ADR-013) |

- T3 is out of scope: a static shell analyser cannot decide names assembled at run time (variables, string
  concatenation, encoding, script files). Such bypasses are recorded as xfail cases and documented in the README, not
  treated as release blockers.
- Every regression case in `gate.jsonl` (`gate.regress.`, `gate.bypass.`, `gate.sec*`) carries a `class` tag (one of
  nine bypass techniques), so the coverage per technique is visible.
- Consequences: the README carries the same T1 to T4 table and keeps the "not a sandbox" sentence. A new bypass in T1,
  T2 or T4 is a defect; a new bypass in T3 becomes an xfail case.

### ADR-013 Undecidable commands

- Status: accepted (runguard 0.2.0).
- Context: some commands cannot be judged statically. The gate already reacted to them, but the rule was spread over
  several branches of `rg_gate` and was not written down.
- Decision: three outcomes, fixed by cases.
  - Fully parsed: the rule result (G1 to G8, or no rule).
  - Parsed, but a part cannot be decided: nesting budget exhausted (`gate.maxUnwrapDepth`), an interpreter whose
    option parsing is ambiguous and whose program source is unknown (then every argument is checked as a program
    candidate), an inline program whose string literal does not close: G8 ask (adjustable to deny, never off).
  - Top-level input the parser rejects (`unparsable`) or an internal exception: G0 deny.
- Undecidable input moves the decision towards G8 or G0, never towards allow.
- Alternatives rejected: allow undecidable input (bypass by malformed input), deny every undecidable part (blocks
  normal nested commands that only exceed the budget).
- Consequences: cases `p2.gate.backstop.undecidable.{unparsable,budget,openliteral}` pin the three outcomes.
- Parser changes of Phase 2a recorded here (local decision D-26, made outside the 2a design scope):
  `rg_shparse._strip_prefix` drops a run of group brackets in one step, so a long `((((…` prefix takes linear time
  (T4); `rg_gate._ps_param` resolves a PowerShell host parameter prefix that only plain switches share to the shortest
  one (`-NoProf` is `-NoProfile`), while every other ambiguous prefix stays unknown and is handled as above.

### ADR-014 G8 cannot be turned off

- Status: accepted (runguard 0.2.0).
- Context: G8 is the gate's answer to T2 (ADR-012). With `"G8": "off"` in a trusted project config the whole T2
  response, including the new inline program backstop, disappears silently.
- Decision: `gate.ruleActions.G8` accepts `deny` or `ask`. The value `off` is ignored (G8 stays `ask`) and logged as
  a ConfigWarning line with the key `gate.ruleActions.G8`. Unlike other ConfigWarning lines this one is counted in the
  SessionStart error count (`rg_log.COUNTED_WARNINGS`), so the user sees it in the first session after the upgrade.
  The warning is written once per config content.
- Alternatives rejected: keep `off` (T2 response can be disabled by config), reject the whole config (other valid keys
  lost), a separate SessionStart notice line (a new fixed template).
- Downgrade: runguard 0.1.5 still accepts `off`. Remove the `gate.ruleActions.G8` entry before downgrading (README,
  CHANGELOG). This cannot be enforced in 0.1.5 code.
- Consequences: users who relied on `off` for false positives fall back to the default `ask`, or switch the whole gate
  off with `RUNGUARD_GATE=off`. On the benign corpus (1,287 rows) the 0.2.0 interpreter and backstop changes moved no
  row to a stricter decision.

### ADR-015 State schema v2 plan

- Status: accepted (plan for Phase 2b; carried out in runguard 0.3.0, evidence case ids below).
- Context: Phase 2b adds state fields and the user chose a state schema v2 with a migration. Phase 2a changes no state,
  event or marker field.
- Decision:
  - The marker (`runguard.json`, `rg_core.MARKER_VERSION = 1`) stays unchanged. Only `state.json` moves to v2, so a
    0.1.x gate keeps reading its config and the effect of mixed versions stays within one session.
  - The switch to v2 is the first task of Phase 2b, before any 2b field is added. Phase 2a only renames the marker
    constant (`SCHEMA_VERSION` to `MARKER_VERSION`) so that the state version in `rg_runs` can change alone.
  - `migrate` is pure, idempotent and only adds fields. It never writes. A v1 file on disk is replaced by v2 only
    through the existing `rg_store.commit` path (lock, read, migrate, mutate, atomic replace), and only when the
    commit succeeds. On a migrate exception or a failed replace the v1 file stays as it is.
  - There is no backup file (`state.v1.json`): v2 keeps the v1 content unchanged, `events.jsonl` is append only, and
    0.1.x would not read a backup.
- Consequences: a 0.2.0 to 0.1.5 downgrade needs no data conversion. The 2b design writes the version mix cases with a
  0.1.4 copy.
- Carried out in 2b (runguard 0.3.0): `rg_runs.migrate` chains v0 to v1 to v2, and the v1 to v2 step only sets
  `schemaVersion` to 2; every 2b field is optional and is created by the feature that first writes it. `meta.writer`
  is stamped on every commit. A state version of 3 or more raises `unsupported`. The marker version stays 1. The
  version mix runs against two frozen copies, 0.1.4 and 0.2.0 (`scripts/hook_tests/data/compat_0_1_4/`,
  `compat_0_2_0/`): an older recorder that meets a v2 state warns and stops recording that session, the older gate is
  not affected, and deleting that session's `state.json` recovers it.
- Evidence cases: `p2.ver.v2.*` (constant, migrate steps, unknown keys kept, commit-time migration, writer),
  `p2.ver.upgrade.*` (resume notice once, second commit, new session starts at v2) and `p2.compat.mix.*` (version mix,
  gate unaffected, recovery, concurrent writers, for both frozen copies).

### ADR-016 Event lines v2

- Status: accepted (runguard 0.3.0).
- Context: Phase 2b records three new hook events and four new derived actions, and every line needs the prompt it
  belongs to. The v1 event schema is closed (`additionalProperties: false`), so external consumers that validate it
  would reject new fields silently added to v1.
- Decision: every event line written by 0.3.0 has `"v": 2`. v2 is the v1 field set plus `promptId` (a required key,
  value matching `^[A-Za-z0-9_-]{1,64}$` or null). The `event` enum gains `PreToolUse`, `SubagentStart` and
  `PreCompact`; the `action` enum gains `cycle`, `depth_warn`, `budget_warn` and `cache_hit`. Three schema files:
  `event.schema.json` (v1, byte for byte unchanged), `event.v2.schema.json` (closed, `v` const 2) and
  `event-line.schema.json` (one of the two). One events file may hold v1 and v2 lines.
- Consumers: a v1-only consumer keeps validating v1 lines and skips lines whose `v` is not 1. The hooks never read
  event files back (rotation only), so the switch carries no runtime risk.
- Alternatives rejected: optional fields on v1 (the closed v1 contract disappears and consumers cannot branch on the
  version), teaching the test harness `oneOf` (a change to the harness core and its self-test).

### ADR-017 One unit per Agent call, chain links and cycle observation

- Status: accepted (runguard 0.3.0).
- Context: pairing PreToolUse:Agent with SubagentStart gives parentId and depth (Q-12), but a second unit per call
  would inflate the unit bound, `record.maxUnits` and the open-unit count.
- Decision: one Agent call is one unit, created on PostToolUse/Failure as before (`unitId` = `tool_use_id`).
  PreToolUse:Agent/Task/Workflow writes a pending item to `chain.pending` (at most 50, 120 s lifetime); SubagentStart
  writes a link item to `chain.agents` (at most 100) and PostToolUse copies the link values (`agentId`, `parentId`,
  `depth`, `parentApprox`, `inputHash`, `sideEffects`) onto the unit. Agents inside a workflow get a link item only.
  With two or more pairing candidates the link is `ambiguous` and parentId and depth stay null.
- Cycles: walking caller links through paired and workflow links only, an agent type that appears again above itself
  emits `action: "cycle"` and sets `escalation = {reason: "cycle", at, scope: "agent", agentId}`. `run.status` does
  not change (observation); the event line is the record of record because the escalation can be overwritten later.
  `cycle` is in the breaker reason list. A depth above `chain.warnDepth` emits `depth_warn`.
- Alternatives rejected: two units told apart by a kind field (every count needs a filter), a running unit created on
  SubagentStart (a new path into the abandoned rule).

### ADR-018 Side effect attribution and conservative cache_hit; signal values only from workflow results

- Status: accepted (runguard 0.3.0).
- Decision: an edit or shell PostToolUse/Failure event with an `agent_id` adds one to the side effects of that agent's
  link. `cache_hit` is recorded only when all hold: same input hash (agent type, whitespace-normalized prompt, git
  HEAD; only 16 hex characters are stored), the previous unit is done, its pairing was `paired`, its agent id is a
  string and its side effect count is the integer 0. No agent id (main session), an ambiguous or workflow link, an
  evicted link or an unreadable HEAD mean "unknown" and give no `cache_hit`; an unreadable HEAD gives no hash at all
  (an empty HEAD would make different commits look the same). The hook records only; nothing is reused or enforced.
- Workflow results: the result of a background workflow arrives inline in the `<task-notification>` prompt as a
  `<result>` element. Only boolean and integer signal values are taken from it; no string from the result is stored.
  `rg_mask.detect(text)` tells whether masking would change a text (pure, the 4,096 character input bound stays).
- Consequences: a wrong answer can only be a missed `cache_hit`. A truncated or non-JSON result leaves the unit to the
  existing abandoned rule.

### ADR-019 The turn boundary stays the prompt; `prompt_id` is recorded, not used as the boundary

- Status: accepted (runguard 0.3.0).
- Context: Phase 1 left a `prompt_id`-based turn boundary for review (ADR-008).
- Decision: the turn boundary stays `TURN_BOUNDARY = "prompt"` with the notification prefix check. `prompt_id` is used
  only for the event line field and to scope the pairing of PreToolUse:Agent with SubagentStart.
- Basis: a background task notification turn also gets a new `prompt_id` (spike notes `out-Q02:10`, `out-Q05:2-13`),
  so a `prompt_id` boundary would still need the prefix check and would add nothing.

### ADR-020 Block mode as the default

- Status: proposed (no behaviour change in runguard 0.3.0).
- Context: block mode has shipped as an opt-in since Phase 1 (D7). Switching the default needs evidence that the
  breaker would not block healthy turns.
- Decision (proposed): observe stays the default; block is turned on only through the existing opt-in (trusted
  `breaker.mode: "block"` or `RUNGUARD_BREAKER=block`). No new setting. To gather evidence, the run-scoped counter
  `counters.wouldBlock` counts observe decisions that block mode would have blocked, and SessionStart (resume) shows
  `T_SESSION_WOULDBLOCK` when it is above 0.
- Switch criteria, to be filled in by the user before the status changes:
- Input (user): number of observed sessions with `would_block` records before the switch: not decided.
- Input (user): accepted number of false positives (healthy turns that would have been blocked): not decided.
- Risks: `testsPass` is filled only once workflow signals are wired, and the runtime limit of 8 consecutive Stop
  blocks is shared with other Stop hooks.
- Evidence collection: in observe mode the breaker counts, per run, every decision that block mode would have
  blocked in `counters.wouldBlock` and writes a `would_block` event line for it. SessionStart (resume) shows
  `T_SESSION_WOULDBLOCK` while the count is above 0. The counter only says that a block would have happened:
  a person judges each would_block as a false positive or not, using the event lines of that run, and the two inputs
  above are filled from those judgements. runguard does not judge, aggregate or switch the default by itself; Phase 3 keeps the
  default at observe and changes no code for this ADR.

### ADR-021 PreCompact summary output follows a caps constant

- Status: accepted (runguard 0.3.0).
- Decision: the `compact` mode always records one PreCompact event line. It prints the fixed summary lines (run status,
  required signals, edit count, open units; identifier-shaped strings only, at most 60 lines and 10,000 characters)
  only when `rg_caps.PRECOMPACT_STDOUT` is True and `RUNGUARD_COMPACT` is not off. The shipped default was False until
  the spike; S2-02 observed that PreCompact stdout reaches the compact summary, so the constant is True.
- Alternatives rejected: a `--record-only` flag in `hooks.json` (ties the hook command and the static command check to
  a spike result; ADR-007 keeps runtime facts in caps).

### ADR-022 Feature registry, derived events and the entry point update list

- Status: accepted (runguard 0.3.0).
- Decision: no new entry point script. `record.py` gains the modes `pre`, `start` and `compact` (hook name `record`).
  Update list for a new mode: `hooks.json` entries, `record.py` `MODES` and `EVENT_BY_MODE`, the expected values of
  `static.command` and `static.events`, the event v2 enums and the entry map check. Not changed: `rg_log.HOOKS` and
  its line pattern, the static no-payload command pattern and the fail policy check.
- Registry: `rg_feat.py` runs the feature modules in a fixed order (`chain`, `cache`, `tokens`, `compact`, `notify`)
  and imports only the modules registered for the current hook point. Per feature: check its switch, snapshot the
  top-level state keys it owns, call it inside `try`; on an exception (including ImportError) restore the snapshot,
  drop that feature's derived events and log one error line. Other features are not affected.
- Derived events: `rg_store.commit(..., extra=None)` takes a list the features fill with `(action, summary)`. The commit
  appends copies of the main event with those actions after it (consecutive seq, at most 4 per commit, then one
  `EmitOverflow` line) under the same lock. With `extra=None` the output is byte for byte the same as before.
- Alternatives rejected: separate entry point scripts (the hook list, log pattern, command pattern and fail policy
  would all change), a second commit per derived event (doubles lock contention and latency).

### ADR-023 Edit claims and ownership

- Status: accepted (runguard 0.4.0).
- Decision: the edit owner is the hook input `agent_id` when `rg_caps.EDIT_PRE_AGENT_ID` is True and the value matches
  `^[A-Za-z0-9_-]{1,128}$`; otherwise it is `"main:" + session_id[:12]` (the session id must match the same pattern).
  Without a valid session id the owner is None and claims skip that edit.
- Caps: `EDIT_PRE_AGENT_ID` shipped as a conservative False until spike S2-13. S2-13 was favourable (a subagent Write
  PreToolUse carried the `agent_id` of its SubagentStart, a main session Write carried none), so the constant is True
  and parallel subagents of one session are told apart. Tests pin both values through the `caps` fault.
- Storage: `<act>/claims.json` = `{"v":1,"items":[{"k","o","at","r"}],"conflicts":n}`. `k` is the first 16 hex
  characters of the sha256 of the root-relative path (case-folded on Windows); the path text is never stored. TTL 120 s,
  at most 200 items (oldest evicted first), worktree prefixes are kept (the same file in two worktrees is two files).
  Writes go through `rg_store.update_doc` with the `store.lockTimeoutMs` budget (the same as the session lock; 200 ms
  until the ADR-047 defect sweep); a lock timeout, a failed replace or a broken
  document skip claims for that edit only (notices `ClaimsLockTimeout`, `ClaimsWriteFail`, `ClaimsReset`).
- Conflicts: another owner inside the TTL gives one `claim_conflict` event per item and TTL window (the `conflicts`
  counter still counts every hit). `claims.mode` defaults to observe (event only); ask also asks with rule `CL`.
  `RUNGUARD_CLAIMS=off` turns claims off.
- Alternatives rejected: the session state lock per edit (contention with the recorder), claims off by default (no
  data to judge a later switch to ask).

### ADR-024 Protected paths and worktree records

- Status: accepted (runguard 0.4.0).
- Decision: `rg_gate.PROTECTED_REL = (".claude", ".claude/worktrees", ".act")` plus the actual act directory when
  `RUNGUARD_DIR` moves it. A recursive delete whose target is inside the root (not the root itself) and equals one of
  them, or, from a worktree cwd, lies under `.claude/worktrees/` but outside the current worktree, gets class `prot` and
  the new rule `G1p` (ask). `G1p` is in `DEFAULT_ACTION` only, not adjustable. Class order is
  `crit > opaque > out > prot`, so `G1p` appears only where runguard 0.3.0 gave no decision.
- Worktree records: the last `rg_feat.FEATURES` row `workspace` (module `rg_wt`) writes
  `workspace = {kind: "worktree", rel}` on the chain link at SubagentStart and copies it with a rollback `plan` to the
  unit at the Agent PostToolUse. `/runguard:rollback` only reads that plan (`allowed-tools: Read`).
- Alternatives rejected: no decision for protected paths (a whole `.act` delete passes silently), `prot` above `out`
  (a user's `G1o` deny would weaken).

### ADR-025 Freeze: data, gate delivery, shell targets

- Status: accepted (runguard 0.4.0).
- Data: `<act>/freeze.json` = `{"v":1,"paths":[1 to 8 root-relative paths of at most 256 characters],"at":ISO}`.
  `rg_core.read_freeze` checks the structure only and is the single loader for the edit hook and the gate. Path meaning
  (separators, absolute or drive paths, `..` escapes, empty or `.` values) is judged by `rg_scope`, with a function-level
  copy in `rg_gate` kept equal by equivalence cases; one bad path turns the whole freeze off.
- Delivery to the gate: `gate.py` passes runtime facts through the reserved `cfg_gate` keys `rg_gate.RUNTIME_KEYS =
  ("cwd", "freeze", "act")`, overwritten after the config merge (config values of these keys are already dropped with a
  warning). Each key is read in its own `try`; a failure empties that key only and never becomes `G0`.
- Shell targets (`G9s`, ask): output redirections, `tee`, `sed -i`, `cp`, `mv` (source and target), `install`, `ln`,
  `touch`, `truncate`, `rm`, `unlink`, `rmdir`, `shred` and the PowerShell write cmdlets (with their aliases and
  parameter abbreviations); an opaque target (variable, substitution) also asks. Everything else is a pinned known limit
  (`p2.freeze.limit.*`). Deletes outside the frozen paths ask too, because they are the hardest change to undo.
- Self protection: while freeze is active an edit inside the act directory is denied (`G9`) whatever `freeze.action`
  says, and a shell write there asks (`G9s`); `/runguard:unfreeze` deletes the file through the shell so a person
  confirms it.
- Non-interactive runs: `G9s` and `G1p` join `rg_gate.ESCALATE_RULES`, so users who set the trusted
  `gate.escalateAskModes` get deny for them in those permission modes. The default stays ask, the README says so, and a
  stricter freeze mode is planned for Phase 2d. SessionStart shows `T_SESSION_FREEZE` while a valid freeze exists.
- Alternatives rejected: `G9s` deny by default (blocks the documented unfreeze path), a built-in list of escalated
  modes (mode names are still being observed), importing `rg_scope` into the gate (an import failure would deny every
  shell command).

### ADR-026 Event v2 action additions

- Status: accepted (runguard 0.4.0).
- Decision: the event `v` changes only when the line shape changes (a new required key or a type change). Adding an
  enum value is a v2 revision. Runguard 0.4.0 adds one action, `claim_conflict`, to `event.v2.schema.json` and
  `rg_events.ACTIONS`. No `freeze_block` event is written (it would cost a commit per edit).
- Consumers treat unknown action values as opaque.

### ADR-027 Edit entry point and change containment

- Status: accepted (runguard 0.4.0).
- Decision: a separate entry point `edit.py check` on PreToolUse `Edit|Write|MultiEdit|NotebookEdit`, fail-open
  (` || true`), not merged into the gate (a missing interpreter must not block every edit). `rg_feat.decide("edit", x)`
  runs the `edit` rows in a fixed order (freeze, then claims), each behind its switch, a lazy import and its own `try`;
  the combined decision is deny over ask over none, and deny short-circuits so a denied edit leaves no claim. Update
  list: `hooks.json`, `rg_log.HOOKS` and its line pattern, the static command pattern and count, the entry map check.
- Reasons are fixed `[runguard] <rule> <label>` texts without paths. The edit hook does not rely on the output or exit
  code of other hooks: spike S2-08 showed that when two hooks block the same Write only the exit-2 hook's message is
  shown, so the runguard message is the only basis.
- Containment: `rg_shparse.parse_ex` adds redirect targets while `parse` keeps the 0.3.0 output byte for byte. A
  differential helper runs a 0.3.0 copy in a child process and allows only the named differences `prot` and `cwdfix`.
  The 2c case id sets live in `scripts/hook_tests/data/ids_2c.jsonl` so a clone without local pipeline files can check
  them. An edit hook failure is logged as an `edit` line and counted by the next SessionStart error line.

### ADR-028 Gate working-directory base

- Status: accepted (runguard 0.4.0).
- Decision: when the hook input `cwd` is a string of at most 4,096 characters without NUL and, normalised, lies below
  the root (not the root itself), relative paths are resolved from it; otherwise from the root as before.
  `RUNGUARD_GATE_CWD=off` restores the root base. The value reaches `rg_gate.evaluate` through the reserved `cfg_gate`
  key `cwd`, so the `evaluate` signature is unchanged.
- Guard: from a subdirectory cwd that is not a worktree, deleting the cwd itself, one of its ancestors inside the root,
  or everything directly in it (`*`, `.*`) stays critical (deny, `G1`), the same decision 0.3.0 gave. In a worktree
  `rm -rf .` and `rm -rf ./build` are deletes inside that worktree (no decision). The only relaxation left is a
  relative path that points at another unprotected path inside the root, which now gets the decision of that real
  target.
- Alternatives rejected: a keyword argument `cwd=None` (changes the pinned `evaluate` contract and splits how runtime
  facts arrive), the cwd base for worktrees only (the requirement covers every cwd below the root), ask for `rm -rf .`
  in a subdirectory (a deny-to-ask relaxation).

### ADR-029 Phase 2d outside sources and selection rows

- Status: accepted (runguard 0.5.0, qa 0.1.0).
- Decision (D4): (d) install guide. The opt-in `qa` plugin lists the install lines and a role table for
  testland qa-web-e2e, qa-visual-regression and qa-accessibility next to dev-toolkit `e2e-testing` and `browser-qa`.
  It ports no code or text, declares no `dependencies`, and the marketplace allowlist keeps its single entry.
  (a) marketplace dependency is deferred until spike S2-05 runs and the user approves widening the allowlist.
- Spike S2-05 (cross-marketplace allowlist resolution and ref pinning): not run, verdict deferred-conservative.
- Spike S2-06 (outside QA source counts and licences): local material only, verdict unrunnable (no-network).
  Q-07 stays open: the input document gives 85 agents, the Phase 1 re-count of its bracketed totals gives 77, and
  the difference of 8 is unresolved. The repository-level MIT licence is a secondary statement of the input document;
  the LICENSE files of qa-web-e2e, qa-visual-regression and qa-accessibility could not be checked. The run evidence
  stays with the local pipeline files; the spike verdicts table keeps the 2c rows only.
- OQ-07: the selection table row gstack freeze, unfreeze changes from port to concept reference, because the 2c
  freeze is a re-implementation of the idea without code or text; the runguard ATTRIBUTION gets a matching row.
- Selection rows: testland qa-web-e2e, qa-visual-regression, qa-accessibility and qa-flake-triage become deferred (a
  port waits for D4 (a) or (b)); qa-process and qa-test-data-privacy keep concept reference; gstack context-save,
  context-restore stays deferred because Phase 2b added the PreCompact summary (ADR-021) without a comparison.
- Carried over from 2d: the freeze strict mode row and the Windows 8.3 short names row stay planned in the ROADMAP
  Phases table; both are outside the 2d scope.
- Basis: the 2d run was unattended, so no approval could be given; (a) widens the supply-chain trust boundary of a
  public repository; (d) brings in no outside text and therefore depends on no licence.
- Preconditions for D4 (a):
  1. Spike S2-05 has run and reported a verdict on allowlist resolution and ref pinning.
  2. The source text is re-read at the pinned SHA `3f673f05`, not at a moving branch.
  3. The LICENSE files of the three skills are checked.
  4. Roadmap risk R13 (outside marketplace trust boundary, upstream changes, install resolution failure) is
     re-evaluated with the S2-05 result, and the user approves widening the allowlist.
- qa-process (Phase 3): whether `plugins/qa/docs/` gets a concept note on the smoke gate and the definition of done is
  not decided; the row stays concept reference, and any such note is written in act's own words with no outside text
  copied.
- Alternatives rejected: (a) without approval; (b) vendoring while the LICENSE files are unconfirmed; (c) selective
  copy, no gain for three skills; keeping freeze as port (not what was done); excluding the context rows (no
  comparison supports it).

### ADR-030 Visual baselines and gate rule G10

- Status: accepted (runguard 0.5.0).
- Decision (D5): baselines are Playwright snapshots committed in the target repository by default; CI artifacts
  when the target repository has an artifact store; a hosted service only when the user approves who holds the keys
  and the cost. Baselines are generated and compared in one environment, `--update-snapshots` runs only after a
  person approves, a flaky test is retried 2 times and a quarantine expires after 14 days.
  Invariant: act holds no image baselines (the `qa` plugin documents the policy in `docs/visual-baseline.md`).
- Decision (G10): a Playwright baseline update run, `playwright test` with `-u` or `--update-snapshots[=...]`,
  directly or through `npx`, `bunx`, `pnpx`, `pnpm [exec|dlx]`, `yarn [exec|dlx]` or `npm exec|x`, gets rule G10
  with the default ask. It is a separate branch (`_g10_seg`) in the `_rules` loop after `_segment_rule`, so the
  other rules keep their decisions and the existing rank combines them.
- G10 is in `ADJUSTABLE`: a trusted `gate.ruleActions.G10` can set ask, deny or off, and an untrusted off is dropped
  with the warning `untrusted.gate.ruleActions.G10`. G10 is not in `NO_OFF` and not in `ESCALATE_RULES`. Reason:
  `ESCALATE_RULES` (G8, G9s, G1p) covers undecidable commands, freeze and protected paths; G4 to G7, confirmations
  of the same kind as G10, are not in it, and in non-interactive `-p` runs an ask already becomes a permission
  denial (S2-07). Adding G10 would only block normal baseline updates for users of `gate.escalateAskModes`.
- Failure direction: an exception inside `_g10_seg` gives G10 ask for that segment, never the G0 deny of the whole
  command.
- G10 is a confirmation against mistakes, not a security boundary. Pinned known limits: npm and yarn script
  indirection, the Playwright config `updateSnapshots`, `node .../cli.js test -u`, `npx -c` and `xargs`.
- Basis: a baseline update changes the expected answer of every later visual test, so a person confirms it.
- Alternatives rejected: deny by default (blocks normal updates), adding `npx` to the shell wrappers (changes the
  G1 to G8 decisions of every command), a last branch inside `_segment_rule` (an earlier branch could hide G10),
  escalation of G10, hosted baselines by default (keys and cost).

### ADR-031 UI test signal uiTestsPass

- Status: accepted (runguard 0.5.0).
- Decision: a seventh signal `uiTestsPass` from shell commands matching the config key `signals.uiCommands`
  (default `[]`, up to 10 regex strings of up to 200 characters). Only the exit code counts: PostToolUse gives true,
  PostToolUseFailure gives false.
- Segment rule: a match counts only when its chain segment (split on `;`, `&`, `|` and newlines; up to the end of
  the command when the segment holds an odd number of quotes) has none of `--list`, `--help`, `-h`, `--version`,
  `-u` and `--update-snapshots`; at most 8 matches per pattern are checked. Listing, help, version and baseline
  update runs are not test passes.
- Optional signal: `uiTestsPass` is in `OPTIONAL_SIGNALS`. New runs and agents do not initialise it, so the key
  appears only when observed and a missing key is unknown for `criteria_status`. `breaker.requiredSignals` accepts
  1 to 7 signals. The state schema gains the optional property and the enum value; `schemaVersion` stays 2.
- Trust: `signals.uiCommands` joins the project config trust boundary, so a cloned repository cannot forge the
  signal.
- Handoff: the handoff `signals` object is closed over the six base signals; `uiTestsPass` is not carried in a
  handoff.
- Own exit code (runguard 0.5.0 code, documented in Phase 3): a match counts only when the exit code is that run's
  own: no `||` before its segment, no `!` in front of it, and only `&&` after it. `playwright test || true`,
  `playwright test | tee log.txt`, `playwright test; echo done` and `playwright test &` therefore give no signal. The
  skip list also holds `--pass-with-no-tests` (a run that may execute no test) and a short option cluster holding
  `u` (`-xu`). The rule is conservative (no false pass); with `uiTestsPass` in `breaker.requiredSignals`, wire the
  test command so its exit code reaches the hook, or the exit condition stays unknown.
- Basis: 0.4.0 and 0.5.0 states stay valid for each other without a migration.
- Alternatives rejected: built-in default patterns (an untrusted repository would get the signal), required
  initialisation or a state schema v3 (breaks mutual validity), excluding by the whole command (`playwright test &&
  git commit -h` would lose a real result).

### ADR-032 Event consumer contract

- Status: accepted (Phase 3).
- Context: the `event` and `action` enums of `event.v2.schema.json` are closed, and ADR-026 already grew `action`
  within v2 (`claim_conflict`). A consumer that validates lines against an older copy of the schema rejects such a
  line, and no rule told consumers what to expect. Phase 3 may add one more `event` value (`StopFailure`).
- Decision: Consumers must ignore unknown `event` and `action` values. A line with a value the consumer does not
  know is skipped or treated as opaque, never a reason to reject the file. Consumers branch on `v` first.
- A v2 revision (same `v`, schema updated in place) may only:
  - add a value to the `event` or `action` enum;
  - add an optional field, provided the shape of a built line (`rg_events.KEYS`, its keys and their order) does not
    change.
- `v` must be raised for:
  - a new required field;
  - a change in the meaning or type of an existing field;
  - a change in the order of the line keys;
  - removing a key.
- Portability: the `workspace.rel` pattern of `state.schema.json` uses a negative lookahead, which RE2-based
  validators (Go, Rust) cannot compile; such consumers check that pattern in code or skip it.
- Consequences: `event.v2.schema.json` names this ADR in its top-level description, and `rg_events.VERSION` stays 2
  for enum additions. The hooks never read event files back, so the contract binds outside readers only.
- Alternatives rejected: an open `action` string (loses the closed list that the harness syncs with
  `rg_events.ACTIONS`), raising `v` for every enum value (a v3 for one new value and a third `oneOf` branch).

### ADR-033 Registry entry contract

- Status: accepted (Phase 3, contract only; the comparison ships later in the same phase).
- Context: the opt-in expected-plugin registry (`<act>/registry.json`) is compared with the enabled plugins at
  session start. Other registries of installed components may be designed later, and two entry shapes would drift.
- Decision: an entry has the fields `kind` (`plugin`, `skill` or `mcp`), `name`, `marketplace` (optional) and
  `version` (optional). The top-level flag `exhaustive` (default false) allows `extra` findings: only when it is true
  is an enabled plugin missing from the list reported. The comparison covers `kind` `plugin` only; `skill` and `mcp`
  entries are valid but not compared, because their real lists cannot be read statically without false findings.
- registry.v1 is the canonical entry contract; other registries must use a superset of its field names.
- Consequences: the schema file is `schemas/registry.v1.schema.json` with two examples. A registry that later lists
  skills, agents or workflows keeps these four field names and may add its own.
- Alternatives rejected: comparing `skill` and `mcp` entries now (no static source of truth), reporting extra plugins
  by default (noise for a partial list).

### ADR-034 HITL gate template and existing gates

- Status: accepted (Phase 3, provisional placement in the sdlc plugin).
- Context: PRD 19 asks for optional human-in-the-loop gate templates. The sdlc family already has three gate points:
  the analysis approval and the design approval of `/sdlc:pipeline`, and GATE 1 (design approval after Plan) and
  GATE 2 (before commit) of `/sdlc:orch-pipeline`. A template that added its own gates would ask twice at the same
  point.
- Decision: the three points are existing gates and the template adds none.
  - The analysis approval exists only in `/sdlc:pipeline`.
  - The design approval of `/sdlc:pipeline` and GATE 1 of `/sdlc:orch-pipeline` are the same point; it is asked once.
  - The confirmation before commit exists only in GATE 2 of `/sdlc:orch-pipeline`; the pipeline alone has no commit
    gate.
  - The template (`plugins/sdlc/skills/pipeline/hitl-gate.md`) fixes only the question format of these three points.
    Points after implement, test and review are opt-in insertion points that ask only when the user requested them.
- Consequences: the template is a supporting file of the `pipeline` skill, not a new skill, so the skill count does
  not change. Both pipeline skills reference it and keep their gate wording. The template is a prompt format for
  Claude and is separate from the runtime PreToolUse ask of runguard. This is the overlap ruling asked for by the
  plugin taxonomy work (AC-028-4).
- Alternatives rejected: a separate gate skill (a second set of gates at the same points), moving GATE 2 into
  `/sdlc:pipeline` (adds a commit gate the pipeline does not have; out of scope).

### ADR-035 Plugin taxonomy layers and rule order

- Taxonomy-ID: ADR-T1
- Status: accepted (plugin taxonomy, B0).
- Context: the 310 elements (skills, agents, commands, workflows) of the marketplace sit in plugins that grew by
  origin, not by purpose; `dev-toolkit` mixes every stage. A reclassification needs layers and a fixed rule order so
  that a script can recompute every placement and the judgement rules leave a written reason.
- Decision: plugins are grouped in layers.
  - Base: `core` (the host itself), `sdlc` (the process that links stages), `runguard` (run guard hooks).
  - Role: `research` (analyze), `arch` (design), `build` (implement), `qa` (test), `review` (review), `docs` (docs).
  - Object: `security`, `data-db`, `infra-devops`, `agentic`.
  - Stack packs: `lang-toolkit`, `web-frontend`, `mobile`. Domain packs and outside copies stay whole.
- Rules: R0 fixed (core, runguard, `sdlc:pipeline` and the seven sdlc workflows do not move), R1 coupling kept
  (link bundles and script call pairs stay together), R8 packs kept, R4 stack (an element bound to one language or
  one framework goes to its stack pack), R6 orchestrator (placed by the purpose of its final output), R2 object
  (security > data > infra > agent and host), R7 agent (follows its own role), R3 stage. R5 (one element, one plugin;
  second homes are tags) and R9 (non-element assets follow R0, R2 and R4 per file) always apply.
- Rule order: R0>R1>R8>R4>R6>R2>R7>R3
- R4 comes before R2 because `lang-toolkit` already holds stack security, persistence and test elements; moving the
  Java and Spring ones by R2 would place the same kind of element differently per stack.
- Consequences: `taxonomy.json.ruleOrder` and the checker constant `RULE_ORDER` hold the same order and a harness case
  compares the three. The names `design`, `data`, `engineering` and `testing` clash with other marketplaces, so the
  design role is `arch` and the test role promotes the existing `qa` plugin.
- Alternatives rejected: R2 before R4 (would also move five existing stack security elements out of `lang-toolkit`),
  one plugin per stage without object plugins (security and data reviews would split across stages).

### ADR-036 Router adoption; correction of the roadmap router exclusion

- Taxonomy-ID: ADR-T2
- Status: accepted (plugin taxonomy; the router ships off by default).
- Context: the selection table of [ROADMAP.md](ROADMAP.md) excluded the gstack `/.` entry as "a router". After the
  reclassification a request has to find its element across about twenty plugins, and several elements can fill
  one slot (for example a Java review: the stack reviewer and the security reviewer).
- Decision: the exclusion stands for the port only; the exclusion of a router as such is corrected. act adds its own
  router `core:route`: a skill entry plus a deterministic `route.py` that maps a request to slots, filters the
  registry candidates (enabled, kind, trust, role, write, match) and picks the smallest score tuple. It lives in
  `core` so that no role plugin becomes mandatory. Nothing from the gstack router is ported.
- Switch: `ACT_ROUTE` (`on` or `off`) wins, otherwise `roster.json.defaultEnabled`, which stays `false` until the
  switch criteria of the last taxonomy bundle are met. When `route.py` fails or the roster is missing or invalid,
  workflows use their built-in defaults and the result records `rosterSource`.
- Consequences: the roadmap note of the `/.` row points to this ADR; the selection table keeps `excluded` as the
  handling of the gstack entry.
- Alternatives rejected: placing the router in `sdlc` (every install set would need `sdlc`), porting the gstack router
  (different host model, no fixed scoring).

### ADR-037 Harness fixed values may be revised by ADR

- Taxonomy-ID: ADR-T3
- Status: accepted (plugin taxonomy).
- Context: moving elements between plugins changes paths and names that existing harness cases pin as fixed values
  (`p2.qa.skel.*`, `static.*`, `p2_docs_*`, counts in `docs.jsonl`). Editing such a case can look like weakening a
  test.
- Decision: a harness case may be revised only when it fails because of a taxonomy move and only under these rules:
  - the revised case carries an `"adr"` field naming this ADR (or a later ADR that covers it) and its reason;
  - the PASS count of the harness after the revision is not lower than before (`tax.gate.passcount`); a new xfail
    states its reason;
  - the lists of revised ids before and after are kept in the bundle ledger.
- Consequences: `tax.adr.cases` checks that every revised case has an `"adr"` field and that the ADR exists. Counts
  that grow with new records (for example the ADR total in `docs.jsonl`) are revised the same way.
- Alternatives rejected: freezing all fixed values (blocks the move), deleting failing cases (lowers coverage).

### ADR-038 HITL template and the two orch-pipeline gates are different documents

- Taxonomy-ID: ADR-T4
- Status: accepted (plugin taxonomy; ruling for AC-028-4, extends ADR-034).
- Context: the Phase 3 template `plugins/sdlc/skills/pipeline/hitl-gate.md` and the section "## The two gates" of
  `plugins/sdlc/skills/orch-pipeline/SKILL.md` both speak about gates. The taxonomy work had to decide whether they
  are the same document and one should go.
- Decision: Different documents: hitl-gate.md defines the question format; The two gates defines when to stop.
  They share the same decision points (ADR-034) and their content does not overlap.
- Consequences: both stay in `sdlc` (the template is a supporting file of `pipeline`, R9 then R0). The taxonomy work
  does not change the wording of the two gates section; a harness anchor checks it.
- Alternatives rejected: merging the template into the orch skill (the plain pipeline would lose its format), moving
  the template to a role plugin (it is not an element and follows its skill).

### ADR-039 Phase 3 placements confirmed; registry boundary

- Taxonomy-ID: ADR-T5
- Status: accepted (plugin taxonomy).
- Context: Phase 3 placed `retro` and the HITL template in `sdlc` provisionally and left a move list for the
  taxonomy. Phase 3 also added a registry reader in runguard, and the taxonomy needs one function that lists
  elements.
- Decision:
  - `sdlc/skills/retro/` stays in `sdlc` by R6 (a process across all stages, triggered by the pipeline report step).
  - `sdlc/skills/pipeline/hitl-gate.md` is a supporting file, not an element, and stays in `sdlc` (R9 then R0).
  - The Phase 3 move list is empty. Rows that the analysis table does not hold (retro, new runguard elements) are
    kept in the oracle addendum with this ADR as their reason.
  - Elements are listed by one function, `scan_plugin_dir` in `plugins/core/scripts/act_elements.py`, used by the
    repository tools and by `route.py`. The runguard registry module reads `enabledPlugins` and is not a lister.
  - The taxonomy registry schema is a superset of the field names of registry.v1 (ADR-033).
- Resync: when Phase 3 changes retro, the template or the pipeline skills after the taxonomy anchors are fixed, the
  addendum gets the new rows, the anchors are recomputed and a "resync <commit>" item is added below in the same
  commit.
- Alternatives rejected: moving retro to `docs` (it is a stage-wide process, not a document skill), a second element
  lister in runguard (two lists would drift).

### ADR-040 Route fixture F11 corrected; F12 added

- Taxonomy-ID: ADR-T6
- Status: accepted (plugin taxonomy).
- Context: the analysis fixture F11 (a Java change review with `--role review`) expected the security slot to degrade
  as "outside the role". The security reviewer carries the tag `review`, and the role filter accepts tags, so the
  expected value contradicted the filter rule.
- Decision: F11 expects both `lang-toolkit:java-reviewer` and `security:security-reviewer` to be selected with no
  degradation. A new fixture F12 (`--role build` on the same change) checks the "outside the role" case: both
  reviewers fail the role filter, both slots degrade and the security slot sets `coverageGap`.
- Alternatives rejected: a security exception in the role filter (the meaning of `--role` would differ per slot).

### ADR-041 Dependency policy and install cost

- Taxonomy-ID: ADR-T7
- Status: accepted (plugin taxonomy).
- Context: the deprecated `dev-toolkit` shell keeps old installs working by depending on the plugins that received its
  elements. Each dependency adds always-on context cost.
- Decision:
  - The shell depends on the 13 plugins computed from the mapping (rows that leave `dev-toolkit`). It stays one minor
    release and is removed in 3.2.0.
  - `sdlc` has no hard dependency and 11 optional dependencies (the 10 plugins its workflows call plus `docs`, the
    compatibility path for the four skills that left `sdlc`).
  - allinone depends on every plugin except runguard (opt-in guard), obsidian (needs MCP setup), the shell and itself.
  - The cost is published per install set. If the measured shell update cost exceeds 30,800 tokens (estimate 26,800
    plus 15%), the cost check reports `shell-cost-trigger` and blocks the release until the user picks the 9-plugin
    variant or accepts the cost.
- Consequences: the hard dependency graph is shell to 13 plugins and allinone to its members, so it has no cycle.
- Alternatives rejected: 9 dependencies by default (Java, infra and web elements would no longer arrive with an
  update), hard dependencies from `sdlc` (every role plugin would become mandatory).

### ADR-042 Task kinds for the Phase 2 approved patches

- Taxonomy-ID: ADR-T8
- Status: accepted (plugin taxonomy; the fields ship with the tasks.v1 schema).
- Context: the Phase 2 approved patches D-2c-P and D-2d-P asked the pipeline to treat some tasks differently, but the
  task file had no field to say so. Each patch item gets one field value.
- Decision:

| approved patch item | field value | meaning |
|---|---|---|
| D-2c-P #1 the session decides checkpoints and verify between waves | `kind:"gate"` | `implement.js` does not run a gate task; it returns it in `sessionTasks` |
| D-2c-P #3 files of tasks marked "confirmed" are filled from the TASK-01 result | `kind:"spike"` | the spike result sets the input of later tasks; the session runs it |
| D-2d-P #8 manual and non-blocking checks kept apart | `kind:"manual"` | an item that needs a human check |
| D-2d-P #9 the session runs TASK-01, 08 and 09; only 02 to 07 go to `only` | `executor:"session"` | an edit task that the session runs |

- Consequences: `kind` takes `edit` (default), `spike`, `gate` or `manual`; `executor` takes `workflow` (default) or
  `session`.
- Alternatives rejected: one free-text `note` field (not checkable), separate task files per kind (breaks the wave
  order).

### ADR-043 Taxonomy spike results and chosen branches

- Taxonomy-ID: ADR-T9
- Status: accepted (plugin taxonomy, B0; spikes recorded 2026-12-05).
- Context: the taxonomy design fixed six spikes (S-1 to S-6) and, for each, the branch to take on pass and on fail.
  The spikes ran through `scripts/tax_e2e.py spikes --write` with a temporary config directory and local directory
  marketplaces, no model calls and no change to user settings. The machine-readable record is
  [docs/taxonomy/spikes.json](../taxonomy/spikes.json) (CLI 2.1.332, base commit `b5af3c8`); this ADR keeps the
  verdicts and the branch taken. Code that depends on a spike reads `spikes.json`, not this text.
- Decision (spike, verdict, branch taken):
  - S-1 `optionalDependencies` install: pass. Installing a plugin from a local marketplace enables its optional
    dependencies, reports the one left out, and exits 0. Branch: as planned; the role bundles may start.
  - S-2 `plugin update` installs a newly added optional dependency: fail. With the remote configuration reachable
    it does; with `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1` it does not, and the verdict is pass only when both
    do. Branch: fail. `deprecated-plugins.json` `partial[0].notice` is `"required"`, the SessionStart notice prints
    the install commands every session, and the 3.0.0 CHANGELOG carries the manual commands, among them
    `claude plugin install docs@act`, `claude plugin install research@act` and `claude plugin install review@act`.
    `sdlc` keeps optional dependencies only (no hard dependency, ADR-041).
  - S-3a re-adding the marketplace at the last 2.x GA tag (`v2.1.0`) installs the old version: deferred-conservative.
    The synthetic run (a worktree of the tag as the source) installed the old version, but the remote `owner/repo#tag`
    step needs the network and local sources reject `#ref`, so it was not run. Branch: procedure B (local clone) is
    the primary documented rollback path; procedure A is listed after it as an alternative.
  - S-3b local clone of the tag as a directory marketplace installs the old version: pass (installed `0.0.1` in the
    fixture). Branch: procedure B is documented as the primary path; since one procedure passed, the "both fail"
    stop on the 3.0.0 GA does not apply.
  - S-4 uninstalling the shell first leaves its dependencies: pass, `cascade:false` (the fixture dependencies `a`
    and `b` stayed). Branch: the trim guide reads "remove the shell, then remove each unwanted role":
    `claude plugin uninstall dev-toolkit@act`, then `claude plugin uninstall <p>@act` per role not used.
  - S-5 mutual optional dependency (research and data-db) finishes the install: pass (1.6 s, both enabled). Branch:
    as planned; `research` keeps its optional dependency on `data-db` and no pair is marked `runtime-only`.
  - S-6 `plugin details` Always-on value is stable: pass, `repeatEqual: true` (three runs each for `dev-toolkit` and
    `security` gave the same value). Branch: one measurement per plugin; the three-run median is not needed.
- Consequences: the S-2 fail branch makes the notice and the CHANGELOG commands the required path for users who only
  update `sdlc`; `check_taxonomy docs` and `tax.docs.s2branch` check it against `spikes.json`. A new CLI version or
  a rerun that changes a verdict changes `spikes.json`; the branch then follows the design table and this ADR gets a
  dated line below its decision.
- Alternatives rejected: a hard dependency from `sdlc` to work around S-2 (every role plugin would become mandatory),
  procedure A as the primary rollback path without a remote check (it was not observed end to end).

### ADR-044 Phase 3 registry tripwire replaced by the superset check

- Taxonomy-ID: ADR-T10
- Status: accepted (plugin taxonomy, B6c).
- Context: Phase 3 kept AC-052-4 (the taxonomy registry schema is a superset of registry.v1) out of its own exit
  criteria and left a tripwire instead: `p3.3a.schema.taxonomy.tripwire` calls `hooktest_v2.registry_tripwire` and
  expects no registry schema other than registry.v1. The Phase 3 design asks that the tripwire be replaced by a
  superset check once the taxonomy schema exists. B6c adds `act-registry.v1.schema.json`, so the tripwire fails from
  that commit on.
- Decision: the case becomes `p3.3a.schema.taxonomy.superset`, a pyfunc that calls
  `taxcheck_meta.registry_superset`. Every schema in `docs/prd-ecosystem/schemas/` whose name holds `registry`,
  other than registry.v1, must hold the top-level `properties` names and the `entries.items.properties` names of
  registry.v1 (ADR-033). Zero such schemas is a failure, so the check never passes without a schema to compare. The
  function lives on the taxonomy side; the Phase 3 module `hooktest_v2` is not changed and its `registry_tripwire`
  stays callable.
- Consequences: one case judges both Phase 3 AC-052-4 and taxonomy AC-012-5. The `kind` value set of the taxonomy
  schema may be wider than registry.v1; only field names are compared.
- Alternatives rejected: deleting the tripwire with no replacement (AC-052-4 would have no check), editing
  `hooktest_v2.registry_tripwire` to flip its meaning (a Phase 3 module would change under a taxonomy task).

### ADR-045 Agent design technique skills added to agentic

- Taxonomy-ID: ADR-T11
- Status: accepted (plugin taxonomy, after 3.1.0-dev.2).
- Context: seven agent design techniques were reviewed for act: CodeAct, LLMCompiler, speculative tool execution,
  blackboard coordination, progressive disclosure, LATS and observation masking. Five of them extend guidance that
  agentic skills already hold. Blackboard coordination and LATS have no host skill. The oracle and addendum list no
  element added after the reclassification other than `retro` and `route`.
- Decision: two new skills, `blackboard-coordination` and `lats-tree-search`, go into `agentic` under R2 (agent and
  LLM harness methods; skill-intake decision 2), with tags `research` and `arch` for their secondary use. CodeAct,
  progressive disclosure and observation masking become sections of `agent-harness-construction`; LLMCompiler and
  speculative execution become sections of `parallel-execution-optimizer`. No roster slot is added: the slots bind
  SDLC stage elements, and these are method skills that no stage workflow calls.
- Consequences: two addendum rows with this ADR; agentic always-on cost grows by the two descriptions (allinone stays
  inside the 0.95..1.05 band). An executable LATS or blackboard workflow, if wanted later, needs its own design and
  may then take a design or analyze slot.
- Alternatives rejected: seven new skills (more always-on cost for guidance that fits existing skills), placing the
  blackboard workflow into `research:codebase-map` (that workflow has an open audit finding on its integrator agent).

### ADR-046 Context footprint reduction and allinone cost rebase

- Taxonomy-ID: ADR-T12
- Status: accepted (plugin taxonomy, after 3.1.0-dev.2; design `.sdlc/context-footprint/02-design.md`, local).
- Context: every installed act plugin puts its skill, agent and command descriptions into each session (Always-on),
  and an invoked skill loads its whole SKILL.md. Measured with CLI 2.1.340 on the working tree, all plugins carry
  23,226 tokens and the allinone members 23,060; 109 descriptions run over 300 characters and 25 SKILL.md files over
  20 KB. The allinone check (AC-007-4) keeps allinone within 0.95..1.05 of the baseline sum. That band was meant to
  show that the reclassification kept the cost unchanged; it also rejects an intentional reduction of more than 5 %.
- Decision: cut the Always-on cost by at least 10 % across all plugins (allinone members and opt-in plugins): every
  description at most 300 characters, written as what it does plus a `Use when` trigger, keeping the trigger terms;
  SKILL.md bodies over 20 KB move long examples and variants into `references/` and keep at most 12 KB. Trigger
  quality is reviewed statically (description diff per element), not by model runs. The allinone reference is
  re-measured: `cost-measured.json` gets a `rebase` entry `{adr, cliVersion, sum, from, reason}`, and the allinone
  part compares `allinoneSum` with `rebase.sum` under the same band. `from` must be above `sum`, so a rebase can only
  record a reduction. `cost-baseline.json` stays the reclassification baseline (its commit is `spikes.baseCommit`).
- Consequences: harness cases `tax.cost.allinone.rebase.*`; the fixed ADR count of `docs.decisions.adr.total` moves
  to 46 under ADR-037 (ADR-045 and this record); with a rebase present the check does not re-measure the
  baseline for a CLI version change. Changed plugins get a version bump and an ATTRIBUTION note; descriptions of
  externally sourced skills are shortened, not reworded in meaning.
- Alternatives rejected: dropping the band's lower bound (growth and reduction would no longer be held to the same
  reference), moving `spikes.baseCommit` (other taxonomy checks measure that commit), cutting skills (separate
  decision, overlaps the 3.2.0 removal of dev-toolkit).

### ADR-047 Defect sweep: python launcher, promotion flow, history hygiene

- Taxonomy-ID: ADR-T13
- Status: accepted (after 3.1.0-dev.3; backlog `.sdlc/fix-20261211/backlog.json`, local).
- Context: the audits of 2026-12-08 and 2026-12-09 left 272 open defects. Three of them needed a decision beyond a
  local fix. (1) Hooks ran `python` or `python3` directly: on Windows `python3` is often the Microsoft Store stub,
  on Linux and macOS `python` may be missing, so a blocking hook (secret guard, gate) silently did nothing or a
  notice hook failed loudly. (2) `promote.py` merged with `-X theirs`, so a hotfix that existed only on the target
  branch (an RSR on main) was overwritten without a word, and it pushed before any release pre-check ran.
  (3) A private term removed from the working tree stays in the public history and tags (V092).
- Decision:
  - Every plugin with hooks ships its own POSIX sh launcher `hooks/run-py.sh`, and `hooks.json` calls
    `sh "${CLAUDE_PLUGIN_ROOT}/hooks/run-py.sh" [--fail-closed] <script> ...`. The launcher picks `python3`, `python`
    and `py -3` in that order by PATH lookup alone, with no `--version` probe per call. On Windows a `python3` /
    `python` under a WindowsApps folder (the Store stub) is passed over for a later PATH entry; only when nothing else
    exists is such a candidate probed once with `--version` (a real Store install). Advisory hooks exec the
    interpreter. A blocking hook (`--fail-closed`: core secret guard, runguard gate) runs it as a waited child
    instead: exit 0 and 2 pass through, and any other code (an interpreter on PATH that cannot start, 126, 127,
    `py -3` with no runtime, a crash) blocks with exit 2 and a reason. With no interpreter, a blocking hook blocks with
    exit 2 and a reason; every other hook exits 0 quietly. Documents give the command as `python3` (Windows: `python`
    or `py -3`).
  - `promote.py` merges without `-X theirs`. The only conflict it settles is the marketplace `metadata.version`
    line; any other conflict aborts the merge and exits 1. After the version commit it runs
    `release.py --stage <stage> --preflight` and pushes only when that passes; on any failure the local target branch
    is reset to the commit it had before the run.
  - The public history is not rewritten and nothing already pushed is force-pushed (user decision; V092 stays
    deferred). Recurrence is prevented instead: `check_neutral.py --history <range>` checks the lines each commit
    adds, and `release.py` (also through `promote.py --preflight`) runs it on `origin/<branch>..HEAD` as pre-check
    4.7b, where a private term blocks every stage.
  - Read-only review lanes get read-only agents (V147): the roster defaults of `review.lang.sql_mapper`, `.migration`
    and `.schema` move from `data-db:sql-pro` / `data-db:database-architect` (no `tools`, write-capable) to
    `data-db:database-reviewer` (Read, Grep, Glob, Bash), and the audit stages of `sql-db-audit`, `migration-verify`
    and `db-diff` use agents without Write, Edit and Agent. Bash remains, so the read-only rule stays in the prompts.
- Consequences: `taxcheck_meta.hooks` reports only hook script references that disappear (AC-038-2), so adding the
  launcher reference is allowed. Harness fixed values that pinned the old command strings, the delegation-pilot tools
  line, the implement.js sha1, README counts and the ADR count (`docs.decisions.adr.total`, 47) move under ADR-037
  with this record. The harness drops `PYTHONIOENCODING` and `PYTHONUTF8` from case environments so hooks see the
  platform encoding. Changed plugins get a patch version bump. After the regression check of this sweep
  (`.sdlc/fix-20261211/regress-backlog.json`) the launchers no longer start a `--version` probe on every call: they
  pick the interpreter by PATH lookup with sh built-ins alone, skipping a `python3` / `python` under a
  WindowsApps folder on Windows (the Store stub) before `py -3`; only when nothing else exists is such a WindowsApps
  candidate probed once. Since the second regression check (`regress2-backlog.json`, S02/S03) the `--fail-closed`
  hooks wait for the interpreter and turn any exit code other than 0 and 2 into a block (exit 2), so a candidate that
  is on PATH but cannot run Python no longer lets a blocking hook fail open; the core status line command is chosen
  by `setup` in the same order. In the same check (S00/S01) the gate's `parallel :::` inputs spend the runner budget
  too. The evaluation caps added there and in the third check (`EVAL_CAP`, `EVAL_CHARS_CAP`, `EVAL_DIRECT_CAP`) cut
  nested unwrapping once spent, which let a harmless prefix turn a `rm -rf ~` two substitutions deep into G8 ask and
  a harmless command into G8 or G0 (fourth check, `regress4-backlog.json` U01/U02/U05/U07). The gate now holds two
  invariants against HEAD 2f51b70: no command gets a weaker decision, and a command HEAD allowed stays allowed unless
  it is pathologically large or a runner hides a command the gate cannot name (fifth check, `regress5-backlog.json`
  W01): a `parallel`, `xargs` or `find -exec` command whose name comes from `$(...)` or `$var`, or a runner line whose
  substitutions or `sh -c` bodies go past `maxUnwrapDepth`, gets the G8 ask HEAD itself gives the same text written
  as a plain command (`$(echo rm) -rf ~`); HEAD missed the runner forms (`xargs $(echo rm) -rf` was allowed).
  Substitutions in a runner's arguments are still judged once, where the outer command is. Within one `evaluate` call every nested result (`_rules`, runner commands) is memoized
  by all inputs it depends on (text, shell, depth and runner budgets, working directories, freeze on or off), and
  each distinct nested text is parsed once, so repeated substitutions and the copies a `parallel :::` line makes
  cost their distinct text only; nothing is skipped for size. Only the depth budgets bound what is judged:
  `maxUnwrapDepth` for substitutions, the runner budget for runner nesting (a `parallel :::` line spends the runner
  budget, not the substitution depth). When the distinct nested work passes `EVAL_WORK_CAP` (about 2 MB of distinct
  nested text, or a `parallel :::` body of more than a thousand segments copied per input; rare, pathological input)
  the call ends as G0 deny, fail-closed. The top-level text costs time linear in its length: PowerShell groups
  (`(...)`, `$(...)`, `@(...)`, also inside double quotes) are each matched once from their opener (W00; before, every
  group re-matched the rest of the line, so 4000 `$(...)` groups took about 10 s and a 218 KB nested script about
  140 s; now 0.01 s and 0.5 s, with the same group list). Registry deletes (U00/U03/U06): only a trailing PowerShell component that
  matches every name (`*`, `**`, `?*`, `*?`) counts as its parent key; a partial pattern (`MyApp*`, `[A-Z]*`, `*.*`)
  keeps its depth (ask G2o below `HKCU\Software`), and a `-LiteralPath` value or a `reg.exe` key name is never read
  as a wildcard. Cases: `fix_reg4-rg-gate.jsonl`, `fix_reg5-rg-gate.jsonl`; `fix_reg3-rg-gate.jsonl` t03.hkcu.class/stardot and
  `fix_reg2-rg-gate.jsonl` s01.par10.rm move under ADR-037.
  `rg_notify` (third check T00, redesigned in the fourth check U04/U08/U09/U17) takes as the result body the text
  from the top-level `<result>` (the first one after the header) to the last `</result>`, and uses it only when the
  whole body parses as one JSON object, so JSON strings in it may hold `<result>` or `</result>` literals (V204). A
  body that does not parse gives no result, and no other `<result>` inside it is tried as a fallback, so the forged
  notifications of R05/S05/T00 stay rejected. The header holds known elements (task-id, tool-use-id, output-file,
  status, summary, usage and its children) and other well-nested elements in any order; the summary is free text and
  may hold tag literals such as `</summary>`, which no longer drop a normal result. Only when the summary or the body
  leaves more than one reading of the top-level `<result>` (a `</summary>` followed later by `<result>`) is the result
  None (fail-safe: the abandoned rule of ADR-018 closes the unit). Cases: `fix_reg4-rg-rest.jsonl`.
  The docs-governance `markdown_links.py` reads each line through the block quotes and list items that hold it, so a
  link that wraps inside a quote within a list item (`- > ...` then `  > ...`) is found and a line indented four
  columns past its container outside a paragraph (an indented code block) is not; tabs count as markdown-it counts
  them, and fences, HTML blocks and reference definitions are read within those containers (fifth check W02,
  `fix_reg5-domain.jsonl`). The design-eng skills are the repository owner's own work, `UNLICENSED` like core and
  obsidian; its NOTICE says so and V179 (unconfirmed upstream licence) is closed by the author's confirmation of
  2026-12-13.
  After the 3.1.0-dev.4 seed, a security review of that commit found git configuration that runs a program passing
  the gate (also so at HEAD): a `-c` / `--config-env` key or a `git config` write outside a small allow list of
  formatting and naming keys (`core.fsmonitor`, `core.pager`, `core.sshCommand`, `core.hooksPath`, `include.path`,
  `*.helper` and the like) is now G8 when the subcommand has no rule of its own, and so is a git command beside an
  assignment of `GIT_CONFIG_GLOBAL`, `GIT_DIR`, `GIT_SSH_COMMAND` or a pager/editor variable set to a command. That
  environment check reads the command text, because the parser's output is pinned (`p2.diff.parse`). The sdlc review
  workflow now names minified bundles and source maps to the security lane, so a change made only of them is reviewed
  instead of passing as "no changes" (`fix.sdlc.review.depsec` updated, ADR-037), and the videodb listener creates
  its files with mode 0600 and signals only a PID file the user owns (`fix_reg6-sec.jsonl`).
  Regression cases live in `scripts/hook_tests/fix_reg-<unit>.jsonl`, `fix_reg2-<unit>.jsonl`,
  `fix_reg3-<unit>.jsonl`, `fix_reg4-<unit>.jsonl`, `fix_reg5-<unit>.jsonl` and `fix_reg6-sec.jsonl`.
- Alternatives rejected: rewriting the public history (breaks every clone and pinned tag; user decision), keeping
  `-X theirs` with a post-merge diff report (a silent overwrite would still be pushed), one shared launcher in core
  (runguard must work without core installed).

## Configuration keys

Priority: environment variable, then `<act>/config.json`, then `rg_core.DEFAULTS`. Missing, broken or out-of-range
config falls back to the default or the clamped value and logs one ConfigWarning line per key and config content.

| key | default | allowed (clamped) | reason | set in |
|---|---|---|---|---|
| `RUNGUARD` | on | on, off | kill switch for the whole plugin | env |
| `RUNGUARD_GATE` | on | on, off | bypass for the gate alone | env |
| `RUNGUARD_BREAKER` / `breaker.mode` | observe | off, observe, block | observe by default (D7) | env, then config |
| `RUNGUARD_DIR` | `.act` | a plain directory name | avoid clashes with an existing `.act/` | env |
| `RUNGUARD_CHAIN` | on | on, off | switch for the call chain and `cache_hit` recording alone (ADR-017, ADR-018) | env |
| `RUNGUARD_COMPACT` | on | on, off | switch for the PreCompact summary output alone; the event line is still written (ADR-021) | env |
| `RUNGUARD_FREEZE` | on | on, off | switch for freeze alone: the edit hook freeze decision and gate `G9s` (ADR-025) | env |
| `RUNGUARD_CLAIMS` | on | on, off | switch for edit claims and `claim_conflict` alone (ADR-023) | env |
| `RUNGUARD_GATE_CWD` | on | on, off | off makes the gate ignore the hook input cwd and resolve from the root (ADR-028) | env |
| `RUNGUARD_REGISTRY` | on | on, off | switch for the session start comparison with `<act>/registry.json` alone (ADR-033) | env |
| `RUNGUARD_STOPFAIL` | on | on, off | switch for the StopFailure record alone (Phase 3 spike verdicts, S3-01) | env |
| `breaker.maxRetries` | 3 | 1 to 7 | one more than the default deliver cycle count of 2; 7 stays under the runtime 8 | config |
| `breaker.sameErrorThreshold` | 3 | 2 to 7 | same as maxRetries so repeated errors are not caught later than exhausted retries | config |
| `breaker.noProgressCycles` | 2 | 1 to 5 | the baseline is the run start, so the second Stop without edits reaches it | config |
| `breaker.maxConsecutiveBlocks` | 5 | 1 to 7 | runtime Stop limit 8 minus 3 for other Stop hooks; above 7 is clamped | config |
| `breaker.requiredSignals` | `["testsPass"]` | a subset of the 7 signals, 1 to 7 items | ADR-003; `uiTestsPass` only with `signals.uiCommands` (ADR-031) | config |
| `breaker.maxAgents` | 50 | 1 to 200 | snapshot size limit; 2.5 times the concurrent subagent limit of 20 | config |
| `record.summaryMaxChars` | 200 | 40 to 200 | event schema `maxLength` 200 is the ceiling; only lowering is allowed | config |
| `record.summaryMode` | masked | masked, verb | option for unknown positional secrets | config |
| `record.eventsMaxBytes` | 5242880 | 1024 to 52428800 | rotation size; about 12,000 events at 0.4 KB per line | config |
| `record.keepRuns` | 20 | 1 to 200 | runs kept per session | config |
| `record.keepSessions` | 20 | 1 to 200 | only session folders idle for more than 24 hours and outside the newest N are removed | config |
| `record.maxUnits` | 200 | 10 to 500 | snapshot size limit (about 80 KB with 200 units, 200 fingerprints, 50 agents; load plus dump about 1 ms) | config |
| `store.lockTimeoutMs` | 3000 | 100 to 6000 | fits in the 10 s hook timeout; on timeout the event spills, nothing is lost | config |
| `signals.buildCommands` / `signals.lintCommands` | `[]` | up to 10 regex strings of up to 200 characters; invalid ones are ignored with a warning | wiring user build and lint commands | config |
| `signals.uiCommands` | `[]` | up to 10 regex strings of up to 200 characters; invalid ones are ignored with a warning | wiring user UI test commands (exit code only; list, help, version and snapshot update runs do not count) | config |
| `gate.maxUnwrapDepth` | 2 | 1 to 3 | wrapper unwrapping depth; deeper input asks (G8) | config |
| `gate.allowPaths` | OS temp directories (`tempfile.gettempdir()`, `/tmp`, `/private/tmp`, `$TMPDIR`) | up to 20 absolute paths, added to the defaults; fatal or system directories are dropped with a warning | ADR-005 | config |
| `gate.ruleActions` | `{}` | keys G1o, G2o, G4 to G8, G10; values deny, ask, off | ADR-005; G0 to G3 are not accepted; G8 takes deny or ask, not off (ADR-014: off is ignored with a counted warning) | config |
| `gate.escalateAskModes` | `[]` | up to 8 permission mode names matching `^[A-Za-z]{1,32}$` | a G8 ask becomes deny when the hook input `permission_mode` is listed; it only tightens; trusted config only | config |
| `chain.warnDepth` | 3 | 1 to 10; out of range keeps the default with a warning | `depth_warn` above the recommended subagent depth of 3 (observation only) | config |
| `tokens.warnAt` | `null` | null or an integer of at least 1 | one `budget_warn` per run when the approximate subagent token total reaches it; null means no warning | config |
| `freeze.action` | deny | deny, ask; ask only from a trusted config (an untrusted ask keeps deny with the warning `untrusted.freeze.action`) | decision for an edit outside the frozen paths while `<act>/freeze.json` is active; edits inside the act directory are always denied | config |
| `freeze.strict` | `false` | true, false | turns the shell ask of G9s and G1p into deny while freeze is active; untrusted config may only set true | config |
| `claims.mode` | observe | observe, ask | observe records `claim_conflict` when another owner edited the same file within 120 s; ask also asks (stricter, so accepted without trust) | config |
| hook timeout | 10 s | - | same as core hooks | hooks.json |
| performance | per hook, (median - B) at most max(150 ms, 3 x (C - B)); (p95 - B) at most 400 ms as a warning | - | B = `python -c pass` start-up, C = start-up importing the allowed stdlib modules, both measured in the same run; 20 runs after 3 warm-up runs | test case file only |
| event line limit | 4096 bytes | fixed | one write | code constant |
| hook-errors.log limit | 1 MB | fixed | disk protection | code constant |

Performance criteria change only with the user's approval after a re-measurement on the failing machine; such a change
is recorded in this file as a design change.

### Project config trust boundary

`<act>/config.json` lives inside the project, so a cloned repository can ship one. Keys that can weaken the gate or
forge success signals are applied only when the user, outside the project, trusts that exact config content:
`gate.ruleActions`, `gate.allowPaths`, `gate.escalateAskModes`, `signals.buildCommands`, `signals.lintCommands`
and `signals.uiCommands`.
Other keys apply without trust.

- Trust sources: `RUNGUARD_TRUST_PROJECT_CONFIG=1` (any project config, this session), the config's sha256 in
  `RUNGUARD_TRUSTED_CONFIG`, or the sha256 on its own line in `~/.config/act/runguard-trusted.txt`.
- An untrusted config keeps its other keys; each dropped key is logged once as `untrusted.<key>` in `hook-errors.log`,
  and SessionStart shows one fixed line (`T_SESSION_UNTRUSTED`) with the count.
- Editing the config changes its sha256, so trust has to be given again.
- Reason: added during review (security lane) so that a repository cannot switch off gate rules or allow-list paths for
  whoever opens it. Implemented in `rg_core.config_trusted` and `rg_core.load_config`.

## Signal wiring

Signals are overwritten with the latest value inside a run; a new run starts with the six base signals at null; uiTestsPass appears only when observed.

| signal | source | extraction rule | Phase 1 default |
|---|---|---|---|
| testsPass | `sdlc:test` return `passed`, `sdlc:review` return `testsPass`, `sdlc:deliver` return `test.passed` | from a structured Workflow response: phase test gives `bool(passed)`, phase review with `testsPass` false gives false, the deliver shape gives `test.passed` | wired in code; inactive while Workflow responses are not structured (see the spike results) |
| unresolvedHigh | `sdlc:review` return `unresolvedHigh`, `sdlc:deliver` return `review.unresolvedHigh` | integer values only | same as testsPass |
| buildOk | `sdlc:implement` return `buildOk`, `sdlc:deliver` return `implementation.buildOk`, or a shell command matching `signals.buildCommands` | Workflow: boolean values; shell: PostToolUse gives true, PostToolUseFailure gives false | shell wiring when configured |
| lintOk | a shell command matching `signals.lintCommands` | same shell rule as buildOk | only when configured |
| checkRefs | `check_refs.py` without `--self-test` | last `[refcheck] ERROR n` in stdout (or in the error text on failure): 0 gives true, otherwise false; no match on PostToolUse leaves it unchanged, on failure gives false | wired |
| checkSkills | `check_skills.py` | same rule with `[skillcheck] ERROR n` | wired |
| uiTestsPass | a shell command matching `signals.uiCommands` | same shell rule as buildOk; a chain segment with `--list`, `--help`, `-h`, `--version`, `-u` or `--update-snapshots` does not count | only when configured |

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
| `WORKFLOW_RESULT_IN_NOTIFICATION` | `True` | Q-02, S2-04 | a background workflow result arrives inline in the `<task-notification>` prompt as `<result>`; S2-04 (result length and truncation) was not observed and is closed conservatively | signal values are read from the inline `<result>`; a truncated or non-JSON result leaves the unit to the abandoned rule (ADR-018) |
| `PRECOMPACT_STDOUT` | `True` | S2-02 | a manual compact fired PreCompact once and the hook's stdout appeared in the compact summary | the `compact` mode prints the fixed summary lines (ADR-021) |
| `EDIT_PRE_AGENT_ID` | `True` | S2-13 | a subagent Write PreToolUse carried `agent_id` equal to its SubagentStart `agent_id`; the main session Write carried none | claims owners are the subagent `agent_id`, or per session (`main:<sid12>`) for main session edits, so parallel subagents of one session can conflict (ADR-023) |

Corrections taken into the design after the spike (patch P1):

- A background task notification fires `UserPromptSubmit` with a prompt that starts with `<task-notification>`; it is
  recorded as `notify` and does not reset the turn. The `prompt_id`-based boundary was reviewed in Phase 2b and not
  adopted (ADR-019).
- Workflow results do not arrive in PostToolUse. They arrive as the inline `<result>` of the notification prompt;
  Phase 2b reads signal values from it (ADR-018).
- `python <missing file>` exits with 2, which the hook protocol treats as a block. The fail-open commands (recorder and
  breaker) end with ` || true`; the gate does not, so a missing gate script still fails closed.
- Phase 2 parentId: pair the caller `agent_id` of a `PreToolUse:Agent` with the next SubagentStart.

Phase 2b spikes (CLI 2.1.331, two `claude -p` runs with a throw-away probe plugin):

- S2-02 favourable: PreCompact stdout reaches the compact summary, so `PRECOMPACT_STDOUT` is True.
- S2-03 favourable: with three parallel Agent calls every PreToolUse:Agent was directly followed by its SubagentStart,
  and all shared one `prompt_id`; SubagentStart carries no `tool_use_id`. The ambiguous pairing rule stays
  (conservative).
- S2-04 deferred-conservative: not observed (see the `WORKFLOW_RESULT_IN_NOTIFICATION` row).
- S2-07 favourable: in `claude -p` a G8 ask became a permission denial; the observed `permission_mode` value was
  `default`. The README keeps the non-interactive warning and `gate.escalateAskModes` stays `[]` by default.

## Phase 2 spike verdicts

Phase 2c spikes (one `claude -p` run with a throw-away probe plugin outside the repository; the run evidence stays with
the local pipeline files, this table keeps its summary). Verdicts: favorable, unfavorable, unrunnable (with a reason:
no-cli, auth, timeout, noncompliant) or deferred-conservative. The evidence hash is the first 16 hex characters of the
sha256 of the cleaned probe dump.

| spike | date | claude version | runs | evidence hash | verdict | reason | caps and docs effect |
|---|---|---|---|---|---|---|---|
| S2-01 | 2026-12-02 | 2.1.331 | 0 | - | deferred-conservative | not run: unattended run, not approved | WorktreeCreate stays unregistered; rechecked in Phase 3, no worktree code change |
| S2-08 | 2026-12-01 | 2.1.331 | 1 | 5f1339d1a568b8f4 | unfavorable | - | only the exit-2 hook's message was shown when two hooks blocked one Write; the runguard message is the only basis (ADR-027), no caps change |
| S2-11 | 2026-12-02 | 2.1.331 | 0 | - | deferred-conservative | not run: unattended run, not approved | the Workflow worktree option is assumed absent; implement gets no worktree option |
| S2-13 | 2026-12-01 | 2.1.331 | 1 | 5f1339d1a568b8f4 | favorable | - | `EDIT_PRE_AGENT_ID` is True (ADR-023) |

## Phase 3 spike verdicts

Phase 3 spikes ran with a throw-away probe plugin outside the repository and an allow-listed environment (no inherited
`CLAUDE*` or `ANTHROPIC*` variables). The trigger was a request for a model that does not exist, so the API answered
with an error and no tokens were used; the four probe runs cost $0. The probe kept only key names, the event name, the
error code and text lengths. Columns, verdict words and the evidence hash rule are the same as in the Phase 2 table.
The two constants live in `plugins/runguard/hooks/rg_caps.py` as module constants outside the Spike results list.
The machine-readable verdicts are in `phase3-spike-verdicts.json` next to this file; the hook tests compare them with
the `rg_caps` constants and `FALLBACK.md`.

| spike | date | claude version | runs | evidence hash | verdict | reason | caps and docs effect |
|---|---|---|---|---|---|---|---|
| S3-01 | 2026-12-02 | 2.1.331 | 2 | 314dcc5c9284aad9 | favorable | - | both runs fired the StopFailure hook with `error` `model_not_found`; `STOPFAILURE_FIRES` is True and the recorder registers the hook (FALLBACK.md) |
| S3-02 | 2026-12-02 | 2.1.331 | 2 | 45440fbadcd00e24 | deferred-conservative | no interactive run was observed (unattended run) | `ENTRYPOINT_SIGNAL` is None; no automatic non-interactive detection is added, and `freeze.strict` is a config switch |
| S3-03 | 2026-12-02 | 2.1.331 | 0 | - | deferred-conservative | not run: unattended run, not approved | the tool restriction of the retro skill is advisory (sdlc README) |
| R19 | 2026-12-02 | 2.1.331 | 2 | 3d02c36b889f750a | favorable | - | tolerant: 2.1.322 and 2.1.331 both loaded a hooks file with an unknown event key and still recorded SessionStart; `plugin validate` warns about an unknown key and accepts StopFailure; older CLIs were not checked |

## Block mode

Block mode ships as an opt-in (`RUNGUARD_BREAKER=block`); observe stays the default (D7). `BLOCK_MODE_SHIPPABLE` is
`True`, so block requests are not demoted. If a later spike sets it to `False`, every block request is recorded as
`demoted` and this section states that block shipping is postponed.

A block from any other Stop hook also counts toward the runtime limit of 8 consecutive Stop blocks.

act keeps its own limit at 5 consecutive blocks (`breaker.maxConsecutiveBlocks`) so that 3 remain for other Stop
hooks, and never reads or raises the runtime block cap.

Making block the default is proposed in ADR-020 and waits for the user's switch criteria; until then observe counts
`would_block` decisions per run.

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
| PRD 16 | the original criterion extended the core `session_check` with a registry diff | the registry diff ships as a runguard SessionStart feature; the core session check is not extended (ADR-033) |
| AC-038-3 | "each line starts with missing, extra or version" conflicts with the `[runguard] registry` prefix counted by AC-038-2 | "starts with" means the first token after the prefix `[runguard] registry ` |
| AC-042-3 | the listed fields `rule` and `at` do not exist in v2 event lines, and events live under `sessions/*/runs/*/` | the retro skill reads `seq`, `ts`, `event` and `action` from `sessions/*/runs/*/events.jsonl`; `at` is `ts`, `rule` has no key; the limits are unchanged and `summary` is not read |
| AC-049-4 | the gate may import only `rg_shparse` (ADR-001, ADR-025), so it cannot call `rg_core.valid_path_str` | one canonical rule in `rg_core` and one gate copy tied by an equivalence test; inline `len(...) > 4096` checks stay at 0 |
| AC-044-4 | "the same decision" could mean the final ask or deny, which differs by hook context | the short-name predicate (`short` or `plain`) of `rg_scope` and the gate copy is equal; final decisions are checked per rule |
| AC-052-4 | the plugin taxonomy registry schema does not exist yet | excluded from the 3d exit criteria; a tripwire case fails when such a schema appears, and taxonomy AC-012-5 carries the superset check |

## Follow-ups (Phase 2)

- Cycle detection and parentId pairing (REQ-015): done in Phase 2b as REQ-009 and REQ-010 (ADR-017).
- Signal extraction from the inline `<result>` of workflow notifications: done in Phase 2b as REQ-011 (ADR-018).
- `prompt_id`-based turn boundary review: done in Phase 2b as REQ-012; the prompt boundary stays (ADR-019).
- Lowering the recommended subagent depth to 2 if the pilot shows a cost problem: deferred; `chain.warnDepth` (REQ-010)
  records deeper calls in the meantime.
- Explicit `tools` for the six agents without a declaration if delegation is observed: deferred until delegation is
  observed.
- Decisions D4 and D5 before the Phase 2 design: decided in Phase 2d (REQ-025, REQ-026; ADR-029, ADR-030).

## Follow-ups (Phase 3)

Phase 2 review findings of low severity that Phase 3 leaves as they are on purpose. Each line names its source
(review of phase 2a, 2b or 2c, finding number) and the reason. Over-asks point in the safe direction; costs stay
inside the measured limits; harness duplication does not reach users.

- 2a #6 unknown long options of `node`, `perl` and `ruby` get the G8 ask: not fixed (safe-direction over-ask).
- 2a #7 trailing arguments of a piped `node` script get the G8 ask: not fixed (safe-direction over-ask).
- 2a #11 one interpreter segment is parsed twice: not fixed (cost inside the gate time limit, no wrong decision).
- 2a #13 the `_mod` import helper is repeated in five harness files: not fixed (harness only).
- 2b #9 a background agent is recorded as done when it starts: not fixed (the record feeds `cache_hit` only).
- 2b #10 `python -m pytest -c <file>` gets the G8 ask: not fixed (safe-direction over-ask).
- 2b #18 the section helper is repeated in `p2_docs_b.jsonl` cases: not fixed (harness only).
- 2c #5 a positional path of PowerShell `Set-Content` is asked as a write target: not fixed (safe-direction over-ask).
- 2c #6 `[[ a > b ]]` is parsed as a redirect: not fixed (safe-direction over-ask).
- 2c #7 the PostToolUse snapshot costs about 3.5 ms: not fixed (inside the hook time limit).
- 2c #13 the `workspace.rel` pattern is not RE2 compatible: not changed; the portability note is in ADR-032.
