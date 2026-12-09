# sdlc

분석 → 설계 → 구현 → 테스트 → 리뷰 → 완료 보고서를 동적 워크플로 단위로 이어 돌리는 파이프라인이다. 각 단계는 스택에 묶이지 않는 제네릭 방식으로 돌고, 같은 마켓의 역할 플러그인(review, qa, build 등)이 설치돼 있으면 그 전문 에이전트·스킬로 리뷰·구현·테스트를 더 깊게 한다. 없으면 제네릭으로 끝까지 간다.

```
claude plugin install sdlc@act
```

```
/sdlc:pipeline 주문 취소 API 추가 — 품질 high
```

- 분석과 설계는 사용자가 통과시킨다. 워크플로 안에서 `작성 → 심사 패널 채점(0~100, 기준별) → 약한 기준부터 보강`을
  사용자가 정한 수준(목표 점수 이상 + 기준별 하한 이상 + 필수 항목 충족)에 닿을 때까지 되풀이한다.
  끝나면 점수·이력·남은 지적을 보여 주고, 사용자는 승인하거나 피드백을 주어 다시 돌리거나 기준을 조정한다.
- 구현부터는 Claude가 알아서 진행한다. 설계가 승인되면 implement → test → review → report 를 묻지 않고 부르고,
  결과에 따라 재시도하거나 사이클을 다시 돈다(게이트 규칙은 `skills/pipeline/SKILL.md`).
- 회고(`/sdlc:retro`)는 모델이 스스로 부르지 않는다(`disable-model-invocation: true`). 프런트매터는 `allowed-tools: Read, Grep, Glob`, `disallowed-tools: Edit, MultiEdit, NotebookEdit, Write`다. In the retro skill the tool restriction is advisory: it was not verified in a run (S3-03 not run). 그래서 쓰기 방지는 모델 자동 호출 금지와 본문 규칙(승인 전 쓰기 없음, Read·Grep·Glob만 사용)에 기댄다.
- 산출물은 대상 레포의 `.sdlc/<slug>/`에 쌓이고, `state.json`으로 중단 후 재개한다. 어떤 단계도 커밋하지 않는다.

## 이전 위치

역할 재분류로 다른 플러그인으로 옮긴 요소다. 옛 호출명은 남기지 않으므로 새 호출명으로 부른다.

<!-- gen:moved-out -->
| 종류 | 이전 호출명 | 새 호출명 |
|---|---|---|
| skill | `sdlc:context-and-decisions` | `docs:context-and-decisions` |
| skill | `sdlc:docs-governance` | `docs:docs-governance` |
| skill | `sdlc:growth-log` | `docs:growth-log` |
| skill | `sdlc:module-governance` | `docs:module-governance` |
| skill | `sdlc:issue-review` | `research:issue-review` |
| skill | `sdlc:product-capability` | `research:product-capability` |
| skill | `sdlc:search-first` | `research:search-first` |
| skill | `sdlc:production-audit` | `review:production-audit` |
<!-- /gen:moved-out -->

## 구성

| 커맨드 | 종류 | 하는 일 |
|---|---|---|
| `/sdlc:pipeline` | 스킬(진행 규약) | 준비 → 분석·설계 관문 → 자동 구간 게이트 → 보고 |
| `/sdlc:analyze` | 워크플로 | 코드·요구·위험 병렬 조사 → 분석서 → **품질 루프** → `01-analysis.md` |
| `/sdlc:design` | 워크플로 | 3각도 접근안 → 설계서 → **품질 루프** → `02-design.md` + `02-tasks.json` |
| `/sdlc:implement` | 워크플로 | 의존 순서·파일 비중첩 묶음으로 병렬 구현 → 빌드 검증·수정 → `03-implementation.md` |
| `/sdlc:test` | 워크플로 | AC→TC 테스트 작성 → 실행 ↔ 실패 수정 루프 → `04-test.md` (`mode:"verify"`는 작성 생략) |
| `/sdlc:review` | 워크플로 | **2계층 리뷰** → 지적별 반박 검증 → 확정 지적 수정·재테스트 → `05-review.md` |
| `/sdlc:report` | 워크플로 | 산출물 종합 → 요구 추적 매트릭스 포함 `REPORT.md` |
| `/sdlc:deliver` | 오케스트레이터 | implement → (test ↔ review 최대 N사이클) → report 를 `workflow()`로 한 번에 |
| `/sdlc:retro` | 스킬(사용자 직접 호출, 읽기 전용) | 보고서 뒤 선택 단계. `.sdlc/<slug>/` 1개와 runguard 이벤트(있으면 최근 세션 5개·세션당 마지막 2,000줄)를 읽고 회고와 규칙 변경안을 응답으로만 낸다 |

