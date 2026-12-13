# agentic

에이전트와 LLM 애플리케이션을 설계하고 점검할 때 쓰는 스킬 모음이다. 아키텍처 감사, 벤치마크 최적화, MCP 서버 개발(mcp-builder)부터 멀티에이전트·병렬 오케스트레이션과 자율 루프 설계(parallel-execution-optimizer, agentic-os, loop-design-check 등)까지 다룬다. 에이전트 보안 하드닝(agent-security-hardening)은 3.0.0부터 `security` 플러그인에 있다.

```
claude plugin install agentic@act
```

- allinone에 포함된다. allinone을 설치하면 함께 설치된다.
- 포함된 제3자 자료의 라이선스 고지는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)(Apache-2.0, mcp-builder), 출처와 항목별 변경 기록은 [ATTRIBUTION.md](ATTRIBUTION.md)(ECC 등 MIT)에 있다.

## 이전 위치

3.0.0 플러그인 재편으로 이 플러그인에 들어오고 나간 요소의 옛 호출명과 새 호출명이다. 아래 두 표는 생성기가 채우므로 손으로 고치지 않는다.

- 들어옴: `mcp-builder` 스킬(dev-toolkit에서). 고지는 THIRD_PARTY_NOTICES.md로 함께 옮겼다.
- 나감: `agent-security-hardening` 스킬(`security` 플러그인으로). 보안 역할을 한 플러그인에 모으기 위해서다. 그 스킬을 계속 쓰려면 `claude plugin install security@act`로 security를 설치한다.

들어온 요소:

<!-- gen:moved-in -->
| 종류 | 이전 호출명 | 새 호출명 |
|---|---|---|
| skill | `dev-toolkit:mcp-builder` | `agentic:mcp-builder` |
<!-- /gen:moved-in -->

나간 요소:

<!-- gen:moved-out -->
| 종류 | 이전 호출명 | 새 호출명 |
|---|---|---|
| skill | `agentic:agent-security-hardening` | `security:agent-security-hardening` |
<!-- /gen:moved-out -->

## 구성

<!-- inventory:begin -->
### 스킬 (43)

