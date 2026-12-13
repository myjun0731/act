# dev-toolkit

레거시·품질, 설계·협업, 디버깅·TDD 같은 일상 개발 작업을 돕던 범용 스킬·에이전트·동적 워크플로 묶음이었다. 3.0.0의 역할별 재분류로 요소를 모두 역할 플러그인으로 옮겼고, 이제 요소가 없는 껍데기다. 특정 회사·제품 정보는 넣지 않는다.

> **폐기 예정 껍데기.** 이 플러그인에는 스킬·에이전트·워크플로·커맨드가 없다. 업데이트만 해도 쓰던 기능이 끊기지 않도록 역할 플러그인 13개를 의존으로 함께 설치한다. dev-toolkit 껍데기는 3.2.0에서 제거한다. 그 전까지 SessionStart에서 폐기 공지가 나온다.

## 들어 있는 것
스킬·에이전트·커맨드·동적 워크플로가 없다. 예전 이름으로 부르던 요소는 옮긴 플러그인 이름을 붙여 `<옮긴 곳>:<이름>`으로 부른다. 구 이름 별칭은 없다.

## 변환표
구 이름 → 새 이름 전체 표는 저장소의 [`docs/taxonomy/RENAMES.md`](../../docs/taxonomy/RENAMES.md)에 있다. 슬래시 커맨드, `workflow()` 호출, `agentType` 값을 따로 적었다. 업데이트한 뒤 할 일은 [`docs/taxonomy/MIGRATION-3.0.md`](../../docs/taxonomy/MIGRATION-3.0.md)를 본다.

| 옮긴 곳 | 요소 |
|---|---|
| lang-toolkit | 스킬 springboot-patterns, springboot-security, springboot-tdd, springboot-verification, java-coding-standards, jpa-patterns, mybatis-patterns / 에이전트 java-reviewer, typescript-reviewer, java-pro, java-build-resolver / 규칙 원본 `rules-payload/java/` 4종 |
| data-db | 스킬 mysql-patterns, postgres-patterns, database-migrations, database-migration, postgresql-table-design, sql-optimization-patterns, data-throughput-accelerator / 에이전트 database-reviewer, sql-pro, database-architect, database-optimizer / 워크플로 sql-db-audit, migration-verify, db-diff, migration-readiness |
| infra-devops | 스킬 docker-patterns, deployment-patterns, canary-watch, dashboard-builder |
| web-frontend | 스킬 web-artifacts-builder / 에이전트 react-reviewer, vue-reviewer |
| security | 에이전트 security-reviewer / 규칙 원본 `rules-payload/common/security.md` |
| core | 스킬 config-health, terminal-opener |
| agentic | 스킬 mcp-builder |
| research | 스킬 change-impact, codebase-onboarding, documentation-lookup, exa-search, intent-driven-development, jira-integration, web-research-mcp / 워크플로 codebase-map, impact-analysis, onboard-pack |
| arch | 스킬 api-design, architecture-decision-records, contract-first, hexagonal-architecture / 에이전트 architect / 워크플로 design-approaches |
| docs | 스킬 code-tour, knowledge-ops, living-docs-governance / 에이전트 doc-updater |
| build | 스킬 api-connector-builder, backend-patterns, coding-standards, content-hash-cache-pattern, error-handling, finishing-a-development-branch, git-workflow, inherit-legacy-style, latency-critical-systems, mailtrap-email-integration, systematic-debugging, using-git-worktrees / 에이전트 build-error-resolver, legacy-modernizer |
| qa | 스킬 ai-regression-testing, benchmark, browser-qa, click-path-audit, e2e-testing, module-regression, pypict, test-collaboration, test-driven-development, verification-before-completion, windows-desktop-e2e / 에이전트 test-automator / 워크플로 test-coverage-boost / 커맨드 test-coverage |
| review | 스킬 codehealth-mcp, conventional-commit-review, plankton-code-quality / 워크플로 review-changes, pre-merge-gate |

새 호출명 예: `/data-db:sql-db-audit`, `lang-toolkit:java-reviewer`, `/research:impact-analysis`, `arch:architect`, `/review:review-changes`, `/qa:test-coverage`, `build:systematic-debugging`. 동적 워크플로 설명은 옮긴 플러그인의 `workflows/README.md`에 있다.