## 역할 플러그인 전문성 연계

sdlc의 하드 의존(`dependencies`)은 빈 배열이다. 역할 플러그인 11개는 모두 optional 의존(`optionalDependencies`)으로 선언한다. arch, build, qa, review, research, docs, data-db, security, lang-toolkit, web-frontend, mobile이다. 새로 설치하면 함께 깔리고, 필요 없는 것은 설치 뒤 따로 지워도 된다. 지운 플러그인의 전문 디스패치는 제네릭으로 내려간다.

sdlc는 제네릭 뼈대를 항상 도는 기본층으로 두고, 역할 플러그인 쪽 전문성은 언제든 걷어낼 수 있는 덧붙임 층으로 얹는다. 들여오는 길은 두 가지다. 다른 리뷰어·에이전트 같은 페르소나는 `agentType`으로 디스패치하고, 방법론·지식은 "…스킬 지침이 있으면 적용" 식으로 부드럽게 참조한다. 심사 패널·반박 검증·종료 가드는 제네릭 그대로 둔다(독립 평가자를 전문가로 바꾸지 않는다).

| 단계 | 전문가(agentType) | 소프트 스킬(있으면 적용) |
|---|---|---|
| review — 유형별 | `java-reviewer` · `sql-pro` · `typescript/react/vue-reviewer` · `database-architect` | — |
| review — 보안 상시 | `security-reviewer` (유형 무관, 전 변경 1회) | — |
| test — 작성 | `test-automator` | `test-driven-development` · `springboot-tdd` |
| implement — 빌드 수정 | `build-error-resolver` | `test-driven-development` · `systematic-debugging` |
| design — 접근안(읽기 전용) | `architect` (미설치·오류 시 제네릭) | — |
| design — 작성 | 제네릭(general-purpose, 쓰기 도구 필요 — 읽기 전용 에이전트 지정 금지) | `api-design` · `hexagonal-architecture` · `contract-first` · `architecture-decision-records` |
| analyze — 작성 | — | `codebase-onboarding` |

review는 두 층으로 나뉜다. 제네릭 리뷰는 `4차원 × 변경 파일 전체`로 보고 역할 플러그인 리뷰는 `파일 유형별 특화`로 보는데, 이 두 축을 억지로 맞추지 않고 역할을 갈랐다.
- 1계층(제네릭, 항상 실행): 설계 준수, 요구 추적(분석서 REQ/AC 대조), 정확성, 성능, 유지보수. 설계서와 AC를 아는 층이라 이 일은 여기서만 한다.
- 2계층(덧붙임, 선택): 변경 파일을 유형별로 나눠 유형별 전문 리뷰어가 정확성·보안·성능을 코드 관용구 수준까지 파고든다.
- 보안 상시 레인: `security-reviewer`가 유형과 상관없이 전체 변경을 1회 본다(OWASP·인젝션·권한·시크릿). 겹치지 않도록 제네릭 쪽의 security 차원은 뺐다.
- 두 층과 보안 레인의 지적은 모두 같은 흐름(반박 검증 → 중복 제거 → 수정 → 재테스트)을 탄다.

전문 디스패치는 모두 try/catch로 감싸서, 설치돼 있지 않거나 오류가 나면 제네릭으로 끝까지 간다. `plugin.json`의 `dependencies`는 빈 배열이고, 역할 플러그인은 위 11개를 `optionalDependencies`로만 선언한다. 에이전트가 돌려준 키로 인덱싱하는 객체는 `Object.create(null)`로 만들어 프로토타입 오염을 막는다. 반박 검증이 실패한 지적은 버리지 않고 "미검증 보존"으로 남긴다.

### 풀 워크플로 연계 (에이전트에 더해)

역할 플러그인의 완성 워크플로도 가져다 쓴다. 다만 워크플로는 한 단계까지만 중첩할 수 있어서(workflow 안에서 또 workflow 금지) 어디서 부르느냐에 따라 층이 갈린다.
- deliver 보강(opt-in `augment:true`): 수렴한 뒤 한 번, 역할 플러그인의 리프 워크플로(`research:impact-analysis`·`data-db:sql-db-audit`·`data-db:migration-verify`·`qa:test-coverage-boost`)를 1단 형제로 부르고 결과를 report의 "보강 분석" 절에 싣는다. 결정성을 지키려고 게이트에는 반영하지 않는다. 오케스트레이터는 부르지 않는다.
- 세션/스킬 층(`/sdlc:pipeline`): 중첩 제한이 없으므로 `codebase-map`·`migration-readiness`·`pre-merge-gate` 같은 오케스트레이터까지 부른다(`skills/pipeline/SKILL.md` 참조).

