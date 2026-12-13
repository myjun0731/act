# docs

개발 단계 중 "문서" 단계를 맡는 역할 플러그인이다. 문서 거버넌스, 결정 맥락, 지식 관리를 한곳에 모은다. ADR 작성은 arch 플러그인의 `architecture-decision-records`가 맡고, docs는 도메인 용어와 결정 맥락을 맡는다. 미디어 제작(슬라이드, 영상, 문서 변환)은 이 플러그인이 아니라 `media-docs`가 맡는다.

## 맡는 일

- 문서 거버넌스: 살아 있는 문서의 소유자, 갱신 시점, 낡은 문서 정리 규칙.
- 결정 맥락: 도메인 용어와 결정의 맥락·근거를 정리한다. ADR 문서 작성은 arch 플러그인의 `architecture-decision-records`가 맡는다(선택 의존 arch).
- 지식 관리: 프로젝트 지식의 수집·정리, 코드 투어, 성장 기록.
- 모듈 거버넌스: 모듈 단위 문서와 책임 경계.

요소는 분류 개편 B3 단계에서 `dev-toolkit`과 `sdlc`에서 옮겨 왔다. 옮겨 온 요소의 옛 호출명과 새 호출명은 아래 [옮겨 온 요소](#옮겨-온-요소) 표에 있다.

## 들어 있는 요소

| 요소 | 종류 | 옮겨 온 곳 | 하는 일 |
|---|---|---|---|
| docs-governance | 스킬 | sdlc | 문서 역할 계약과 감사 스크립트(`scripts/audit-docs.py`)로 저장소 문서를 점검 |
| living-docs-governance | 스킬 | dev-toolkit | 살아 있는 문서의 소유자·갱신 시점·정리 규칙 |
| module-governance | 스킬 | sdlc | 모듈 단위 지침과 책임 경계. 감사는 docs-governance의 스크립트를 `--scope modules`로 부른다 |
| context-and-decisions | 스킬 | sdlc | 도메인 용어와 결정의 맥락·근거 기록 |
| growth-log | 스킬 | sdlc | 끝낸 작업에서 재사용할 규칙을 뽑아 성장 기록으로 남김 |
| knowledge-ops | 스킬 | dev-toolkit | 프로젝트 지식의 수집·정리 |
| code-tour | 스킬 | dev-toolkit | 실제 파일·줄을 짚는 CodeTour `.tour` 작성 |
| doc-updater | 에이전트 | dev-toolkit | 코드맵·README·가이드 갱신 |

module-governance와 docs-governance는 같은 스크립트(`${CLAUDE_PLUGIN_ROOT}/skills/docs-governance/scripts/audit-docs.py`)를 쓴다. 두 스킬이 함께 이 플러그인으로 옮겨 와서 경로가 그대로 맞는다.

sdlc는 이 플러그인을 선택 의존(`optionalDependencies`)으로 선언한다. sdlc 단계가 이 플러그인의 스킬을 부르기 때문이다.

## 설치

```
claude plugin install docs@act
```

## 옮겨 온 요소

아래 표는 `scripts/gen_taxonomy.py`가 생성한다. 손으로 고치지 않는다.

<!-- gen:moved-in -->
| 종류 | 이전 호출명 | 새 호출명 |
|---|---|---|
| skill | `dev-toolkit:code-tour` | `docs:code-tour` |
| skill | `sdlc:context-and-decisions` | `docs:context-and-decisions` |
| skill | `sdlc:docs-governance` | `docs:docs-governance` |
| skill | `sdlc:growth-log` | `docs:growth-log` |
| skill | `dev-toolkit:knowledge-ops` | `docs:knowledge-ops` |
| skill | `dev-toolkit:living-docs-governance` | `docs:living-docs-governance` |
| skill | `sdlc:module-governance` | `docs:module-governance` |
| agent | `dev-toolkit:doc-updater` | `docs:doc-updater` |
<!-- /gen:moved-in -->

## 출처

외부 출처 요소(ECC, Matt Pocock skills)의 출처와 변경 기록은 [ATTRIBUTION.md](ATTRIBUTION.md)에 있다.