| 스킬 | 설명 |
|---|---|
| `agent-architecture-audit` | Full-stack diagnostic for agent and LLM apps — audits the 12-layer agent stack for wrapper regression, memory pollution, tool discipline failures, hi… |
| `agent-eval` | Head-to-head evaluation of Claude Code configurations (model, effort, plugins, skills, CLAUDE.md variants) on your own tasks, with pass rate, cost and time. |
| `agent-harness-construction` | Design and optimize AI agent action spaces, tool definitions, and observation formatting, including CodeAct and observation masking. |
| `agent-introspection-debugging` | Structured self-debugging workflow for AI agent failures using capture, diagnosis, contained recovery, and introspection reports. |
| `agent-payment-x402` | Add x402 payment execution to AI agents with per-task budgets, spending controls, and non-custodial wallets on Base (agentwallet-sdk), X Layer (OKX A… |
| `agent-runtime-gateway-smoke-test` | Verify a local agent API, temporary gateway tunnel, and remote sandbox callback with a tool-free task, then restore the original app connection. |
| `agent-self-evaluation` | Self-rates a completed task's output on 5 axes — accuracy, completeness, clarity, actionability, conciseness — with concrete evidence per criterion. |
| `agentic-engineering` | Operate as an agentic engineer using eval-first execution, decomposition, and cost-aware model routing. |
| `agentic-os` | Build persistent multi-agent operating systems on Claude Code — kernel architecture, specialist agents, slash commands, file-based memory, scheduled … |
| `ai-first-engineering` | Engineering operating model for teams where AI agents generate a large share of implementation output. |
| `autonomous-loops` | Patterns and architectures for autonomous Claude Code loops, from simple sequential pipelines to RFC-driven multi-agent DAG systems, with the one dec… |
| `benchmark-optimization-loop` | Turn an improvement goal into a bounded benchmark-guided loop: success criteria and hard constraints, a baseline, one-hypothesis variants, and the be… |
| `blackboard-coordination` | Coordinate several agents through a shared blackboard file instead of a supervisor that relays summaries. |
| `blueprint` | Turn a one-line objective into a step-by-step construction plan for multi-session, multi-agent engineering projects, with one-PR-sized steps, context… |
| `context-budget` | Routes live context checks to Claude Code's /context, /usage and /skill-doctor (or status line context_window fields) without scanning files, and run… |
| `continuous-agent-loop` | Patterns for continuous autonomous agent loops with quality gates, evals, and recovery controls. |
| `cost-aware-llm-pipeline` | Cost optimization patterns for LLM API usage — model routing by task complexity, budget tracking, retry logic, and prompt caching. |
| `council` | Convene a four-voice council for ambiguous decisions, tradeoffs, and go/no-go calls. |
| `council-multi-model` | Add one optional external Codex critique after the council has produced a decision draft, with explicit consent before sending it to OpenAI. |
| `data-scraper-agent` | Build a scheduled AI data collection agent for any public source (jobs, prices, news). |
| `dev-team` | Simulate a collaborative dev team session where role-based personas (PM, Architect, Developer, QA) respond to the same problem together in one sessio… |
| `dmux-workflows` | Parallel Claude Code sessions with dmux (a tmux pane manager that gives each pane its own git worktree), compared with Claude Code's native options - worktree sessions, worktree subagents, background sessions and agent teams. |
| `dynamic-workflow-mode` | Design task-local harnesses, eval gates, and reusable skill extraction for adaptive agent harnesses (not Claude Code's built-in dynamic workflows runtime). |
| `enterprise-agent-ops` | Operational controls for long-lived or cloud-hosted agent systems — lifecycle, observability, least-privilege scopes, kill switches, and rollout/roll… |
| `eval-harness` | Eval-driven development (EDD) framework for AI coding sessions — define capability and regression evals before coding and track pass@k reliability. |
| `gan-style-harness` | GAN-inspired Generator-Evaluator agent harness for building high-quality applications autonomously. |
| `hookify-rules` | Create and configure hookify rules — markdown files with YAML frontmatter that match bash, file, prompt, or stop events and warn or block. |
| `iterative-retrieval` | Pattern for progressively refining context retrieval to solve the subagent context problem. |
| `lats-tree-search` | Language Agent Tree Search (LATS): explore candidate actions as a tree, score them, and backtrack from dead ends with recorded lessons instead of rep… |
| `loop-design-check` | Design a goal-oriented agent loop or review one for failure modes: spinning, Goodhart-gaming the verifier, or running a wrong answer to completion. |
| `mcp-builder` | Guide for creating high-quality MCP (Model Context Protocol) servers that enable LLMs to interact with external services through well-designed tools. |
| `parallel-execution-optimizer` | Speed up a task by turning it into a dependency graph of parallel lanes or LLMCompiler tool DAGs with speculative reads, batched checks, isolated wri… |
| `prompt-caching-strategy` | Restructure LLM prompts so provider prompt caching (Anthropic, OpenAI and others) hits more often, cutting API cost and latency. |
| `ralphinho-rfc-pipeline` | Split an RFC into a multi-agent execution DAG — work units with dependencies, acceptance tests and a complexity tier that sets their stages (research… |
| `recursive-decision-ledger` | Run repeated rollouts ("Prime Gauss" style recursive prompting) with an append-only decision ledger and gates that never auto-approve trading, deploy… |
| `regex-vs-llm-structured-text` | Decision framework for parsing structured text (forms, invoices, receipts, tables) with a regex-first pipeline, a confidence scorer, and an LLM valid… |
| `rules-distill` | Scan skills to extract cross-cutting principles and distill them into rules — append, revise, or create new rule files. |
| `santa-method` | Multi-agent adversarial verification: two independent reviewers with the same rubric must both pass before output ships, with a fix-and-re-review loo… |
| `skill-comply` | Visualize whether skills, rules, and agent definitions are actually followed — generates scenarios at 3 strictness levels, runs agents, and reports c… |
| `skill-host-compat` | Read-only Claude Code compatibility check for a skill - frontmatter fields, name, listing length, substitutions, location/precedence, invocation flags, context fork and plugin namespacing. |
| `team-agent-orchestration` | Run team-based orchestration for Claude Code squads (named subagents, agent teams, worktree sessions) with owned work items, agent Kanban state, bran… |
| `team-builder` | Interactive picker that discovers agent personas, lets the user select up to five, dispatches them in parallel on one task, and synthesizes agreement… |
| `token-budget-advisor` | Offer a choice of response depth (25%/50%/75%/100%) with token estimates, then answer at that level. |
<!-- inventory:end -->
