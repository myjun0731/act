# ACT : Agentic Claude Toolkit

개인이 만들어 쓰는 Claude Code 플러그인 마켓플레이스(공개). 마켓 이름은 `act`.

```
/plugin install allinone --marketplace myjun0731/act
```

셸에서는 `claude plugin install allinone --marketplace https://github.com/myjun0731/act.git`

새 PC라면 먼저 공식 마켓플레이스가 등록돼 있어야 한다. `claude`를 대화형으로 한 번 실행하면 자동으로 등록되고, 바로 셸에서 설치하려면 아래를 먼저 실행한다.

```
claude plugin marketplace add anthropics/claude-plugins-official
```

이게 없으면 공식 플러그인이 설치되지 않고 allinone이 로드되지 않는다.

나중에 allinone에 의존성이 추가되면 Claude Code 2.1.319 이상에서는 `claude plugin update allinone@act`(또는 `/plugin` 의 Update now) 뒤 `/reload-plugins` 를 실행하면 새 플러그인이 함께 설치된다. 그보다 오래된 버전이면 `claude plugin install <새 플러그인>@act`로 따로 설치한다.

## 채널/대상별 설치

채널 4개(개발자 베타 → 공개 베타 → RC → 정식)를 git 브랜치로 운영한다. 설치할 때 `#<ref>`로 채널을 고른다.

| 대상 | 명령 | 채널 |
|---|---|---|
| 일반/안정 | `claude plugin marketplace add myjun0731/act` | 정식(main) |
| 공개 베타 | `claude plugin marketplace add myjun0731/act#beta` | 공개 베타 |
| RC 검증 | `claude plugin marketplace add myjun0731/act#rc` | RC |
| 최신 개발본(불안정) | `claude plugin marketplace add myjun0731/act#dev` | 개발자 베타 |
| 특정 버전 고정 | `claude plugin marketplace add myjun0731/act#v2.0.0` | 그 버전 |

