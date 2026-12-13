# qa

시험 역할 플러그인이다(층 `role`, 역할 `qa`). 시험 산출물을 만들고 검증하는 일을 맡는다: TDD, E2E 시험, 회귀 시험, 커버리지 보강, 완료 전 검증. 코드 리뷰는 이 플러그인의 범위가 아니다(`review`가 맡는다). 구현 패턴과 디버깅은 `build`가 맡는다.

이 플러그인은 원래 웹 QA 자동화와 시각 회귀 시험을 안내하는 문서 전용 opt-in 플러그인이었다. 분류 개편 B4 단계에서 시험 역할 플러그인으로 승격했고, 시험 요소 14개(스킬 11, 에이전트 1, 커맨드 1, 워크플로 1)를 dev-toolkit에서 옮겨 왔다. 옮기면서 내용은 바꾸지 않았다. 옮겨 온 요소의 이전 이름과 새 이름은 아래 "옮겨 온 요소" 표에 있다. 예전 안내 문서 3개는 그대로 남아 있다. `taxonomy.json`에서 qa는 allinone 멤버(`allinone: true`)이고, allinone 의존 목록에 실제로 들어가는 시점은 분류 개편 B5 단계다. 그 전에는 따로 설치한다.

## 무엇이 들어 있나

- TDD와 완료 전 검증: `test-driven-development`(구현 코드보다 시험을 먼저 쓰는 절차, 보조 문서 `writing-good-tests.md` 포함), `verification-before-completion`(완료·통과를 말하기 전에 검증 명령을 돌리고 출력으로 확인).
- E2E 시험: `e2e-testing`(Playwright 시험 코드 패턴: 페이지 객체, 설정, CI 연동, flaky 대응), `browser-qa`(배포 뒤 브라우저 자동화 MCP로 화면을 확인하는 점검 절차), `windows-desktop-e2e`(pywinauto·UI Automation으로 Windows 데스크톱 앱 E2E), `click-path-audit`(버튼·터치포인트마다 상태 변화를 끝까지 따라가 서로 상쇄되는 버그 찾기).
- 회귀 시험: `module-regression`(모듈별 하류 소비자와 수용 명령을 `REGRESSION.md` 원장으로 관리하고 변경 뒤 함께 실행), `ai-regression-testing`(AI 보조 개발에서 같은 모델이 쓰고 리뷰할 때 놓치는 회귀를 잡는 전략), `benchmark`(Core Web Vitals, API 지연 백분위, 빌드·시험 시간의 기준선과 회귀 비교).
- 시험 설계와 시험 자산 관리: `pypict`(PICT 쌍별 조합으로 시험 케이스 설계, 동봉 스크립트 포함), `test-collaboration`(요구·규칙·위험·버그를 안정된 TEST-ID와 실행 근거로 연결).
- 커버리지: 커맨드 `test-coverage`(커버리지를 분석해 빈 곳의 시험을 만든다), 워크플로 `test-coverage-boost`(시험이 빈 단위를 소스 파일별로 묶어 파일마다 새 시험 파일 하나를 만들고 마지막에 빌드를 한 번 돌려 검증한다. 기존 파일은 고치지 않는다).
- 시험 작성 에이전트: `test-automator`(시험 자동화 전략과 시험 코드 작성). sdlc의 test 단계가 이 에이전트를 부른다.
- 선택 의존(`optionalDependencies`)으로 `lang-toolkit`을 선언했다. `test-coverage-boost`가 시험 생성 프롬프트에서 `springboot-tdd` 스킬(lang-toolkit)을 "있으면 적용"으로 안내하기 때문이다. lang-toolkit이 없으면 그 안내만 빠지고 나머지는 그대로 동작한다.
- 스킬은 별도 하네스(커맨드·에이전트·훅·메모리) 없이 단독으로 동작해야 하며, `python scripts/check_skills.py --plugin qa` 결과가 ERROR 0이어야 한다.
- 포함된 제3자 자료(ECC, Superpowers, pypict-claude-skill, wshobson/agents, 모두 MIT)의 항목별 출처·변경 기록과 라이선스 원문은 [ATTRIBUTION.md](ATTRIBUTION.md)에 있다.

