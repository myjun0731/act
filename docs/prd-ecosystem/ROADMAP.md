# Roadmap

Phase plan for the PRD ecosystem work and the selection table for outside sources. Phase 1 is being implemented; Phase
2 and 3 are structure only and get their own design before work starts. Decisions are in [DECISIONS.md](DECISIONS.md).

## Phases

| phase | content | PRD items |
|---|---|---|
| 1 | 1a-0 spike and caps; 1a state schema, recorder, masking, test harness; 1b PreToolUse safety gate; 1c Stop/SubagentStop circuit breaker (observe by default) and signal wiring; 1d layering conventions, handoff contract, nesting pilot | 01-08, 10, 11, minimal 17 |
| 2 | recorder: parentId and depth from SubagentStart pairing, call-chain cycle detection | 12, REQ-015 |
| 2 | recorder: PreCompact summary mode, token approximation fields (state v1 to v2) | 13 |
| 2 | recorder: input-hash cache key (completed unit with the same hash points to existing artifacts) | 14 |
| 2 | gate: G9 edit-scope freeze (adds Edit tools to PreToolUse; overlap with the core secrets guard to be re-analysed) | 15 |
| 2 | worktree rollback (WorktreeCreate/Remove), worktree option for implement | 09, 15 |
| 2 | wider masking (handoff artifacts), review of block mode as default | 17, 07 |
| 2 | QA automation and visual regression (D4, D5); runguard gets one signals adapter only | REQ-016, REQ-017 |
| 2 | workflow result signals from notification output files; `prompt_id` turn boundary review | 08 |
| 3 | session: registry diff health check (the core session check is not extended) | 16 |
| 3 | recorder: StopFailure record and fallback policy document | 18 |
| 3 | optional HITL gate templates, retrospective skill (concept from gstack retro, no edits without approval) | 19, 20 |
| excluded | moving the deliver verdict into hooks (D1), token budget enforcement in Phase 1 | - |

Phase 1 also excludes: worktree auto rollback, testland adoption (D4 is decided before the Phase 2 design), visual
regression, porting gstack text, retrospective automation.

## Selection table

Source: the grade tables of gstack and testland in the input documents, filtered by PRD relevance and by overlap with
existing act skills (F18). Repositories are pinned to the commits below; before any text is ported, the original is
re-checked at that commit (Phase 2, AC-018-3). Rows are kept one to one with the analysis.

| item | repo | commit | grade | handling | phase |
|---|---|---|---|---|---|
| gstack careful, guard | garrytan/gstack | 0b7af8a | A | concept reference | 1 |
| gstack runaway-stopper | garrytan/gstack | 0b7af8a | A | concept reference | 1 |
| gstack build-check | garrytan/gstack | 0b7af8a | A | concept reference | 1 |
| gstack freeze, unfreeze | garrytan/gstack | 0b7af8a | A | port | 2 |
| gstack context-save, context-restore | garrytan/gstack | 0b7af8a | A | deferred | 2 |
| gstack retro | garrytan/gstack | 0b7af8a | A | port | 3 |
| gstack plan-eng-review, office-hours | garrytan/gstack | 0b7af8a | A | port | 3 |
| gstack autoplan | garrytan/gstack | 0b7af8a | A | deferred | - |
| gstack learn, spec, qa, qa-only, review, ship, benchmark, canary | garrytan/gstack | 0b7af8a | A/B | excluded | - |
| gstack `/.` | garrytan/gstack | 0b7af8a | B | excluded | - |
| gstack other B (19), C (12), D (14) | garrytan/gstack | 0b7af8a | B/C/D | out of scope | - |
| testland qa-web-e2e, qa-visual-regression, qa-accessibility | testland | 3f673f05 | A | port | 2 |
| testland qa-process | testland | 3f673f05 | A | concept reference | 3 |
| testland qa-test-data-privacy | testland | 3f673f05 | B | concept reference | 2 |
| testland qa-flake-triage | testland | 3f673f05 | A | port | 2 |
| testland other A (25), B (30), C (7), R (11) | testland | 3f673f05 | A/B/C/R | out of scope | - |
| agent-browser (Apache-2.0) | agent-browser | 3f43a2a | - | port | 3 (optional) |

Notes per row, in table order:

- careful, guard: re-implemented as the PreToolUse safety gate; no text copied, source credited (PRD 10).
- runaway-stopper: idea only, for the Stop/SubagentStop circuit breaker, without its host-specific parts (PRD 07).
- build-check: idea only, for exit-criteria signal wiring (PRD 08).
- freeze, unfreeze: edit-scope limits in PreToolUse (PRD 15).
- context-save, context-restore: overlaps SessionStart resume; decided after a Phase 2 comparison (PRD 11).
- retro: retrospective skill combined with growth-log and rules-distill (PRD 20).
- plan-eng-review, office-hours: candidates for optional HITL gate templates (PRD 19).
- autoplan: same axis as the sdlc pipeline; on hold (PRD 07/08).
- learn, spec, qa, qa-only, review, ship, benchmark, canary: duplicates of existing act skills (F18), excluded.
- `/.`: a router, excluded.
- other gstack entries: outside this roadmap; reviewed separately.
- qa-web-e2e, qa-visual-regression, qa-accessibility: brought in by the D4 method, with a document separating their role
  from dev-toolkit `e2e-testing` and `browser-qa` (W3).
- qa-process: smoke gate and definition of done as input to the gate definitions of PRD 08.
- qa-test-data-privacy: input to the masking rules (PRD 17).
- qa-flake-triage: flaky management for visual regression (W3).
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
