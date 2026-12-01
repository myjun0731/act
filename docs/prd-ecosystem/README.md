# PRD ecosystem documents

Public, English copies of the settled decisions, conventions and data contracts for the PRD ecosystem work (hook layer,
layering conventions, handoff contract). Working documents stay in the local `.sdlc/` folder and are not published.

## Documents

| document | content |
|---|---|
| [DECISIONS.md](DECISIONS.md) | decisions D1 to D10, ADR-001 to ADR-011, configuration keys, signal wiring, spike results, block mode, redefined acceptance criteria |
| [LAYERING.md](LAYERING.md) | layer call permission table, isolation rule, parallelism limits, model policy, depth, agents without a tools declaration |
| [HANDOFF.md](HANDOFF.md) | handoff contract between layers and the mapping from sdlc leaf workflow returns |
| [ROADMAP.md](ROADMAP.md) | Phase 1 to 3 plan, selection table for outside sources, D4 and D5 decision conditions |

## Schemas

All schemas are JSON Schema draft 2020-12 and use only keywords that the act test harness validates.

| schema | describes | examples |
|---|---|---|
| [schemas/state.schema.json](schemas/state.schema.json) | per-session `state.json` snapshot under `.act/sessions/<sk>/` | [state-running.json](examples/state-running.json), [state-escalated.json](examples/state-escalated.json), [state-invalid-missing-run.json](examples/state-invalid-missing-run.json) (must fail) |
| [schemas/event.schema.json](schemas/event.schema.json) | one line of the append-only `events.jsonl` | [event-post.json](examples/event-post.json), [event-breaker.json](examples/event-breaker.json) |
| [schemas/handoff.schema.json](schemas/handoff.schema.json) | handoff returned by a unit to its caller | [handoff-implement.json](examples/handoff-implement.json), [handoff-test.json](examples/handoff-test.json), [handoff-review.json](examples/handoff-review.json) |

## Checks

`python scripts/test_hooks.py -k docs` checks these documents (tables, required sentences, agreement with
`plugins/runguard/hooks/rg_caps.py` and with the agent frontmatter, working links, English only).
