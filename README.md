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
| allinone | 0.5.4 | 메타 플러그인: core·dev-toolkit·sdlc·design-eng·agentic·overkill·recursive-research + 공식 플러그인 8종 |
| dev-toolkit | 0.12.6 | Java·Spring·DB·레거시·설계·협업·디버깅·TDD·PICT·MCP·코드 품질·외부 연동(Jira·CodeScene·Exa·웹 조사 등, MCP 필요) 스킬 62, 동적 워크플로 11, 리뷰·구현 에이전트 16, 커버리지 커맨드, 규칙 원본 |
| core | 0.5.7 | 비밀파일 가드·prettier 훅, 상태줄, /remember·/recall, /core:setup, 설정 정리·스킬 점검 스킬 5 |
| sdlc | 0.7.0 | 분석→설계→구현→테스트→리뷰→보고서 동적 워크플로 7 + 진행 스킬(`/sdlc:pipeline`) + 스킬 18(orch-* 시나리오 오케스트레이션 6, production-audit, search-first, 회고 `/sdlc:retro`(읽기 전용, 도구 제한은 advisory), 이슈 리뷰·문서·모듈 거버넌스·스토리 진행·오픈소스 공개 파이프라인 등). HITL 게이트 질문 형식(`pipeline/hitl-gate.md`)은 기존 게이트의 형식만 정하고 게이트를 늘리지 않는다. 분석·설계는 사용자 지정 품질까지 반복, 이후 자동 연계. review는 2계층(제네릭+유형별 전문 리뷰어+보안 상시 레인), dev-toolkit 전문 에이전트·스킬 재사용(의존, 미설치 시 제네릭 폴백). 토큰 모델 라우팅(judges·리뷰어·verify→sonnet, 기계→haiku). allinone 포함 |
| agentic | 0.4.5 | 에이전트 아키텍처·루프·파이프라인·보안 설계·평가·멀티에이전트 협의 스킬 41 (외부 원본 내재화, MIT) |
| design-eng | 0.2.2 | 디자인·애니메이션 스킬 7종 |
| overkill | 0.1.3 | 더 고급·극대화된 대안을 복잡도 점수와 함께 제시 (santiago-vargas-de-kruijf/claude-overkill 사본, MIT) |
| recursive-research | 2.2.1 | 출처 등급·체크포인트를 갖춘 재귀 심층 조사 (Anjos2/recursive-research 사본, MIT) |
| lang-toolkit | 0.2.3 | 언어·백엔드 프레임워크 스킬 (C++·C#·F#·Go·Kotlin·Perl·Python·Rust·TypeScript·Bun, Django·FastAPI·Laravel·NestJS·Prisma·Quarkus·Rails·Ktor·tinystruct, Godot) 43, 언어별 리뷰어·빌드 해결 에이전트 17. ECC 내재화, allinone 미포함 |
| security | 0.1.2 | 보안 리뷰·OWASP Top 10:2025 외곽 진단·버그바운티·리버스 엔지니어링·트레이딩 에이전트 보안·Claude 설정 스캔(AgentShield) 스킬 6. ECC 내재화, allinone 미포함 |
| data-db | 0.1.2 | ClickHouse·Redis 스킬 2. ECC 내재화, allinone 미포함 |
| web-frontend | 0.2.4 | React·Vue·Angular·Nuxt·Next.js·Vite, 접근성·i18n·모션·디자인 시스템 스킬 22(React 패턴·성능·테스트, SEO 포함), react-build-resolver 에이전트. ECC 내재화, allinone 미포함 |
| mobile | 0.3.0 | Android/KMP·Compose·Flutter 스킬 5, Flutter 리뷰어·Dart 빌드 해결 에이전트 2. ECC 내재화, allinone 미포함 |
| infra-devops | 0.1.3 | Kubernetes·Terraform·Flox·Uncloud, 홈랩 네트워크·네트워크 진단·Platform Factory 스킬 15. ECC 내재화, allinone 미포함 |
| web3 | 0.1.2 | DeFi AMM 보안·EVM 소수점·keccak256·예측시장 검토 스킬 5. ECC 내재화, allinone 미포함 |
| ml | 0.2.2 | PyTorch·ML 도입·추천 파이프라인·벵골어 NLP·MLE 워크플로 스킬 5, pytorch-build-resolver 에이전트. ECC 내재화, allinone 미포함 |
| media-docs | 0.1.5 | Manim 영상·UI 데모 녹화·HTML 슬라이드 + 외부 서비스 연동(fal.ai·VideoDB·Nutrient·Google Workspace·Blender) 스킬 9. ECC 내재화, allinone 미포함 |
| obsidian | 0.1.3 | Obsidian MCP (API 키는 설치 시 입력, allinone 미포함) |
| qa | 0.1.0 | QA 자동화·시각 회귀 안내(문서만, 훅·스킬 없음): 브라우저 시험 도구의 역할 구분, 시험 계층, 스냅샷 기준선 정책, 외부 QA 플러그인 설치 안내. opt-in, allinone 미포함 |
| runguard | 0.6.0 | 실행 기록기·위험 셸 명령 게이트·반복 실패 서킷브레이커 훅(관측 모드 기본), freeze(strict 모드 opt-in), 세션 시작 때 기대 플러그인 목록 대조(`registry.json`), API 오류로 끝난 턴의 StopFailure 기록. 레포마다 `/runguard:enable`로 켜는 opt-in. allinone 미포함(not in allinone: hooks with side effects, opt-in): 훅이 셸 명령을 막고 레포에 기록을 쓰므로 설치를 따로 고른다. Registry diff and StopFailure recording reach only users who install runguard. CLI 2.1.295 이상, StopFailure 기록은 2.1.322·2.1.331에서 확인 |

## 메인테이너

릴리스·채널 승격·태그 규칙은 [RELEASE.md](RELEASE.md)에 있다.
