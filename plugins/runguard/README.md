# runguard

에이전트 실행을 기록하고, 셸 파괴 명령을 막고, 같은 실패를 반복하는 루프를 감지하는 훅 플러그인. 기본은 꺼져 있고(opt-in), 레포마다 `/runguard:enable`로 켠다. allinone에는 들어 있지 않다.

## 들어 있는 것
| 종류 | 이름 | 하는 일 |
|---|---|---|
| 훅 | gate (PreToolUse, `Bash`·`PowerShell`) | 셸 명령을 실행 전에 정적으로 분석해 치명 경로 재귀 삭제·디스크 파괴 명령은 막고(deny), 강제 push·로컬 변경 폐기·파괴 SQL·다운로드 파이프 실행·분석할 수 없는 명령은 확인을 받는다(ask). 마커가 없어도 동작한다 |
| 훅 | record (SessionStart·PostToolUse·PostToolUseFailure) | 서브에이전트·워크플로·셸·편집 이벤트를 대상 레포의 `.act/`에 기록한다. 셸 명령은 비밀값을 가린(`***`) 요약만 남긴다. 마커가 있을 때만 쓴다 |
| 훅 | breaker (Stop·SubagentStop·UserPromptSubmit) | 재시도 소진·같은 오류 반복·진전 없음을 판정한다. 기본 `observe`는 기록만 하고, `block`이면 종료를 막고 다시 고치라고 알린다 |
| 커맨드 | `/runguard:enable` | 현재 레포에 소유 마커 `.act/runguard.json`을 만들어 기록을 켠다 |
| 에이전트 | delegation-pilot | 읽기 전용 위임 시범 에이전트(하위 Agent 호출 기록 확인용) |

## 필요한 것
- Claude Code CLI **2.1.295 이상**. 게이트 훅의 `onFailure: "block"`(게이트 스크립트가 죽으면 셸을 막는 설정)은 2.1.295부터 지원된다. 그보다 낮은 버전은 이 키를 무시하므로 게이트 스크립트가 실패하면 명령이 그대로 실행된다(fail-open).
- Python 3.8 이상(`python` 명령). 모든 훅이 Python 표준 라이브러리 스크립트다.

## 설치 직후 점검
1. 터미널에서 `python -c "import sys;print(sys.version)"`를 실행해 3.8 이상이 나오는지 본다. Windows Store 별칭만 있거나 `python3`만 있는 OS면 훅이 실행되지 않는다.
2. 게이트는 `onFailure: "block"`이라 Python이 없으면 **모든 셸 명령이 막힌다.**

### Bash가 모두 차단되면
- 화면에 `[runguard] G0 gate internal error; set RUNGUARD_GATE=off and restart to bypass`가 보이거나 셸 명령이 전부 거부되면, Claude Code 밖의 별도 터미널에서 `claude plugin disable runguard`를 실행하고 세션을 재시작한다(Bash가 막혀도 CLI는 쓸 수 있다).
- 플러그인을 유지한 채 게이트만 끄려면 settings의 `env`에 `RUNGUARD_GATE=off`를 넣고 세션을 재시작한다.
- 레포 안 파일로 게이트를 끄는 방법은 일부러 두지 않았다. 모델이 쓰기 도구로 그 파일을 만들어 스스로 우회할 수 있기 때문이다.

## 켜기 (opt-in 2단계)
1단계 — 설치:
```
/plugin install runguard --marketplace myjun0731/act
```
설치만 하면 게이트만 동작하고 기록·브레이커는 아무것도 쓰지 않는다.

2단계 — 레포마다 `/runguard:enable` 실행. 커맨드는 아래 순서대로 진행하고 문제가 생기면 그 자리에서 멈춘다.
1. **Python 확인.** `python --version`을 실행한다. 실패하거나 3.8 미만이면 Python 3.8 이상을 PATH에 두라고 알리고 멈춘다.
2. **디렉터리 결정.** 프로젝트 루트는 현재 작업 디렉터리다. act 디렉터리는 루트 아래 `.act`이고, 환경변수 `RUNGUARD_DIR`을 다른 상대 이름으로 지정했으면 그 이름을 쓴다.
3. **기존 내용 확인(덮어쓰거나 지우지 않음).**
   - act 디렉터리가 없으면 만든다.
   - 안에 `runguard.json`이 이미 있으면 읽는다. `"owner": "runguard"`면 이미 켜져 있다고 알리고 5번으로 간다. 아니면 다른 도구의 디렉터리라고 알리고 `RUNGUARD_DIR`을 다른 이름으로 지정하라고 권한 뒤 멈춘다.
   - 다른 파일은 있는데 `runguard.json`이 없으면 그 파일은 건드리지 않고, 이 디렉터리에 마커를 넣어도 되는지 또는 다른 `RUNGUARD_DIR`을 쓸지 묻는다. 동의한 뒤에만 진행한다.
