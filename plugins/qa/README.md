# qa

웹 QA 자동화와 시각 회귀 시험을 위한 안내 플러그인이다. 스킬·훅·에이전트·커맨드 없이 문서만 담는다. allinone에는 포함되지 않는 opt-in 플러그인이다.

이 플러그인이 하는 일은 세 가지다. 저장소 안에 이미 있는 브라우저 시험 스킬과 사용자가 따로 설치하는 외부 QA 플러그인의 역할을 나눠 적고, 브라우저 시험 도구를 어떤 순서로 고를지 정하고, 스냅샷 기준선을 어디에 두고 누가 갱신을 승인하는지 정한다.

## 문서

- [역할 표](docs/roles.md): `dev-toolkit`의 `e2e-testing`·`browser-qa`와 외부 플러그인 3개를 언제 쓰는지 구분한다.
- [브라우저 시험 계층](docs/browser-layers.md): Playwright 테스트 러너, 브라우저 MCP, 선택 CLI의 순서와 로그인 상태 재사용 방법.
- [시각 회귀 기준선 정책](docs/visual-baseline.md): 기준선 보관 위치, 갱신 승인 절차, flaky 처리 규칙.
- [외부 플러그인 기록](ATTRIBUTION.md): 설치 안내에 이름을 적은 외부 플러그인과 라이선스 확인 상태.

기준선 갱신 명령(`--update-snapshots`, `-u`)은 runguard 게이트 규칙 G10이 사람 확인을 요청한다. runguard를 함께 쓸 때만 해당한다.

## 설치

이 플러그인 자체는 다음 한 줄로 설치한다.

```
/plugin install qa --marketplace myjun0731/act
```

외부 QA 플러그인 3개는 act가 의존성으로 묶지 않는다. 필요하면 사용자가 직접 설치하며, 출처와 라이선스를 직접 확인한 뒤 설치한다. 외부 플러그인이 등록된 마켓 이름은 확인되지 않았다(S2-06). 아래 `<testland-marketplace>` 자리에 확인한 마켓 이름을 넣는다.

```
claude plugin install qa-web-e2e@<testland-marketplace>
claude plugin install qa-visual-regression@<testland-marketplace>
claude plugin install qa-accessibility@<testland-marketplace>
```

외부 플러그인을 설치하지 않아도 이 플러그인의 문서와 `dev-toolkit` 스킬만으로 시험을 진행할 수 있다.
