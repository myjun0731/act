# arch

설계 역할 플러그인이다. 아키텍처 구조, API·계약, ADR(아키텍처 결정 기록), 설계안 비교를 맡는다. 구현 패턴은 `build`가, 요구 정리와 영향 분석은 `research`가 맡는다.

이름이 `design`이 아닌 이유는 다른 마켓에 같은 이름의 플러그인이 있어서다.

## 설치

```
claude plugin install arch@act
```

- 다른 플러그인에 의존하지 않는다. 혼자 설치해도 모든 요소가 동작한다.
- 스킬은 별도 하네스(커맨드·에이전트·훅·메모리) 없이 단독으로 동작해야 하며, `python scripts/check_skills.py --plugin arch` 결과가 ERROR 0이어야 한다.
- 워크플로 `design-approaches`는 읽기 전용이다. 코드를 받지 않고 설계 브리프(무엇을, 목표, 제약)를 입력으로 받아 설계안 N개를 만들고, 심사 패널 점수를 거쳐 결정 기록이 붙은 설계 제안서 하나로 합친다. 쓰는 법은 `workflows/README.md`에 있다.
- 포함된 제3자 자료의 출처, 변경 기록, 라이선스 원문은 [ATTRIBUTION.md](ATTRIBUTION.md)에 있다.

## 구성

### 스킬 (4)

| 스킬 | 설명 |
|---|---|
| `api-design` | REST API 설계 패턴. 리소스 이름, 상태 코드, 페이지네이션, 필터, 오류 응답, 버전, 요청 제한. |
| `architecture-decision-records` | 아키텍처 결정을 `docs/adr/`에 번호 붙은 ADR 문서로 남긴다. 맥락, 검토한 대안, 결과, 색인 README. |
| `contract-first` | 프런트·백엔드나 서비스 사이 작업을 기계로 검사할 수 있는 계약 하나(OpenAPI, AsyncAPI, Protocol Buffers, JSON Schema)로 맞춘다. |
| `hexagonal-architecture` | 포트와 어댑터 구조의 설계·구현·리팩터링. 도메인 경계, 의존성 역전, 테스트 가능한 유스케이스 조율. |

### 에이전트 (1)

| 에이전트 | 설명 |
|---|---|
| `arch:architect` | 시스템 설계, 확장성, 기술 결정을 맡는 소프트웨어 아키텍처 전문가. 새 기능 계획, 대규모 리팩터링, 아키텍처 결정 때 쓴다. |

### 워크플로 (1)

| 워크플로 | 설명 |
|---|---|
| `/arch:design-approaches` | 설계 문제에 대해 관점이 다른 설계안 N개를 만들고, 심사 패널이 기준별로 점수를 매긴 뒤, 최고안을 중심으로 다른 안의 장점을 접목한 설계(+ 결정 기록)를 합성한다. |

## 이전 위치

다른 플러그인에서 옮겨 온 스킬·에이전트·워크플로의 옛 이름과 새 이름이다. 이 표는 생성기가 채우므로 손으로 고치지 않는다.

<!-- gen:moved-in -->
| 종류 | 이전 호출명 | 새 호출명 |
|---|---|---|
| skill | `dev-toolkit:api-design` | `arch:api-design` |
| skill | `dev-toolkit:architecture-decision-records` | `arch:architecture-decision-records` |
| skill | `dev-toolkit:contract-first` | `arch:contract-first` |
| skill | `dev-toolkit:hexagonal-architecture` | `arch:hexagonal-architecture` |
| agent | `dev-toolkit:architect` | `arch:architect` |
| workflow | `dev-toolkit:design-approaches` | `arch:design-approaches` |
<!-- /gen:moved-in -->