### SDLC 매핑 (역할 플러그인 워크플로)

dev-toolkit `workflows/README.md`에 있던 매핑을 옮겼다. 단계별로 쓸 수 있는 역할 플러그인 워크플로다.
- 분석: `research:codebase-map`, `research:impact-analysis`
- 설계: `arch:design-approaches`
- 테스트: `qa:test-coverage-boost`
- 유지보수·이관: `review:review-changes`, `data-db:sql-db-audit`, `data-db:migration-verify`, `data-db:db-diff`
- 구현은 전용 워크플로를 두지 않는다. 병렬 코드 생성은 충돌·중복 위험이 있어 `feature-dev`나 대화가 맞다.

## 품질 루프 (analyze·design 공통)

```
args.quality = {
  level: "standard" | "high" | "strict",   // 75/60 · 85/70(기본) · 92/80  (목표/하한)
  target: 88, floor: 75,                    // 직접 지정 시 level 보다 우선
  mustHave: ["롤백 절차", "권한 검사 요구"],  // 심사위원 과반이 충족 판정해야 통과
  criteria: [{ key, desc, weight }],        // 기본 기준 대체
  judges: 3, maxRounds: 5, patience: 2
}
```

- 심사위원은 서로 다른 관점(엄격한 검토자·다음 단계 담당자·요청자·사실 검증자·위험)으로 독립 채점한다.
- 점수 = 기준별 심사 평균의 가중 평균. 통과 = `score ≥ target` ∧ `모든 기준 ≥ floor` ∧ `mustHave 게이트 통과`.
- `mustHave` 판정은 심사위원이 프롬프트의 번호로 돌려준 항목을 대조한다. 번호가 없으면 정규화한 뒤 정확히 일치하는지로 대신 판정한다(부분 일치로 잘못 맞는 일을 막으려고). 게이트는 이렇게 동작한다. 평가된 항목 중 하나라도 과반이 미충족으로 보면 막는다. 필수 항목이 있는데 절반 넘게 평가되지 않았으면 '심사 누락'으로 막는다. 평가되지 않은 항목이 소수일 때만 통과를 막지 않는다(`0/0(미평가)`로 표시).
- 보강은 언제나 지금까지 나온 최고본에서 시작한다. `patience` 라운드 연속으로 0.5점 넘게 오르지 않으면 정체로 멈춘다.
- 재실행: `previous`(기존 문서)만 주면 먼저 채점, `feedback`도 주면 반영본부터 작성.

**기본 채점 기준**

| 분석 | 가중치 | 설계 | 가중치 |
|---|---|---|---|
| completeness 요구 완전성 | 3 | traceability REQ/AC→설계→TASK→TC | 3 |
| evidence 현황 근거(file:line) | 2 | soundness 구조 타당성·결정 근거 | 2 |
| clarity 판정 가능한 AC | 2 | implementability 작업 구체성·순서 | 2 |
| scope 범위·가정·제약·빌드법 | 1 | testability AC별 테스트 정의 | 2 |
| risk 영향·위험 | 1 | risk 위험·완화·롤백 | 1 |

## 전제·주의

- 하드 의존은 없다(`dependencies: []`). 전문 리뷰어·에이전트·스킬은 `optionalDependencies`의 역할 플러그인에서 온다. allinone으로 설치하면 함께 깔리고, 단독 설치해도 선택 의존이 따라 설치된다. 역할 플러그인 에이전트가 없으면 빌드 검증·테스트 작성·보안 상시 레인은 같은 지시로 제네릭 에이전트가 맡고(`agent()`는 설치되지 않은 `agentType`에 `agent type '…' not found` 오류를 던진다), 유형별 전문 리뷰만 생략된다. 에이전트가 있는데 결과 없이 끝나면(사용자가 멈췄거나 실패) 제네릭으로 다시 돌리지 않고 실패로 기록한다. 사용자가 권한 거부 규칙으로 `security-reviewer`를 막으면 보안 레인이 실패로 기록되어 deliver는 매번 `partial`로 끝난다.
- 역할 플러그인은 `optionalDependencies`로 선언한다. arch, build, qa, review, research, docs, data-db, security, lang-toolkit, web-frontend, mobile의 11개다. 단계가 이 플러그인의 에이전트·스킬을 부르기 때문이다(예: 설계 접근안의 `architect`, 분석의 `codebase-onboarding`). 새로 설치하면 함께 깔리고, 필요 없으면 설치 뒤 따로 지워도 된다. 지운 플러그인의 전문 디스패치는 위와 같이 제네릭으로 내려간다.
- sdlc에 있던 스킬 중 `context-and-decisions`, `docs-governance`, `growth-log`, `module-governance`는 docs로, `issue-review`, `product-capability`, `search-first`는 research로, `production-audit`는 review로 옮겼다. 새 이름은 `docs:growth-log`처럼 바뀐 플러그인 이름을 쓴다.
- 레포를 바꾸는 단계는 implement·test·review(fix)다. 커밋은 하지 않는다. 보고서를 보고 사용자가 정한다.
- 작업 트리가 깨끗한 상태에서 시작하는 것이 좋다(리뷰가 `baseRef` 대비 변경을 본다).
- 규모: 분석·설계 1라운드 ≈ 작성 1 + 심사 N, 구현 ≈ 작업 수 + 2, 리뷰 ≈ 제네릭 4 + 유형 수 + 보안 1 + 지적 수 + 수정 파일 수.
  `/config`의 Dynamic workflow size는 Claude가 새 워크플로를 쓸 때의 권고일 뿐 상한이 아니어서 저장된 `sdlc:*` 워크플로의 실행 규모는 바뀌지 않는다. `Large workflow` 경고는 에이전트가 기본 25개(크기를 직접 골랐으면 그 크기의 에이전트 수)를 넘거나 예상 토큰이 150만을 넘을 때 뜨며 실행을 막지 않는다. 런타임 한도(실행당 에이전트 1,000개 등)는 이 설정과 무관하게 적용된다.
