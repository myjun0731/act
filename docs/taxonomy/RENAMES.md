# 호출명 변환표 (RENAMES)

생성물이다. 손으로 고치지 않는다. 원천은 `docs/taxonomy/mapping.json`, 다시 만들기는 `python scripts/gen_taxonomy.py --write --target renames_md`.

이동 요소 99개의 구 호출명 → 신 호출명. 호출 형태(slash, `workflow()`, `agentType`)마다 그 종류에 해당하는 열에만 값이 있다. skill과 command는 slash, workflow는 slash와 `workflow()`, agent는 `agentType`이다. 별칭은 없다(AC-008-6). 구 이름은 이동한 버전부터 동작하지 않는다.

| 목적지 | 종류 | 구 이름 | 신 이름 | slash | `workflow()` | `agentType` |
|---|---|---|---|---|---|---|
| agentic | skill | `dev-toolkit:mcp-builder` | `agentic:mcp-builder` | `/dev-toolkit:mcp-builder` → `/agentic:mcp-builder` | - | - |
| arch | skill | `dev-toolkit:api-design` | `arch:api-design` | `/dev-toolkit:api-design` → `/arch:api-design` | - | - |
| arch | skill | `dev-toolkit:architecture-decision-records` | `arch:architecture-decision-records` | `/dev-toolkit:architecture-decision-records` → `/arch:architecture-decision-records` | - | - |
| arch | skill | `dev-toolkit:contract-first` | `arch:contract-first` | `/dev-toolkit:contract-first` → `/arch:contract-first` | - | - |
| arch | skill | `dev-toolkit:hexagonal-architecture` | `arch:hexagonal-architecture` | `/dev-toolkit:hexagonal-architecture` → `/arch:hexagonal-architecture` | - | - |
| arch | agent | `dev-toolkit:architect` | `arch:architect` | - | - | `dev-toolkit:architect` → `arch:architect` |
| arch | workflow | `dev-toolkit:design-approaches` | `arch:design-approaches` | `/dev-toolkit:design-approaches` → `/arch:design-approaches` | `workflow('dev-toolkit:design-approaches')` → `workflow('arch:design-approaches')` | - |
| build | skill | `dev-toolkit:api-connector-builder` | `build:api-connector-builder` | `/dev-toolkit:api-connector-builder` → `/build:api-connector-builder` | - | - |
| build | skill | `dev-toolkit:backend-patterns` | `build:backend-patterns` | `/dev-toolkit:backend-patterns` → `/build:backend-patterns` | - | - |
| build | skill | `dev-toolkit:coding-standards` | `build:coding-standards` | `/dev-toolkit:coding-standards` → `/build:coding-standards` | - | - |
| build | skill | `dev-toolkit:content-hash-cache-pattern` | `build:content-hash-cache-pattern` | `/dev-toolkit:content-hash-cache-pattern` → `/build:content-hash-cache-pattern` | - | - |
| build | skill | `dev-toolkit:error-handling` | `build:error-handling` | `/dev-toolkit:error-handling` → `/build:error-handling` | - | - |
| build | skill | `dev-toolkit:finishing-a-development-branch` | `build:finishing-a-development-branch` | `/dev-toolkit:finishing-a-development-branch` → `/build:finishing-a-development-branch` | - | - |
| build | skill | `dev-toolkit:git-workflow` | `build:git-workflow` | `/dev-toolkit:git-workflow` → `/build:git-workflow` | - | - |
| build | skill | `dev-toolkit:inherit-legacy-style` | `build:inherit-legacy-style` | `/dev-toolkit:inherit-legacy-style` → `/build:inherit-legacy-style` | - | - |
| build | skill | `dev-toolkit:latency-critical-systems` | `build:latency-critical-systems` | `/dev-toolkit:latency-critical-systems` → `/build:latency-critical-systems` | - | - |
| build | skill | `dev-toolkit:mailtrap-email-integration` | `build:mailtrap-email-integration` | `/dev-toolkit:mailtrap-email-integration` → `/build:mailtrap-email-integration` | - | - |
| build | skill | `dev-toolkit:systematic-debugging` | `build:systematic-debugging` | `/dev-toolkit:systematic-debugging` → `/build:systematic-debugging` | - | - |
| build | skill | `dev-toolkit:using-git-worktrees` | `build:using-git-worktrees` | `/dev-toolkit:using-git-worktrees` → `/build:using-git-worktrees` | - | - |
| build | agent | `dev-toolkit:build-error-resolver` | `build:build-error-resolver` | - | - | `dev-toolkit:build-error-resolver` → `build:build-error-resolver` |
| build | agent | `dev-toolkit:legacy-modernizer` | `build:legacy-modernizer` | - | - | `dev-toolkit:legacy-modernizer` → `build:legacy-modernizer` |
| core | skill | `dev-toolkit:config-health` | `core:config-health` | `/dev-toolkit:config-health` → `/core:config-health` | - | - |
| core | skill | `dev-toolkit:terminal-opener` | `core:terminal-opener` | `/dev-toolkit:terminal-opener` → `/core:terminal-opener` | - | - |
| data-db | skill | `dev-toolkit:data-throughput-accelerator` | `data-db:data-throughput-accelerator` | `/dev-toolkit:data-throughput-accelerator` → `/data-db:data-throughput-accelerator` | - | - |
| data-db | skill | `dev-toolkit:database-migration` | `data-db:database-migration` | `/dev-toolkit:database-migration` → `/data-db:database-migration` | - | - |
| data-db | skill | `dev-toolkit:database-migrations` | `data-db:database-migrations` | `/dev-toolkit:database-migrations` → `/data-db:database-migrations` | - | - |
| data-db | skill | `dev-toolkit:mysql-patterns` | `data-db:mysql-patterns` | `/dev-toolkit:mysql-patterns` → `/data-db:mysql-patterns` | - | - |
| data-db | skill | `dev-toolkit:postgres-patterns` | `data-db:postgres-patterns` | `/dev-toolkit:postgres-patterns` → `/data-db:postgres-patterns` | - | - |
| data-db | skill | `dev-toolkit:postgresql-table-design` | `data-db:postgresql-table-design` | `/dev-toolkit:postgresql-table-design` → `/data-db:postgresql-table-design` | - | - |
| data-db | skill | `dev-toolkit:sql-optimization-patterns` | `data-db:sql-optimization-patterns` | `/dev-toolkit:sql-optimization-patterns` → `/data-db:sql-optimization-patterns` | - | - |
| data-db | agent | `dev-toolkit:database-architect` | `data-db:database-architect` | - | - | `dev-toolkit:database-architect` → `data-db:database-architect` |
| data-db | agent | `dev-toolkit:database-optimizer` | `data-db:database-optimizer` | - | - | `dev-toolkit:database-optimizer` → `data-db:database-optimizer` |
| data-db | agent | `dev-toolkit:database-reviewer` | `data-db:database-reviewer` | - | - | `dev-toolkit:database-reviewer` → `data-db:database-reviewer` |
| data-db | agent | `dev-toolkit:sql-pro` | `data-db:sql-pro` | - | - | `dev-toolkit:sql-pro` → `data-db:sql-pro` |
| data-db | workflow | `dev-toolkit:db-diff` | `data-db:db-diff` | `/dev-toolkit:db-diff` → `/data-db:db-diff` | `workflow('dev-toolkit:db-diff')` → `workflow('data-db:db-diff')` | - |
| data-db | workflow | `dev-toolkit:migration-readiness` | `data-db:migration-readiness` | `/dev-toolkit:migration-readiness` → `/data-db:migration-readiness` | `workflow('dev-toolkit:migration-readiness')` → `workflow('data-db:migration-readiness')` | - |
| data-db | workflow | `dev-toolkit:migration-verify` | `data-db:migration-verify` | `/dev-toolkit:migration-verify` → `/data-db:migration-verify` | `workflow('dev-toolkit:migration-verify')` → `workflow('data-db:migration-verify')` | - |
| data-db | workflow | `dev-toolkit:sql-db-audit` | `data-db:sql-db-audit` | `/dev-toolkit:sql-db-audit` → `/data-db:sql-db-audit` | `workflow('dev-toolkit:sql-db-audit')` → `workflow('data-db:sql-db-audit')` | - |
| docs | skill | `dev-toolkit:code-tour` | `docs:code-tour` | `/dev-toolkit:code-tour` → `/docs:code-tour` | - | - |
| docs | skill | `sdlc:context-and-decisions` | `docs:context-and-decisions` | `/sdlc:context-and-decisions` → `/docs:context-and-decisions` | - | - |
| docs | skill | `sdlc:docs-governance` | `docs:docs-governance` | `/sdlc:docs-governance` → `/docs:docs-governance` | - | - |
| docs | skill | `sdlc:growth-log` | `docs:growth-log` | `/sdlc:growth-log` → `/docs:growth-log` | - | - |
| docs | skill | `dev-toolkit:knowledge-ops` | `docs:knowledge-ops` | `/dev-toolkit:knowledge-ops` → `/docs:knowledge-ops` | - | - |
| docs | skill | `dev-toolkit:living-docs-governance` | `docs:living-docs-governance` | `/dev-toolkit:living-docs-governance` → `/docs:living-docs-governance` | - | - |
| docs | skill | `sdlc:module-governance` | `docs:module-governance` | `/sdlc:module-governance` → `/docs:module-governance` | - | - |
| docs | agent | `dev-toolkit:doc-updater` | `docs:doc-updater` | - | - | `dev-toolkit:doc-updater` → `docs:doc-updater` |
| infra-devops | skill | `dev-toolkit:canary-watch` | `infra-devops:canary-watch` | `/dev-toolkit:canary-watch` → `/infra-devops:canary-watch` | - | - |
| infra-devops | skill | `dev-toolkit:dashboard-builder` | `infra-devops:dashboard-builder` | `/dev-toolkit:dashboard-builder` → `/infra-devops:dashboard-builder` | - | - |
| infra-devops | skill | `dev-toolkit:deployment-patterns` | `infra-devops:deployment-patterns` | `/dev-toolkit:deployment-patterns` → `/infra-devops:deployment-patterns` | - | - |
| infra-devops | skill | `dev-toolkit:docker-patterns` | `infra-devops:docker-patterns` | `/dev-toolkit:docker-patterns` → `/infra-devops:docker-patterns` | - | - |
| lang-toolkit | skill | `dev-toolkit:java-coding-standards` | `lang-toolkit:java-coding-standards` | `/dev-toolkit:java-coding-standards` → `/lang-toolkit:java-coding-standards` | - | - |
| lang-toolkit | skill | `dev-toolkit:jpa-patterns` | `lang-toolkit:jpa-patterns` | `/dev-toolkit:jpa-patterns` → `/lang-toolkit:jpa-patterns` | - | - |
| lang-toolkit | skill | `dev-toolkit:mybatis-patterns` | `lang-toolkit:mybatis-patterns` | `/dev-toolkit:mybatis-patterns` → `/lang-toolkit:mybatis-patterns` | - | - |
| lang-toolkit | skill | `dev-toolkit:springboot-patterns` | `lang-toolkit:springboot-patterns` | `/dev-toolkit:springboot-patterns` → `/lang-toolkit:springboot-patterns` | - | - |
| lang-toolkit | skill | `dev-toolkit:springboot-security` | `lang-toolkit:springboot-security` | `/dev-toolkit:springboot-security` → `/lang-toolkit:springboot-security` | - | - |
| lang-toolkit | skill | `dev-toolkit:springboot-tdd` | `lang-toolkit:springboot-tdd` | `/dev-toolkit:springboot-tdd` → `/lang-toolkit:springboot-tdd` | - | - |
| lang-toolkit | skill | `dev-toolkit:springboot-verification` | `lang-toolkit:springboot-verification` | `/dev-toolkit:springboot-verification` → `/lang-toolkit:springboot-verification` | - | - |
| lang-toolkit | agent | `dev-toolkit:java-build-resolver` | `lang-toolkit:java-build-resolver` | - | - | `dev-toolkit:java-build-resolver` → `lang-toolkit:java-build-resolver` |
| lang-toolkit | agent | `dev-toolkit:java-pro` | `lang-toolkit:java-pro` | - | - | `dev-toolkit:java-pro` → `lang-toolkit:java-pro` |
| lang-toolkit | agent | `dev-toolkit:java-reviewer` | `lang-toolkit:java-reviewer` | - | - | `dev-toolkit:java-reviewer` → `lang-toolkit:java-reviewer` |
| lang-toolkit | agent | `dev-toolkit:typescript-reviewer` | `lang-toolkit:typescript-reviewer` | - | - | `dev-toolkit:typescript-reviewer` → `lang-toolkit:typescript-reviewer` |
| qa | skill | `dev-toolkit:ai-regression-testing` | `qa:ai-regression-testing` | `/dev-toolkit:ai-regression-testing` → `/qa:ai-regression-testing` | - | - |
| qa | skill | `dev-toolkit:benchmark` | `qa:benchmark` | `/dev-toolkit:benchmark` → `/qa:benchmark` | - | - |
| qa | skill | `dev-toolkit:browser-qa` | `qa:browser-qa` | `/dev-toolkit:browser-qa` → `/qa:browser-qa` | - | - |
| qa | skill | `dev-toolkit:click-path-audit` | `qa:click-path-audit` | `/dev-toolkit:click-path-audit` → `/qa:click-path-audit` | - | - |
| qa | skill | `dev-toolkit:e2e-testing` | `qa:e2e-testing` | `/dev-toolkit:e2e-testing` → `/qa:e2e-testing` | - | - |
| qa | skill | `dev-toolkit:module-regression` | `qa:module-regression` | `/dev-toolkit:module-regression` → `/qa:module-regression` | - | - |
| qa | skill | `dev-toolkit:pypict` | `qa:pypict` | `/dev-toolkit:pypict` → `/qa:pypict` | - | - |
| qa | skill | `dev-toolkit:test-collaboration` | `qa:test-collaboration` | `/dev-toolkit:test-collaboration` → `/qa:test-collaboration` | - | - |
| qa | skill | `dev-toolkit:test-driven-development` | `qa:test-driven-development` | `/dev-toolkit:test-driven-development` → `/qa:test-driven-development` | - | - |
| qa | skill | `dev-toolkit:verification-before-completion` | `qa:verification-before-completion` | `/dev-toolkit:verification-before-completion` → `/qa:verification-before-completion` | - | - |
| qa | skill | `dev-toolkit:windows-desktop-e2e` | `qa:windows-desktop-e2e` | `/dev-toolkit:windows-desktop-e2e` → `/qa:windows-desktop-e2e` | - | - |
| qa | agent | `dev-toolkit:test-automator` | `qa:test-automator` | - | - | `dev-toolkit:test-automator` → `qa:test-automator` |
| qa | workflow | `dev-toolkit:test-coverage-boost` | `qa:test-coverage-boost` | `/dev-toolkit:test-coverage-boost` → `/qa:test-coverage-boost` | `workflow('dev-toolkit:test-coverage-boost')` → `workflow('qa:test-coverage-boost')` | - |
| qa | command | `dev-toolkit:test-coverage` | `qa:test-coverage` | `/dev-toolkit:test-coverage` → `/qa:test-coverage` | - | - |
| research | skill | `dev-toolkit:change-impact` | `research:change-impact` | `/dev-toolkit:change-impact` → `/research:change-impact` | - | - |
| research | skill | `dev-toolkit:codebase-onboarding` | `research:codebase-onboarding` | `/dev-toolkit:codebase-onboarding` → `/research:codebase-onboarding` | - | - |
| research | skill | `dev-toolkit:documentation-lookup` | `research:documentation-lookup` | `/dev-toolkit:documentation-lookup` → `/research:documentation-lookup` | - | - |
| research | skill | `dev-toolkit:exa-search` | `research:exa-search` | `/dev-toolkit:exa-search` → `/research:exa-search` | - | - |
| research | skill | `dev-toolkit:intent-driven-development` | `research:intent-driven-development` | `/dev-toolkit:intent-driven-development` → `/research:intent-driven-development` | - | - |
| research | skill | `sdlc:issue-review` | `research:issue-review` | `/sdlc:issue-review` → `/research:issue-review` | - | - |
| research | skill | `dev-toolkit:jira-integration` | `research:jira-integration` | `/dev-toolkit:jira-integration` → `/research:jira-integration` | - | - |
| research | skill | `sdlc:product-capability` | `research:product-capability` | `/sdlc:product-capability` → `/research:product-capability` | - | - |
| research | skill | `sdlc:search-first` | `research:search-first` | `/sdlc:search-first` → `/research:search-first` | - | - |
| research | skill | `dev-toolkit:web-research-mcp` | `research:web-research-mcp` | `/dev-toolkit:web-research-mcp` → `/research:web-research-mcp` | - | - |
| research | workflow | `dev-toolkit:codebase-map` | `research:codebase-map` | `/dev-toolkit:codebase-map` → `/research:codebase-map` | `workflow('dev-toolkit:codebase-map')` → `workflow('research:codebase-map')` | - |
| research | workflow | `dev-toolkit:impact-analysis` | `research:impact-analysis` | `/dev-toolkit:impact-analysis` → `/research:impact-analysis` | `workflow('dev-toolkit:impact-analysis')` → `workflow('research:impact-analysis')` | - |
| research | workflow | `dev-toolkit:onboard-pack` | `research:onboard-pack` | `/dev-toolkit:onboard-pack` → `/research:onboard-pack` | `workflow('dev-toolkit:onboard-pack')` → `workflow('research:onboard-pack')` | - |
| review | skill | `dev-toolkit:codehealth-mcp` | `review:codehealth-mcp` | `/dev-toolkit:codehealth-mcp` → `/review:codehealth-mcp` | - | - |
| review | skill | `dev-toolkit:conventional-commit-review` | `review:conventional-commit-review` | `/dev-toolkit:conventional-commit-review` → `/review:conventional-commit-review` | - | - |
| review | skill | `dev-toolkit:plankton-code-quality` | `review:plankton-code-quality` | `/dev-toolkit:plankton-code-quality` → `/review:plankton-code-quality` | - | - |
| review | skill | `sdlc:production-audit` | `review:production-audit` | `/sdlc:production-audit` → `/review:production-audit` | - | - |
| review | workflow | `dev-toolkit:pre-merge-gate` | `review:pre-merge-gate` | `/dev-toolkit:pre-merge-gate` → `/review:pre-merge-gate` | `workflow('dev-toolkit:pre-merge-gate')` → `workflow('review:pre-merge-gate')` | - |
| review | workflow | `dev-toolkit:review-changes` | `review:review-changes` | `/dev-toolkit:review-changes` → `/review:review-changes` | `workflow('dev-toolkit:review-changes')` → `workflow('review:review-changes')` | - |
| security | skill | `agentic:agent-security-hardening` | `security:agent-security-hardening` | `/agentic:agent-security-hardening` → `/security:agent-security-hardening` | - | - |
| security | agent | `dev-toolkit:security-reviewer` | `security:security-reviewer` | - | - | `dev-toolkit:security-reviewer` → `security:security-reviewer` |
| web-frontend | skill | `dev-toolkit:web-artifacts-builder` | `web-frontend:web-artifacts-builder` | `/dev-toolkit:web-artifacts-builder` → `/web-frontend:web-artifacts-builder` | - | - |
| web-frontend | agent | `dev-toolkit:react-reviewer` | `web-frontend:react-reviewer` | - | - | `dev-toolkit:react-reviewer` → `web-frontend:react-reviewer` |
| web-frontend | agent | `dev-toolkit:vue-reviewer` | `web-frontend:vue-reviewer` | - | - | `dev-toolkit:vue-reviewer` → `web-frontend:vue-reviewer` |
