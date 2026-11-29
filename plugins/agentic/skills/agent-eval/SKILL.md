---
name: agent-eval
description: Head-to-head comparison of coding agents (Claude Code, Aider, or a custom adapter) on custom tasks with pass rate, cost, time, and consistency metrics. Use when choosing between coding agents, or when a change to an agent setup needs measured pass rate, cost, and time rather than an impression.
license: MIT
metadata:
  origin: ECC
---

# Agent Eval Skill

A lightweight CLI tool for comparing coding agents head-to-head on reproducible tasks. Every "which coding agent is best?" comparison runs on vibes — this tool systematizes it.

## When to Activate

- Comparing coding agents (Claude Code, Aider, or a custom `AgentAdapter`) on your own codebase
- Measuring agent performance before adopting a new tool or model
- Running regression checks when an agent updates its model or tooling
- Producing data-backed agent selection decisions for a team

## Installation

> **Note:** Install agent-eval from its repository after reviewing the source.

## Core Concepts

### YAML Task Definitions

One YAML file holds a suite: a `name` and a `tasks` list. Each task has an `id`, a `description` (the prompt given to the agent), a `repo`, and a `test_cmd` that judges success by exit code:

```yaml
name: "Retry work"
tasks:
  - id: add-retry-logic
    description: |
      Add exponential backoff retry to all HTTP requests in src/http_client.py.
      Max 3 retries. Initial delay 1s, max delay 30s.
    repo: "./my-project"
    ref: "abc1234"          # git ref for the worktree (default HEAD); pin it for reproducibility
    test_cmd: "pytest tests/test_http_client.py -v"
    timeout_seconds: 300
    tags: [python, http]
```

### Git Worktree Isolation

Each agent run gets its own detached git worktree at `ref` — no Docker required. Agents cannot interfere with each other or corrupt the base repo.

### Metrics Collected

| Metric | What It Measures |
|--------|-----------------|
| Pass rate | Did `test_cmd` exit 0? |
| Cost | API spend per task (when the adapter reports it) |
| Time | Wall-clock seconds to completion |
| Consistency | Agreement across repeated runs |

## Workflow

### 1. Define Tasks

Write the suite file (see template above), for example `tasks.yaml`.

### 2. Run Agents

```bash
agent-eval list-agents    # available adapters (claude-code, aider, ...)
agent-eval run --tasks tasks.yaml --agents claude-code,aider --runs 3 --output report.json
```

Each run:
1. Creates a fresh git worktree from `ref`
2. Hands the task description to the agent
3. Runs `test_cmd` in the worktree
4. Records pass/fail, cost, and time

### 3. Compare Results

```bash
agent-eval report --input report.json
```

The report prints one row per agent with pass rate, average time, average cost and consistency, plus the best, fastest and cheapest agent.

## Judging

Only `test_cmd` is enforced: exit code 0 is a pass. Use any deterministic command (tests, build, a grep):

```yaml
    test_cmd: "npm run build && npm test"
```

A task can also set `judge_prompt`, but LLM-as-judge is not implemented yet: a task with only `judge_prompt` (or no criteria) is recorded as passed. Always give each task a `test_cmd`.

## Best Practices

- **Start with 3-5 tasks** that represent your real workload, not toy examples
- **Run at least 3 trials** per agent to capture variance — agents are non-deterministic
- **Pin the commit** (`ref`) in your task YAML so results are reproducible across days/weeks
- **Include at least one deterministic judge** (tests, build) per task — LLM judges add noise
- **Track cost alongside pass rate** — a 95% agent at 10x the cost may not be the right choice
- **Version your task definitions** — they are test fixtures, treat them as code

## Links

- Repository: [github.com/joaquinhuigomez/agent-eval](https://github.com/joaquinhuigomez/agent-eval)
