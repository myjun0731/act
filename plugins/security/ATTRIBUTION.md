# 출처 (Attribution)

이 플러그인의 스킬은 ECC(https://github.com/affaan-m/ECC, MIT License, © 2026 Affaan Mustafa)
커밋 `4adeee6732a12d1540f49a4d50a38ce8c97f9a53`에서 선별 내재화한다.

- 각 스킬의 SKILL.md frontmatter `metadata.origin`을 보존한다. `origin`이 `ECC`가 아닌 스킬(community 등)은
  ECC 저장소에 기여된 원 저작자를 아래 목록에 함께 적는다.
- ECC 하네스 전용 참조(커맨드·에이전트·훅·메모리·런타임)를 걷어내거나 "있으면 적용"으로 바꾼 내용은 스킬별로 적는다.
- 재배포 시 본 표기를 유지할 것.

## 가져온 스킬 (W2, 0.1.0)

- security-review(+ references), web-perimeter-owasp-2025-audit, security-bounty-hunter, leanrea, llm-trading-agent-security
- security-bounty-hunter, llm-trading-agent-security — origin `ECC direct-port adaptation`

### 변경한 내용
- leanrea: 최상위 `origin:` → `metadata.origin`. 예시 명령을 고쳤다: UTF-16LE 문자열 추출(`rg -E utf-16le`), pefile 섹션 이름 디코딩, PowerShell 블록의 `head` → `Select-Object -First`.
- security-review: 비밀값은 환경 변수가 최소선이고 운영 클라우드는 비밀 관리자를 권장한다고 정정, 파일 업로드 검사를 `file.type` 대신 매직 바이트(`file-type`)로, 코드·명령 주입(3a)과 SSRF(3b) 절 추가, JWT 서명·검증(무작위 비밀값·`algorithms` 고정·`maxAge`), 권한 검사에서 사용자가 없을 때 거부·`403 Forbidden`, Supabase 쿼리는 쿼리 빌더 필터 메서드로, Supabase RLS `WITH CHECK`와 열 단위 권한, Express 서버 출력 인코딩, SameSite·CSRF 설명, express-rate-limit `limit`, Solana 서명 검증 예시(tweetnacl·bs58)를 고쳤다. `cloud-infrastructure-security.md`: 환경 변수만 쓰는 예시를 "최소선"으로 정정, IAM 예시의 버킷·객체 ARN 분리, CloudWatch SDK v3 호출, GitHub Actions를 커밋 SHA로 고정·`id-token: write`, 재귀하는 `install` 스크립트 예시 삭제, S3 Public Access Block, 깨진 참고 링크 교체.
- web-perimeter-owasp-2025-audit: Next.js 16 `proxy.ts`(15 이하는 `middleware.ts`)로 바꾸고 경로 차단 예시가 인코딩·`;`·NTFS 짧은 이름 우회에 뚫리지 않게 고쳤다. `/.well-known/agent.json` → `agent-card.json`, App Router 페이지에서는 `headers()`의 `Vary`가 Next.js 값으로 바뀐다는 주석 추가, stealthmark CLI를 의존성까지 버전 고정·`--ignore-scripts` 설치 후 실행으로.
- 위에 적은 곳 말고는 원본 그대로. `security-review`는 act의 다른 플러그인(core·dev-toolkit·agentic 스킬)이 참조하는 허브 스킬이다 — security를 설치하지 않으면 그 참조는 건너뛴다.

## W5 추가 (0.1.0에 포함)
- security-scan — AgentShield CLI(`ecc-agentshield`, https://github.com/affaan-m/agentshield)로 `.claude/` 설정을 감사한다. ECC 하네스가 아니라 독립 npm 도구라서 남겼고, `npx`가 내려받아 실행한다는 점과 버전 고정 방법을 `> **Requires:**` 줄에 적었다.
  설치·실행 예시를 실제 CLI에 맞게(`agentshield` 명령, `scan --path .`, `--path` 없을 때 검사 위치) 고치고, `--opus` 분석이 `ANTHROPIC_API_KEY`로 과금된다는 점을 적었다.
