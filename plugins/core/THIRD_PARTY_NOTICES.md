# 제3자 고지 (Third-party notices)

core의 훅·상태줄·setup·메모리 커맨드는 직접 작성했다. 아래 스킬만 외부에서 가져왔다.

## ECC (Everything Claude Code)
- 출처: https://github.com/affaan-m/ECC
- 가져온 커밋: `4adeee6732a12d1540f49a4d50a38ce8c97f9a53` (v2.2.3)
- 라이선스: MIT (아래 원문)

### 가져온 파일 (0.2.0)
- `skills/config-gc`, `skills/skill-stocktake`(scripts 포함), `skills/skill-scout`, `skills/mcp-dependency-review`

### dev-toolkit에서 옮겨 온 파일 (0.5.10, 같은 커밋)
- `skills/terminal-opener`(dev-toolkit 0.11.0에 추가) — 변경 내용은 dev-toolkit ATTRIBUTION.md 6차 추가
- `skills/config-health`: `SKILL.md`와 `scripts/` 4개(ECC 저장소 루트 `scripts/config-health.py`·`config_health_*.py`, dev-toolkit 0.12.1) — dev-toolkit ATTRIBUTION.md
- dev-toolkit에서 고친 내용은 그대로 가져왔다:
  - `terminal-opener/SKILL.md`, `terminal-opener/scripts/open-terminal.js`: act에 없는 ECC 스킬·명령 참조를 빼거나 act 이름으로 바꿈
  - `config-health/SKILL.md`, `config-health/scripts/config-health.py`·`config_health_paths.py`·`config_health_scan.py`를 고쳤다. `config_health_constants.py`는 원본 그대로다.
  - 뺀 파일: `skills/terminal-opener/agents/openai.yaml`(Codex 메타).

### 변경한 내용
- `skills/skill-stocktake/SKILL.md`
  - 스크립트 경로 `~/.claude/skills/skill-stocktake/scripts/` → `<skill-base-dir>/scripts/` (플러그인 안에서는 원래 경로가 없음)
  - 결과 캐시 `~/.claude/skills/skill-stocktake/results.json` → `~/.claude/managed/skill-stocktake/results.json` (플러그인 업데이트 때 지워지지 않게)
  - 위 내용을 알리는 안내 한 줄 추가
  - 커맨드 이름을 `/core:skill-stocktake`로, 이 사본이 평가하지 않는 "commands" 언급 삭제
  - Retire 예시의 `continuous-learning-v2` → `memory-curator`
- `skills/skill-stocktake/scripts/scan.sh`·`quick-diff.sh`: bash 5.2+에서 `~` 치환이 깨지던 경로 표시를 고치고, 홈 폴더에서 실행해 프로젝트 스킬 폴더와 전역 스킬 폴더가 같으면 한 번만 처리한다. 두 스크립트에 jq·node 확인을 추가하고, `scan.sh`의 프로세스 치환 `<(...)`을 표준입력 파이프로 바꿨다(Windows jq.exe). `save-results.sh`: 처음 실행할 때 결과 캐시 폴더를 만든다.
- `skills/config-gc/SKILL.md`: 스킬 끄기를 `skillOverrides` `"off"`로 안내하고, 권한 항목 정리 예시를 사용자 범위 `~/.claude/settings.json`과 프로젝트 `.claude/settings.local.json`을 구분해 다루도록, `date -Iseconds`를 이식성 있는 형식으로 고쳤다. 관련 스킬 목록을 act 기준으로 정리(`workspace-surface-audit` → `skill-scout`, `configure-ecc`·`continuous-learning` 삭제, `security-review` → `security:security-review`(security 플러그인이 설치된 경우)), 고아 훅 검사 예시에서 `settings.local.json`을 빼고 프로젝트별 안내 추가, 와일드카드 검사에 bare `Bash` 추가.
- `skills/skill-scout/SKILL.md`: 예시 표의 ECC 전용 스킬 이름(`article-writing`·`content-engine`)을 일반 이름으로 바꾸고 "Local ECC" → "Local", 관련 목록에서 `agent-sort`(act 미보유) 삭제, `search-first` → `research:search-first`(research가 설치된 경우).
- `skills/mcp-dependency-review/SKILL.md`: 관련 스킬 `mcp-server-patterns` → `agentic:mcp-builder`(agentic이 설치된 경우), `security-review`·`security-scan` → `security:security-review`·`security:security-scan`(security 플러그인이 설치된 경우).

### 원본 라이선스

```
MIT License

Copyright (c) 2026 Affaan Mustafa

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