4. **마커 작성.** act 디렉터리에 `runguard.json`을 아래 내용 그대로 만든다(`createdAt`은 현재 UTC 시각, ISO 8601).
   ```json
   {"owner": "runguard", "schemaVersion": 1, "createdAt": "2026-01-01T00:00:00Z"}
   ```
5. **.gitignore 확인.** 실행 기록은 로컬 전용이라 커밋하지 않는다. act 디렉터리(예: `.act/`)를 레포 `.gitignore`에 넣을지 묻고, 동의할 때만 한 줄을 덧붙인다.
6. **보고.** 마커 위치, 기록은 다음 도구 호출부터 시작한다는 것(세션 안내 줄은 다음 세션 시작 때 보임), `RUNGUARD=off`는 runguard 훅 전체를, `RUNGUARD_GATE=off`는 셸 안전 게이트만 끈다는 것(둘 다 세션 재시작 후 반영), `runguard.json`을 지우면 기록이 다시 꺼진다는 것을 한두 줄로 알린다.

## .gitignore
대상 레포의 `.gitignore`에 `.act/`(또는 `RUNGUARD_DIR`로 바꾼 이름)를 넣는다. `.act/`에는 실행 기록·상태·오류 로그가 쌓이며 커밋할 대상이 아니다. `/runguard:enable` 5단계가 묻고, 마커가 생긴 뒤 첫 SessionStart에서도 한 번만 아래 안내가 나온다(`meta.gitignoreHintShown`).

## SessionStart 안내 줄
기록이 켜진 레포에서 세션이 시작(startup·resume·clear)되면 해당하는 줄만 표시한다. 문구는 고정이다.

| 상황 | 문구 |
|---|---|
| 이전 run 재개 | `[runguard] resume run {id12} status={status} phase={phase} retries={n}/{max}` |
| 지난 세션 이후 훅 오류 | `[runguard] hook errors since last session: {n}. See {dir}/hook-errors.log` |
| act 디렉터리가 다른 도구 것 | `[runguard] {dir}/ exists but is not owned by runguard; recording disabled. Set RUNGUARD_DIR to use another directory.` |
| 모르는 상태 스키마 버전 | `[runguard] unsupported state schemaVersion {n}; recording disabled.` |
| .gitignore 안내(최초 1회) | `[runguard] add {dir}/ to .gitignore to keep run records out of commits.` |
| 브레이커 block 모드 | `[runguard] breaker block mode is on; do not combine with other blocking Stop hooks.` |
| 게이트 스크립트 없음 | `[runguard] gate script missing; shell safety gate is not active.` |
| 신뢰하지 않은 프로젝트 config | `[runguard] project config not trusted; {n} gate/signals settings ignored. See the runguard README (project config trust).` |

## 스위치와 설정
우선순위는 환경변수 > `<act>/config.json` > 기본값이다. **settings의 env 변경은 세션 재시작 후 반영되고, `config.json` 변경은 다음 훅 호출부터 반영된다.** 범위를 벗어난 값은 경계값으로 맞추고, 깨진 config는 기본값으로 동작하며 `hook-errors.log`에 경고 1줄을 남긴다.

환경변수(settings의 `env` 또는 셸 환경):

| 변수 | 기본 | 값 | 효과 |
|---|---|---|---|
| `RUNGUARD` | on | on\|off | off면 runguard 훅 전체가 아무것도 하지 않는다 |
| `RUNGUARD_GATE` | on | on\|off | off면 셸 안전 게이트만 끈다 |
| `RUNGUARD_BREAKER` | (config) | off\|observe\|block | `breaker.mode`보다 우선 |
| `RUNGUARD_DIR` | `.act` | 영숫자·`._-` 상대 이름(최대 3단계) | act 디렉터리 이름. 기존 `.act/`와 충돌할 때 바꾼다 |

`<act>/config.json` 키(섹션별 객체, 예: `{"breaker": {"mode": "block"}}`):

