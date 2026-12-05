# 출처 (Attribution)

> **B2·B3·B4 재분류 뒤 상태.** 아래 기록은 내재화 당시 그대로 두고, 다른 역할 플러그인으로 옮긴 요소에는 `(→ 플러그인)`을 붙였다.
> 옮긴 요소의 출처·변경 기록은 받는 플러그인의 `ATTRIBUTION.md`/`THIRD_PARTY_NOTICES.md`가 이어받는다(AC-010-2).
> B4 뒤 이 플러그인에 남은 요소는 없다. 이 파일은 내재화 이력 기록으로 남긴다.

| 옮긴 곳 | 이 파일에 기록된 요소 |
|---|---|
| security | 에이전트 security-reviewer |
| lang-toolkit | 에이전트 typescript-reviewer, java-pro |
| web-frontend | 에이전트 react-reviewer, vue-reviewer |
| infra-devops | 스킬 docker-patterns, deployment-patterns, canary-watch, dashboard-builder |
| data-db | 스킬 data-throughput-accelerator, postgresql-table-design, sql-optimization-patterns, database-migration / 에이전트 sql-pro, database-architect, database-optimizer |
| core | 스킬 config-health(동봉 스크립트 포함), terminal-opener |
| arch | 스킬 hexagonal-architecture, contract-first / 에이전트 architect |
| research | 스킬 codebase-onboarding, documentation-lookup, web-research-mcp, exa-search, jira-integration |
| docs | 스킬 living-docs-governance, code-tour, knowledge-ops / 에이전트 doc-updater |
| build | 스킬 backend-patterns, coding-standards, error-handling, content-hash-cache-pattern, latency-critical-systems, api-connector-builder, mailtrap-email-integration / 에이전트 build-error-resolver, legacy-modernizer |
| qa | 스킬 browser-qa, ai-regression-testing, test-collaboration, windows-desktop-e2e, benchmark / 에이전트 test-automator |
| review | 스킬 codehealth-mcp, plankton-code-quality |