## 의존
`plugin.json`의 `dependencies`에 역할 플러그인 13개(agentic, arch, build, core, data-db, docs, infra-devops, lang-toolkit, qa, research, review, security, web-frontend)를 적었다. 이 플러그인에서 옮겨 간 요소가 이 플러그인들에 있어서다. 이 목록은 `docs/taxonomy/mapping.json`에서 생성된다. 선택 의존(`optionalDependencies`)은 두지 않는다. 같은 이름을 두 곳에 적으면 하드 의존으로 처리되기 때문이다.

## 축소
13개 의존이 함께 깔려 상시 로드 비용이 늘어난다. 상시 토큰(`claude plugin details`의 Always-on, 저장소 `docs/taxonomy/cost-measured.json`)으로 2.1.0의 dev-toolkit은 6,190, 지금 껍데기(0)와 13개 의존의 합은 16,660이다(3.1.0에서 ADR-046 축소 뒤 다시 잰 값, 3.0.0 측정 때는 18,626). 쓰지 않는 역할은 지워도 된다. 껍데기를 먼저 지운 뒤 쓰지 않는 역할을 지운다. 껍데기를 지워도 의존 플러그인은 남는다.

```
claude plugin uninstall dev-toolkit@act
claude plugin uninstall <쓰지 않는 플러그인>@act
```

| 플러그인 | 상시 토큰 | 지워도 되는 경우 |
|---|---|---|
| lang-toolkit | 4,498 | Java·Spring이나 다른 언어 스택 스킬을 쓰지 않을 때. 비용이 큰 쪽이다 |
| agentic | 3,249 | 에이전트·하네스 설계 스킬과 mcp-builder를 쓰지 않을 때. 비용이 큰 쪽이다 |
| web-frontend | 1,880 | 프론트엔드 리뷰어와 웹 아티팩트 스킬을 쓰지 않을 때 |
| infra-devops | 1,438 | Docker·배포·카나리 스킬을 쓰지 않을 때 |
| data-db | 891 | DB 스킬·에이전트와 SQL 감사·이관 워크플로를 쓰지 않을 때 |

처음부터 필요한 것만 설치하려면 dev-toolkit 대신 역할 플러그인을 직접 설치한다. 예: 설계·구현·리뷰만 쓰면 `arch`, `build`, `review`.

## 롤백
3.0.0에서 막히는 일이 생기면 마지막 2.x GA 태그 `v2.1.0`으로 돌아갈 수 있다. 아래 두 절차(B를 먼저 쓴다, ADR-043)는 `docs/taxonomy/MIGRATION-3.0.md`, CHANGELOG 3.0.0 Rollback 절과 같은 명령이다.

절차 B(로컬 클론, 주 경로). 사전 확인(S-3b)과 실제 저장소 태그로 한 확인(`tax_e2e.py s3b-rollback-real`)을 모두 마친 절차다. `<dir>`은 클론할 로컬 경로다.

```
git clone --branch v2.1.0 --depth 1 https://github.com/myjun0731/act <dir>
claude plugin uninstall dev-toolkit@act
claude plugin marketplace remove act
claude plugin marketplace add <dir>
claude plugin install dev-toolkit@act
```

절차 A(원격 태그 고정, 대안). 원격 `#ref` 고정은 네트워크가 필요해 사전 확인을 하지 못했다(S-3a). 절차 B를 쓸 수 없을 때만 쓰고, 플러그인 캐시 때문에 구버전이 깔리지 않으면 절차 B로 돌아간다.

```
claude plugin uninstall research@act
claude plugin uninstall arch@act
claude plugin uninstall build@act
claude plugin uninstall review@act
claude plugin uninstall docs@act
claude plugin uninstall dev-toolkit@act
claude plugin marketplace remove act
claude plugin marketplace add myjun0731/act#v2.1.0
claude plugin install dev-toolkit@act
```

어느 절차든 그다음 전에 쓰던 플러그인을 `claude plugin install <플러그인>@act`로 다시 설치하고, `/core:setup`으로 `rules/dev-toolkit/` 페이로드를 되살린다. `migrate.py --apply`를 썼다면 `settings.json.bak-*`를 원래 이름으로 복원한다.

다시 최신으로 올라오려면 `claude plugin marketplace remove act`, `claude plugin marketplace add myjun0731/act`, `claude plugin update dev-toolkit@act` 순서로 실행한다.

## 설치
```
/plugin install dev-toolkit --marketplace myjun0731/act
```

## 라이선스
포함된 제3자 자료의 라이선스 고지는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)와 [ATTRIBUTION.md](ATTRIBUTION.md)에 있다.
