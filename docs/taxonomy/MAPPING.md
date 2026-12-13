# 요소 배치 표 (MAPPING)

생성물이다. 손으로 고치지 않는다. 원천은 `docs/taxonomy/mapping.json`, 다시 만들기는 `python scripts/gen_taxonomy.py --write --target mapping_md`.

행 441개, 이동하는 요소 99개. 키는 (현재, 종류, 이름)이다. 종류: S skill, A agent, W workflow, C command, 나머지는 비요소다.

| 현재 | 종류 | 이름 | 제안 | 규칙 | 이유 | tags | adr |
|---|---|---|---|---|---|---|---|
| agentic | S | `agent-architecture-audit` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `agent-eval` | agentic | R2 | 에이전트 평가(R2>R3 시험) | qa | - |
| agentic | S | `agent-harness-construction` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `agent-introspection-debugging` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `agent-payment-x402` | agentic | R2 | 에이전트 결제 통제(보안은 부차) | security | - |
| agentic | S | `agent-runtime-gateway-smoke-test` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `agent-security-hardening` | security | R2 | 보안>에이전트 우선 | agentic | - |
| agentic | S | `agent-self-evaluation` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `agentic-engineering` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `agentic-os` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `ai-first-engineering` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `autonomous-loops` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `benchmark-optimization-loop` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `blackboard-coordination` | agentic | R2 | 다중 에이전트 조율 방법(R2>R3 분석) | research | ADR-T11 |
| agentic | S | `blueprint` | agentic | R2 | 다중 에이전트 작업 계획(R2>R3 설계) | arch | - |
| agentic | S | `context-budget` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `continuous-agent-loop` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `cost-aware-llm-pipeline` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `council` | agentic | R2 | 다중 관점 의사결정 방법 | arch | - |
| agentic | S | `council-multi-model` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `data-scraper-agent` | agentic | R2 | 에이전트 구축(수집 대상은 부차) | data | - |
| agentic | S | `dev-team` | agentic | R2 | 역할 페르소나 시뮬레이션 | - | - |
| agentic | S | `dmux-workflows` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `dynamic-workflow-mode` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `enterprise-agent-ops` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `eval-harness` | agentic | R2 | LLM 평가 하네스(R2>R3 시험) | qa | - |
| agentic | S | `gan-style-harness` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `hookify-rules` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `iterative-retrieval` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `lats-tree-search` | agentic | R2 | 에이전트 탐색 방법(R2>R3 설계) | arch | ADR-T11 |
| agentic | S | `loop-design-check` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `parallel-execution-optimizer` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `prompt-caching-strategy` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `ralphinho-rfc-pipeline` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `recursive-decision-ledger` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `regex-vs-llm-structured-text` | agentic | R2 | LLM 활용 판단 기준 | build | - |
| agentic | S | `rules-distill` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `santa-method` | agentic | R2 | 이중 검증 에이전트 방법(R2>R3 시험) | qa | - |
| agentic | S | `skill-comply` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `skill-host-compat` | agentic | R2 | 스킬 호스트 호환 점검(R2 에이전트·호스트) | review | - |
| agentic | S | `team-agent-orchestration` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `team-builder` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | S | `token-budget-advisor` | agentic | R2 | 에이전트·LLM 하네스 운영 | - | - |
| agentic | docs | `README.md` | agentic | R9 | R9: plugin-level document of agentic; each plugin keeps its own (REQ-030) | - | - |
| agentic | notice | `ATTRIBUTION.md` | agentic | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| agentic | notice | `THIRD_PARTY_NOTICES.md` | agentic | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| allinone | docs | `README.md` | allinone | R9 | R9: plugin-level document of allinone; each plugin keeps its own (REQ-030) | - | - |
| arch | docs | `README.md` | arch | R9 | R9: plugin-level document of arch; each plugin keeps its own (REQ-030) | - | - |
| arch | docs | `workflows/README.md` | arch | R9 | R9: generated workflow table of arch (REQ-037); stays with arch | - | - |
| arch | notice | `ATTRIBUTION.md` | arch | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| build | docs | `README.md` | build | R9 | R9: plugin-level document of build; each plugin keeps its own (REQ-030) | - | - |
| build | notice | `ATTRIBUTION.md` | build | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| core | S | `config-gc` | core | R0 | 호스트·설정·메모리. 훅 경로 고정 | - | - |
| core | S | `mcp-dependency-review` | core | R0 | 호스트·설정·메모리. 훅 경로 고정 | - | - |
| core | S | `route` | core | R0 | R0: core:route router (ADR-T2); reads registry and roster held in core | - | ADR-T2 |
| core | S | `setup` | core | R0 | 호스트·설정·메모리. 훅 경로 고정 | - | - |
| core | S | `skill-scout` | core | R0 | 호스트·설정·메모리. 훅 경로 고정 | - | - |
| core | S | `skill-stocktake` | core | R0 | 호스트·설정·메모리. 훅 경로 고정 | - | - |
| core | C | `recall` | core | R0 | 호스트·설정·메모리. 훅 경로 고정 | - | - |
| core | C | `remember` | core | R0 | 호스트·설정·메모리. 훅 경로 고정 | - | - |
| core | docs | `README.md` | core | R9 | R9: plugin-level document of core; each plugin keeps its own (REQ-030) | - | - |
| core | hooks | `hooks/format_on_edit.py` | core | R9 | R9: hooks asset follows R0; harness paths are fixed to core | - | - |
| core | hooks | `hooks/guard_secrets.py` | core | R9 | R9: hooks asset follows R0; harness paths are fixed to core | - | - |
| core | hooks | `hooks/hooks.json` | core | R9 | R9: hooks asset follows R0; harness paths are fixed to core | - | - |
| core | hooks | `hooks/run-py.sh` | core | R9 | R9: hooks asset follows R0; harness paths are fixed to core | - | - |
| core | hooks | `hooks/session_check.py` | core | R9 | R9: hooks asset follows R0; harness paths are fixed to core | - | - |
| core | notice | `THIRD_PARTY_NOTICES.md` | core | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| core | settings-payload | `settings/base.json` | core | R9 | R9: settings-payload asset follows R0; harness paths are fixed to core | - | - |
| data-db | S | `clickhouse-io` | data-db | R2 | 데이터 엔진 대상; R2 object rule: the data object belongs to data-db | - | - |
| data-db | S | `redis-patterns` | data-db | R2 | 데이터 엔진 대상; R2 object rule: the data object belongs to data-db | - | - |
| data-db | docs | `README.md` | data-db | R9 | R9: plugin-level document of data-db; each plugin keeps its own (REQ-030) | - | - |
| data-db | docs | `workflows/README.md` | data-db | R9 | R9: generated workflow table of data-db (REQ-037); stays with data-db | - | - |
| data-db | notice | `ATTRIBUTION.md` | data-db | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| data-db | notice | `THIRD_PARTY_NOTICES.md` | data-db | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| design-eng | S | `animation-vocabulary` | design-eng | R8 | 외부 사본 팩, NOTICE 유지 | - | - |
| design-eng | S | `apple-design` | design-eng | R8 | 외부 사본 팩, NOTICE 유지 | - | - |
| design-eng | S | `emil-design-eng` | design-eng | R8 | 외부 사본 팩, NOTICE 유지 | - | - |
| design-eng | S | `find-animation-opportunities` | design-eng | R8 | 외부 사본 팩, NOTICE 유지 | - | - |
| design-eng | S | `improve-animations` | design-eng | R1 | 상대 링크 쌍 | - | - |
| design-eng | S | `pick-ui-library` | design-eng | R8 | 외부 사본 팩, NOTICE 유지 | - | - |
| design-eng | S | `review-animations` | design-eng | R1 | 상대 링크 쌍 | - | - |
| design-eng | docs | `README.md` | design-eng | R9 | R9: plugin-level document of design-eng; each plugin keeps its own (REQ-030) | - | - |
| design-eng | docs | `skills/improve-animations/AUDIT.md` | design-eng | R9 | R9: document of skill improve-animations; follows that skill (R1) to design-eng | - | - |
| design-eng | docs | `skills/improve-animations/PLAN-TEMPLATE.md` | design-eng | R9 | R9: document of skill improve-animations; follows that skill (R1) to design-eng | - | - |
| design-eng | docs | `skills/review-animations/STANDARDS.md` | design-eng | R9 | R9: document of skill review-animations; follows that skill (R1) to design-eng | - | - |
| design-eng | notice | `NOTICE.md` | design-eng | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| dev-toolkit | S | `ai-regression-testing` | qa | R3 | 시험·검증; R3 stage rule: test work belongs to qa | - | - |
| dev-toolkit | S | `api-connector-builder` | build | R3 | 구현 패턴·표준; R3 stage rule: implement work belongs to build | - | - |
| dev-toolkit | S | `api-design` | arch | R3 | 설계: API·계약·구조·결정 | - | - |
| dev-toolkit | S | `architecture-decision-records` | arch | R3 | 설계: API·계약·구조·결정 | - | - |
| dev-toolkit | S | `backend-patterns` | build | R3 | 구현 패턴·표준; R3 stage rule: implement work belongs to build | - | - |
| dev-toolkit | S | `benchmark` | qa | R3 | 시험·검증; R3 stage rule: test work belongs to qa | - | - |
| dev-toolkit | S | `browser-qa` | qa | R3 | 시험·검증; R3 stage rule: test work belongs to qa | - | - |
| dev-toolkit | S | `canary-watch` | infra-devops | R2 | 배포·컨테이너·모니터링 | - | - |
| dev-toolkit | S | `change-impact` | research | R3 | 분석: 조사·코드 이해·영향 | - | - |
| dev-toolkit | S | `click-path-audit` | qa | R3 | 시험·검증; R3 stage rule: test work belongs to qa | - | - |
| dev-toolkit | S | `code-tour` | docs | R3 | 문서·지식 관리; R3 stage rule: docs work belongs to docs | - | - |
| dev-toolkit | S | `codebase-onboarding` | research | R3 | 분석: 조사·코드 이해·영향 | - | - |
| dev-toolkit | S | `codehealth-mcp` | review | R3 | 코드·커밋 품질 관문 | - | - |
| dev-toolkit | S | `coding-standards` | build | R3 | 구현 패턴·표준; R3 stage rule: implement work belongs to build | - | - |
| dev-toolkit | S | `config-health` | core | R2 | 호스트(Claude Code·터미널) 대상 | - | - |
| dev-toolkit | S | `content-hash-cache-pattern` | build | R3 | 구현 패턴·표준; R3 stage rule: implement work belongs to build | - | - |
| dev-toolkit | S | `contract-first` | arch | R3 | 설계: API·계약·구조·결정 | - | - |
| dev-toolkit | S | `conventional-commit-review` | review | R3 | 코드·커밋 품질 관문 | - | - |
| dev-toolkit | S | `dashboard-builder` | infra-devops | R2 | 배포·컨테이너·모니터링 | - | - |
| dev-toolkit | S | `data-throughput-accelerator` | data-db | R2 | 대량 데이터 이동·적재 | - | - |
| dev-toolkit | S | `database-migration` | data-db | R2 | 스키마·데이터 마이그레이션. 이름 둘 다 유지 | - | - |
| dev-toolkit | S | `database-migrations` | data-db | R2 | 스키마·데이터 마이그레이션. 이름 둘 다 유지 | - | - |
| dev-toolkit | S | `deployment-patterns` | infra-devops | R2 | 배포·컨테이너·모니터링 | - | - |
| dev-toolkit | S | `docker-patterns` | infra-devops | R2 | 배포·컨테이너·모니터링 | - | - |
| dev-toolkit | S | `documentation-lookup` | research | R3 | 분석: 조사·코드 이해·영향 | - | - |
| dev-toolkit | S | `e2e-testing` | qa | R3 | 시험·검증; R3 stage rule: test work belongs to qa | - | - |
| dev-toolkit | S | `error-handling` | build | R3 | 구현 패턴·표준; R3 stage rule: implement work belongs to build | - | - |
| dev-toolkit | S | `exa-search` | research | R3 | 분석: 조사·코드 이해·영향 | - | - |
| dev-toolkit | S | `finishing-a-development-branch` | build | R3 | 구현 통합(git) | - | - |
| dev-toolkit | S | `git-workflow` | build | R3 | 구현 통합(git) | - | - |
| dev-toolkit | S | `hexagonal-architecture` | arch | R3 | 설계: API·계약·구조·결정 | - | - |
| dev-toolkit | S | `inherit-legacy-style` | build | R3 | 구현 패턴·표준; R3 stage rule: implement work belongs to build | - | - |
| dev-toolkit | S | `intent-driven-development` | research | R3 | 분석: 요구·수용 기준 정리 | - | - |
| dev-toolkit | S | `java-coding-standards` | lang-toolkit | R4 | Java/Spring 단일 스택. quarkus-patterns 선례 | - | - |
| dev-toolkit | S | `jira-integration` | research | R3 | 분석: 요구·수용 기준 정리 | - | - |
| dev-toolkit | S | `jpa-patterns` | lang-toolkit | R4 | Java 영속 라이브러리. prisma·kotlin-exposed 선례(R4>R2) | data | - |
| dev-toolkit | S | `knowledge-ops` | docs | R3 | 문서·지식 관리; R3 stage rule: docs work belongs to docs | - | - |
| dev-toolkit | S | `latency-critical-systems` | build | R3 | 구현 패턴·표준; R3 stage rule: implement work belongs to build | - | - |
| dev-toolkit | S | `living-docs-governance` | docs | R3 | 문서·지식 관리; R3 stage rule: docs work belongs to docs | - | - |
| dev-toolkit | S | `mailtrap-email-integration` | build | R3 | 구현 패턴·표준; R3 stage rule: implement work belongs to build | - | - |
| dev-toolkit | S | `mcp-builder` | agentic | R2 | 에이전트 도구(MCP 서버) 제작 | - | - |
| dev-toolkit | S | `module-regression` | qa | R3 | 시험·검증; R3 stage rule: test work belongs to qa | - | - |
| dev-toolkit | S | `mybatis-patterns` | lang-toolkit | R4 | Java 영속 라이브러리. prisma·kotlin-exposed 선례(R4>R2) | data | - |
| dev-toolkit | S | `mysql-patterns` | data-db | R2 | DB 엔진·SQL 대상(언어 아님) | - | - |
| dev-toolkit | S | `plankton-code-quality` | review | R3 | 코드·커밋 품질 관문 | - | - |
| dev-toolkit | S | `postgres-patterns` | data-db | R2 | DB 엔진·SQL 대상(언어 아님) | - | - |
| dev-toolkit | S | `postgresql-table-design` | data-db | R2 | DB 엔진·SQL 대상(언어 아님) | - | - |
| dev-toolkit | S | `pypict` | qa | R3 | 시험·검증; R3 stage rule: test work belongs to qa | - | - |
| dev-toolkit | S | `springboot-patterns` | lang-toolkit | R4 | Java/Spring 단일 스택. quarkus-patterns 선례 | - | - |
| dev-toolkit | S | `springboot-security` | lang-toolkit | R4 | Spring 단일 스택. django-security 선례(R4>R2) | security | - |
| dev-toolkit | S | `springboot-tdd` | lang-toolkit | R4 | Spring 단일 스택. django-tdd/-verification 선례 | qa | - |
| dev-toolkit | S | `springboot-verification` | lang-toolkit | R4 | Spring 단일 스택. django-tdd/-verification 선례 | qa | - |
| dev-toolkit | S | `sql-optimization-patterns` | data-db | R2 | DB 엔진·SQL 대상(언어 아님) | - | - |
| dev-toolkit | S | `systematic-debugging` | build | R3 | 구현 중 결함 원인 추적 | - | - |
| dev-toolkit | S | `terminal-opener` | core | R2 | 호스트(Claude Code·터미널) 대상 | - | - |
| dev-toolkit | S | `test-collaboration` | qa | R3 | 시험·검증; R3 stage rule: test work belongs to qa | - | - |
| dev-toolkit | S | `test-driven-development` | qa | R3 | 시험·검증; R3 stage rule: test work belongs to qa | - | - |
| dev-toolkit | S | `using-git-worktrees` | build | R3 | 구현 통합(git) | - | - |
| dev-toolkit | S | `verification-before-completion` | qa | R3 | 시험·검증; R3 stage rule: test work belongs to qa | - | - |
| dev-toolkit | S | `web-artifacts-builder` | web-frontend | R4 | React·Tailwind 산출물 생성(프레임워크 결합) | build | - |
| dev-toolkit | S | `web-research-mcp` | research | R3 | 분석: 조사·코드 이해·영향 | - | - |
| dev-toolkit | S | `windows-desktop-e2e` | qa | R3 | 시험·검증; R3 stage rule: test work belongs to qa | - | - |
| dev-toolkit | A | `architect` | arch | R7 | 설계 에이전트(읽기 전용) | - | - |
| dev-toolkit | A | `build-error-resolver` | build | R7 | 구현·빌드 복구 에이전트 | - | - |
| dev-toolkit | A | `database-architect` | data-db | R7 | DB 설계·튜닝 에이전트 | - | - |
| dev-toolkit | A | `database-optimizer` | data-db | R7 | DB 설계·튜닝 에이전트 | - | - |
| dev-toolkit | A | `database-reviewer` | data-db | R2 | DB 리뷰는 목적어(데이터) 우선 | review | - |
| dev-toolkit | A | `doc-updater` | docs | R7 | 문서 갱신 에이전트 | - | - |
| dev-toolkit | A | `java-build-resolver` | lang-toolkit | R4 | Java 빌드 복구. go-build-resolver 선례 | build | - |
| dev-toolkit | A | `java-pro` | lang-toolkit | R4 | Java 구현 전문 에이전트 | build | - |
| dev-toolkit | A | `java-reviewer` | lang-toolkit | R4 | 언어 리뷰어. go/python-reviewer 선례 | review | - |
| dev-toolkit | A | `legacy-modernizer` | build | R7 | 구현·빌드 복구 에이전트 | - | - |
| dev-toolkit | A | `react-reviewer` | web-frontend | R4 | UI 프레임워크 리뷰어. react-build-resolver 선례 | review | - |
| dev-toolkit | A | `security-reviewer` | security | R2 | 보안 대상 에이전트 | review | - |
| dev-toolkit | A | `sql-pro` | data-db | R7 | DB 설계·튜닝 에이전트 | - | - |
| dev-toolkit | A | `test-automator` | qa | R7 | 시험 작성 에이전트 | - | - |
| dev-toolkit | A | `typescript-reviewer` | lang-toolkit | R4 | 언어 리뷰어. go/python-reviewer 선례 | review | - |
| dev-toolkit | A | `vue-reviewer` | web-frontend | R4 | UI 프레임워크 리뷰어. react-build-resolver 선례 | review | - |
| dev-toolkit | W | `codebase-map` | research | R3 | 분석 산출물 워크플로 | - | - |
| dev-toolkit | W | `db-diff` | data-db | R2 | DB 스키마·SQL 대상 워크플로 | - | - |
| dev-toolkit | W | `design-approaches` | arch | R3 | 설계안 비교 워크플로 | - | - |
| dev-toolkit | W | `impact-analysis` | research | R3 | 분석 산출물 워크플로 | - | - |
| dev-toolkit | W | `migration-readiness` | data-db | R6 | 최종 산출물=이관 준비 판정. impact-analysis는 선택 의존 | - | - |
| dev-toolkit | W | `migration-verify` | data-db | R2 | DB 스키마·SQL 대상 워크플로 | - | - |
| dev-toolkit | W | `onboard-pack` | research | R6 | 최종 산출물=온보딩 문서. sql-db-audit는 선택 의존 | - | - |
| dev-toolkit | W | `pre-merge-gate` | review | R6 | 최종 산출물=병합 판정. 다른 리프는 선택 의존 | - | - |
| dev-toolkit | W | `review-changes` | review | R3 | 변경분 리뷰 워크플로 | - | - |
| dev-toolkit | W | `sql-db-audit` | data-db | R2 | DB 스키마·SQL 대상 워크플로 | - | - |
| dev-toolkit | W | `test-coverage-boost` | qa | R3 | 시험 보강 워크플로 | - | - |
| dev-toolkit | C | `test-coverage` | qa | R3 | 커버리지 커맨드; R3 stage rule: test work belongs to qa | - | - |
| dev-toolkit | docs | `README.md` | dev-toolkit | R9 | R9: plugin-level document of dev-toolkit; each plugin keeps its own (REQ-030) | - | - |
| dev-toolkit | docs | `skills/systematic-debugging/condition-based-waiting.md` | build | R9 | R9: document of skill systematic-debugging; follows that skill (R3) to build | - | - |
| dev-toolkit | docs | `skills/systematic-debugging/defense-in-depth.md` | build | R9 | R9: document of skill systematic-debugging; follows that skill (R3) to build | - | - |
| dev-toolkit | docs | `skills/systematic-debugging/root-cause-tracing.md` | build | R9 | R9: document of skill systematic-debugging; follows that skill (R3) to build | - | - |
| dev-toolkit | docs | `skills/test-driven-development/writing-good-tests.md` | qa | R9 | R9: document of skill test-driven-development; follows that skill (R3) to qa | - | - |
| dev-toolkit | docs | `workflows/README.md` | dev-toolkit | R9 | R9: split into generated per-plugin workflows/README.md files (REQ-037); the original stays until the shell is emptied | - | - |
| dev-toolkit | notice | `ATTRIBUTION.md` | dev-toolkit | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| dev-toolkit | notice | `THIRD_PARTY_NOTICES.md` | dev-toolkit | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| dev-toolkit | rules-payload | `rules-payload/README.md` | security | R9 | R9: payload README is split into a README per receiving plugin; the security copy keeps this key | - | - |
| dev-toolkit | rules-payload | `rules-payload/common/security.md` | security | R9 | R9: rule payload placed per file by R2 (security object) | - | - |
| dev-toolkit | rules-payload | `rules-payload/java/coding-style.md` | lang-toolkit | R9 | R9: rule payload placed per file by R4 (java stack) | - | - |
| dev-toolkit | rules-payload | `rules-payload/java/patterns.md` | lang-toolkit | R9 | R9: rule payload placed per file by R4 (java stack) | - | - |
| dev-toolkit | rules-payload | `rules-payload/java/security.md` | lang-toolkit | R9 | R9: rule payload placed per file by R4 (java stack) | - | - |
| dev-toolkit | rules-payload | `rules-payload/java/testing.md` | lang-toolkit | R9 | R9: rule payload placed per file by R4 (java stack) | - | - |
| docs | docs | `README.md` | docs | R9 | R9: plugin-level document of docs; each plugin keeps its own (REQ-030) | - | - |
| docs | notice | `ATTRIBUTION.md` | docs | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| infra-devops | S | `cisco-ios-patterns` | infra-devops | R2 | 인프라 대상; R2 object rule: the infra object belongs to infra-devops | - | - |
| infra-devops | S | `flox-environments` | infra-devops | R2 | 인프라 대상; R2 object rule: the infra object belongs to infra-devops | - | - |
| infra-devops | S | `homelab-network-readiness` | infra-devops | R2 | 인프라 대상; R2 object rule: the infra object belongs to infra-devops | - | - |
| infra-devops | S | `homelab-network-setup` | infra-devops | R2 | 인프라 대상; R2 object rule: the infra object belongs to infra-devops | - | - |
| infra-devops | S | `homelab-pihole-dns` | infra-devops | R2 | 인프라 대상; R2 object rule: the infra object belongs to infra-devops | - | - |
| infra-devops | S | `homelab-vlan-segmentation` | infra-devops | R2 | 인프라 대상; R2 object rule: the infra object belongs to infra-devops | - | - |
| infra-devops | S | `homelab-wireguard-vpn` | infra-devops | R2 | 인프라 대상; R2 object rule: the infra object belongs to infra-devops | - | - |
| infra-devops | S | `kubernetes-patterns` | infra-devops | R2 | 인프라 대상; R2 object rule: the infra object belongs to infra-devops | - | - |
| infra-devops | S | `netmiko-ssh-automation` | infra-devops | R2 | 인프라 대상; R2 object rule: the infra object belongs to infra-devops | - | - |
| infra-devops | S | `network-bgp-diagnostics` | infra-devops | R2 | 인프라 대상; R2 object rule: the infra object belongs to infra-devops | - | - |
| infra-devops | S | `network-config-validation` | infra-devops | R2 | 인프라 대상; R2 object rule: the infra object belongs to infra-devops | - | - |
| infra-devops | S | `network-interface-health` | infra-devops | R2 | 인프라 대상; R2 object rule: the infra object belongs to infra-devops | - | - |
| infra-devops | S | `platform-factory` | infra-devops | R2 | 인프라 대상; R2 object rule: the infra object belongs to infra-devops | - | - |
| infra-devops | S | `terraform-patterns` | infra-devops | R2 | 인프라 대상; R2 object rule: the infra object belongs to infra-devops | - | - |
| infra-devops | S | `uncloud` | infra-devops | R2 | 인프라 대상; R2 object rule: the infra object belongs to infra-devops | - | - |
| infra-devops | docs | `README.md` | infra-devops | R9 | R9: plugin-level document of infra-devops; each plugin keeps its own (REQ-030) | - | - |
| infra-devops | notice | `ATTRIBUTION.md` | infra-devops | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| infra-devops | notice | `THIRD_PARTY_NOTICES.md` | infra-devops | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| lang-toolkit | S | `bun-runtime` | lang-toolkit | R4 | JS 런타임 단일 스택 | - | - |
| lang-toolkit | S | `cpp-coding-standards` | lang-toolkit | R4 | 단일 언어·프레임워크 | - | - |
| lang-toolkit | S | `cpp-testing` | lang-toolkit | R4 | 단일 언어·프레임워크 | qa | - |
| lang-toolkit | S | `csharp-testing` | lang-toolkit | R4 | 단일 언어·프레임워크 | qa | - |
| lang-toolkit | S | `django-celery` | lang-toolkit | R4 | 단일 언어·프레임워크 | - | - |
| lang-toolkit | S | `django-patterns` | lang-toolkit | R4 | 단일 언어·프레임워크 | - | - |
| lang-toolkit | S | `django-security` | lang-toolkit | R4 | 단일 언어·프레임워크 | security | - |
| lang-toolkit | S | `django-tdd` | lang-toolkit | R4 | 단일 언어·프레임워크 | qa | - |
| lang-toolkit | S | `django-verification` | lang-toolkit | R4 | 단일 언어·프레임워크 | qa | - |
| lang-toolkit | S | `dotnet-patterns` | lang-toolkit | R4 | 단일 언어·프레임워크 | - | - |
| lang-toolkit | S | `fastapi-patterns` | lang-toolkit | R4 | 단일 언어·프레임워크 | - | - |
| lang-toolkit | S | `fsharp-testing` | lang-toolkit | R4 | 단일 언어·프레임워크 | qa | - |
| lang-toolkit | S | `generating-python-installer` | lang-toolkit | R4 | Python 배포 도구 | build | - |
| lang-toolkit | S | `godot-patterns` | lang-toolkit | R4 | 단일 언어·프레임워크 | - | - |
| lang-toolkit | S | `godot-testing` | lang-toolkit | R4 | 단일 언어·프레임워크 | qa | - |
| lang-toolkit | S | `golang-patterns` | lang-toolkit | R4 | 단일 언어·프레임워크 | - | - |
| lang-toolkit | S | `golang-testing` | lang-toolkit | R4 | 단일 언어·프레임워크 | qa | - |
| lang-toolkit | S | `kotlin-exposed-patterns` | lang-toolkit | R4 | 단일 언어·프레임워크 | data | - |
| lang-toolkit | S | `kotlin-ktor-patterns` | lang-toolkit | R4 | 단일 언어·프레임워크 | - | - |
| lang-toolkit | S | `kotlin-patterns` | lang-toolkit | R4 | 단일 언어·프레임워크 | - | - |
| lang-toolkit | S | `kotlin-testing` | lang-toolkit | R4 | 단일 언어·프레임워크 | qa | - |
| lang-toolkit | S | `laravel-patterns` | lang-toolkit | R4 | 단일 언어·프레임워크 | - | - |
| lang-toolkit | S | `laravel-plugin-discovery` | lang-toolkit | R4 | 단일 언어·프레임워크 | - | - |
| lang-toolkit | S | `laravel-security` | lang-toolkit | R4 | 단일 언어·프레임워크 | security | - |
| lang-toolkit | S | `laravel-tdd` | lang-toolkit | R4 | 단일 언어·프레임워크 | qa | - |
| lang-toolkit | S | `laravel-verification` | lang-toolkit | R4 | 단일 언어·프레임워크 | qa | - |
| lang-toolkit | S | `nestjs-patterns` | lang-toolkit | R4 | 단일 언어·프레임워크 | - | - |
| lang-toolkit | S | `perl-patterns` | lang-toolkit | R4 | 단일 언어·프레임워크 | - | - |
| lang-toolkit | S | `perl-security` | lang-toolkit | R4 | 단일 언어·프레임워크 | security | - |
| lang-toolkit | S | `perl-testing` | lang-toolkit | R4 | 단일 언어·프레임워크 | qa | - |
| lang-toolkit | S | `prisma-patterns` | lang-toolkit | R4 | 단일 언어·프레임워크 | data | - |
| lang-toolkit | S | `python-patterns` | lang-toolkit | R4 | 단일 언어·프레임워크 | - | - |
| lang-toolkit | S | `python-testing` | lang-toolkit | R4 | 단일 언어·프레임워크 | qa | - |
| lang-toolkit | S | `quarkus-patterns` | lang-toolkit | R4 | 단일 언어·프레임워크 | - | - |
| lang-toolkit | S | `quarkus-security` | lang-toolkit | R4 | 단일 언어·프레임워크 | security | - |
| lang-toolkit | S | `quarkus-tdd` | lang-toolkit | R4 | 단일 언어·프레임워크 | qa | - |
| lang-toolkit | S | `quarkus-verification` | lang-toolkit | R4 | 단일 언어·프레임워크 | qa | - |
| lang-toolkit | S | `rails-patterns` | lang-toolkit | R4 | 단일 언어·프레임워크 | - | - |
| lang-toolkit | S | `rails-security` | lang-toolkit | R4 | 단일 언어·프레임워크 | security | - |
| lang-toolkit | S | `rust-patterns` | lang-toolkit | R4 | 단일 언어·프레임워크 | - | - |
| lang-toolkit | S | `rust-testing` | lang-toolkit | R4 | 단일 언어·프레임워크 | qa | - |
| lang-toolkit | S | `tinystruct-patterns` | lang-toolkit | R4 | Java 프레임워크(tinystruct) | - | - |
| lang-toolkit | S | `typescript-patterns` | lang-toolkit | R4 | 단일 언어·프레임워크 | - | - |
| lang-toolkit | A | `cpp-build-resolver` | lang-toolkit | R4 | 단일 언어·프레임워크 | build | - |
| lang-toolkit | A | `cpp-reviewer` | lang-toolkit | R4 | 단일 언어·프레임워크 | review | - |
| lang-toolkit | A | `csharp-reviewer` | lang-toolkit | R4 | 단일 언어·프레임워크 | review | - |
| lang-toolkit | A | `django-build-resolver` | lang-toolkit | R4 | 단일 언어·프레임워크 | build | - |
| lang-toolkit | A | `django-reviewer` | lang-toolkit | R4 | 단일 언어·프레임워크 | review | - |
| lang-toolkit | A | `fastapi-reviewer` | lang-toolkit | R4 | 단일 언어·프레임워크 | review | - |
| lang-toolkit | A | `fsharp-reviewer` | lang-toolkit | R4 | 단일 언어·프레임워크 | review | - |
| lang-toolkit | A | `gdscript-reviewer` | lang-toolkit | R4 | 단일 언어·프레임워크 | review | - |
| lang-toolkit | A | `go-build-resolver` | lang-toolkit | R4 | 단일 언어·프레임워크 | build | - |
| lang-toolkit | A | `go-reviewer` | lang-toolkit | R4 | 단일 언어·프레임워크 | review | - |
| lang-toolkit | A | `kotlin-build-resolver` | lang-toolkit | R4 | 단일 언어·프레임워크 | build | - |
| lang-toolkit | A | `kotlin-reviewer` | lang-toolkit | R4 | 단일 언어·프레임워크 | review | - |
| lang-toolkit | A | `php-reviewer` | lang-toolkit | R4 | 단일 언어·프레임워크 | review | - |
| lang-toolkit | A | `python-reviewer` | lang-toolkit | R4 | 단일 언어·프레임워크 | review | - |
| lang-toolkit | A | `ruby-reviewer` | lang-toolkit | R4 | 단일 언어·프레임워크 | review | - |
| lang-toolkit | A | `rust-build-resolver` | lang-toolkit | R4 | 단일 언어·프레임워크 | build | - |
| lang-toolkit | A | `rust-reviewer` | lang-toolkit | R4 | 단일 언어·프레임워크 | review | - |
| lang-toolkit | docs | `README.md` | lang-toolkit | R9 | R9: plugin-level document of lang-toolkit; each plugin keeps its own (REQ-030) | - | - |
| lang-toolkit | notice | `ATTRIBUTION.md` | lang-toolkit | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| lang-toolkit | notice | `THIRD_PARTY_NOTICES.md` | lang-toolkit | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| lang-toolkit | rules-payload | `rules-payload/README.md` | lang-toolkit | R9 | R9: lang-toolkit part of the split payload README (design 2.9); stays with lang-toolkit | - | - |
| media-docs | S | `blender-motion-state-inspection` | media-docs | R8 | 도메인 팩(미디어·문서 제작) | - | - |
| media-docs | S | `fal-ai-media` | media-docs | R8 | 도메인 팩(미디어·문서 제작) | - | - |
| media-docs | S | `frontend-slides` | media-docs | R8 | 도메인 팩(미디어·문서 제작) | - | - |
| media-docs | S | `google-workspace-ops` | media-docs | R8 | 도메인 팩(문서 작업 표면) | docs | - |
| media-docs | S | `manim-video` | media-docs | R8 | 도메인 팩(미디어·문서 제작) | - | - |
| media-docs | S | `nutrient-document-processing` | media-docs | R8 | 도메인 팩(문서 변환 API) | docs | - |
| media-docs | S | `ui-demo` | media-docs | R8 | 도메인 팩(미디어·문서 제작) | - | - |
| media-docs | S | `video-editing` | media-docs | R8 | 도메인 팩(미디어·문서 제작) | - | - |
| media-docs | S | `videodb` | media-docs | R8 | 도메인 팩(미디어·문서 제작) | - | - |
| media-docs | docs | `README.md` | media-docs | R9 | R9: plugin-level document of media-docs; each plugin keeps its own (REQ-030) | - | - |
| media-docs | docs | `skills/frontend-slides/STYLE_PRESETS.md` | media-docs | R9 | R9: document of skill frontend-slides; follows that skill (R8) to media-docs | - | - |
| media-docs | docs | `skills/frontend-slides/animation-patterns.md` | media-docs | R9 | R9: document of skill frontend-slides; follows that skill (R8) to media-docs | - | - |
| media-docs | docs | `skills/frontend-slides/html-template.md` | media-docs | R9 | R9: document of skill frontend-slides; follows that skill (R8) to media-docs | - | - |
| media-docs | notice | `ATTRIBUTION.md` | media-docs | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| media-docs | notice | `THIRD_PARTY_NOTICES.md` | media-docs | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| ml | S | `bengali-nlp` | ml | R8 | 도메인 팩(ML) | - | - |
| ml | S | `ml-adoption-playbook` | ml | R8 | 도메인 팩(ML) | - | - |
| ml | S | `mle-workflow` | ml | R8 | 도메인 팩(ML) | - | - |
| ml | S | `pytorch-patterns` | ml | R8 | 도메인 팩(ML) | - | - |
| ml | S | `recsys-pipeline-architect` | ml | R8 | 도메인 팩(ML) | - | - |
| ml | A | `pytorch-build-resolver` | ml | R8 | 도메인 팩(ML) | build | - |
| ml | docs | `README.md` | ml | R9 | R9: plugin-level document of ml; each plugin keeps its own (REQ-030) | - | - |
| ml | notice | `ATTRIBUTION.md` | ml | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| ml | notice | `THIRD_PARTY_NOTICES.md` | ml | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| mobile | S | `android-clean-architecture` | mobile | R4 | 모바일 스택 | - | - |
| mobile | S | `compose-multiplatform-patterns` | mobile | R4 | 모바일 스택 | - | - |
| mobile | S | `dart-flutter-patterns` | mobile | R4 | 모바일 스택 | - | - |
| mobile | S | `flutter-dart-code-review` | mobile | R4 | 모바일 스택 | review | - |
| mobile | S | `kotlin-coroutines-flows` | mobile | R4 | 모바일 스택 | - | - |
| mobile | A | `dart-build-resolver` | mobile | R4 | 모바일 스택 | build | - |
| mobile | A | `flutter-reviewer` | mobile | R4 | 모바일 스택 | review | - |
| mobile | docs | `README.md` | mobile | R9 | R9: plugin-level document of mobile; each plugin keeps its own (REQ-030) | - | - |
| mobile | notice | `ATTRIBUTION.md` | mobile | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| mobile | notice | `THIRD_PARTY_NOTICES.md` | mobile | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| obsidian | docs | `README.md` | obsidian | R9 | R9: plugin-level document of obsidian; each plugin keeps its own (REQ-030) | - | - |
| overkill | S | `overkill` | overkill | R8 | 외부 사본, 이름 유지 | - | - |
| overkill | docs | `README.md` | overkill | R9 | R9: plugin-level document of overkill; each plugin keeps its own (REQ-030) | - | - |
| overkill | notice | `LICENSE` | overkill | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| overkill | notice | `NOTICE.md` | overkill | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| qa | docs | `README.md` | qa | R9 | R9: plugin-level document of qa; each plugin keeps its own (REQ-030) | - | - |
| qa | docs | `docs/browser-layers.md` | qa | R9 | R9: role document of qa; moves with the plugin, not with an element | - | - |
| qa | docs | `docs/roles.md` | qa | R9 | R9: role document of qa; moves with the plugin, not with an element | - | - |
| qa | docs | `docs/visual-baseline.md` | qa | R9 | R9: role document of qa; moves with the plugin, not with an element | - | - |
| qa | docs | `workflows/README.md` | qa | R9 | R9: generated workflow table of qa (REQ-037); stays with qa | - | - |
| qa | notice | `ATTRIBUTION.md` | qa | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| recursive-research | S | `recursive-research` | recursive-research | R8 | 외부 사본, 이름 유지 | - | - |
| recursive-research | docs | `README.md` | recursive-research | R9 | R9: plugin-level document of recursive-research; each plugin keeps its own (REQ-030) | - | - |
| recursive-research | notice | `LICENSE` | recursive-research | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| recursive-research | notice | `NOTICE.md` | recursive-research | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| research | docs | `README.md` | research | R9 | R9: plugin-level document of research; each plugin keeps its own (REQ-030) | - | - |
| research | docs | `workflows/README.md` | research | R9 | R9: generated workflow table of research (REQ-037); stays with research | - | - |
| research | notice | `ATTRIBUTION.md` | research | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| review | docs | `README.md` | review | R9 | R9: plugin-level document of review; each plugin keeps its own (REQ-030) | - | - |
| review | docs | `workflows/README.md` | review | R9 | R9: generated workflow table of review (REQ-037); stays with review | - | - |
| review | notice | `ATTRIBUTION.md` | review | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| runguard | A | `delegation-pilot` | runguard | R0 | 실행 가드. 하네스 경로 1,158건 고정 | - | - |
| runguard | C | `enable` | runguard | R0 | 실행 가드. 하네스 경로 1,158건 고정 | - | - |
| runguard | C | `freeze` | runguard | R0 | 실행 가드. 하네스 경로 1,158건 고정 | - | - |
| runguard | C | `rollback` | runguard | R0 | 실행 가드. 하네스 경로 1,158건 고정 | - | - |
| runguard | C | `unfreeze` | runguard | R0 | 실행 가드. 하네스 경로 1,158건 고정 | - | - |
| runguard | docs | `CHANGELOG.md` | runguard | R9 | R9: plugin-level document of runguard; each plugin keeps its own (REQ-030) | - | - |
| runguard | docs | `README.md` | runguard | R9 | R9: plugin-level document of runguard; each plugin keeps its own (REQ-030) | - | - |
| runguard | hooks | `hooks/breaker.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/edit.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/gate.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/hooks.json` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/record.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/rg_breaker.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/rg_cache.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/rg_caps.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/rg_chain.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/rg_claims.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/rg_compact.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/rg_core.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/rg_events.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/rg_feat.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/rg_freeze.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/rg_gate.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/rg_inventory.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/rg_log.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/rg_mask.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/rg_notify.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/rg_registry.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/rg_runs.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/rg_scope.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/rg_shparse.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/rg_signals.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/rg_store.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/rg_tokens.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/rg_wt.py` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | hooks | `hooks/run-py.sh` | runguard | R9 | R9: hooks asset follows R0; harness paths are fixed to runguard | - | - |
| runguard | notice | `ATTRIBUTION.md` | runguard | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| sdlc | S | `brownfield-retrospective` | sdlc | R6 | 단계 전체 회고 공정 | docs | - |
| sdlc | S | `context-and-decisions` | docs | R3 | 문서 거버넌스·결정 기록 | - | - |
| sdlc | S | `docs-governance` | docs | R3 | 문서 거버넌스·결정 기록 | - | - |
| sdlc | S | `growth-log` | docs | R3 | 문서 거버넌스·결정 기록 | - | - |
| sdlc | S | `issue-review` | research | R3 | 요구 분석(이름의 review보다 단계 우선) | - | - |
| sdlc | S | `module-governance` | docs | R1 | docs-governance 스크립트 호출 쌍 | - | - |
| sdlc | S | `opensource-pipeline` | sdlc | R6 | 다단계 공개 준비 공정 | security | - |
| sdlc | S | `orch-add-feature` | sdlc | R1 | orch-pipeline 상대 링크 묶음, 호출명 유지 | - | - |
| sdlc | S | `orch-build-mvp` | sdlc | R1 | orch-pipeline 상대 링크 묶음, 호출명 유지 | - | - |
| sdlc | S | `orch-change-feature` | sdlc | R1 | orch-pipeline 상대 링크 묶음, 호출명 유지 | - | - |
| sdlc | S | `orch-fix-defect` | sdlc | R1 | orch-pipeline 상대 링크 묶음, 호출명 유지 | - | - |
| sdlc | S | `orch-pipeline` | sdlc | R1 | orch-pipeline 상대 링크 묶음, 호출명 유지 | - | - |
| sdlc | S | `orch-refine-code` | sdlc | R1 | orch-pipeline 상대 링크 묶음, 호출명 유지 | - | - |
| sdlc | S | `pipeline` | sdlc | R0 | sdlc:* 호출명 고정(참조 263건) | - | - |
| sdlc | S | `product-capability` | research | R3 | 분석: 요구→역량, 선행 조사 | - | - |
| sdlc | S | `production-audit` | review | R3 | 출시 준비 리뷰; R3 stage rule: review work belongs to review | - | - |
| sdlc | S | `retro` | sdlc | R6 | phase-spanning retrospective process triggered by the pipeline report stage; stays with sdlc | docs | ADR-T5 |
| sdlc | S | `search-first` | research | R3 | 분석: 요구→역량, 선행 조사 | - | - |
| sdlc | S | `story-lifecycle` | sdlc | R6 | 에픽→스토리 공정 관리 | - | - |
| sdlc | W | `analyze` | sdlc | R0 | sdlc:* 호출명 고정(참조 263건) | - | - |
| sdlc | W | `deliver` | sdlc | R0 | sdlc:* 호출명 고정(참조 263건) | - | - |
| sdlc | W | `design` | sdlc | R0 | sdlc:* 호출명 고정(참조 263건) | - | - |
| sdlc | W | `implement` | sdlc | R0 | sdlc:* 호출명 고정(참조 263건) | - | - |
| sdlc | W | `report` | sdlc | R0 | sdlc:* 호출명 고정(참조 263건) | - | - |
| sdlc | W | `review` | sdlc | R0 | sdlc:* 호출명 고정(참조 263건) | - | - |
| sdlc | W | `test` | sdlc | R0 | sdlc:* 호출명 고정(참조 263건) | - | - |
| sdlc | docs | `README.md` | sdlc | R9 | R9: plugin-level document of sdlc; each plugin keeps its own (REQ-030) | - | - |
| sdlc | docs | `skills/pipeline/hitl-gate.md` | sdlc | R9 | R9: document of skill pipeline; follows that skill (R0) to sdlc | - | - |
| sdlc | docs | `workflows/README.md` | sdlc | R9 | R9: generated workflow table of sdlc (REQ-037); stays with sdlc | - | - |
| sdlc | notice | `ATTRIBUTION.md` | sdlc | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| sdlc | notice | `THIRD_PARTY_NOTICES.md` | sdlc | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| security | S | `leanrea` | security | R2 | 보안 대상; R2 object rule: the security object belongs to security | - | - |
| security | S | `llm-trading-agent-security` | security | R2 | 보안 대상; R2 object rule: the security object belongs to security | - | - |
| security | S | `security-bounty-hunter` | security | R2 | 보안 대상; R2 object rule: the security object belongs to security | - | - |
| security | S | `security-review` | security | R2 | 보안 대상; R2 object rule: the security object belongs to security | - | - |
| security | S | `security-scan` | security | R2 | 보안 대상; R2 object rule: the security object belongs to security | - | - |
| security | S | `web-perimeter-owasp-2025-audit` | security | R2 | 보안 대상; R2 object rule: the security object belongs to security | - | - |
| security | docs | `README.md` | security | R9 | R9: plugin-level document of security; each plugin keeps its own (REQ-030) | - | - |
| security | docs | `skills/security-review/cloud-infrastructure-security.md` | security | R9 | R9: document of skill security-review; follows that skill (R2) to security | - | - |
| security | notice | `ATTRIBUTION.md` | security | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| security | notice | `THIRD_PARTY_NOTICES.md` | security | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| web-frontend | S | `accessibility` | web-frontend | R1 | 교차 상대 링크 묶음(18건) | - | - |
| web-frontend | S | `angular-developer` | web-frontend | R1 | 교차 상대 링크 묶음(18건) | - | - |
| web-frontend | S | `design-system` | web-frontend | R4 | 웹 UI 스택 | - | - |
| web-frontend | S | `frontend-a11y` | web-frontend | R4 | 웹 UI 스택 | - | - |
| web-frontend | S | `frontend-design-direction` | web-frontend | R4 | 웹 UI 스택 | - | - |
| web-frontend | S | `frontend-patterns` | web-frontend | R1 | 교차 상대 링크 묶음(18건) | - | - |
| web-frontend | S | `i18n-sync` | web-frontend | R1 | 교차 상대 링크 묶음(18건) | - | - |
| web-frontend | S | `make-interfaces-feel-better` | web-frontend | R4 | 웹 UI 스택 | - | - |
| web-frontend | S | `motion-advanced` | web-frontend | R4 | 웹 UI 스택 | - | - |
| web-frontend | S | `motion-foundations` | web-frontend | R4 | 웹 UI 스택 | - | - |
| web-frontend | S | `motion-patterns` | web-frontend | R4 | 웹 UI 스택 | - | - |
| web-frontend | S | `nextjs-turbopack` | web-frontend | R1 | 교차 상대 링크 묶음(18건) | - | - |
| web-frontend | S | `nuxt4-patterns` | web-frontend | R4 | 웹 UI 스택 | - | - |
| web-frontend | S | `react-native-patterns` | web-frontend | R1 | 교차 상대 링크 묶음(18건) | - | - |
| web-frontend | S | `react-patterns` | web-frontend | R1 | 교차 상대 링크 묶음(18건) | - | - |
| web-frontend | S | `react-performance` | web-frontend | R1 | 교차 상대 링크 묶음(18건) | - | - |
| web-frontend | S | `react-testing` | web-frontend | R1 | 교차 상대 링크 묶음(18건) | qa | - |
| web-frontend | S | `seo` | web-frontend | R1 | 교차 상대 링크 묶음(18건) | - | - |
| web-frontend | S | `ui-to-vue` | web-frontend | R4 | 웹 UI 스택 | - | - |
| web-frontend | S | `vite-patterns` | web-frontend | R4 | 웹 UI 스택 | - | - |
| web-frontend | S | `vue-patterns` | web-frontend | R4 | 웹 UI 스택 | - | - |
| web-frontend | S | `yoruba-localization-testing` | web-frontend | R4 | 웹 i18n 시험(스택 결합) | qa | - |
| web-frontend | A | `react-build-resolver` | web-frontend | R4 | 웹 UI 스택 | build | - |
| web-frontend | docs | `README.md` | web-frontend | R9 | R9: plugin-level document of web-frontend; each plugin keeps its own (REQ-030) | - | - |
| web-frontend | notice | `ATTRIBUTION.md` | web-frontend | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| web-frontend | notice | `THIRD_PARTY_NOTICES.md` | web-frontend | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| web3 | S | `defi-amm-security` | web3 | R8 | 도메인 팩(web3) | security | - |
| web3 | S | `evm-token-decimals` | web3 | R8 | 도메인 팩(web3) | - | - |
| web3 | S | `nodejs-keccak256` | web3 | R8 | 도메인 팩(web3) | - | - |
| web3 | S | `prediction-market-oracle-research` | web3 | R8 | 도메인 팩(web3) | - | - |
| web3 | S | `prediction-market-risk-review` | web3 | R8 | 도메인 팩(web3) | review | - |
| web3 | docs | `README.md` | web3 | R9 | R9: plugin-level document of web3; each plugin keeps its own (REQ-030) | - | - |
| web3 | notice | `ATTRIBUTION.md` | web3 | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
| web3 | notice | `THIRD_PARTY_NOTICES.md` | web3 | R9 | R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010) | - | - |