- `#<ref>`를 빼면 기본 브랜치 `main`, 즉 정식을 따라간다. 베타를 받으려면 `#beta`를 명시한다.
- 브랜치 ref(`#beta` 등)는 그 채널의 새 버전을 계속 따라가고, 태그 ref(`#v2.0.0` 등)는 그 버전에 고정된다. 버전 목록은 [Releases](https://github.com/myjun0731/act/releases)에 있다.
- 채널 전환: `claude plugin marketplace remove act`(이 마켓에서 설치한 act 플러그인이 모두 제거된다) 후 다른 ref로 다시 추가하고, `claude plugin install allinone@act`(및 따로 설치했던 opt-in 플러그인 `claude plugin install <플러그인>@act`)로 다시 설치한다. 한 PC에서는 채널 하나만 쓸 수 있다.

## 채널별 안정성

| 채널 | 브랜치 | 버전 예 | 안정성 |
|---|---|---|---|
| 정식 | `main` | `2.0.0` | 릴리스된 상태만 |
| RC | `rc` | `2.0.0-rc.1` | 정식 직전 검증본 |
| 공개 베타 | `beta` | `2.0.0-beta.1` | 안정화 중 |
| 개발자 베타 | `dev` | `2.0.0-dev.1` | 작업 중인 최신본, 깨질 수 있음 |

버전별 변경 내용은 [CHANGELOG.md](CHANGELOG.md)에 있다.

## 플러그인

| 플러그인 | 상태 | 내용 |
|---|---|---|
| allinone | 0.5.8 | act의 기본 묶음을 한 번에 설치하는 메타 플러그인이다. core·sdlc·design-eng·agentic·overkill·recursive-research, 역할 플러그인(research·arch·build·qa·review·docs), 대상·스택·도메인 플러그인(lang-toolkit·security·data-db·web-frontend·mobile·infra-devops·web3·ml·media-docs)과 공식 플러그인 8종이 함께 설치된다. runguard·obsidian·dev-toolkit은 들어 있지 않다. |
| dev-toolkit | 0.12.13 | 폐기됨(3.2.0에서 제거). 3.0.0 분류 개편으로 스킬·에이전트·워크플로·커맨드를 모두 역할 플러그인으로 옮긴 껍데기다. 설치하면 옮겨 간 곳(lang-toolkit·data-db·infra-devops·web-frontend·security·core·agentic·research·arch·docs·build·qa·review)을 의존성으로 함께 설치한다. allinone 미포함. 아래 "dev-toolkit 폐기와 축소" 참고. |
| core | 0.5.18 | 비밀 파일 가드와 prettier 훅, 상태줄, `/remember`·`/recall` 메모리 커맨드를 제공하는 공통 기반이다. `/core:setup`으로 규칙을 설치하고, 스킬 8개로 `~/.claude` 설정을 정리·점검하고 스킬 품질을 확인하며 새 터미널 창을 열고, `core:route`로 개발 요청을 설치된 요소에 연결한다(기본 꺼짐). allinone 포함. |
| sdlc | 0.7.15 | 분석→설계→구현→테스트→리뷰→보고서를 동적 워크플로 7개로 이어 주는 개발 파이프라인이다(`/sdlc:pipeline`). 분석·설계는 정한 품질 점수에 닿을 때까지 반복하고, 회고 스킬 `/sdlc:retro`와 HITL 질문 형식 `pipeline/hitl-gate.md`도 들어 있다. allinone 포함. |
| research | 0.1.5 | 분석 역할 플러그인이다. 요구·수용 기준 정리, 선행 조사, 코드 이해, 영향 분석을 맡는다. 스킬 10개와 동적 워크플로 3개(`codebase-map`, `impact-analysis`, `onboard-pack`)를 3.0.0 분류 개편에서 dev-toolkit·sdlc에서 옮겨 왔다. allinone 포함. |
| arch | 0.1.4 | 설계 역할 플러그인이다. 아키텍처, API·계약, ADR, 설계안 비교를 맡는다. 스킬 4개, `architect` 에이전트, 동적 워크플로 `design-approaches`를 3.0.0 분류 개편에서 dev-toolkit에서 옮겨 왔다. allinone 포함. |
| build | 0.1.3 | 구현 역할 플러그인이다. 언어 중립 코딩 표준·구현 패턴, 빌드 오류 복구, 체계적 디버깅, git 통합을 맡는다. 스킬 12개와 에이전트 2개(`build-error-resolver`, `legacy-modernizer`)를 3.0.0 분류 개편에서 dev-toolkit에서 옮겨 왔다. allinone 포함. |
| review | 0.1.6 | 리뷰 역할 플러그인이다. 변경·커밋·릴리스 준비 리뷰와 머지 게이트를 맡는다. 스킬 4개와 동적 워크플로 2개(`review-changes`, `pre-merge-gate`)를 3.0.0 분류 개편에서 dev-toolkit·sdlc에서 옮겨 왔다. allinone 포함. |
| docs | 0.1.3 | 문서 역할 플러그인이다. 문서 거버넌스, 결정 맥락(ADR 작성은 arch), 지식 관리, 모듈 거버넌스, 성장 기록, 코드 투어를 맡는다. 스킬 7개와 `doc-updater` 에이전트를 3.0.0 분류 개편에서 dev-toolkit·sdlc에서 옮겨 왔다. allinone 포함. |
| agentic | 0.5.1 | 에이전트의 아키텍처, 루프, 파이프라인을 설계하고 평가하는 스킬 43개다. 에이전트 보안 설계와 멀티에이전트 협의 방법, CodeAct·LLMCompiler·블랙보드·LATS·관찰 마스킹 같은 설계 기법도 다룬다. allinone 포함. |
| design-eng | 0.2.5 | UI 디자인과 애니메이션 작업용 스킬 7개다. 화면 동작을 다듬거나 애니메이션을 넣을 곳을 찾을 때 쓴다. allinone 포함. |
| overkill | 0.1.6 | 실용적인 답 대신 고급 자료구조·분산 알고리즘·니치 프레임워크 같은 극대화된 대안을 복잡도 점수와 함께 보여 준다. 지금 방식보다 나은 선택지가 있는지 넓게 살펴볼 때 쓴다. allinone 포함. |
| recursive-research | 2.2.2 | 질문을 하위 질문으로 나눠 재귀적으로 조사하고 출처마다 신뢰 등급을 매긴다. 디스크 체크포인트가 있어 컨텍스트가 압축돼도 조사를 이어 갈 수 있다. allinone 포함. |
| lang-toolkit | 0.2.10 | C++·C#·F#·Go·Kotlin·Python·Rust·TypeScript 등 언어와 Django·FastAPI·Laravel·NestJS·Rails 같은 백엔드 프레임워크, Java·Spring·JPA·MyBatis 스킬 50개, 언어별 리뷰어·빌드 해결 에이전트 21개다. allinone 포함. |
| security | 0.1.6 | 보안 리뷰, OWASP Top 10:2025 외곽 진단, 버그바운티, 리버스 엔지니어링, 트레이딩 에이전트 보안, 에이전트 보안 강화, Claude 설정 보안 스캔 스킬 7개와 보안 리뷰 에이전트다. allinone 포함. |
| data-db | 0.1.9 | PostgreSQL·MySQL 스키마 설계와 쿼리 튜닝, 마이그레이션, 대량 적재, ClickHouse·Redis 스킬 9개, DB 설계·최적화·리뷰 에이전트 4개, 이관 점검 동적 워크플로 4개다. allinone 포함. |
| web-frontend | 0.2.9 | React·Vue·Angular·Nuxt·Next.js·Vite, 접근성·i18n·모션·디자인 시스템·SEO, 웹 아티팩트 빌더 스킬 23개와 React·Vue 리뷰어, React 빌드 오류를 고치는 에이전트다. allinone 포함. |
| mobile | 0.3.4 | Android/KMP·Compose·Flutter 스킬 5개와 Flutter 리뷰어·Dart 빌드 해결 에이전트 2개다. allinone 포함. |
| infra-devops | 0.1.8 | Kubernetes·Terraform·Flox·Uncloud, 홈랩 네트워크(VLAN·DNS·WireGuard), 네트워크 진단, Docker·배포·카나리 점검·모니터링 대시보드 스킬 19개다. allinone 포함. |
| web3 | 0.1.5 | DeFi AMM 보안, EVM 토큰 소수점, keccak256 해시, 예측시장 오라클과 리스크를 검토하는 스킬 5개다. allinone 포함. |
| ml | 0.2.7 | PyTorch 패턴, ML 도입, 추천 파이프라인, 벵골어 NLP, MLE 워크플로 스킬 5개와 PyTorch 빌드 해결 에이전트다. allinone 포함. |
| media-docs | 0.1.10 | Manim 영상, UI 데모 녹화, HTML 슬라이드와 fal.ai·VideoDB·Nutrient·Google Workspace·Blender 연동 스킬 9개다. allinone 포함. |
| obsidian | 0.1.4 | Obsidian 볼트를 Claude에서 읽고 쓰게 해 주는 MCP 서버다. allinone 미포함. MCP 서버와 설치 때 입력하는 API 키(userConfig)가 있어야 동작하므로 필요한 사람만 따로 설치한다: `claude plugin install obsidian@act`. |
| qa | 0.2.3 | 시험 역할 플러그인이다. TDD, E2E, 회귀, PICT 시험 설계, 커버리지 보강, 완료 전 검증을 맡는다. 스킬 11개, `test-automator` 에이전트, `test-coverage` 커맨드, 동적 워크플로 `test-coverage-boost`를 3.0.0 분류 개편에서 dev-toolkit에서 옮겨 왔고, 예전 웹 QA·시각 회귀 안내 문서도 그대로 있다. allinone 포함. |
| runguard | 0.6.3 | 위험한 셸 명령을 막고 실행 기록, 반복 실패 차단, 편집 범위 freeze, 기대 플러그인 목록 대조, StopFailure 기록을 제공하는 안전 훅이다(레포마다 `/runguard:enable`로 켬). allinone 미포함. opt-in 가드라서, 훅이 명령을 막고 레포에 기록을 쓰기 때문에 따로 설치하게 했다: `claude plugin install runguard@act`. 설치한 사람만 레지스트리 대조와 StopFailure 기록을 받는다(CLI 2.1.322·2.1.331에서 확인). |

> **`core` 이름 주의**: 다른 마켓에도 `core`라는 이름의 플러그인이 있을 수 있다. act의 `core`는 이름을 바꾸지 않으므로, 두 마켓의 `core`를 함께 켜면 `/core:...` 커맨드와 스킬이 어느 쪽 것인지 헷갈릴 수 있다. 같은 이름의 플러그인이 여러 마켓에서 켜져 있으면 세션 시작 때 core의 `session_check.py`가 경고하니, 그때는 한쪽(`claude plugin disable core@<다른 마켓>`)을 끈다. 새 역할 플러그인(research, arch, build, review, docs)의 이름은 다른 마켓과 겹치지 않는지 `scripts/check_names.py`로 확인했다.

## 역할별 플러그인

아래 표는 `scripts/gen_taxonomy.py`가 `docs/taxonomy/taxonomy.json`에서 만든다. 손으로 고치지 않는다.

<!-- gen:roles -->
| 역할 | 플러그인 | 요소 수 | 설치 명령 | allinone 포함 | 상시 토큰 |
|---|---|---|---|---|---|
| foundation | core | 10 | `claude plugin install core@act` | 포함 | 555 |
| foundation | runguard | 5 | `claude plugin install runguard@act` | 미포함 | 166 |
| foundation | sdlc | 18 | `claude plugin install sdlc@act` | 포함 | 779 |
| research | research | 13 | `claude plugin install research@act` | 포함 | 695 |
| arch | arch | 6 | `claude plugin install arch@act` | 포함 | 360 |
| build | build | 14 | `claude plugin install build@act` | 포함 | 893 |
| qa | qa | 14 | `claude plugin install qa@act` | 포함 | 829 |
| review | review | 6 | `claude plugin install review@act` | 포함 | 267 |
| docs | docs | 8 | `claude plugin install docs@act` | 포함 | 547 |
| object | agentic | 43 | `claude plugin install agentic@act` | 포함 | 3,249 |
| object | data-db | 17 | `claude plugin install data-db@act` | 포함 | 891 |
| object | infra-devops | 19 | `claude plugin install infra-devops@act` | 포함 | 1,438 |
| object | security | 8 | `claude plugin install security@act` | 포함 | 558 |
| stack | lang-toolkit | 71 | `claude plugin install lang-toolkit@act` | 포함 | 4,498 |
| stack | mobile | 7 | `claude plugin install mobile@act` | 포함 | 506 |
| stack | web-frontend | 26 | `claude plugin install web-frontend@act` | 포함 | 1,880 |
| domain | design-eng | 7 | `claude plugin install design-eng@act` | 포함 | 487 |
| domain | media-docs | 9 | `claude plugin install media-docs@act` | 포함 | 644 |
| domain | ml | 6 | `claude plugin install ml@act` | 포함 | 416 |
| domain | obsidian | 0 | `claude plugin install obsidian@act` | 미포함 | 0 |
| domain | web3 | 5 | `claude plugin install web3@act` | 포함 | 372 |
| vendored | overkill | 1 | `claude plugin install overkill@act` | 포함 | 78 |
| vendored | recursive-research | 1 | `claude plugin install recursive-research@act` | 포함 | 81 |
| shell | dev-toolkit | 0 | `claude plugin install dev-toolkit@act` | 미포함 | 0 |
| bundle | allinone | 0 | `claude plugin install allinone@act` | - | 0 |

> 요소 수는 skill·agent·workflow·command 합이다. 상시 토큰은 `docs/taxonomy/cost-measured.json` 값이다.
<!-- /gen:roles -->

## dev-toolkit 폐기와 축소

dev-toolkit은 3.0.0에서 폐기됐고 3.2.0에서 마켓에서 제거된다. 요소는 모두 역할 플러그인으로 옮겨 갔고, 구 호출명(`dev-toolkit:<이름>`)은 동작하지 않는다. 구 이름 → 신 이름은 `docs/taxonomy/RENAMES.md`에 있고, `/core:setup`의 이행 점검(`migrate.py`)이 사용자 설정에 남은 구 이름을 찾아 준다. dev-toolkit이 켜져 있으면 세션 시작 때 core가 같은 안내를 띄운다.

dev-toolkit을 업데이트하면 의존성으로 역할 플러그인 13개가 함께 설치되어 상시 로드 비용이 늘어난다. 상시 토큰(위 표의 값, `claude plugin details`의 Always-on)으로 2.1.0의 dev-toolkit 하나는 6,190이었고, 지금 껍데기(0)와 13개 의존의 합은 16,660이다(3.1.0에서 ADR-046 축소 뒤 다시 잰 값, 3.0.0 측정 때는 18,626). 쓰지 않는 역할은 지워도 된다. 껍데기를 먼저 지운 뒤 쓰지 않는 역할을 지운다. 껍데기를 지워도 의존 플러그인은 남는다.

```
claude plugin uninstall dev-toolkit@act
claude plugin uninstall <쓰지 않는 플러그인>@act
```

| 플러그인 | 상시 토큰 | 지워도 되는 경우 |
|---|---|---|
| lang-toolkit | 4,498 | Java·Spring이나 다른 언어 스택 스킬을 쓰지 않을 때. 비용이 큰 쪽이다 |
| agentic | 3,249 | 에이전트·하네스 설계 스킬과 mcp-builder를 쓰지 않을 때. 비용이 큰 쪽이다 |

비필수 트래픽을 끈 환경(`CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`)에서는 업데이트가 껍데기 버전만 올리고 13개 의존을 설치하지 않는다("dependencies still unresolved"). 그때는 쓰는 역할을 `claude plugin install <플러그인>@act`로 직접 설치한다.

sdlc만 새로 설치하면 선택 의존 11개(arch, build, data-db, docs, lang-toolkit, mobile, qa, research, review, security, web-frontend)가 마켓에 있는 대로 함께 설치되어 상시 토큰 합이 12,703(sdlc 779 포함)이 된다. 선택 의존 플러그인들의 선택 의존도 이 11개 안에 있어서 더 따라 설치되는 플러그인은 없고, 폐기된 dev-toolkit도 설치되지 않는다. 선택 의존은 설치 뒤 `claude plugin uninstall <플러그인>@act`로 하나씩 지워도 sdlc는 켜진 채로 남는다.

처음부터 필요한 것만 설치하려면 dev-toolkit 대신 역할 플러그인을 직접 설치한다. 되돌리는 절차는 `plugins/dev-toolkit/README.md`의 Rollback 절에 있다.

## 메인테이너

릴리스·채널 승격·태그 규칙은 [RELEASE.md](RELEASE.md)에 있다.
