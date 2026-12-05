# dev-toolkit

레거시·품질, 설계·협업, 디버깅·TDD 같은 일상 개발 작업을 돕는 범용 스킬·에이전트·동적 워크플로 묶음이다. 변경 리뷰, 영향 분석, 코드베이스 지도 같은 작업을 한 플러그인에서 처리한다. 특정 회사·제품 정보는 넣지 않는다.

> **역할별 재분류 진행 중.** Java·Spring, DB, 인프라, 프론트엔드, 보안 요소(B2)와 분석·설계·문서 요소(B3)는 역할 플러그인으로 옮겼다(아래 "옮긴 요소"). 남은 요소도 다음 단계에서 build·qa·review로 옮겨 가고, dev-toolkit은 결국 요소 없는 껍데기가 된다.

## 들어 있는 것
| 종류 | 이름 |
|---|---|
| 스킬: 레거시·품질 (3) | inherit-legacy-style(레거시 컨벤션 정리), module-regression(모듈 회귀 장부), click-path-audit(화면 동작 추적) |
| 스킬: 협업·테스트 (3) | e2e-testing(Playwright), git-workflow, conventional-commit-review(커밋 메시지) |
| 스킬: 개발 워크플로 (5) | systematic-debugging, test-driven-development, verification-before-completion, using-git-worktrees, finishing-a-development-branch |
| 스킬: 백엔드 (1) | backend-patterns |
| 스킬: QA·성능 (5) | browser-qa, ai-regression-testing, test-collaboration, windows-desktop-e2e, benchmark |
| 스킬: 코드 품질·도구 (5) | coding-standards, error-handling, content-hash-cache-pattern, latency-critical-systems, pypict(PICT 페어와이즈 테스트 설계) |
| 스킬: 외부 연동 (4, MCP·API 필요) | api-connector-builder, codehealth-mcp(CodeScene), mailtrap-email-integration, plankton-code-quality. 각 스킬 맨 위 `Requires:` 참고 |
| 커맨드 (1) | `/dev-toolkit:test-coverage`: 커버리지 공백 분석과 테스트 생성 (JaCoCo·Jest·pytest 등) |
| 에이전트 (3) | build-error-resolver, legacy-modernizer, test-automator |

## 동적 워크플로우 (3)

`workflows/`에는 멀티에이전트 오케스트레이션 스크립트 3종이 있고, 설치하면 각각 슬래시 커맨드가 된다. 구조·전제·규모 가이드는 `workflows/README.md` 참조(오케스트레이터는 규모 `large` 권장).

- 리프 2개: `/dev-toolkit:review-changes` · `test-coverage-boost`
- `review-changes`는 변경 유형별로 다른 플러그인의 리뷰어를 쓴다. Java·TypeScript와 Python·Go·Rust·Kotlin·C++·C#·F#·PHP·Ruby·GDScript는 lang-toolkit, React·Vue는 web-frontend, SQL·스키마는 data-db, Dart는 mobile 리뷰어다. 해당 플러그인이 없으면 제네릭 리뷰로 대신한다.
- 연계(오케스트레이터) 1개: `/dev-toolkit:pre-merge-gate` (리프를 `workflow()`로 엮음, 중첩 1단). 이 플러그인의 `review-changes`와 함께 data-db의 `/data-db:sql-db-audit`, research의 `/research:impact-analysis`를 리프로 부른다.

## 선택 의존
`plugin.json`의 `optionalDependencies`에 data-db, lang-toolkit, web-frontend, security, research, arch, docs를 적었다. 위 워크플로가 부르는 리뷰어·스킬·리프와, 이 플러그인에서 옮겨 간 분석·설계·문서 요소가 이 플러그인들에 있어서다. 마켓에 있으면 함께 설치되고, 설치 뒤 따로 지워도 dev-toolkit은 동작한다(해당 차원만 제네릭 리뷰로 대신하거나 "미실행"으로 표시).

## 옮긴 요소 (B2·B3)
| 옮긴 곳 | 요소 |
|---|---|
| lang-toolkit | 스킬 springboot-patterns, springboot-security, springboot-tdd, springboot-verification, java-coding-standards, jpa-patterns, mybatis-patterns / 에이전트 java-reviewer, typescript-reviewer, java-pro, java-build-resolver / 규칙 원본 `rules-payload/java/` 4종 |
| data-db | 스킬 mysql-patterns, postgres-patterns, database-migrations, database-migration, postgresql-table-design, sql-optimization-patterns, data-throughput-accelerator / 에이전트 database-reviewer, sql-pro, database-architect, database-optimizer / 워크플로 sql-db-audit, migration-verify, db-diff, migration-readiness |
| infra-devops | 스킬 docker-patterns, deployment-patterns, canary-watch, dashboard-builder |
| web-frontend | 스킬 web-artifacts-builder / 에이전트 react-reviewer, vue-reviewer |
| security | 에이전트 security-reviewer / 규칙 원본 `rules-payload/common/security.md` |
| core | 스킬 config-health, terminal-opener |
| agentic | 스킬 mcp-builder |
| research (B3) | 스킬 change-impact, codebase-onboarding, documentation-lookup, exa-search, intent-driven-development, jira-integration, web-research-mcp / 워크플로 codebase-map, impact-analysis, onboard-pack |
| arch (B3) | 스킬 api-design, architecture-decision-records, contract-first, hexagonal-architecture / 에이전트 architect / 워크플로 design-approaches |
| docs (B3) | 스킬 code-tour, knowledge-ops, living-docs-governance / 에이전트 doc-updater |

새 호출명은 `<옮긴 곳>:<이름>`이다(예: `/data-db:sql-db-audit`, `lang-toolkit:java-reviewer`, `/research:impact-analysis`, `arch:architect`). 전체 변환표는 저장소의 이전 위치 문서를 본다.

## 설치
```
/plugin install dev-toolkit --marketplace myjun0731/act
```

## 라이선스
포함된 제3자 자료의 라이선스 고지는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)와 [ATTRIBUTION.md](ATTRIBUTION.md)에 있다.
