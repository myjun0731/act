# 제3자 고지 (Third-party notices)

> **이 플러그인에는 제3자 파일이 없다.** 3.0.0 분류 개편(B2·B3·B4)으로 아래에 적힌 스킬·에이전트·커맨드·규칙은 모두
> 다른 플러그인으로 옮겨 갔고, dev-toolkit에는 `plugin.json`, README, 이 고지와 `ATTRIBUTION.md`만 남았다.
> 그래서 아래의 `skills/…`, `agents/…`, `commands/…`, `rules/…` 경로와 "각 스킬 폴더의 `LICENSE`·`LICENSE.txt`"는
> 이 플러그인 안에 없다. 이 문서는 내재화 당시의 이력 기록이다.
>
> 지금 파일과 라이선스 원문이 있는 곳:
>
> | 출처 | 받은 플러그인 (고지 파일) | 라이선스 원문 |
> |---|---|---|
> | ECC | lang-toolkit·data-db·core·security·infra-devops·web-frontend (`THIRD_PARTY_NOTICES.md`), research·arch·build·qa·review·docs (`ATTRIBUTION.md`) | 각 고지 파일 |
> | Anthropic Agent Skills | agentic `mcp-builder`, web-frontend `web-artifacts-builder` (`THIRD_PARTY_NOTICES.md`·`ATTRIBUTION.md`) | `plugins/agentic/skills/mcp-builder/LICENSE.txt`, `plugins/web-frontend/skills/web-artifacts-builder/LICENSE.txt` |
> | Superpowers | build (`finishing-a-development-branch`, `systematic-debugging`, `using-git-worktrees`), qa (`test-driven-development`, `verification-before-completion`) (`ATTRIBUTION.md`) | 각 스킬 폴더의 `LICENSE` |
> | pypict-claude-skill | qa `pypict` (`ATTRIBUTION.md`) | `plugins/qa/skills/pypict/LICENSE` |
> | wshobson/agents | data-db·lang-toolkit·build·qa (`ATTRIBUTION.md`) | 각 고지 파일 |

## ECC (Everything Claude Code)
- 출처: https://github.com/affaan-m/ECC
- 가져온 커밋: `4adeee6732a12d1540f49a4d50a38ce8c97f9a53` (v2.2.3)
- 라이선스: MIT (아래 원문)

### 가져온 파일
- 스킬: `skills/springboot-patterns`, `skills/springboot-security`, `skills/springboot-tdd`, `skills/springboot-verification`, `skills/java-coding-standards`, `skills/jpa-patterns`, `skills/mybatis-patterns`, `skills/mysql-patterns`, `skills/postgres-patterns`, `skills/database-migrations`
- 스킬 (0.2.0에 추가, 같은 커밋): `skills/inherit-legacy-style`, `skills/change-impact`, `skills/module-regression`, `skills/click-path-audit`, `skills/api-design`, `skills/e2e-testing`, `skills/architecture-decision-records`, `skills/git-workflow`
- 스킬 (0.3.0에 추가, 같은 커밋): `skills/intent-driven-development`, `skills/conventional-commit-review`
- 커맨드 (0.3.0에 추가): `commands/test-coverage.md`
- 스킬 (0.11.0에 추가, 같은 커밋): `skills/coding-standards`, `skills/error-handling`, `skills/content-hash-cache-pattern`, `skills/latency-critical-systems`, `skills/code-tour`, `skills/terminal-opener` — 변경 내용은 ATTRIBUTION.md 6차 추가
- 스크립트 (0.12.1): `skills/config-health/scripts/` 4개(ECC 저장소 루트 `scripts/config-health.py`·`config_health_*.py`) — ATTRIBUTION.md
- 스킬 (W5, 같은 커밋): `skills/api-connector-builder`, `skills/codehealth-mcp`, `skills/web-research-mcp`(원본 `deep-research`), `skills/exa-search`, `skills/jira-integration`, `skills/knowledge-ops`, `skills/mailtrap-email-integration`, `skills/plankton-code-quality` — ATTRIBUTION.md 7차 추가
- 에이전트: `agents/java-reviewer.md`, `agents/java-build-resolver.md`, `agents/database-reviewer.md`
- 규칙: `rules/java/coding-style.md`, `rules/java/patterns.md`, `rules/java/security.md`, `rules/java/testing.md`, `rules/common/security.md` → `rules-payload/`에 보관

### 변경한 내용
- `agents/java-reviewer.md`: description의 "MUST BE USED for all Java code changes."를
  "Use when reviewing Java code changes."로 바꿈. 모든 Java 변경에 자동 위임되는 것을 막기 위함.
