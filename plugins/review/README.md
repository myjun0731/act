# review

SDLC 리뷰 단계를 맡는 역할 플러그인이다. 변경 묶음, 커밋, 릴리스 준비 상태를 리뷰하고 머지 전에 게이트를 건다.

요소는 분류 개편 B4 단계에서 dev-toolkit과 sdlc에서 옮겨 왔다. 옮겨 온 요소의 이전 이름과 새 이름은 아래 "옮겨 온 요소" 표에 있다.

다음은 이 플러그인에 두지 않는다.

- 언어별 리뷰어 에이전트(java-reviewer 등): 스택 플러그인 `lang-toolkit`, `web-frontend`, `mobile`에 있다.
- 보안 리뷰어와 DB 리뷰어: 대상 플러그인 `security`, `data-db`에 있다.

리뷰 워크플로는 이 에이전트들을 슬롯으로 불러 쓴다. 해당 플러그인이 설치되어 있지 않으면 그 슬롯은 `general-purpose`로 대체된다.

## 설치

```
claude plugin install review@act
```

allinone을 설치했다면 따로 설치하지 않아도 된다.

선택 의존(`optionalDependencies`)으로 `data-db`, `research`, `lang-toolkit`, `web-frontend`, `mobile`을 선언했다. 워크플로가 이 플러그인들의 에이전트·스킬·워크플로를 부르기 때문이다. 설치 뒤 필요 없는 것은 따로 제거해도 된다. 제거하면 해당 슬롯이나 단계만 축소된다.

## 무엇이 들어 있나

- 코드 품질 점검: `codehealth-mcp`(CodeScene 코드 헬스 MCP로 구조 점검, 외부 MCP 필요), `plankton-code-quality`(파일 편집마다 훅으로 포맷·린트를 강제하는 Plankton 설정 안내, 프로젝트에 Plankton 훅 필요).
- 커밋 리뷰: `conventional-commit-review`(스테이징된 변경을 보고 Conventional Commits 형식의 커밋 메시지를 쓰거나 점검).
- 릴리스 준비: `production-audit`(외부 감사 서비스에 저장소를 보내지 않고 로컬 근거로 운영 준비 상태 점검).
- 워크플로 2개: `review-changes`(변경 파일을 유형별로 나눠 전문 리뷰어에게 보내고, 지적을 반박 검증한 뒤 심각도순 리포트 하나로 합친다)와 `pre-merge-gate`(아래 "연계" 절의 오케스트레이터). 둘 다 읽기 전용이다.
- `review-changes`의 레인별 리뷰어는 `lang-toolkit`(java·typescript·python 등), `web-frontend`(react·vue), `mobile`(dart), `data-db`(SQL·매퍼·이관·스키마)에 있다. 해당 플러그인이 없으면 그 레인은 `general-purpose`로 돌고 결과에 축소로 표시된다.
- 외부 MCP·API 키가 필요한 스킬은 SKILL.md 제목 아래 `> **Requires:**` 줄에 필요한 것을 적었다.
- 포함된 제3자 자료(ECC, MIT)의 항목별 출처·변경 기록과 라이선스 원문은 [ATTRIBUTION.md](ATTRIBUTION.md)에 있다.

## 연계(오케스트레이터)

리프 워크플로를 `workflow('<플러그인>:<리프>', args)`로 엮어 하나의 판정이나 문서로 합성한다. 이 내용은 dev-toolkit `workflows/README.md`의 "연계(오케스트레이터)" 절에서 옮겼다.

- 중첩은 1단만 허용한다. 오케스트레이터는 리프를 호출하지만, 오케스트레이터끼리는 호출할 수 없다.
- 리프 팬아웃이 합산되므로 에이전트 수가 크다. 설치 규모 `large`를 권장하고, 범위는 좁게 잡는다.

| 커맨드 | 엮는 리프 | 산출 |
|---|---|---|
| `/review:pre-merge-gate` | `review:review-changes` + `data-db:sql-db-audit` + `research:impact-analysis` | 병합·배포 전 GO/NO-GO 게이트 |
| `/data-db:migration-readiness` | `data-db:migration-verify` + `research:impact-analysis` + `data-db:db-diff` | 이관 준비도 리포트(읽기 전용. 테스트 생성은 `qa:test-coverage-boost`를 따로 돌린다) |
| `/research:onboard-pack` | `research:codebase-map` + `data-db:sql-db-audit` | 모듈 온보딩 팩(구조 + DB 품질) |

- 리프는 순차 실행한다. 동시성과 토큰 예산을 공유하므로 이쪽이 예측하기 쉽다. 실패한 리프는 "미실행"으로 표시하고 계속한다.
- 리프 이름(`<플러그인>:<리프>`)은 설치 뒤 런타임에서만 해석된다. 리프가 든 플러그인이 설치돼 있지 않으면 그 리프는 실패로 기록되고, 나머지 결과로 판정한다.
- `db-diff`는 migration-readiness에 리프로 들어 있다. DB 구조 차이를 실제로 보려면 복합 args(`{target, targets, scope, options}`)로 DB 스냅샷(`targets`)을 함께 넘겨야 한다. 없으면 db-diff는 "스냅샷 필요" 안내만 하고, 준비도 리포트에도 그렇게 표시된다(설계: `docs/design/db-diff.md`).

## 옮겨 온 요소

아래 표는 `scripts/gen_taxonomy.py`가 만든다. 손으로 고치지 않는다.

<!-- gen:moved-in -->
| 종류 | 이전 호출명 | 새 호출명 |
|---|---|---|
| skill | `dev-toolkit:codehealth-mcp` | `review:codehealth-mcp` |
| skill | `dev-toolkit:conventional-commit-review` | `review:conventional-commit-review` |
| skill | `dev-toolkit:plankton-code-quality` | `review:plankton-code-quality` |
| skill | `sdlc:production-audit` | `review:production-audit` |
| workflow | `dev-toolkit:pre-merge-gate` | `review:pre-merge-gate` |
| workflow | `dev-toolkit:review-changes` | `review:review-changes` |
<!-- /gen:moved-in -->