| 키 | 기본 | 허용 범위 | 설명 |
|---|---|---|---|
| `breaker.mode` | observe | off\|observe\|block | observe는 판정만 기록, block은 종료를 막는다 |
| `breaker.maxRetries` | 3 | 1~7 | 미충족 상태로 멈춘 횟수 상한. 넘으면 escalation |
| `breaker.sameErrorThreshold` | 3 | 2~7 | 같은 오류 시그니처 반복 상한 |
| `breaker.noProgressCycles` | 2 | 1~5 | 편집 없는 Stop 연속 상한 |
| `breaker.maxConsecutiveBlocks` | 5 | 1~7 | 연속 차단 상한(런타임 상한 8 중 3회는 다른 Stop 훅 몫) |
| `breaker.requiredSignals` | `["testsPass"]` | `testsPass`·`buildOk`·`lintOk`·`unresolvedHigh`·`checkRefs`·`checkSkills` 중 1~6개 | 종료 조건으로 볼 신호 |
| `breaker.maxAgents` | 50 | 1~200 | 상태에 보관하는 서브에이전트 수 상한 |
| `record.summaryMaxChars` | 200 | 40~200 | 셸 명령 요약 최대 길이 |
| `record.summaryMode` | masked | masked\|verb | masked는 비밀값을 가린 뒤 자른 요약, verb는 동사와 첫 인자 basename만 남긴다(형식을 모르는 비밀까지 걱정되면 verb) |
| `record.eventsMaxBytes` | 5242880 | 1024~52428800 | run 이벤트 파일 회전 크기 |
| `record.keepRuns` | 20 | 1~200 | 세션마다 남길 run 수 |
| `record.keepSessions` | 20 | 1~200 | 24시간 넘게 갱신 없는 세션 디렉터리 중 남길 수 |
| `record.maxUnits` | 200 | 10~500 | 상태에 보관하는 실행 단위 수 상한 |
| `store.lockTimeoutMs` | 3000 | 100~6000 | 세션 락 대기 시간. 넘으면 spill 파일에 따로 쓴다(손실 없음) |
| `signals.buildCommands` | `[]` | 정규식 ≤10개, 각 ≤200자 | 빌드 성공 신호로 볼 셸 명령 |
| `signals.lintCommands` | `[]` | 정규식 ≤10개, 각 ≤200자 | 린트 성공 신호로 볼 셸 명령 |
| `gate.maxUnwrapDepth` | 2 | 1~3 | `bash -c`·`eval` 등 래퍼 해제 깊이. 넘으면 확인(ask) |
| `gate.allowPaths` | `[]`(임시 디렉터리는 항상 포함) | 절대 경로 ≤20개 | 재귀 삭제를 허용할 경로. 기본 임시 경로에 **추가**된다 |
| `gate.ruleActions` | `{}` | 키 `G1o` `G2o` `G4`~`G8`, 값 deny\|ask\|off | 조정 가능한 규칙의 결정을 바꾼다. `G0`~`G3`은 바꿀 수 없다 |

### 프로젝트 설정 신뢰 (project config trust)
`<act>/config.json`은 프로젝트 안에 있어서, 남이 만든 저장소를 클론하면 그 저장소가 정한 값이 따라온다. 그래서 안전에 영향을 주는 키는 **사용자가 그 config 내용을 신뢰한다고 표시했을 때만** 적용한다.

- 대상 키: `gate.ruleActions`(규칙을 끄거나 약하게 하는 값), `gate.allowPaths`, `signals.buildCommands`, `signals.lintCommands`. 그 밖의 키(breaker·record·store, `gate.maxUnwrapDepth`)는 신뢰 표시 없이 적용된다.
- 신뢰 표시 방법(모두 프로젝트 밖에서 한다):
  - config 파일의 sha256을 `~/.config/act/runguard-trusted.txt`에 한 줄에 하나씩 적는다. 확인 명령: `python -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" .act/config.json`
  - 또는 환경변수 `RUNGUARD_TRUSTED_CONFIG`에 sha256을 적는다(쉼표·공백 구분).
  - 또는 `RUNGUARD_TRUST_PROJECT_CONFIG=1`로 그 세션의 모든 프로젝트 config를 신뢰한다(직접 만든 저장소에서만 권장).
- config 내용을 고치면 sha256이 바뀌므로 다시 표시해야 한다.
- 신뢰하지 않은 config의 대상 키는 무시된다. 무시된 키는 `hook-errors.log`에 `untrusted.<키>`로 남고, 세션 시작 때 위 표의 안내 줄이 한 번 나온다.

