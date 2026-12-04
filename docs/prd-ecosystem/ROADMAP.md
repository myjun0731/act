# Roadmap

Phase plan for the PRD ecosystem work and the selection table for outside sources. Phase 1 is done. Phase 2 is split
into 2a (gate threat model, runguard 0.2.0), 2b (observation, runguard 0.3.0), 2c (scope limits, runguard 0.4.0) and
2d (QA); each part gets its own design before work starts. Phase 3 (runguard 0.6.0, sdlc 0.7.0) adds the session
registry diff, the StopFailure record and fallback policy, freeze strict mode, 8.3 short names, the HITL gate template
and the retro skill. Decisions are in [DECISIONS.md](DECISIONS.md).

Status values: `done` (shipped), `partial` (part shipped, the rest planned or deferred), `planned` (scheduled for a later
Phase 2 part or for Phase 3), `deferred` (not scheduled).

## Phases

| phase | content | PRD items | status |
|---|---|---|---|
| 1 | 1a-0 spike and caps; 1a state schema, recorder, masking, test harness; 1b PreToolUse safety gate; 1c Stop/SubagentStop circuit breaker (observe by default) and signal wiring; 1d layering conventions, handoff contract, nesting pilot | 01-08, 10, 11, minimal 17 | done |
| 2 | recorder: parentId and depth from SubagentStart pairing, call-chain cycle detection (2b, observation only, ADR-017) | 12, REQ-015 | done |
| 2 | recorder: PreCompact summary mode, token approximation fields (state v1 to v2) (2b, ADR-015, ADR-021) | 13 | done |
| 2 | recorder: input-hash cache key; 2b records `cache_hit` only (ADR-018), pointing to existing artifacts is deferred (Phase 4 candidate) | 14 | partial |
| 2 | gate: G9 edit-scope freeze through a separate edit hook (`edit.py`), shell writes ask under freeze (`G9s`), protected paths (`G1p`), cwd-based gate paths; the core secrets guard keeps secret files (2c, ADR-024, ADR-025, ADR-027, ADR-028) | 15 | done |
| 2 | edit claims: per-file owner records and `claim_conflict` observation, per-subagent owners (2c, ADR-023, S2-13) | 15 | done |
| 2 | worktree rollback: worktree records and a read-only rollback plan (`/runguard:rollback`) are done; WorktreeCreate stays unregistered and implement gets no worktree option (S2-01, S2-11 deferred-conservative, not run again in Phase 3) (2c, ADR-024) | 09, 15 | partial |
| 2 | wider masking (2a; handoff artifact detection in 2b), review of block mode as default (ADR-020 proposed) | 17, 07 | partial |
| 2 | QA automation and visual regression (D4, D5): opt-in `qa` plugin with an install guide, baseline policy, gate rule G10 and the `uiTestsPass` signal; testland ports wait for D4 (a) (2d, ADR-029, ADR-030, ADR-031) | REQ-016, REQ-017 | partial |
| 3 | freeze strict mode: shell write and protected path asks become deny in non-interactive runs without per-mode config; shipped as the opt-in `freeze.strict` switch (default false), which denies G9s and G1p while freeze is active whatever the mode; no automatic non-interactive detection (S3-02 deferred-conservative) (3c) | 15 | done |
| 3 | gate: Windows 8.3 short names (`CLAUDE~1`) in protected and frozen paths ask (G1p, G9s, G9) instead of being resolved; the gate stays lexical (3c) | 15 | done |
| 2 | workflow result signals from the inline `<result>` of the notification prompt; `prompt_id` turn boundary review (2b, ADR-018, ADR-019) | 08 | done |
| 3 | session: registry diff health check (the core session check is not extended); opt-in `<act>/registry.json` compared at session start (3d, ADR-033) | 16 | done |
| 3 | recorder: StopFailure record and fallback policy document; the hook is registered after S3-01 was favorable ([FALLBACK.md](FALLBACK.md)) (3b) | 18 | done |
| 3 | optional HITL gate templates, retrospective skill (no edits without approval); `pipeline/hitl-gate.md` and `/sdlc:retro` in sdlc (provisional placement, ADR-034); the tool restriction is advisory (S3-03 not run) (3e) | 19, 20 | done |
| excluded | moving the deliver verdict into hooks (D1), token budget enforcement in Phase 1 | - | - |

Phase 1 also excludes: worktree auto rollback, testland adoption (D4 is decided before the Phase 2 design), visual
regression, porting outside text, retrospective automation.

## Selection table

Source: the grade tables of gstack and testland in the input documents, filtered by PRD relevance and by overlap with
existing act skills (F18). Repositories are pinned to the commits below; before any text is ported, the original is
re-checked at that commit (Phase 2, AC-018-3). Rows are kept one to one with the analysis.