- 위 커밋과 비교해 아래 파일을 수정했다. 주로 act에 없는 ECC 스킬·훅·명령 참조를 빼거나 dev-toolkit 이름으로 바꾸고,
  바뀐 API·제품명과 예제 코드 오류를 바로잡았다. 자세한 내용은 ATTRIBUTION.md와 CHANGELOG.
  - 스킬 `SKILL.md`: `springboot-patterns`, `springboot-security`, `springboot-tdd`, `springboot-verification`,
    `java-coding-standards`, `jpa-patterns`, `mysql-patterns`, `postgres-patterns`, `database-migrations`,
    `inherit-legacy-style`, `module-regression`, `click-path-audit`, `api-design`, `e2e-testing`,
    `architecture-decision-records`, `git-workflow`, `intent-driven-development`, `coding-standards`, `error-handling`,
    `content-hash-cache-pattern`, `latency-critical-systems`, `code-tour`, `terminal-opener`, `api-connector-builder`,
    `codehealth-mcp`, `exa-search`, `jira-integration`, `knowledge-ops`, `mailtrap-email-integration`,
    `plankton-code-quality`, `web-research-mcp`(원본 `deep-research`), `mybatis-patterns`
  - 스킬의 다른 파일: `terminal-opener/scripts/open-terminal.js`, `module-regression/templates/REGRESSION.example.md`,
    `config-health/scripts/config-health.py`·`config_health_paths.py`·`config_health_scan.py`
  - 커맨드: `commands/test-coverage.md`
  - 에이전트: `agents/java-reviewer.md`, `agents/java-build-resolver.md`, `agents/database-reviewer.md`
  - 규칙: `rules-payload/java/coding-style.md`, `rules-payload/java/patterns.md`, `rules-payload/java/testing.md`,
    `rules-payload/java/security.md`
  - ATTRIBUTION.md에 적은 앞선 ECC 내재화분도 같은 커밋과 비교하면 다르다:
    스킬 `SKILL.md` `browser-qa`, `ai-regression-testing`, `test-collaboration`, `windows-desktop-e2e`,
    `docker-patterns`, `deployment-patterns`, `canary-watch`, `hexagonal-architecture`, `contract-first`,
    `data-throughput-accelerator`, `backend-patterns`, `dashboard-builder`, `benchmark`, `config-health`,
    `living-docs-governance`, `documentation-lookup`, 에이전트 `security-reviewer`, `typescript-reviewer`,
    `react-reviewer`, `vue-reviewer`, `architect`, `build-error-resolver`, `doc-updater`.
- 뺀 파일: `skills/terminal-opener/agents/openai.yaml`(Codex 메타).
- 그 외 가져온 파일은 원본 그대로다(`change-impact`, `conventional-commit-review`,
  `database-migrations/examples/`, `config_health_constants.py`,
  `rules-payload/common/security.md`, `codebase-onboarding`,
  `test-collaboration/templates/`).

### 일부러 뺀 것
- `rules/java/hooks.md`, `rules/common/`의 security 외 파일: ECC 훅·에이전트를 전제로 하거나
  ("ALWAYS create new objects" 같은) 전역 강제 규칙이라 기존 코드베이스와 충돌할 수 있음.

### 원본 라이선스