## core guard_secrets와의 역할 구분
- core `guard_secrets`는 `Edit`·`Write`·`MultiEdit`로 비밀·키 파일을 **쓰는 것**을 파일 이름으로 막는다.
- runguard gate는 `Bash`·`PowerShell` **셸 명령**의 파괴 동작을 본다. matcher가 겹치지 않아 둘은 서로 영향을 주지 않으며 함께 켜 두면 된다. runguard는 허용(allow) 결정을 내지 않으므로 다른 훅의 차단을 약하게 만들지 않는다.

## 알려진 한계
- **게이트는 심층 방어이지 샌드박스가 아니다.** 스크립트 파일 안의 명령(`python clean.py`, `./x.sh`), 다른 인터프리터로 하는 삭제(`python -c "import shutil;shutil.rmtree('/')"`), 다운로드한 뒤 별도 명령으로 실행하는 경우, 심볼릭 링크를 거친 치명 경로(`rm -rf ./link-to-root/`)는 막지 못한다.
- Phase 1에서는 sdlc 워크플로 결과에서 종료 신호를 뽑지 않는다(Workflow 도구 응답은 접수 응답뿐이라 unit을 `launched`로만 기록): "sdlc workflow signals are not wired in Phase 1". `testsPass` 등은 셸 명령 결과와 설정만으로 정해진다.
- worktree 격리 서브에이전트도 본 세션의 프로젝트 경로를 물려받아 본 레포의 act 디렉터리에 기록한다: "worktree subagents record into the main repository's .act/". 마커가 있는 루트의 act 디렉터리가 아니면 어디에도 쓰지 않는다.
- 브레이커는 현재 턴에 갱신된 신호만 판정한다. 그래서 편집만 하고 검사를 다시 돌리지 않은 턴은 이전 턴의 실패 신호로 차단하지 않는다(`stale` 기록만 남긴다). 브레이커의 목적은 자율 반복 루프 차단이지 검사 강제가 아니다.
- 훅 입력에 session_id가 없으면 기록·브레이커는 아무것도 기록하지 않고 판정하지 않는다(`hook-errors.log`에 `NoSessionId` 1줄만). 게이트는 session_id를 쓰지 않아 영향이 없다.
- `UserPromptSubmit` 훅이 없는 런타임에서는 턴 경계가 생기지 않아 observe 카운터가 누적될 수 있다(출력은 없음).
- 비Windows OS의 정식 검증은 Phase 2 항목이다.

## 끄기·제거·데이터 삭제 (L1~L4)
| 단계 | 조치 | 효과 |
|---|---|---|
| L1 | settings `env`에 `RUNGUARD=off`(전체) 또는 `RUNGUARD_GATE=off`(게이트만)·`RUNGUARD_BREAKER=off`(브레이커만)를 넣고 세션 재시작 | runguard 훅이 아무것도 하지 않는다 |
| L2 | 별도 터미널에서 `claude plugin disable runguard`(Bash가 막혀도 가능), 이후 세션 재시작 | 훅이 로드되지 않는다 |
| L3 | 플러그인 제거(`claude plugin uninstall runguard`) 후 대상 레포의 `.act/` 삭제 | 기록 데이터 제거 |
| L4 | 이 저장소에서 runguard 코드를 되돌림(개발자용) | 기준 커밋 상태 |

`.act/` 삭제 절차:
1. 세션을 끝내거나 L1·L2로 훅을 먼저 끈다(기록 중 삭제 방지).
2. 레포 루트에서 `.act/`(또는 `RUNGUARD_DIR`로 바꾼 디렉터리) 전체를 지운다. 휴지통으로 옮기는 방식을 우선한다. 마커 `runguard.json`만 지우면 기록만 꺼지고 이전 기록은 남는다.
3. `.gitignore`에 넣었던 `.act/` 줄은 다시 켤 계획이 없을 때만 지운다.

세션 상태만 지우기: 버전을 내린 뒤 `[runguard] unsupported state schemaVersion` 안내가 나오는 등 한 세션의 상태만 초기화하려면 `.act/sessions/<sk>/state.json`만 지운다(`<sk>`는 세션 디렉터리 이름). 마커와 이벤트 파일은 남고, 다음 기록은 새 run으로 이어진다. 이전 run 디렉터리는 감사용으로 남았다가 보존 규칙(`record.keepRuns`)으로 정리된다.

## 출처
gstack의 careful·guard·runaway-stopper·build-check는 개념만 참고했고 코드·문구는 가져오지 않았다. 커밋·라이선스는 `ATTRIBUTION.md`에 있다.