- 실행 승인은 권한 규칙 `Workflow`(모든 워크플로) 또는 `Workflow(sdlc:deliver)`처럼 워크플로 이름별로 허용한다. 이름은 정확히 일치해야 하며 `Workflow(sdlc:*)` 같은 와일드카드는 매칭되지 않는다.
- 자체 저작물.

## 스킬·에이전트 목록

<!-- inventory:begin -->
### 스킬 (19)

| 스킬 | 설명 |
|---|---|
| `brownfield-retrospective` | Run a structured engineering process retroactively on an existing project slice — audit, reconstruct decisions, build a four-axis gap register, then … |
| `context-and-decisions` | Govern stable domain context with a narrowly scoped CONTEXT.md, and route hard-to-reverse decisions to the architecture-decision-records skill. |
| `docs-governance` | Route broad documentation-governance requests to existing act skills and run an opt-in, read-only audit of mapped doc roles, links, ADR indexes, and … |
| `growth-log` | Write growth log entries that extract reusable patterns from completed work (root cause, transferable rule, recognizable signal) instead of diary-sty… |
| `issue-review` | Review a GitHub issue the way a code review checks a PR — fetch it with gh, check it against the codebase, find duplicates, assign severity, and draf… |
| `module-governance` | Establish or maintain a business module's local agent instructions, domain-context links, and interface ownership. |
| `opensource-pipeline` | Open-source pipeline: fork, sanitize, and package private projects for safe public release via forker, sanitizer, and packager stages. |
| `orch-add-feature` | Orchestrate building a brand-new feature end to end — research, plan, TDD implementation, review, and gated commit — by delegating each phase to the … |
| `orch-build-mvp` | Orchestrate bootstrapping a working MVP from a design or spec document — plan thin vertical slices, scaffold the first slice, then run a generator-ev… |
| `orch-change-feature` | Orchestrate altering an existing, working feature to new desired behavior — update its tests to the new spec, change the implementation to match, rev… |
| `orch-fix-defect` | Orchestrate fixing a bug — reproduce it as a failing regression test, fix to green, review, and gated commit — by delegating each phase to the matchi… |
| `orch-pipeline` | Shared orchestration engine behind the orch-* skill family — the gated Research-Plan-TDD-Review-Commit pipeline mapped onto act's sdlc stages. |
| `orch-refine-code` | Orchestrate a behavior-preserving refactor — confirm tests are green, restructure without changing behavior, keep tests green, review, and gated comm… |
| `pipeline` | SDLC pipeline protocol that chains analysis → design → implementation → test → review → report as sdlc dynamic workflow units, with judge-panel quali… |
| `product-capability` | Translate PRD intent, roadmap asks, or product discussions into an implementation-ready capability plan that exposes constraints, invariants, interfa… |
| `production-audit` | Local-evidence production readiness audit for shipped apps, pre-launch reviews, post-merge checks, and "what breaks in prod?" questions without sendi… |
| `retro` | User-invoked, read-only retrospective of one finished sdlc run (one `.sdlc/<slug>/` folder, plus optional runguard events) that reports what went wel… |
| `search-first` | Research-before-coding workflow: search npm/PyPI, MCP servers, skills, and GitHub for existing tools before writing custom code, then adopt, extend, … |
| `story-lifecycle` | Manage a file-based epic → story → sprint development loop without an external project management tool. |
<!-- inventory:end -->
