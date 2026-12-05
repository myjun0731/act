# research

분석 단계를 맡는 역할 플러그인이다. 요구와 수용 기준을 정리하고, 선행 조사를 하고, 코드를 이해하고, 변경의 영향을 분석한다. 설계 결정은 이 플러그인의 범위가 아니다(arch가 맡는다).

요소는 분류 개편 B3 단계에서 dev-toolkit과 sdlc에서 옮겨 왔다. 옮겨 온 요소의 이전 이름과 새 이름은 아래 "옮겨 온 요소" 표에 있다.

## 설치

```
claude plugin install research@act
```

## 무엇이 들어 있나

- 요구·이슈 정리: `product-capability`(제품 의도를 구현 가능한 능력 계획으로), `issue-review`(GitHub 이슈를 현재 코드와 대조해 검토, gh CLI 필요), `intent-driven-development`(의도와 수용 기준 먼저 정하기).
- 선행 조사: `search-first`(만들기 전에 기존 도구·라이브러리 찾기), `documentation-lookup`(라이브러리 최신 문서 조회, Context7 MCP 필요), `web-research-mcp`·`exa-search`(웹 조사, 외부 MCP 필요), `jira-integration`(Jira 티켓 조회·갱신, MCP 또는 REST API 필요).
- 코드 이해와 영향 분석: `codebase-onboarding`(낯선 코드베이스 파악), `change-impact`(변경 전 영향 분석과 변경 뒤 비교).
- 워크플로 3개(`codebase-map`, `impact-analysis`, `onboard-pack`)는 모두 읽기 전용이다. 저장소를 읽고 보고서만 낸다.
- `onboard-pack`은 data-db 플러그인의 `sql-db-audit`을 함께 돌린다. data-db가 없으면 그 단계는 실패로 기록되고, 나머지 결과로 문서를 만든다.
- 외부 MCP·API 키가 필요한 스킬은 SKILL.md 제목 아래 `> **Requires:**` 줄에 필요한 것을 적었다.
- 스킬은 별도 하네스(커맨드·에이전트·훅·메모리) 없이 단독으로 동작해야 하며, `python scripts/check_skills.py --plugin research` 결과가 ERROR 0이어야 한다.
- 포함된 제3자 자료(ECC, MIT)의 항목별 출처·변경 기록과 라이선스 원문은 [ATTRIBUTION.md](ATTRIBUTION.md)에 있다.

## 옮겨 온 요소

아래 표는 `scripts/gen_taxonomy.py`가 만든다. 손으로 고치지 않는다.

<!-- gen:moved-in -->
| 종류 | 이전 호출명 | 새 호출명 |
|---|---|---|
| skill | `dev-toolkit:change-impact` | `research:change-impact` |
| skill | `dev-toolkit:codebase-onboarding` | `research:codebase-onboarding` |
| skill | `dev-toolkit:documentation-lookup` | `research:documentation-lookup` |
| skill | `dev-toolkit:exa-search` | `research:exa-search` |
| skill | `dev-toolkit:intent-driven-development` | `research:intent-driven-development` |
| skill | `sdlc:issue-review` | `research:issue-review` |
| skill | `dev-toolkit:jira-integration` | `research:jira-integration` |
| skill | `sdlc:product-capability` | `research:product-capability` |
| skill | `sdlc:search-first` | `research:search-first` |
| skill | `dev-toolkit:web-research-mcp` | `research:web-research-mcp` |
| workflow | `dev-toolkit:codebase-map` | `research:codebase-map` |
| workflow | `dev-toolkit:impact-analysis` | `research:impact-analysis` |
| workflow | `dev-toolkit:onboard-pack` | `research:onboard-pack` |
<!-- /gen:moved-in -->
