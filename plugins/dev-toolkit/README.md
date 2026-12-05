# dev-toolkit

레거시·품질, 설계·협업, 디버깅·TDD 같은 일상 개발 작업을 돕던 범용 스킬·에이전트·동적 워크플로 묶음이다. 역할별 재분류로 요소를 모두 역할 플러그인으로 옮겼다. 특정 회사·제품 정보는 넣지 않는다.

> **역할별 재분류 진행 중.** Java·Spring, DB, 인프라, 프론트엔드, 보안 요소(B2), 분석·설계·문서 요소(B3), 구현·테스트·리뷰 요소(B4)를 역할 플러그인으로 옮겼다(아래 "옮긴 요소"). 이제 이 플러그인에는 스킬·에이전트·워크플로·커맨드가 없다. 다음 단계에서 dev-toolkit은 역할 플러그인을 함께 설치하는 껍데기가 된다.

## 들어 있는 것
스킬·에이전트·커맨드·동적 워크플로가 없다. 예전 이름으로 부르던 요소는 아래 표의 옮긴 곳에서 `<옮긴 곳>:<이름>`으로 부른다. `workflows/README.md`는 이전 문서로 남아 있고, 다음 단계에서 지운다.

## 의존
`plugin.json`의 `dependencies`에 역할 플러그인 13개(agentic, arch, build, core, data-db, docs, infra-devops, lang-toolkit, qa, research, review, security, web-frontend)를 적었다. 이 플러그인에서 옮겨 간 요소가 이 플러그인들에 있어서다. 이 목록은 `docs/taxonomy/mapping.json`에서 생성된다. 선택 의존(`optionalDependencies`)은 두지 않는다. 같은 이름을 두 곳에 적으면 하드 의존으로 처리되기 때문이다.

## 옮긴 요소 (B2·B3·B4)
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
| build (B4) | 스킬 api-connector-builder, backend-patterns, coding-standards, content-hash-cache-pattern, error-handling, finishing-a-development-branch, git-workflow, inherit-legacy-style, latency-critical-systems, mailtrap-email-integration, systematic-debugging, using-git-worktrees / 에이전트 build-error-resolver, legacy-modernizer |
| qa (B4) | 스킬 ai-regression-testing, benchmark, browser-qa, click-path-audit, e2e-testing, module-regression, pypict, test-collaboration, test-driven-development, verification-before-completion, windows-desktop-e2e / 에이전트 test-automator / 워크플로 test-coverage-boost / 커맨드 test-coverage |
| review (B4) | 스킬 codehealth-mcp, conventional-commit-review, plankton-code-quality / 워크플로 review-changes, pre-merge-gate |

새 호출명은 `<옮긴 곳>:<이름>`이다(예: `/data-db:sql-db-audit`, `lang-toolkit:java-reviewer`, `/research:impact-analysis`, `arch:architect`, `/review:review-changes`, `/qa:test-coverage`, `build:systematic-debugging`). 전체 변환표는 저장소의 이전 위치 문서를 본다.

## 설치
```
/plugin install dev-toolkit --marketplace myjun0731/act
```

## 라이선스
포함된 제3자 자료의 라이선스 고지는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)와 [ATTRIBUTION.md](ATTRIBUTION.md)에 있다.
