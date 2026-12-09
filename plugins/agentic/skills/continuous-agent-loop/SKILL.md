---
name: continuous-agent-loop
description: Patterns for continuous autonomous agent loops with quality gates, evals, and recovery controls. Use when running an agent loop that must self-check, gate on evals, and recover from failures.
metadata:
  origin: ECC
---

# Continuous Agent Loop

This is the canonical loop skill. `autonomous-loops` is kept for compatibility and holds the detailed pattern write-ups.

## Loop Selection Flow

```text
Start
  |
  +-- Need strict CI/PR control? -- yes --> continuous-pr
  |
  +-- Need RFC decomposition? -- yes --> rfc-dag
  |
  +-- Need exploratory parallel generation? -- yes --> infinite
  |
  +-- default --> sequential
```

Pattern details are sections of `autonomous-loops`: sequential = 1. Sequential Pipeline, infinite = 2. Infinite
Agentic Loop, continuous-pr = 3. Continuous Claude PR Loop, rfc-dag = 5. Ralphinho / RFC-Driven DAG Orchestration
(see also `ralphinho-rfc-pipeline`).

## Combined Pattern

Recommended production stack:
1. RFC decomposition (`ralphinho-rfc-pipeline`)
2. quality gates ((if the dev-toolkit plugin is installed) `review:plankton-code-quality` + build/test/lint checks)
3. eval loop (`eval-harness`)
4. session persistence (checkpoint files in the repo that survive context compaction)
5. observation masking for runs of dozens of tool calls (`agent-harness-construction`, Observation Lifecycle)

## Failure Modes

- loop churn without measurable progress
- repeated retries with same root cause
- merge queue stalls
- cost drift from unbounded escalation

## Recovery

- freeze loop
- audit the loop's harness configuration (prompts, tools, gates)
- reduce scope to failing unit
- replay with explicit acceptance criteria