```
MIT License

Copyright (c) 2026 Affaan Mustafa

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Anthropic Agent Skills (0.4.0에 추가)
- 출처: https://github.com/anthropics/skills, 커밋 `e4bb5d960d87126ff3b3a8af1a104b7db67560ba`
- 라이선스: Apache License 2.0 (각 스킬 폴더의 `LICENSE.txt`)
- 가져온 파일: `skills/web-artifacts-builder`, `skills/mcp-builder`
- 변경(Apache-2.0 §4(b)에 따른 고지 — 아래 파일은 원본에서 수정됐다):
  web-artifacts-builder `SKILL.md`·`scripts/init-artifact.sh`·`scripts/bundle-artifact.sh`,
  mcp-builder `SKILL.md`·`reference/evaluation.md`·`reference/mcp_best_practices.md`·`reference/node_mcp_server.md`·
  `reference/python_mcp_server.md`·`scripts/connections.py`·`scripts/evaluation.py`·`scripts/requirements.txt`.
  나머지 파일은 원본 그대로다. 바뀐 내용은 릴리스마다 CHANGELOG에 적는다.

## Superpowers (0.4.0에 추가)
- 출처: https://github.com/obra/superpowers, 커밋 `22f0b463e7a5e579904dd6211a520321035526f7`
- 라이선스: MIT, Copyright (c) 2025 Jesse Vincent (각 스킬 폴더의 `LICENSE`)
- 가져온 파일: `skills/finishing-a-development-branch`, `skills/systematic-debugging`, `skills/test-driven-development`,
  `skills/using-git-worktrees`, `skills/verification-before-completion`
- 변경: 다른 스킬을 가리키는 `superpowers:<이름>` 표기를 `dev-toolkit:<이름>`으로 바꿨다.
  `superpowers:writing-skills`는 이 플러그인에 없어서 공식 `skill-creator:skill-creator`로 바꿨다.
  ECC의 `skills/click-path-audit`에 있던 같은 표기도 함께 바꿨다.
  그 밖에 `systematic-debugging`의 `find-polluter.sh`(테스트 파일 찾기, 테스트마다 실행 전후 상태 비교)도 고쳤다.
  위 커밋과 비교해 수정한 파일: `finishing-a-development-branch/SKILL.md`, `systematic-debugging/SKILL.md`·
  `condition-based-waiting.md`·`defense-in-depth.md`·`root-cause-tracing.md`·`find-polluter.sh`,
  `test-driven-development/SKILL.md`·`writing-good-tests.md`, `using-git-worktrees/SKILL.md`.
  나머지 파일(`verification-before-completion/SKILL.md`, `condition-based-waiting-example.ts`)은 원본 그대로다.

## pypict-claude-skill (0.4.0에 추가)
- 출처: https://github.com/omkamal/pypict-claude-skill, 커밋 `fbda212bca79dfa7611be12527b102c89cc8faeb`
- 라이선스: MIT, Omar Kamal Hosney (`skills/pypict/LICENSE`)
- 가져온 파일: `SKILL.md`, `scripts/`, `references/`, `examples/` → `skills/pypict/`
- 변경: `SKILL.md`, `scripts/pict_helper.py`·`scripts/README.md`, `references/examples.md`·`references/pict_syntax.md`,
  `examples/README.md`·`examples/atm-test-plan.md`·`examples/gearbox-test-plan.md`를 수정했다
  (예: 예시 통계·테스트 표를 실제 모델 기준으로 다시 계산, `pict_helper.py` 인코딩·종료 코드 수정). 자세한 내용은 CHANGELOG.

## wshobson/agents (0.10.0에 추가)
- 출처: https://github.com/wshobson/agents, 커밋 `34e50fee32114afd9475f25d81492712f08cb71c` (2026-11-23)
- 라이선스: MIT, Copyright (c) 2024 Seth Hobson (아래 원문)

### 가져온 파일
- 에이전트: `agents/java-pro.md`, `agents/sql-pro.md`, `agents/database-architect.md`,
  `agents/database-optimizer.md`, `agents/legacy-modernizer.md`, `agents/test-automator.md`
- 스킬: `skills/postgresql-table-design`, `skills/sql-optimization-patterns`, `skills/database-migration`
  (각각 `SKILL.md` + `references/details.md`)

### 변경한 내용
- 에이전트 `name:`에서 원본의 플러그인 접두사를 제거했다
  (`database-design-database-architect` → `database-architect`,
  `database-migrations-database-optimizer` → `database-optimizer`,
  `framework-migration-legacy-modernizer` → `legacy-modernizer`,
  `unit-testing-test-automator` → `test-automator`).
  `java-pro`, `sql-pro`는 원본부터 접두사가 없었다.
- 스킬 frontmatter에 `metadata.origin: wshobson/agents`를 추가했다.
- 본문을 고친 에이전트: `database-architect`, `java-pro`, `sql-pro`, `test-automator`(제품명·버전 갱신,
  act에 없는 에이전트 참조 교체). `database-optimizer`, `legacy-modernizer`는 `name:`만 바꿨다.
- 본문을 고친 스킬 파일: `postgresql-table-design`, `sql-optimization-patterns`, `database-migration`의
  `SKILL.md`와 `references/details.md` 모두(잘못된 SQL·예제 코드와 PostgreSQL 동작 설명 정정, 롤백 예시 보강).
  자세한 내용은 ATTRIBUTION.md와 CHANGELOG.

### 비고
- 원본은 같은 에이전트를 여러 플러그인에 중복 수록한다. `database-architect`는 `database-design`,
  `database-optimizer`는 `database-migrations`, `legacy-modernizer`는 `framework-migration`,
  `test-automator`는 `unit-testing` 변형을 가져왔다(변형 간 차이는 `name:`/`model:`뿐).
- `skills/database-migration`(단수)은 ECC에서 온 기존 `skills/database-migrations`(복수)와 이름이 비슷하다.
  전자는 ORM(Sequelize/TypeORM/Prisma) 마이그레이션 중심, 후자는 범용 스키마 마이그레이션 패턴.

### 원본 라이선스

```
MIT License

Copyright (c) 2024 Seth Hobson

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