| item | repo | commit | grade | handling | phase |
|---|---|---|---|---|---|
| gstack careful, guard | garrytan/gstack | 0b7af8a | A | concept reference | 1 |
| gstack runaway-stopper | garrytan/gstack | 0b7af8a | A | concept reference | 1 |
| gstack build-check | garrytan/gstack | 0b7af8a | A | concept reference | 1 |
| gstack freeze, unfreeze | garrytan/gstack | 0b7af8a | A | concept reference | 2 |
| gstack context-save, context-restore | garrytan/gstack | 0b7af8a | A | deferred | 2 |
| gstack retro | garrytan/gstack | 0b7af8a | A | concept reference | 3 |
| gstack plan-eng-review, office-hours | garrytan/gstack | 0b7af8a | A | concept reference | 3 |
| gstack autoplan | garrytan/gstack | 0b7af8a | A | deferred | - |
| gstack learn, spec, qa, qa-only, review, ship, benchmark, canary | garrytan/gstack | 0b7af8a | A/B | excluded | - |
| gstack `/.` | garrytan/gstack | 0b7af8a | B | excluded | - |
| gstack other B (19), C (12), D (14) | garrytan/gstack | 0b7af8a | B/C/D | out of scope | - |
| testland qa-web-e2e, qa-visual-regression, qa-accessibility | testland | 3f673f05 | A | deferred | 2 |
| testland qa-process | testland | 3f673f05 | A | concept reference | 3 |
| testland qa-test-data-privacy | testland | 3f673f05 | B | concept reference | 2 |
| testland qa-flake-triage | testland | 3f673f05 | A | deferred | 2 |
| testland other A (25), B (30), C (7), R (11) | testland | 3f673f05 | A/B/C/R | out of scope | - |
| agent-browser (Apache-2.0) | agent-browser | 3f43a2a | - | port | 3 (optional) |

Notes per row, in table order:

- careful, guard: re-implemented as the PreToolUse safety gate; no text copied, source credited (PRD 10).
- runaway-stopper: idea only, for the Stop/SubagentStop circuit breaker, without its host-specific parts (PRD 07).
- build-check: idea only, for exit-criteria signal wiring (PRD 08).
- freeze, unfreeze: edit-scope limits in PreToolUse (PRD 15).
- context-save, context-restore: overlaps SessionStart resume; decided after a Phase 2 comparison (PRD 11).
  Phase 2b added the PreCompact summary (REQ-014, ADR-021) but made no comparison; the row stays deferred.
- retro: retrospective skill combined with growth-log and rules-distill (PRD 20). Phase 3: `/sdlc:retro` uses the
  concept only; no text was ported (sdlc ATTRIBUTION).
- plan-eng-review, office-hours: candidates for optional HITL gate templates (PRD 19). Phase 3: the gate concept
  informs `pipeline/hitl-gate.md`; no text was ported (sdlc ATTRIBUTION, ADR-034).
- autoplan: same axis as the sdlc pipeline; on hold (PRD 07/08).
- learn, spec, qa, qa-only, review, ship, benchmark, canary: duplicates of existing act skills (F18), excluded.
- `/.`: a router; the port stays excluded, but the exclusion of a router is corrected by ADR-036: act ships its own
  opt-in router `core:route` (plugin taxonomy).
- other gstack entries: outside this roadmap; reviewed separately.
- qa-web-e2e, qa-visual-regression, qa-accessibility: brought in by the D4 method, with a document separating their role
  from dev-toolkit `e2e-testing` and `browser-qa` (W3). Phase 2d: D4 = (d) install guide; `plugins/qa` lists the
  install lines and the role table; a port waits for D4 (a) (ADR-029).
- qa-process: smoke gate and definition of done as input to the gate definitions of PRD 08.
  Unchanged in Phase 2 (phase 3).
- qa-test-data-privacy: input to the masking rules (PRD 17). Phase 2a widened masking (REQ-007) without porting its
  text; concept reference stays.
- qa-flake-triage: flaky management for visual regression (W3). Phase 2d: the
  flaky policy in `plugins/qa/docs/visual-baseline.md` (REQ-026) sets its own numbers; a port waits for D4 (a).
- other testland entries: out of scope; the R bundle qa-role-frontend is an install-unit candidate if D4 = (a).
- agent-browser: a driver stub skill only; the CLI is installed by the user (no grade in the input; licence Apache-2.0).

## D4 and D5 decision conditions

- D4 (testland adoption): (a) marketplace dependency when the Q-04 spike shows that an allowlist entry plus a pinned
  dependency installs and updates, the Q-07 source counts are confirmed and the user approves widening the allowlist;
  (b) pinned-SHA vendoring when (a) fails or upstream changes often and the licence is MIT; (c) selective copy when 3
  skills or fewer are needed and an MIT notice is possible; (d) install guide only when licence or origin cannot be
  confirmed or all three cost too much.
- D5 (visual regression baselines): (b) Playwright snapshots committed in the target repository by default; (c) CI
  artifacts when the target repository has an artifact store; (a) a hosted service only when the user approves who
  holds the keys and the cost. Invariant: the act repository holds no image baselines.
- Outcome (Phase 2d, ADR-029, ADR-030): D4 = (d) install guide, (a) deferred until S2-05 and user approval; D5 =
  (b) by default, (c) and (a) as conditioned above.