## 문서

승격 전부터 있던 웹 QA·시각 회귀 안내 문서다. 저장소 안 브라우저 시험 스킬과 사용자가 따로 설치하는 외부 QA 플러그인의 역할을 나눠 적고, 브라우저 시험 도구를 어떤 순서로 고를지 정하고, 스냅샷 기준선을 어디에 두고 누가 갱신을 승인하는지 정한다.

- [역할 표](docs/roles.md): 이 플러그인의 `e2e-testing`·`browser-qa`와 외부 플러그인 3개를 언제 쓰는지 구분한다.
- [브라우저 시험 계층](docs/browser-layers.md): Playwright 테스트 러너, 브라우저 MCP, 선택 CLI의 순서와 로그인 상태 재사용 방법.
- [시각 회귀 기준선 정책](docs/visual-baseline.md): 기준선 보관 위치, 갱신 승인 절차, flaky 처리 규칙.
- [출처 기록](ATTRIBUTION.md): 옮겨 온 요소의 출처와, 설치 안내에 이름을 적은 외부 플러그인의 라이선스 확인 상태.

기준선 갱신 명령(`--update-snapshots`, `-u`)은 runguard 게이트 규칙 G10이 사람 확인을 요청한다. runguard를 함께 쓸 때만 해당한다.

## 설치

이 플러그인 자체는 다음 한 줄로 설치한다. CLI에서는 `claude plugin install qa@act`와 같다.

```
/plugin install qa --marketplace myjun0731/act
```

외부 QA 플러그인 3개는 act가 의존성으로 묶지 않는다. 필요하면 사용자가 직접 설치하며, 출처와 라이선스를 직접 확인한 뒤 설치한다. 외부 플러그인이 등록된 마켓 이름은 확인되지 않았다(S2-06). 아래 `<testland-marketplace>` 자리에 확인한 마켓 이름을 넣는다.

```
claude plugin install qa-web-e2e@<testland-marketplace>
claude plugin install qa-visual-regression@<testland-marketplace>
claude plugin install qa-accessibility@<testland-marketplace>
```

외부 플러그인을 설치하지 않아도 이 플러그인의 스킬과 문서만으로 시험을 진행할 수 있다.

## 옮겨 온 요소

다른 플러그인에서 옮겨 온 스킬·에이전트·커맨드·워크플로의 옛 이름과 새 이름이다. 이 표는 `scripts/gen_taxonomy.py`가 채우므로 손으로 고치지 않는다.

<!-- gen:moved-in -->
| 종류 | 이전 호출명 | 새 호출명 |
|---|---|---|
| skill | `dev-toolkit:ai-regression-testing` | `qa:ai-regression-testing` |
| skill | `dev-toolkit:benchmark` | `qa:benchmark` |
| skill | `dev-toolkit:browser-qa` | `qa:browser-qa` |
| skill | `dev-toolkit:click-path-audit` | `qa:click-path-audit` |
| skill | `dev-toolkit:e2e-testing` | `qa:e2e-testing` |
| skill | `dev-toolkit:module-regression` | `qa:module-regression` |
| skill | `dev-toolkit:pypict` | `qa:pypict` |
| skill | `dev-toolkit:test-collaboration` | `qa:test-collaboration` |
| skill | `dev-toolkit:test-driven-development` | `qa:test-driven-development` |
| skill | `dev-toolkit:verification-before-completion` | `qa:verification-before-completion` |
| skill | `dev-toolkit:windows-desktop-e2e` | `qa:windows-desktop-e2e` |
| agent | `dev-toolkit:test-automator` | `qa:test-automator` |
| workflow | `dev-toolkit:test-coverage-boost` | `qa:test-coverage-boost` |
| command | `dev-toolkit:test-coverage` | `qa:test-coverage` |
<!-- /gen:moved-in -->