아래 항목은 ECC(https://github.com/affaan-m/ECC, MIT License, © 2026 Affaan Mustafa)에서 선별 내재화했다.

리뷰어 에이전트: security-reviewer(→ security), typescript-reviewer(→ lang-toolkit), react-reviewer(→ web-frontend), vue-reviewer(→ web-frontend)
QA 스킬: browser-qa(→ qa), ai-regression-testing(→ qa), test-collaboration(→ qa), windows-desktop-e2e(→ qa)

각 파일의 frontmatter 메타데이터를 보존했다. 재배포 시 MIT 표기를 유지할 것.
(나머지 dev-toolkit 스킬은 act 자체 저작물.)

## 2차 추가 (배포·아키텍처)
스킬: docker-patterns(→ infra-devops), deployment-patterns(→ infra-devops), canary-watch(→ infra-devops), hexagonal-architecture(→ arch) (출처 ECC, MIT)
에이전트: architect(→ arch) (출처 ECC, MIT)

## 3차 추가 (아키텍처·데이터·빌드)
스킬: contract-first(→ arch), data-throughput-accelerator(→ data-db), backend-patterns(→ build) (출처 ECC, MIT)
에이전트: build-error-resolver(→ build) (출처 ECC, MIT; Node/TS 빌드용 — lang-toolkit의 java-build-resolver 보완)

## 4차 추가 (분석·관측·성능·설정)
codebase-onboarding(→ research), dashboard-builder(→ infra-devops), benchmark(→ qa), config-health(→ core) — 출처 ECC, MIT

## 5차 추가 (문서)
스킬: living-docs-governance(→ docs), documentation-lookup(→ research) (출처 ECC, MIT)
에이전트: doc-updater(→ docs) (출처 ECC, MIT)

## 6차 추가 (ECC 내재화 W2, 0.11.0)
스킬: coding-standards(→ build), error-handling(→ build), content-hash-cache-pattern(→ build), latency-critical-systems(→ build), code-tour(→ docs), terminal-opener(→ core) (출처 ECC@`4adeee6`, MIT)
- terminal-opener: ECC 기여자 haelyra (원본에 origin 없음 → `community`로 기록)
- 변경: coding-standards — ECC 규칙 파일 안내 삭제, `frontend-patterns`를 web-frontend 플러그인 조건부 안내로, "narrower ECC skill" → "narrower skill".
  code-tour — 관련 목록에서 `council`(act 미보유) 삭제. latency-critical-systems — 스킬 frontmatter에 무의미한 `tools:` 삭제. error-handling — Go 예시를 pgx v5(`QueryRow(...).Scan`, `pgx.ErrNoRows`)로, fetch 재시도 예시가 HTTP 오류 상태를 `AppError`로 바꿔 5xx도 재시도하게. content-hash-cache-pattern — 캐시 파일 이름에 `EXTRACTOR_VERSION`을 넣어 추출기가 바뀌면 무효화되게, 읽기 오류(`OSError`·`TypeError`)도 캐시 미스로.
  terminal-opener — Codex 메타(`agents/openai.yaml`) 삭제, 스크립트 경로를 `${CLAUDE_PLUGIN_ROOT}` 기준으로, 환경변수 `ECC_TERMINAL` → `TERMINAL_OPENER`, description의 "Codex" → "you".

## 7차 추가 (ECC 내재화 W5 — 외부 MCP·API 필요, 0.11.0에 포함)
스킬: api-connector-builder(→ build), codehealth-mcp(→ review), web-research-mcp(→ research), exa-search(→ research), jira-integration(→ research), knowledge-ops(→ docs), mailtrap-email-integration(→ build), plankton-code-quality(→ review) (출처 ECC@`4adeee6`, MIT)
- 원 기여자: codehealth-mcp·plankton-code-quality — origin `community`(Plankton 원작 @alxfazio 표기 유지). api-connector-builder — `ECC direct-port adaptation`.
- **web-research-mcp**: ECC `deep-research`를 이름만 바꿔 넣었다(다른 `deep-research` 스킬과 충돌 방지).
- 외부 의존이 있는 스킬은 제목 아래에 `> **Requires:**` 줄로 필요한 MCP·API 키·도구를 적었다.
- 변경: codehealth-mcp — ECC MCP 템플릿·`ECC_DISABLED_MCPS`·"Pairing with ECC" 표를 일반 안내로, `verification-loop`·`tdd-workflow`·`/quality-gate` → dev-toolkit 이름. plankton-code-quality — "Pairing with ECC"·"ECC v1.8 Additions"(`ECC_HOOK_PROFILE` 등)를 걷어내고, act `core`의 Prettier 훅과 충돌할 수 있다는 안내로. exa-search — 관련 스킬을 `web-research-mcp`로, `market-research`(제외) 삭제. api-connector-builder — `mcp-server-patterns` → `mcp-builder`, `github-ops` 삭제. mailtrap — 최상위 `origin` → `metadata`.

## config-health 스크립트 동봉 (0.12.1) — config-health와 함께 core로 옮김
`skills/config-health/scripts/`: `config-health.py`, `config_health_constants.py`, `config_health_paths.py`, `config_health_scan.py` — 출처 ECC@`4adeee6` 저장소 루트 `scripts/`, MIT.
- 스킬만 있고 실행 스크립트가 빠져 있어 act 에서 동작하지 않던 것을 고쳤다. 설치 안내의 ECC 설치기(`npx ecc-universal install …`)는 스킬 폴더 기준 실행·수동 훅 연결 안내로 바꿨다.
- 스크립트 주석의 ECC 표현(delivery-gate, `rules/ecc/` 예시)을 일반화했다. 읽기 전용·항상 exit 0이라는 동작 계약은 원본 그대로다. 그 뒤 오탐·누락을 고쳤다: `config-health.py`는 CLAUDE.md의 규칙 참조를 프로젝트 상대 경로만 보고 가져오는 파일 기준으로도 찾으며, 숫자가 아니거나 객체가 아닌 기록은 건너뛰고, 보조 모듈이 없으면 `--check`에서 아무것도 검사하지 않았다고 알린다. `config_health_paths.py`는 BOM이 있는 UTF-8 파일을 읽고(`utf-8-sig`), `config_health_scan.py`는 node의 `-p`/`--print`도 프로그램 인자로 본다. `--pretool` 경고는 stderr 대신 stdout의 JSON `systemMessage` 한 개로 내보내고(종료 코드 0, 차단 없음), 프로젝트 안에서 찾은 상대 경로는 "다른 루트에서 찾음" 카운트에서 뺀다.
- docker-patterns(→ infra-devops): ECC 저장소의 `docker/plugin-setup/` 파일을 전제로 한 "ECC Plugin Setup Harness" 세 하위 섹션을 걷어내고 일반 지침으로 바꿨다.

---

아래 항목은 wshobson/agents(https://github.com/wshobson/agents, MIT License, © 2024 Seth Hobson)에서 선별 내재화했다.
(ECC가 아닌 별도 소스. 커밋·라이선스 원문은 `THIRD_PARTY_NOTICES.md` 참조.)

## 6차 추가 (스택 심화 — wshobson/agents, MIT)
에이전트: java-pro(→ lang-toolkit), sql-pro(→ data-db), database-architect(→ data-db), database-optimizer(→ data-db), legacy-modernizer(→ build), test-automator(→ qa)
스킬: postgresql-table-design(→ data-db), sql-optimization-patterns(→ data-db), database-migration(→ data-db)
- 에이전트의 `name:`에서 플러그인 접두사를 제거(예: `database-design-database-architect` → `database-architect`).
- 본문을 고친 에이전트: database-architect(서비스가 끝난 FaunaDB를 빼는 등 제품 목록 갱신, act에 없는 에이전트 참조를 `architect`·`database-reviewer`·`sql-pro`로), java-pro(Spring Boot 4.x·Spring Security 7 기준으로, 철회된 String Templates와 보관된 Spring Native 안내 정정), sql-pro(MemSQL·VoltDB를 현재 이름으로), test-automator(없는 "TDD orchestrator"를 dev-toolkit `test-driven-development` 스킬로). database-optimizer·legacy-modernizer 본문은 원본 그대로.
- 스킬은 `references/details.md`까지 함께 가져왔고, frontmatter에 `metadata.origin: wshobson/agents`를 추가.
