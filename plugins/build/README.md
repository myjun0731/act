# build

구현 역할 플러그인이다. 언어에 묶이지 않는 코딩 표준과 구현 패턴, 빌드 오류 복구, 구현 중 디버깅, git 통합(브랜치 마무리·워크트리)을 맡는다. 시험 산출물(TDD, E2E, 회귀, 커버리지)은 `qa`가 맡는다. 한 스택에만 쓰는 요소(예: Java 빌드 복구)는 `lang-toolkit` 같은 스택 플러그인에 둔다.

요소는 분류 개편 B4 단계에서 dev-toolkit에서 옮겨 왔다. 옮겨 온 요소의 이전 이름과 새 이름은 아래 "이전 위치" 표에 있다.

## 설치

```
claude plugin install build@act
```

## 무엇이 들어 있나

- 코딩 표준과 구현 패턴: `coding-standards`(언어 공통 코딩 규칙), `backend-patterns`(Node.js·Express·Next.js API 라우트의 서버 측 구조·API·데이터 접근 패턴), `error-handling`(오류 모델과 재시도), `content-hash-cache-pattern`(내용 해시 기반 캐시), `latency-critical-systems`(지연에 민감한 시스템의 p50·p95·p99 측정과 최적화), `inherit-legacy-style`(레거시 코드베이스의 암묵적 규칙을 찾아 규칙 파일로 정리).
- 외부 연동 구현: `api-connector-builder`(저장소의 기존 연동 패턴을 그대로 따라 새 API 커넥터 추가), `mailtrap-email-integration`(Mailtrap 메일 발송 연동, API 키 필요).
- 빌드 오류 복구: 에이전트 `build-error-resolver`(Node/TS 빌드·타입 오류를 최소 변경으로 고친다). Java 같은 스택 전용 빌드 복구 에이전트는 `lang-toolkit` 같은 스택 플러그인에 있다. 라우터는 스택이 맞으면 스택 쪽을 먼저 고른다.
- 레거시 현대화: 에이전트 `legacy-modernizer`(오래된 프레임워크 이전, 단계적 현대화, 기술 부채 정리).
- 구현 중 디버깅: `systematic-debugging`(원인을 찾기 전에 고치지 않는 4단계 디버깅, 보조 문서와 `find-polluter.sh` 포함).
- git 통합: `git-workflow`(브랜치·커밋·병합 관례), `using-git-worktrees`(격리된 작업 공간 만들기), `finishing-a-development-branch`(구현을 마친 브랜치를 병합·PR·정리 중에서 마무리).
- 외부 MCP·API 키가 필요한 스킬은 SKILL.md 제목 아래 `> **Requires:**` 줄에 필요한 것을 적었다.
- 스킬은 별도 하네스(커맨드·에이전트·훅·메모리) 없이 단독으로 동작해야 하며, `python scripts/check_skills.py --plugin build` 결과가 ERROR 0이어야 한다.
- 포함된 제3자 자료(ECC, Superpowers, wshobson/agents, 모두 MIT)의 항목별 출처·변경 기록과 라이선스 원문은 [ATTRIBUTION.md](ATTRIBUTION.md)에 있다.

## 이전 위치

다른 플러그인에서 옮겨 온 스킬·에이전트·워크플로의 옛 이름과 새 이름이다. 이 표는 생성기가 채우므로 손으로 고치지 않는다.

<!-- gen:moved-in -->
| 종류 | 이전 호출명 | 새 호출명 |
|---|---|---|
| skill | `dev-toolkit:api-connector-builder` | `build:api-connector-builder` |
| skill | `dev-toolkit:backend-patterns` | `build:backend-patterns` |
| skill | `dev-toolkit:coding-standards` | `build:coding-standards` |
| skill | `dev-toolkit:content-hash-cache-pattern` | `build:content-hash-cache-pattern` |
| skill | `dev-toolkit:error-handling` | `build:error-handling` |
| skill | `dev-toolkit:finishing-a-development-branch` | `build:finishing-a-development-branch` |
| skill | `dev-toolkit:git-workflow` | `build:git-workflow` |
| skill | `dev-toolkit:inherit-legacy-style` | `build:inherit-legacy-style` |
| skill | `dev-toolkit:latency-critical-systems` | `build:latency-critical-systems` |
| skill | `dev-toolkit:mailtrap-email-integration` | `build:mailtrap-email-integration` |
| skill | `dev-toolkit:systematic-debugging` | `build:systematic-debugging` |
| skill | `dev-toolkit:using-git-worktrees` | `build:using-git-worktrees` |
| agent | `dev-toolkit:build-error-resolver` | `build:build-error-resolver` |
| agent | `dev-toolkit:legacy-modernizer` | `build:legacy-modernizer` |
<!-- /gen:moved-in -->
