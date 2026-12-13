# security

코드와 서비스의 보안을 점검할 때 쓰는 대상(object) 플러그인이다. 보안 리뷰 체크리스트, OWASP Top 10:2025 외곽 진단, 버그바운티 헌팅, 리버스 엔지니어링, 트레이딩 에이전트 보안, 설정 보안 스캔, AI 에이전트 런타임 보안 강화를 다룬다. 보안 리뷰 에이전트 `security:security-reviewer`와 공통 보안 규칙 원본(`rules-payload/`)도 여기 있다.

```
claude plugin install security@act
```

- allinone에 포함된다. allinone을 설치했다면 따로 설치하지 않아도 되고, 이 플러그인만 쓰려면 `claude plugin install security@act`로 설치한다.
- `sdlc` 리뷰 단계의 보안 슬롯(`review.security/agent`)은 `security:security-reviewer`를 쓴다. security가 없으면 그 슬롯은 대체 에이전트로 내려가고 보안 커버리지 공백(coverageGap)으로 보고된다.
- 규칙 원본 `rules-payload/`는 플러그인으로 배포되지 않는다. security를 user 범위로 설치한 뒤 `core:setup`을 실행하면 `<설정 폴더>/rules/security/`로 복사된다. 자세한 내용은 [rules-payload/README.md](rules-payload/README.md).
- 스킬은 별도 하네스(커맨드·에이전트·훅·메모리) 없이 단독으로 동작해야 하며, `python scripts/check_skills.py --plugin security` 결과가 ERROR 0이어야 한다.
- 포함된 제3자 자료의 라이선스 고지는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), 항목별 변경 기록은 [ATTRIBUTION.md](ATTRIBUTION.md)에 있다.

## 구성

<!-- inventory:begin -->
### 스킬 (7)

| 스킬 | 설명 |
|---|---|
| `agent-security-hardening` | Security hardening guidance for AI agent frameworks that process untrusted content, invoke tools, write files, or handle credentials. |
| `leanrea` | Reverse engineers shipped software with bounded local CLI inspection. |
| `llm-trading-agent-security` | Security patterns for autonomous trading agents with wallet or transaction authority — prompt injection, spend limits, simulation, circuit breakers, … |
| `security-bounty-hunter` | Hunt for exploitable, bounty-worthy security issues in repositories. |
| `security-review` | Security review checklist and patterns for adding authentication, handling user input, managing secrets, creating API endpoints, or implementing paym… |
| `security-scan` | Scan your Claude Code configuration (.claude/ directory) for security vulnerabilities, misconfigurations, and injection risks using AgentShield. |
| `web-perimeter-owasp-2025-audit` | Passive, non-destructive web perimeter security audit mapped to OWASP Top 10:2025 — cache poisoning, exposed manifests and /.git, security headers, a… |

### 에이전트 (1)

| 에이전트 | 설명 |
|---|---|
| `security:security-reviewer` | Security vulnerability detection and remediation specialist. |

### 규칙 원본

| 파일 | 설명 |
|---|---|
| `rules-payload/common/security.md` | 언어와 무관한 보안 원칙(커밋 전 점검, 비밀값 관리, 보안 대응 절차). 항상 적용된다 |
<!-- inventory:end -->

## 이전 위치

다른 플러그인에서 옮겨 온 스킬·에이전트의 옛 이름과 새 이름이다. 이 표는 생성기가 채우므로 손으로 고치지 않는다.

<!-- gen:moved-in -->
| 종류 | 이전 호출명 | 새 호출명 |
|---|---|---|
| skill | `agentic:agent-security-hardening` | `security:agent-security-hardening` |
| agent | `dev-toolkit:security-reviewer` | `security:security-reviewer` |
<!-- /gen:moved-in -->
