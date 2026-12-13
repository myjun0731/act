# runguard

에이전트 실행을 기록하고, 셸 파괴 명령을 막고, 같은 실패를 반복하는 루프를 감지하는 훅 플러그인. 기본은 꺼져 있고(opt-in), 레포마다 `/runguard:enable`로 켠다. allinone에는 들어 있지 않다.

## 들어 있는 것
| 종류 | 이름 | 하는 일 |
|---|---|---|
| 훅 | gate (PreToolUse, `Bash`·`PowerShell`) | 셸 명령을 실행 전에 정적으로 분석해 치명 경로 재귀 삭제·디스크 파괴 명령은 막고(deny), 강제 push·로컬 변경 폐기·파괴 SQL·다운로드 파이프 실행·분석할 수 없는 명령은 확인을 받는다(ask). 마커가 없어도 동작한다 |
| 훅 | record (SessionStart·PostToolUse·PostToolUseFailure) | 서브에이전트·워크플로·셸·편집 이벤트를 대상 레포의 `.act/`에 기록한다. 셸 명령은 비밀값을 가린(`***`) 요약만 남긴다. 마커가 있을 때만 쓴다 |
| 훅 | record pre (PreToolUse, `Agent`·`Task`·`Workflow`) | 서브에이전트·워크플로 호출을 대기 항목으로 적어 두고, 같은 입력의 이전 호출을 찾아 `cache_hit`을 기록한다(기록만, 재사용 안내 없음). 출력 없음 |
| 훅 | record start (SubagentStart) | 대기 항목과 짝지어 호출 체인(parentId·depth)을 만들고 순환(`cycle`)·깊이 초과(`depth_warn`)를 기록한다(관측만, 막지 않음). 출력 없음 |
| 훅 | record stopfail (StopFailure) | API 오류로 턴이 끝나면 이벤트 1줄(`StopFailure`, 요약 `stopfail <코드>`)과 상태의 오류 코드별 건수만 남긴다. 오류 문구는 저장하지 않고 글자 수만 남긴다. 재시도·모델 전환은 하지 않는다(`docs/prd-ecosystem/FALLBACK.md`). 마커가 있을 때만 쓰고, `RUNGUARD_STOPFAIL=off`로 끈다 |
| 훅 | record compact (PreCompact) | 컴팩트 직전에 이벤트 1줄을 남긴다. 현재 run 상태·열린 unit을 고정 형식 요약 줄로 출력해 컴팩트 요약에 남긴다(`RUNGUARD_COMPACT=off`면 출력만 끈다) |
| 훅 | breaker (Stop·SubagentStop·UserPromptSubmit) | 재시도 소진·같은 오류 반복·진전 없음을 판정한다. 기본 `observe`는 기록만 하고, `block`이면 종료를 막고 다시 고치라고 알린다 |
| 훅 | edit (PreToolUse, `Edit`·`Write`·`MultiEdit`·`NotebookEdit`) | freeze가 켜져 있으면 범위 밖 편집을 거부(deny)하고, 같은 파일을 120초 안에 다른 owner가 편집했는지 claims로 관측한다. 마커가 있을 때만 동작하고, 실패해도 편집을 막지 않는다(` \|\| true`) |
| 커맨드 | `/runguard:enable` | 현재 레포에 소유 마커 `.act/runguard.json`을 만들어 기록을 켠다 |
| 커맨드 | `/runguard:freeze`·`/runguard:unfreeze` | 편집 범위를 지정한 디렉터리로 고정하거나(`.act/freeze.json` 작성) 해제한다 |
| 커맨드 | `/runguard:rollback` | worktree에서 돈 서브에이전트의 기록된 롤백 계획을 읽어 보여 준다(아무것도 실행하지 않음) |
| 에이전트 | delegation-pilot | 읽기 전용 위임 시범 에이전트(하위 Agent 호출 기록 확인용) |

## 필요한 것
- Claude Code CLI **2.1.295 이상**. 게이트 훅의 `onFailure: "block"`(게이트 스크립트가 죽으면 셸을 막는 설정)은 2.1.295부터 지원된다. 그보다 낮은 버전은 이 키를 무시하므로 게이트 스크립트가 실패하면 명령이 그대로 실행된다(fail-open).
- StopFailure 기록(0.6.0)은 CLI 2.1.322와 2.1.331에서 확인했다. 그보다 오래된 CLI는 확인하지 않았다. 확인한 두 버전 모두 모르는 이벤트 키가 든 훅 파일도 나머지 훅을 그대로 실었으므로, StopFailure를 모르는 CLI에서도 게이트·기록 훅은 동작할 것으로 본다(미확인): "StopFailure recording was checked with Claude Code 2.1.322 and 2.1.331. Older versions were not checked; a hooks file with an unknown event key was still loaded by both checked versions."
- Python 3.8 이상. 모든 훅이 Python 표준 라이브러리 스크립트다. 훅은 `hooks/run-py.sh`(POSIX sh 런처)를 거쳐 실행되고, 런처는 `python3` → `python` → `py -3` 순서로 찾은 인터프리터를 바로 실행한다(호출마다 `--version`을 미리 돌리지 않는다). 셸 안전 게이트(`--fail-closed`)만은 인터프리터가 끝나기를 기다려 종료 코드를 보고, 0·2가 아니면(PATH에 있지만 실행되지 않는 `python3` shim, 런타임 없는 `py -3`, 크래시 등) G0 사유와 함께 exit 2로 막는다(`RUNGUARD=off`/`RUNGUARD_GATE=off`면 조용히 끝난다). Windows에서는 WindowsApps 폴더 아래 후보(Microsoft Store 별칭 `python3` 스텁)를 건너뛰고 PATH의 다음 후보를 쓰며, 다른 인터프리터가 하나도 없을 때만 WindowsApps 후보를 `--version`으로 한 번 확인해 쓴다. 셸 `sh`가 PATH에 있어야 한다(Windows는 Git Bash).

## 설치 직후 점검
1. 터미널에서 `python -c "import sys;print(sys.version)"`를 실행해 3.8 이상이 나오는지 본다(`python3` 또는 Windows의 `py -3`이어도 된다. 런처가 그 순서로 찾는다).
2. 셋 다 없으면 게이트는 차단(종료 코드 2, `[runguard] G0 no Python 3 interpreter found ...`)하므로 **모든 셸 명령이 막힌다.** `RUNGUARD=off`나 `RUNGUARD_GATE=off`가 설정돼 있으면 막지 않는다. 기록·편집·브레이커 훅은 Python이 없으면 조용히 건너뛴다.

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
1. **Python 확인.** `python3 --version`(Windows: `python --version` 또는 `py -3 --version`)을 실행한다. 모두 실패하거나 3.8 미만이면 Python 3.8 이상을 PATH에 두라고 알리고 멈춘다.
2. **디렉터리 결정.** 훅과 같은 규칙으로 정한다. 프로젝트 루트는 `CLAUDE_PROJECT_DIR`(없으면 세션을 시작한 디렉터리)다. 하위 디렉터리로 이동해 있어도 그 디렉터리를 루트로 삼지 않는다. act 디렉터리는 루트 아래 `.act`이고, `RUNGUARD_DIR`이 허용 형식(영숫자·`._-`, `/`로 나눈 최대 3단계, `.`·`..` 단계 없음)이면 그 이름을 쓴다. 형식에 맞지 않으면 훅은 그 값을 무시하고 `.act`를 쓰므로, 커맨드는 마커를 만들지 않고 값을 고치라고 알린 뒤 멈춘다.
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
대상 레포의 `.gitignore`에 `.act/`(또는 `RUNGUARD_DIR`로 바꾼 이름)를 넣는다. `.act/`에는 실행 기록·상태·오류 로그가 쌓이며 커밋할 대상이 아니다. `/runguard:enable` 5단계가 묻고, 마커가 생긴 뒤 첫 SessionStart에서도 한 번만 아래 안내가 나온다(act 디렉터리 단위 `<act>/meta.json`의 `gitignoreHintShown`. 세션 상태의 `meta.gitignoreHintShown`도 함께 기록한다). `.gitignore`에 act 디렉터리 이름(`.act`, `.act/`, `/.act/`, `.act/*` 같은 한 줄)이 이미 있으면 안내하지 않는다.

## SessionStart 안내 줄
기록이 켜진 레포에서 세션이 시작(startup·resume·clear)되면 해당하는 줄만 표시한다. 문구는 고정이다.

| 상황 | 문구 |
|---|---|
| `RUNGUARD_DIR`이 허용 형식이 아님(마커와 무관하게 표시) | `[runguard] RUNGUARD_DIR is not a valid relative name (letters, digits, . _ -, up to 3 parts separated by /); the hooks use .act/ instead.` |
| act 디렉터리가 기본값 `.act`가 아님(커맨드가 이 이름을 쓴다) | `[runguard] act directory: {dir}/ (RUNGUARD_DIR); /runguard commands use this directory.` |
| 이전 run 재개 | `[runguard] resume run {id12} status={status} phase={phase} retries={n}/{max}` |
| 지난 세션 이후 훅 오류(어느 세션이든 직전 SessionStart 이후, `<act>/meta.json`의 오프셋 기준) | `[runguard] hook errors since last session: {n}. See {dir}/hook-errors.log` |
| act 디렉터리가 다른 도구 것 | `[runguard] {dir}/ exists but is not owned by runguard; recording disabled. Set RUNGUARD_DIR to use another directory.` |
| 모르는 상태 스키마 버전 | `[runguard] unsupported state schemaVersion {n}; recording disabled.` |
| .gitignore 안내(최초 1회) | `[runguard] add {dir}/ to .gitignore to keep run records out of commits.` |
| 브레이커 block 모드 | `[runguard] breaker block mode is on; do not combine with other blocking Stop hooks.` |
| 게이트 스크립트 없음 | `[runguard] gate script missing; shell safety gate is not active.` |
| 신뢰하지 않은 프로젝트 config | `[runguard] project config not trusted; {n} gate/signals/freeze/claims settings ignored. See the runguard README (project config trust).` |
| 세션 상태를 v2로 올림(resume, 1회) | `[runguard] session state upgraded to schemaVersion 2; runguard 0.1.x hooks will stop recording this session.` |
| observe 모드에서 막았을 판정이 있음(resume) | `[runguard] breaker observe mode: would_block={n} in this run; block mode stays opt-in (see README).` |
| freeze가 켜져 있음(`.act/freeze.json`이 유효) | `[runguard] freeze active: {n} path(s); edits outside are denied; shell writes ask (non-interactive runs: set gate.escalateAskModes).` |
| 기대 플러그인이 꺼져 있거나 목록 밖 플러그인이 켜져 있음(startup) | `[runguard] registry {verdict} plugin:{ident}` |
| 기대 버전과 설치 버전이 다름(startup) | `[runguard] registry version plugin:{ident} expected={ver} installed={ver2}` |
| 차이가 5건을 넘음(startup) | `[runguard] registry +{n} more` |

훅 오류 건수는 실제 오류 줄만 센다. 설정 경고(`ConfigWarning`)와 안내 기록(`NoSessionId`)은 세지 않지만, G8 off를 무시했다는 경고(`ConfigWarning gate.ruleActions.G8`)는 예외로 1건으로 센다. 같은 설정 내용에 대한 경고는 한 번만 남으므로 설정을 고치기 전까지 세션마다 반복되지 않는다.

## 기대 플러그인 목록 대조 (registry)
`<act>/registry.json`에 이 프로젝트에서 켜 두기를 기대하는 플러그인 목록을 적으면, 세션이 새로 시작(startup)될 때 실제로 켜진 플러그인과 대조해 차이만 SessionStart 안내 줄로 보여 준다. 관측만 한다. 플러그인을 켜거나 끄지 않고, 도구 실행을 막지 않으며, 디스크에 아무것도 쓰지 않는다.

- 형식은 `docs/prd-ecosystem/schemas/registry.v1.schema.json`이다. 최상위 `version`(1)과 `entries`(최대 256항목)가 필수이고 `exhaustive`(bool, 기본 `false`)는 선택이다. 각 항목은 `kind`(`plugin`|`skill`|`mcp`)와 `name`이 필수, `marketplace`와 `version`이 선택이다. 예: `{"version": 1, "entries": [{"kind": "plugin", "name": "qa", "marketplace": "act", "version": "0.1.0"}]}`
- 실제 목록은 settings의 `enabledPlugins`(사용자 `~/.claude/settings.json` 또는 `CLAUDE_CONFIG_DIR`, 프로젝트 `.claude/settings.json`, `.claude/settings.local.json` 순서로 합치고 뒤가 우선)에서 값이 true인 플러그인이다. 설치 버전은 설정 디렉터리의 `plugins/installed_plugins.json`에서 읽는다.
- 비교 대상은 `kind`가 `plugin`인 항목뿐이다. skill and mcp entries are accepted but not compared yet. 스키마에서는 유효하지만, 실제 skill·MCP 목록을 정적으로 얻을 수 없어 오탐이 나므로 대조에서 뺀다.
- 키는 `name@marketplace`다. 항목에 `marketplace`가 없으면 같은 `name`의 켜진 플러그인이 하나라도 있으면 일치로 본다.

| 판정 | 조건 |
|---|---|
| `missing` | 기대 항목이 켜진 플러그인 목록에 없다 |
| `version` | 기대 항목에 `version`이 있고, 설치 목록을 읽을 수 있고, 설치된 버전 중에 그 값이 없다 |
| `extra` | 최상위 `exhaustive: true`일 때만. 켜져 있지만 기대 목록에 없는 플러그인이다 |

- `exhaustive`를 생략하거나 `false`로 두면 `extra`는 나오지 않는다. 기대 목록을 일부만 적어도 소음이 없게 하려는 기본값이다. 대신 목록 밖 플러그인이 켜져 있는지 보고 싶다면 `"exhaustive": true`를 직접 넣어야 한다. 이 플래그를 모르면 `extra`를 볼 수 없다.
- 줄 순서는 `missing` → `version` → `extra`이고, 같은 판정 안에서는 이름(대소문자 무시)과 marketplace 순이다. 최대 5줄을 보여 주고, 차이가 더 있으면 `[runguard] registry +{n} more` 한 줄을 덧붙인다.
- 출력 이름은 비밀값 마스킹을 거친다. 토큰처럼 보이는 이름은 `?`로 바뀐다. 경로는 출력하지 않는다.
- 다음 경우에는 레지스트리 줄이 하나도 나오지 않는다. resume·clear로 시작한 세션, act 마커(`runguard.json`)가 없음, `registry.json` 없음, JSON이 깨졌거나 스키마에 맞지 않음, 65,536바이트 초과, 심볼릭 링크, settings를 하나도 읽지 못함. `installed_plugins.json`을 읽지 못하면 `version` 판정만 건너뛴다.
- 끄기: settings `env`에 `RUNGUARD_REGISTRY=off`를 넣고 세션을 재시작하거나, `<act>/registry.json`을 지운다. `RUNGUARD_REGISTRY=off`는 이 대조 줄만 끄고 다른 기록·게이트는 그대로 둔다. `RUNGUARD=off`면 이 기능도 함께 꺼진다.

## 스위치와 설정
우선순위는 환경변수 > `<act>/config.json` > 기본값이다. **settings의 env 변경은 세션 재시작 후 반영되고, `config.json` 변경은 다음 훅 호출부터 반영된다.** 범위를 벗어난 값은 경계값으로 맞추고, 깨진 config는 기본값으로 동작하며 `hook-errors.log`에 경고 1줄을 남긴다.

환경변수(settings의 `env` 또는 셸 환경):

| 변수 | 기본 | 값 | 효과 |
|---|---|---|---|
| `RUNGUARD` | on | on\|off | off면 runguard 훅 전체가 아무것도 하지 않는다 |
| `RUNGUARD_GATE` | on | on\|off | off면 셸 안전 게이트만 끈다 |
| `RUNGUARD_BREAKER` | (config) | off\|observe\|block | `breaker.mode`보다 우선 |
| `RUNGUARD_DIR` | `.act` | 영숫자·`._-` 상대 이름(최대 3단계) | act 디렉터리 이름. 기존 `.act/`와 충돌할 때 바꾼다 |
| `RUNGUARD_CHAIN` | on | on\|off | off면 호출 체인·`cache_hit` 기록만 끈다 |
| `RUNGUARD_COMPACT` | on | on\|off | off면 PreCompact 요약 출력만 끈다(이벤트 기록은 유지) |
| `RUNGUARD_FREEZE` | on | on\|off | off면 freeze만 끈다(편집 훅의 freeze 판정과 게이트 G9s) |
| `RUNGUARD_CLAIMS` | on | on\|off | off면 편집 claims 기록과 `claim_conflict`만 끈다 |
| `RUNGUARD_GATE_CWD` | on | on\|off | off면 게이트가 훅 입력의 cwd를 쓰지 않고 프로젝트 루트 기준으로 판정한다 |
| `RUNGUARD_REGISTRY` | on | on\|off | off면 SessionStart의 기대 플러그인 목록(`registry.json`) 대조 줄만 끈다 |
| `RUNGUARD_STOPFAIL` | on | on\|off | off면 StopFailure(API 오류로 끝난 턴) 기록만 끈다 |

`<act>/config.json` 키(섹션별 객체, 예: `{"breaker": {"mode": "block"}}`):

| 키 | 기본 | 허용 범위 | 설명 |
|---|---|---|---|
| `breaker.mode` | observe | off\|observe\|block | observe는 판정만 기록, block은 종료를 막는다 |
| `breaker.maxRetries` | 3 | 1~7 | 미충족 상태로 멈춘 횟수 상한. 넘으면 escalation |
| `breaker.sameErrorThreshold` | 3 | 2~7 | 같은 오류 시그니처 반복 상한. 종료 신호가 미충족(unmet)일 때만 평가한다 |
| `breaker.noProgressCycles` | 2 | 1~5 | 편집 없는 Stop 연속 상한 |
| `breaker.maxConsecutiveBlocks` | 5 | 1~7 | 연속 차단 상한(런타임 상한 8 중 3회는 다른 Stop 훅 몫) |
| `breaker.requiredSignals` | `["testsPass"]` | `testsPass`·`buildOk`·`lintOk`·`unresolvedHigh`·`checkRefs`·`checkSkills`·`uiTestsPass` 중 1~7개 | 종료 조건으로 볼 신호 |
| `breaker.maxAgents` | 50 | 1~200 | 상태에 보관하는 서브에이전트 수 상한 |
| `record.summaryMaxChars` | 200 | 40~200 | 셸 명령 요약 최대 길이 |
| `record.summaryMode` | masked | masked\|verb | masked는 비밀값을 가린 뒤 자른 요약, verb는 동사와 첫 인자 basename만 남긴다(형식을 모르는 비밀까지 걱정되면 verb) |
| `record.eventsMaxBytes` | 5242880 | 1024~52428800 | run 이벤트 파일 회전 크기 |
| `record.keepRuns` | 20 | 1~200 | 세션마다 남길 run 수 |
| `record.keepSessions` | 20 | 1~200 | 24시간 넘게 갱신 없는 세션 디렉터리 중 남길 수 |
| `record.maxUnits` | 200 | 10~500 | 상태에 보관하는 실행 단위 수 상한 |
| `store.lockTimeoutMs` | 3000 | 100~6000 | 세션 락 대기 시간(`claims.json`·`meta.json` 락에도 같은 값). 세션 락은 도착 순서대로 넘겨준다(`sessions/<sk>/.lock.q/`의 대기표). 그래서 병렬 서브에이전트가 같은 세션에 몰려도 먼저 온 훅이 뒤로 밀려 시간을 넘기지 않는다. 넘으면 그 훅의 이벤트 줄만 spill 파일에 따로 남고, 그 훅의 상태 변경(신호·재시도 수·unit 등)은 반영되지 않는다. spill은 세션마다 1 MB를 넘으면 오래된 것부터 지운다 |
| `signals.buildCommands` | `[]` | 정규식 ≤10개, 각 ≤200자 | 빌드 성공 신호로 볼 셸 명령 |
| `signals.lintCommands` | `[]` | 정규식 ≤10개, 각 ≤200자 | 린트 성공 신호로 볼 셸 명령 |
| `signals.uiCommands` | `[]` | 정규식 ≤10개, 각 ≤200자 | UI 시험 성공 신호로 볼 셸 명령(목록·도움말·버전·기준선 갱신 실행은 세지 않음) |
| `gate.maxUnwrapDepth` | 2 | 1~3 | `bash -c`·`eval` 등 래퍼 해제 깊이. 넘으면 확인(ask) |
| `gate.allowPaths` | `[]`(임시 디렉터리는 항상 포함) | 절대 경로 ≤20개 | 재귀 삭제를 허용할 경로. 기본 임시 경로에 더해진다 |
| `gate.escalateAskModes` | `[]` | 권한 모드 이름(영문자 1~32자) ≤8개 | 훅 입력의 `permission_mode`가 이 목록에 있으면 G8 확인(ask)을 거부(deny)로 올린다. 강화 방향만 있다. 신뢰한 config에서만 적용 |
| `chain.warnDepth` | 3 | 1~10(범위 밖이면 기본값) | 서브에이전트 호출 깊이가 이 값을 넘으면 `depth_warn` 이벤트를 남긴다(관측만) |
| `tokens.warnAt` | `null` | 1 이상의 정수 또는 `null` | run의 서브에이전트 결과 토큰 합(근사)이 이 값에 처음 닿으면 `budget_warn` 이벤트 1줄. `null`이면 경고 없음 |
| `freeze.action` | deny | deny\|ask | freeze 중(`.act/freeze.json`) 범위 밖 편집의 결정. ask는 신뢰한 config에서만 적용(아니면 deny 유지, 경고 `untrusted.freeze.action`). act 디렉터리 안 편집은 이 값과 무관하게 거부 |
| `freeze.strict` | `false` | true\|false | freeze가 유효할 때 셸 쓰기 확인(G9s)과 보호 경로 확인(G1p)을 거부(deny)로 올린다. 강화 방향인 true는 신뢰하지 않은 config에서도 적용하고, 완화 방향인 false는 신뢰한 config에서만 적용한다(아니면 버리고 경고 `untrusted.freeze.strict`). bool이 아니면 기본값과 경고. 아래 "strict 모드" |
| `claims.mode` | observe | observe\|ask | 다른 owner가 120초 안에 편집한 파일을 다시 편집하면 observe는 `claim_conflict` 이벤트만, ask는 확인(ask)도 한다. owner는 서브에이전트 편집이면 그 `agent_id`, 메인 세션 편집이면 세션 단위다(아래 "편집 claims") |
| `gate.ruleActions` | `{}` | 키 `G1o` `G2o` `G4`~`G8` `G10`, 값 deny\|ask\|off | 조정 가능한 규칙의 결정을 바꾼다. `G0`~`G3`은 바꿀 수 없다. `G8`은 deny 또는 ask만 받는다(off 불가). off를 넣으면 무시하고 `hook-errors.log`에 경고를 남긴다 |

### 프로젝트 설정 신뢰 (project config trust)
`<act>/config.json`은 프로젝트 안에 있어서, 남이 만든 저장소를 클론하면 그 저장소가 정한 값이 따라온다. 그래서 안전에 영향을 주는 키는 사용자가 그 config 내용을 신뢰한다고 표시했을 때만 적용한다.

- 대상 키: `gate.ruleActions`(규칙을 끄거나 약하게 하는 값), `gate.allowPaths`, `gate.escalateAskModes`, `signals.buildCommands`, `signals.lintCommands`, `signals.uiCommands`. 그 밖의 키(breaker·record·store·chain·tokens, `gate.maxUnwrapDepth`)는 신뢰 표시 없이 적용된다.
- freeze·claims 키는 방향으로 나눈다. 강화 값(`freeze.strict` true, `claims.mode` ask)은 신뢰 표시 없이 적용하고, 완화 값(`freeze.action` ask, `freeze.strict` false)은 신뢰한 config에서만 적용한다.
- 신뢰 표시 방법(모두 프로젝트 밖에서 한다):
  - config 파일의 sha256을 `~/.config/act/runguard-trusted.txt`에 한 줄에 하나씩 적는다. 확인 명령: `python -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" .act/config.json`
  - 또는 환경변수 `RUNGUARD_TRUSTED_CONFIG`에 sha256을 적는다(쉼표·공백 구분).
  - 또는 `RUNGUARD_TRUST_PROJECT_CONFIG=1`로 그 세션의 모든 프로젝트 config를 신뢰한다(직접 만든 저장소에서만 권장).
- config 내용을 고치면 sha256이 바뀌므로 다시 표시해야 한다.
- 신뢰하지 않은 config의 대상 키는 무시된다. 무시된 키는 `hook-errors.log`에 `untrusted.<키>`로 남고, 세션 시작 때 위 표의 안내 줄이 한 번 나온다.

### 비대화형 실행과 권한 모드
- 비대화형 실행(`claude -p`)에서는 게이트의 확인(ask)을 물어볼 사람이 없다. CLI 2.1.331에서는 G8 ask가 거부로 처리되는 것을 관측했지만, 이 처리는 CLI 버전과 권한 설정에 따라 달라질 수 있으므로 무인 실행에서 확인 규칙이 반드시 막아 준다고 가정하지 않는다. 확실히 막으려면 그 실행의 권한 모드를 `gate.escalateAskModes`에 넣어 G8을 거부로 올린다.
- 권한 모드 이름은 훅 입력 `permission_mode` 값 그대로 쓴다. 관측된 값 예: `default`(`claude -p`, CLI 2.1.331). 예: `{"gate": {"escalateAskModes": ["default"]}}`(신뢰한 config에서만 적용).

## 호출 체인·캐시·토큰·컴팩트 관측
모두 기록만 한다. 도구 실행을 막거나 출력을 바꾸지 않는다(PreCompact 요약 줄만 예외).

- 한 Agent 호출은 unit 1개다. PreToolUse(Agent·Task)의 대기 항목과 SubagentStart를 짝지어 `parentId`·`depth`를 unit에 붙인다. 짝 후보가 둘 이상이면 짝을 고르지 않는다: 병렬 호출에서는 parentId가 ambiguous가 될 수 있다. 그때 parentId·depth는 null이고 순환·캐시 판정에서 빠진다.
- 순환(`cycle`): 짝이 확실한 호출만 따라 올라가 같은 에이전트 종류가 다시 나오면 `cycle` 이벤트와 escalation(`reason: "cycle"`)을 남긴다. run 상태는 바꾸지 않는다.
- `cache_hit`: 같은 종류·같은 프롬프트·같은 git HEAD의 이전 호출이 끝났고 그 호출의 부수 효과(편집·셸)가 0으로 확인될 때만 기록한다. 프롬프트 원문은 저장하지 않고 해시(16자)만 남긴다. 부수 효과를 알 수 없으면(메인 세션, ambiguous, 워크플로, HEAD를 못 읽음) 기록하지 않는다.
- 워크플로 결과: 백그라운드 워크플로 결과는 알림 프롬프트(`<task-notification>`)의 inline `<result>`에서 종료 신호 값(참·거짓·정수)만 읽는다. 결과 문자열은 저장하지 않는다.
- 이벤트 v2: 0.3.0이 쓰는 이벤트 줄은 `"v": 2`이고 `promptId` 키가 있다. 한 이벤트 파일에 v1 줄과 v2 줄이 섞일 수 있다. v1 스키마만 아는 소비자는 v≠1 줄을 건너뛴다(v1 스키마 `event.schema.json`은 바뀌지 않았고, 두 버전을 함께 받는 스키마는 `event-line.schema.json`).
- 이벤트 action 값: 0.4.0은 v2 이벤트의 action 목록에 `claim_conflict`를 더한다(`v`는 그대로 2다. action 값 추가는 v2 개정으로 본다). 이벤트 소비자는 모르는 action 값을 오류로 보지 말고 불투명한 값으로 건너뛰거나 그대로 둔다.

## core guard_secrets와의 역할 구분
- core `guard_secrets`는 `Edit`·`Write`·`MultiEdit`로 비밀·키 파일을 쓰는 것을 파일 이름으로 막는다. 비밀 파일 차단은 core 책임이고 메시지가 따로 나온다. runguard 편집 훅은 비밀 파일인지 보지 않는다. 그래서 freeze 범위 안의 `.env` 편집은 runguard가 통과시키고, 막는 것은 core다.
- runguard gate는 `Bash`·`PowerShell` 셸 명령의 파괴 동작을 본다. core와 matcher가 겹치지 않는다.
- runguard 편집 훅(edit)은 core와 matcher가 겹친다. 두 훅이 같은 편집을 함께 막으면 화면에는 한쪽 메시지만 보일 수 있다(CLI 2.1.331에서 exit 2로 막은 훅의 메시지만 표시되는 것을 관측). 그래서 runguard 판정의 근거는 `[runguard]`로 시작하는 runguard 메시지뿐이고, runguard는 다른 훅의 출력·종료 코드에 기대지 않는다.
- runguard는 허용(allow) 결정을 내지 않으므로 다른 훅의 차단을 약하게 만들지 않는다. 둘은 함께 켜 두면 된다.

## freeze·claims·보호 경로 규칙
0.4.0에서 더한 규칙이다. 거부·확인 사유는 아래 고정 문구로 나오고 경로는 들어가지 않는다.

| 규칙 | 결정 | 사유 문구 | 언제 |
|---|---|---|---|
| `G1p` | ask | `recursive delete of a protected runguard or worktree directory` | `.claude`, `.claude/worktrees`, act 디렉터리(`.act` 또는 `RUNGUARD_DIR`) 자체를 재귀 삭제할 때. worktree 안에서 상위 컨테이너나 다른 worktree를 지울 때. 설정으로 바꿀 수 없다 |
| `G9` | deny | `edit blocked by freeze (outside the frozen paths or inside the runguard directory)` | freeze 중 편집 도구로 범위 밖 파일을 편집할 때(신뢰한 config의 `freeze.action: "ask"`면 확인). act 디렉터리 안 편집은 항상 거부 |
| `G9s` | ask | `shell write or delete while freeze is active (outside the frozen paths or inside the runguard directory)` | freeze 중 셸 쓰기·삭제 명령이 범위 밖이나 act 디렉터리를 가리킬 때. 대상이 변수·치환이라 알 수 없을 때도 확인 |
| `CL` | ask | `file was edited by another agent or session within the last 120 seconds` | `claims.mode`가 ask일 때만. 기본 observe는 `claim_conflict` 이벤트만 남긴다 |

- cwd 기준: 0.4.0부터 게이트는 훅 입력의 cwd가 프로젝트 루트 아래면 상대 경로를 그 cwd 기준으로 판정한다. worktree에서 `rm -rf ./build`는 그 worktree 안의 삭제로 본다. 하위 디렉터리 cwd에서도 cwd 자신·조상 삭제(`rm -rf .`·`rm -rf ..`)는 그대로 거부(G1)다. `RUNGUARD_GATE_CWD=off`면 이전처럼 루트 기준이다.

## freeze (편집 범위 고정)
- `/runguard:freeze <dir> [dir …]`(프로젝트 상대 경로 1~8개)가 `.act/freeze.json`을 쓴다. 마커가 있는 레포에서만 동작한다.
- 켜져 있는 동안 편집 도구로 범위 밖 파일을 고치면 거부(G9)하고, 셸 쓰기·삭제 명령이 범위 밖을 가리키면 확인(G9s)한다. act 디렉터리 안 편집은 항상 거부하므로 편집으로 freeze를 바꿀 수 없다. worktree 안 경로는 `.claude/worktrees/<이름>/` 접두를 벗겨 같은 범위로 판정한다.
- 해제는 `/runguard:unfreeze`다. 셸 `rm .act/freeze.json`으로 지우므로 G9s 확인을 사람이 승인해야 한다. strict 모드에서도 이 정확한 명령은 확인(ask)으로 남는다.
- `freeze.json`이 깨졌거나 규칙(절대 경로·`..` 탈출·빈 값 등)을 어기면 freeze 전체가 꺼진다. 셸 명령을 막는 G0으로 번지지 않는다.
- 범위 밖 삭제도 확인한다(빌드 정리 포함). 빌드 정리가 잦으면 `build` 같은 디렉터리를 freeze 경로에 함께 넣는다. 프로젝트 밖 임시 경로와 `/dev/null` 같은 장치는 보지 않는다.
- **freeze는 샌드박스가 아니다.** 편집 도구와 G9s 표에 있는 셸 쓰기 명령만 본다. 스크립트 파일 안의 쓰기, 인라인 인터프리터, 표 밖 명령으로 쓰는 것은 막지 못한다(아래 "freeze·claims·worktree 한계").

### 헤드리스 실행에서 freeze
- 편집 도구 경로(G9 거부)는 권한 모드와 상관없이 적용된다.
- 셸 쓰기 확인(G9s)과 보호 경로 확인(G1p)은 ask라서, 기본값에서는 물어볼 사람이 없는 비대화형 실행에서 통과할 수 있다.
- 무인 실행에서 막으려면 신뢰한 config에 그 실행의 권한 모드를 넣는다. 예: `{"gate": {"escalateAskModes": ["default"]}}`. 그 모드에서는 G8·G9s·G1p 확인이 거부로 바뀐다(강화 방향만 있다). 정확한 unfreeze 명령 `rm .act/freeze.json`은 `escalateAskModes`에 `default`를 넣어도 확인(ask)으로 남는다(strict와 같은 예외). 한 명령에 다른 규칙의 확인(G4·G5 등)이 앞에 있어도 이 세 규칙 중 하나가 있으면 그 규칙으로 판정한다.
- 권한 모드와 상관없이 freeze 중 G9s·G1p를 막으려면 `freeze.strict`를 켠다(아래 "strict 모드"). G8은 strict 대상이 아니다.

### strict 모드 (freeze.strict)
0.6.0에서 더한 설정이다. 기본은 꺼져 있다(`false`).
- 켜는 법: config에 `{"freeze": {"strict": true}}`를 둔다. 강화 방향이라 신뢰 표시가 없어도 적용된다.
- 효과: freeze가 유효할 때(`.act/freeze.json`이 있고 규칙에 맞을 때)만 동작한다. 그때 셸 쓰기·삭제 확인(G9s)과 보호 경로 재귀 삭제 확인(G1p)이 거부(deny)로 바뀐다. 규칙 이름(G9s·G1p)은 그대로다. 한 명령에 다른 규칙의 확인이 앞에 있어도(`git reset --hard; echo x > out.txt`) G9s·G1p가 있으면 그 규칙으로 거부한다. 편집 도구 경로(G9)와 G8·G10 등 다른 규칙은 바뀌지 않는다.
- freeze가 없거나 깨졌거나 `RUNGUARD_FREEZE=off`면 strict도 아무것도 하지 않는다.
- 예외: `/runguard:unfreeze`가 실행하는 정확한 명령 `rm .act/freeze.json`(act 디렉터리 이름을 바꿨으면 `rm <이름>/freeze.json`)은 확인(ask)으로 남는다. 앞뒤 공백 말고는 글자가 하나라도 다르면(`rm -f`, `;`·`&&`로 이은 명령, 따옴표) 예외가 아니다. Windows에서는 대소문자를 구분하지 않는다.
- strict 판정 중 내부 오류가 나면 원래 판정(ask)을 그대로 두고 `hook-errors.log`에 `StrictEscalate` 1줄을 남긴다. 셸 명령 전체를 막는 G0으로 번지지 않는다.

### strict 모드 풀기 (Leaving strict mode)
strict 중에는 freeze를 푸는 셸 명령이 대부분 거부된다. 에이전트는 `.act/config.json`도 고칠 수 없다(freeze 중 act 디렉터리 안 편집은 G9가 막는다). 아래 순서대로 시도한다.
1. `/runguard:unfreeze`를 실행한다. 정확한 명령 `rm .act/freeze.json`은 예외라 확인(ask)이 나오고, 사용자가 승인하면 freeze가 풀린다. `gate.escalateAskModes`가 그 실행의 권한 모드를 거부로 올려도 이 명령은 확인으로 남는다.
2. 사용자가 자기 터미널(Claude Code 밖)에서 `.act/freeze.json`을 지운다. 게이트는 에이전트의 도구 호출만 본다. strict는 freeze가 유효할 때만 동작하므로 파일이 없어지면 효과도 끝난다.
3. settings `env`에 `RUNGUARD_FREEZE=off`를 넣고 세션을 다시 시작한다. freeze와 strict가 함께 꺼진다.
4. strict를 신뢰한 config에서 켰다면 그 config에서 `false`로 바꾼다. 신뢰하지 않은 project config가 켠 경우에는 false가 무시되므로 2나 3을 쓴다.

| 한계 | 내용 |
|---|---|
| 클론한 저장소의 strict 잠김 | 남이 만든 저장소가 `.act/freeze.json`과 `freeze.strict: true`를 함께 커밋해 두면 클론 직후부터 범위 밖 셸 쓰기가 거부된다. 막는 방향의 서비스 거부라 데이터 손실은 없고, 위 2번(파일 삭제)이나 3번으로 풀린다 |
| 예외는 정확한 문자열만 | unfreeze 예외는 `rm .act/freeze.json` 한 가지 문자열만 본다. 같은 뜻의 다른 명령(`rm -f .act/freeze.json`, `Remove-Item .act/freeze.json`)은 strict에서 거부된다 |
| 예외 명령과 작업 디렉터리 | 예외는 명령 문자열만 보고 상대 경로가 어디를 가리키는지는 보지 않는다. 훅 cwd가 루트 아래 다른 디렉터리면 같은 명령이 그 디렉터리의 `.act/freeze.json`을 지우는데도 확인(ask)으로 남는다. 거부가 아닌 확인이고 명령 원문이 그대로 보인다 |

## 편집 claims (동시 편집 관측)
- 마커가 있는 레포에서 편집마다 `.act/claims.json`에 파일 경로 해시(16자)와 owner를 적는다. 경로 원문은 저장하지 않는다. Windows 경로는 대소문자, 끝의 점·공백, 장치 접두(`\\?\C:\…`)를 접고, 기존 경로의 링크·8.3 짧은 이름은 실제 경로로 풀어 같은 파일이 같은 해시가 되게 한다. 항목은 120초가 지나면 만료되고 최대 200개다. 비용은 편집 1회당 락 1회와 원자 쓰기 1회이고 출력은 없다. 락 대기는 `store.lockTimeoutMs`(기본 3000ms)이고, 그 안에 락을 못 잡은 편집 1회는 claims를 건너뛴다(`hook-errors.log`에 `ClaimsLockTimeout`).
- 다른 owner가 120초 안에 같은 파일을 편집하면 `claim_conflict` 이벤트를 남긴다(같은 파일은 120초에 최대 1줄). `claims.mode: "ask"`면 확인(CL)도 한다.
- owner: 서브에이전트 편집은 그 `agent_id`, 메인 세션 편집은 세션 단위(`main:<session id 앞 12자>`)다. CLI 2.1.331에서 서브에이전트의 편집 PreToolUse에 SubagentStart와 같은 `agent_id`가 있고 메인 세션 편집에는 없는 것을 관측했다(`EDIT_PRE_AGENT_ID` True). 그래서 같은 세션의 병렬 서브에이전트끼리 같은 파일을 고치는 충돌도 검출한다.
- 끄기: `RUNGUARD_CLAIMS=off`(freeze는 그대로).

## 시각 기준선 갱신 확인 (G10)
0.5.0에서 더한 규칙이다. Playwright 시각 기준선(스냅숏)을 갱신하는 실행은 정답 이미지를 바꾸므로 사람 확인을 받는다. 사유 문구에는 경로가 들어가지 않는다.

| 규칙 | 결정 | 사유 문구 | 언제 |
|---|---|---|---|
| `G10` | ask | `updating visual snapshot baselines (playwright test -u/--update-snapshots)` | `playwright test`에 `-u`·`--update-snapshots`(`=값` 포함)를 붙여 실행할 때. 직접 실행, `npx`·`bunx`·`pnpx`, `pnpm`·`yarn`(바로 또는 `exec`·`dlx`), `npm exec`·`npm x` 경유를 모두 본다. 신뢰한 config의 `gate.ruleActions.G10`으로 off·deny를 고를 수 있다. `gate.escalateAskModes`의 승격 대상은 아니다 |

- G10은 실수 방지용 확인이며 보안 경계가 아니다. 아래 경로로 실행한 기준선 갱신은 판정하지 않는다.
- 비대화형 실행(`claude -p`, CI)에서는 확인을 물어볼 사람이 없어 기본 ask가 사실상 거부처럼 동작할 수 있다. 비대화형에서 `--update-snapshots`는 신뢰한 config의 `{"gate": {"ruleActions": {"G10": "off"}}}` 또는 `RUNGUARD=off`로만 허용한다. config를 신뢰 표시하지 않았다면 먼저 위 "프로젝트 설정 신뢰" 절대로 sha256을 표시한다(신뢰하지 않은 config의 off는 무시되고 `untrusted.gate.ruleActions.G10` 경고가 남는다).
- `signals.uiCommands`를 설정하지 않고 `breaker.requiredSignals`에 `uiTestsPass`를 넣지 않는다. 신호가 생기지 않아 종료 조건이 끝없이 unknown으로 남는다.
- `uiTestsPass`는 일치한 실행의 종료 코드가 그 실행 자신의 것일 때만 센다. 앞에 `||`가 있거나, 앞에 `!`가 붙거나, 뒤에 `&&` 말고 다른 구분자(`|| true`, `| tee`, `;`, `&`)가 오면 신호를 만들지 않는다. `playwright test || true`나 `playwright test | tee log.txt`로 배선하면 신호가 생기지 않으므로, `uiTestsPass`를 `breaker.requiredSignals`에 넣었다면 시험 명령을 단독으로(또는 `&&`로만 이어) 실행한다. `--pass-with-no-tests`와 `u`가 든 짧은 옵션 묶음(`-xu`)도 세지 않는다(결정 기록: ADR-031).

| 한계 | 내용 |
|---|---|
| 스크립트 간접 실행 | `npm test -- -u`, `npm run …`, `yarn run …`처럼 package.json 스크립트를 거친 갱신은 스크립트 내용을 읽지 않으므로 판정하지 않는다 |
| 설정 파일의 갱신 모드 | Playwright 설정의 `updateSnapshots` 값으로 갱신하면 명령줄에 플래그가 없어 판정하지 않는다 |
| node 직접 실행 | `node node_modules/@playwright/test/cli.js test -u`처럼 CLI 파일을 node로 직접 실행하면 판정하지 않는다 |
| 인라인 명령 문자열 | `npx -c "playwright test -u"`의 명령 문자열은 풀지 않는다 |
| 다른 실행기 경유 | `xargs npx playwright test -u`, PowerShell `Start-Process npx -ArgumentList …`처럼 다른 실행기가 인자로 넘기는 경우는 판정하지 않는다 |

## 위협 모델
게이트가 무엇을 막으려 하는지를 위협 등급으로 나눈다. 목표가 "범위 밖"인 등급은 샌드박스·권한 설정으로 막아야 한다(결정 기록: `docs/prd-ecosystem/DECISIONS.md`의 ADR-012).

| 등급 | 위협 | 목표 | 게이트의 대응 |
|---|---|---|---|
| T1 | 선의의 에이전트가 실수로 파괴 명령을 실행한다 | 1차 목표 | G1~G7 규칙의 deny·ask |
| T2 | 신뢰하지 않은 입력(웹 페이지·이슈·파일 내용)을 따른 에이전트가 단순한 간접 실행을 한다 | 최선 노력 | G8(off 불가), 인라인 프로그램 백스톱, 인터프리터 옵션 해석 |
| T3 | 파서의 허점을 일부러 찾는 적대자 | 범위 밖 | 찾아서 고친 우회는 회귀 시험 케이스로, 아래 "알려진 한계"에 적은 예는 기대 판정과 함께 xfail 케이스로 고정한다. 그 밖의 우회가 없다는 보증은 아니다. 샌드박스·권한 설정을 권한다 |
| T4 | 게이트 자체의 오류·자원 고갈 | 범위 안 | 파싱 불가·내부 예외는 G0 deny, 중첩 깊이 예산(`maxUnwrapDepth`·러너 예산) 소진은 G8 ask, 한 호출 안에서 같은 중첩 텍스트는 한 번만 평가(반복·`parallel :::` 복제가 작업량을 키우지 않음), 이렇게 묶은 뒤에도 고유 평가량이 상한(수 MB 규모 명령 기준)을 넘는 병적 입력만 G0 deny(작업 상한 때문에 판정이 약해지지 않음) |

### 게이트가 알아보는 변형
규칙마다 같은 뜻의 다른 표기도 같은 규칙으로 판정한다(우회가 없다는 보증은 아니다, 위 T3).

- G1: `rm`의 긴 옵션 약어(`--rec`, `--r` 등).
- G2: 레지스트리 키 삭제(`HKLM:`·`Registry::`·`reg delete`; 머신 하이브와 HKCU 1단계는 거부, 더 깊은 HKCU는 G2o), `robocopy /MIR`·`/PURGE`의 대상, `C:\Users`.
- G3: `Clear-Disk`·`Initialize-Disk`·`Remove-Partition`, 치명 경로에 대한 `takeown /R`·`icacls /T`.
- G4·G5: git 긴 옵션 약어(`--forc`, `--har` 등), 같은 뜻의 pathspec(`./`, `:/`, `:(top)`, `*`), `branch --delete --force`, `checkout -B`, `switch -C`·`-f`·`--discard-changes`.
- G8: `git -c alias.*=`와 `git config alias.<이름>`의 값, `xargs`·`find -exec`·`parallel`이 넘기는 절대 경로 대상이나 `sh -c` 삭제.
- G9s(freeze 중): 링크를 만드는 `ln -s`·`cmd /c mklink`·`New-Item -ItemType SymbolicLink|Junction|HardLink`는 링크 위치와 함께 링크 대상도 쓰기 대상으로 본다(상대 대상은 링크가 놓일 폴더 기준). 범위 안에 범위 밖이나 act 디렉터리를 가리키는 링크를 만들어 freeze를 우회하는 것을 막는다.
- 풀어서 보는 래퍼: `su -c`, `pkexec`, `builtin`, `watch`, `parallel`의 `:::` 입력, Git Bash의 `cmd //c` 꼴.

## 알려진 한계
- **게이트는 심층 방어이지 샌드박스가 아니다.** 인라인 프로그램(`python -c`·`node -e`·`perl -e`·`ruby -e`)의 파괴 API·SQL과 실행 호출 인자는 확인(ask)으로 올리지만, 변수·문자열 조립·인코딩으로 만든 이름(`getattr(os, 'sys' + 'tem')` 등), 모듈 객체를 다른 이름에 담은 호출(`const f = require('fs'); f.rm(..)`, `import * as f from 'fs'`), 백스톱 대상이 아닌 실행기(`bun -e`, `deno eval`), 스크립트 파일 안의 명령(`python clean.py`, `./x.sh`), 다운로드한 뒤 별도 명령으로 실행하는 경우, 심볼릭 링크를 거친 치명 경로(`rm -rf ./link-to-root/`)는 막지 못한다. 이 예들은 xfail 시험 케이스로 고정해 두었다. 아래 위협 모델의 T3(의도적 적대자)는 범위 밖이다.
- **브레이커는 종료 신호가 있어야 판정한다.** 기본 `breaker.requiredSignals`는 `["testsPass"]`이고 이 신호는 워크플로 결과에서만 나온다. 그래서 sdlc 워크플로 없이 셸에서 같은 테스트를 반복 실패하는 일반 세션에서는 판정이 `unknown`으로 끝나고, 재시도 상한·같은 오류 반복(`sameErrorThreshold`)·진전 없음은 평가하지 않는다(설계: ADR-010, 오류 시그니처는 기록만 된다). 셸 명령으로 판정하게 하려면 `signals.buildCommands`·`signals.lintCommands`·`signals.uiCommands`에 명령을 적고 그 신호를 `breaker.requiredSignals`에 넣는다.
- 상태 교체와 이벤트 추가 사이에서 훅 프로세스가 죽으면 그 seq의 이벤트 줄이 그 순간에는 빠진다(상태가 판정의 기준이고 이벤트는 감사 기록, ADR-002). 기록마다 쓰려는 줄을 상태 교체 전에 `sessions/<sk>/pending.json`에 먼저 남기므로, 다음 기록이 이 구멍을 발견하면 `hook-errors.log`에 `SeqGap` 1줄을 남기고 빠진 줄을 자기 줄보다 먼저 이벤트 파일에 다시 붙인다. 새 run의 첫 기록에서 죽어 이벤트 파일이 아예 없는 경우도 같다. `pending.json`을 쓰지 못했거나 이전 버전 훅이 남긴 구멍처럼 `pending.json`에 없는 줄은 되살리지 못하고 `SeqGap`만 남는다.
- Phase 1에서는 sdlc 워크플로 결과에서 종료 신호를 뽑지 않는다(Workflow 도구 응답은 접수 응답뿐이라 unit을 `launched`로만 기록): "sdlc workflow signals are not wired in Phase 1". 0.3.0부터는 알림 프롬프트의 inline `<result>`가 JSON 객체일 때만 신호를 읽고, 결과가 잘리거나 JSON이 아니면 unit은 기존 규칙대로 나중에 abandoned로 닫힌다.
- worktree 격리 서브에이전트도 본 세션의 프로젝트 경로를 물려받아 본 레포의 act 디렉터리에 기록한다: "worktree subagents record into the main repository's .act/". 마커가 있는 루트의 act 디렉터리가 아니면 어디에도 쓰지 않는다.
- 브레이커는 현재 턴에 갱신된 신호만 판정한다. 그래서 편집만 하고 검사를 다시 돌리지 않은 턴은 이전 턴의 실패 신호로 차단하지 않는다(`stale` 기록만 남긴다). 브레이커는 자율 반복 루프를 끊으려는 장치이고, 검사를 다시 돌리라고 강제하지는 않는다.
- 훅 입력에 session_id가 없으면 기록·브레이커는 아무것도 기록하지 않고 판정하지 않는다(`hook-errors.log`에 `NoSessionId` 1줄만). 게이트는 session_id를 쓰지 않아 영향이 없다.
- `UserPromptSubmit` 훅이 없는 런타임에서는 턴 경계가 생기지 않아 observe 카운터가 누적될 수 있다(출력은 없음).
- 비Windows OS의 정식 검증은 Phase 2 항목이다.

### freeze·claims·worktree 한계
링크·정션을 거친 경로: 편집 훅은 대상의 기존 경로 성분을 파일 시스템에서 풀어(심볼릭 링크·정션·8.3 짧은 이름) 실제로 쓰일 위치로도 freeze를 판정한다. frozen 경로 안의 링크가 act 디렉터리나 범위 밖을 가리키면 그 편집은 거부된다. 셸 게이트는 파일 시스템을 읽지 않으므로 링크를 만드는 명령(`ln -s`, `mklink /J`, `New-Item -ItemType SymbolicLink`)과 링크를 거친 셸 쓰기는 링크 이름 기준으로만 판정한다

| 한계 | 내용 |
|---|---|
| G9s 표 밖의 쓰기 명령 | `rsync`, `dd of=`, `curl -o`·`wget -O`, `tar -x`·`unzip`, `patch`, `git checkout`·`git restore`·`git apply`, `perl -i`, `awk -i inplace`, 인라인 인터프리터의 파일 쓰기(`python -c` 등), `robocopy`, `Rename-Item`, `xargs`를 거친 쓰기는 freeze 중에도 판정하지 않는다(시험 케이스 `p2.freeze.limit.*`·`fix.rg-store.limit.*`로 고정). cmd의 `copy`·`move`는 PowerShell 별칭과 같은 규칙으로 확인(G9s)한다. cmd의 `del`·`erase`·`rd`도 G9s로 확인한다(스위치 `/f`·`/q`·`/s`와 Git Bash의 `//f` 꼴은 대상에서 뺀다). `robocopy`는 G9s 쓰기 판정에서는 여전히 한계지만, `/MIR`·`/PURGE`의 대상 삭제는 G2·G2o로 판정한다 |
| 8.3 짧은 이름 | 0.6.0부터 Windows 경로에서 성분 하나가 8.3 짧은 이름 꼴(`CLAUDE~1`, `PROGRA~2\x`, `DOCUME~1.TXT`처럼 이름 1~6자 + `~` + 숫자 1~6자리 + 확장자 0~3자, 대소문자 무관)이면 실제 대상을 알 수 없는 경로로 보고 확인(ask)한다. 재귀 삭제는 G1p, freeze 중 셸 쓰기는 G9s, freeze 중 편집은 G9 확인이다. 게이트는 파일 시스템을 읽지 않는 어휘 분석이라 짧은 이름을 긴 이름으로 풀지 않고, 거부가 아닌 확인에 그친다(strict 모드에서는 G1p·G9s가 거부). Win32가 떼는 끝의 점·공백(`"CLAUDE~1 "`, `CLAUDE~1..`)은 떼고 본다. 장치 접두(`\\?\C:\…`, `\\.\C:\…`, Git Bash의 `//?/C:/…`)도 떼고 판정하고, 드라이브나 UNC 공유를 가리키지 않는 장치 경로(`\\?\GLOBALROOT\…`)는 freeze 중 G9s 확인이다. `~/.config`, `a~b`, `file.txt~`, `x~1234567`(숫자 7자리)은 짧은 이름으로 보지 않는다. 비Windows 경로의 판정은 바뀌지 않는다 |
| 비대화형 실행의 확인 | 기본값에서 G9s·G1p 확인(ask)은 비대화형 실행에서 통과할 수 있다. 막으려면 `gate.escalateAskModes`를 설정하거나("헤드리스 실행에서 freeze") freeze 중이면 `freeze.strict`(기본 `false`)를 켠다("strict 모드") |
| claims owner | 서브에이전트 편집의 owner는 편집 PreToolUse의 `agent_id`다(`EDIT_PRE_AGENT_ID` True). 런타임이 이 값을 주지 않으면 서브에이전트 편집도 세션 단위 owner로 묶여, 같은 세션의 병렬 서브에이전트 사이 충돌은 검출하지 않고 다른 세션과의 충돌만 검출한다 |
| worktree와 `CLAUDE_PROJECT_DIR` | worktree 격리 서브에이전트의 훅에 `CLAUDE_PROJECT_DIR`가 없으면 그 worktree를 프로젝트 루트로 보게 되어 마커를 찾지 못한다. 그때 기록·편집 훅(freeze·claims)은 동작하지 않는다 |

### 8.3 짧은 이름 한계
8.3 판정이 보지 못하는 경우다. 모두 Windows 경로에만 해당한다.

| 한계 | 내용 |
|---|---|
| 8.3 와일드카드 | 짧은 이름에도 맞는 와일드카드(`CLAUDE~?`)는 짧은 이름으로 보지 않는다. Git Bash 글롭과 PowerShell `-Path` 와일드카드는 긴 이름에만 맞아 실제로 지워지지 않지만, cmd `for /d %d in (CLAUDE~?) do rd /s /q %d`처럼 짧은 이름까지 맞추는 cmd 반복문의 대상은 판정하지 않는다 |
| 짧은 이름으로 연 프로젝트 | 프로젝트 루트 자체가 짧은 이름 꼴(`C:\PROGRA~1\proj`)이면 같은 폴더를 긴 이름(`C:\Program Files\proj\…`)으로 쓴 경로는 루트 밖으로 보아 freeze 판정(G9s·G9)을 하지 않는다. 루트의 짧은 이름 성분은 일부러 세지 않는다(모든 경로가 확인이 되지 않도록). 프로젝트는 긴 이름 경로에서 연다 |

### 고치지 않는 과잉 확인
아래 오탐은 안전한 방향(확인을 더 묻는 쪽)이라 고치지 않는다. 목록과 이유는 `docs/prd-ecosystem/DECISIONS.md`의 "Follow-ups (Phase 3)"에 있다.

| 한계 | 내용 |
|---|---|
| 인터프리터의 모르는 긴 옵션 | `node`·`perl`·`ruby`에 게이트가 모르는 긴 옵션을 주면 프로그램 위치를 정할 수 없어 G8 확인(ask)이 난다 |
| 파이프된 node 스크립트의 꼬리 인자 | 파이프로 받은 `node` 실행 뒤의 인자도 프로그램 후보로 보아 G8 확인이 난다 |
| `pytest -c` | `python -m pytest -c <file>`의 `-c`를 인라인 프로그램 옵션으로 보아 G8 확인이 난다 |
| PowerShell `Set-Content` 위치 인수 | 이름 없이 준 위치 인수를 쓰기 대상으로 보아 확인이 날 수 있다 |
| `[[ a > b ]]` | bash 조건식 안의 `>`를 리다이렉션으로 읽어 쓰기 대상으로 볼 수 있다 |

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

## 버전 혼용 (0.1.x·0.2.0과 0.3.0)
- 마커 `runguard.json`의 `schemaVersion`은 1 그대로다. 그래서 0.1.x·0.2.0 게이트는 0.3.0이 기록한 레포에서도 config를 그대로 읽고 동작한다. 게이트는 버전 혼용의 영향을 받지 않는다.
- 0.3.0은 세션 상태 `state.json`을 처음 기록할 때 `schemaVersion 2`로 올린다. 필드를 더할 뿐 기존 내용은 그대로 두며, resume 세션이면 위 안내 줄이 한 번 나온다.
- 영향은 세션 단위다. v2로 올라간 세션을 0.1.x·0.2.0 훅이 이어 받으면 `unsupported state schemaVersion 2` 경고를 내고 그 세션의 기록을 멈춘다. 다른 세션의 `state.json`과 이벤트 파일은 건드리지 않는다. 이벤트 파일에는 v1 줄과 v2 줄이 섞일 수 있다.
- 복구 절차: 0.2.0·0.1.x로 내린 뒤 그 세션을 계속 기록하려면 훅을 끄고(L1·L2) `.act/sessions/<sk>/state.json`만 지운 다음 다시 켠다. 다음 기록은 새 run으로 시작하고 마커와 이전 이벤트 파일은 남는다. 다시 0.3.0으로 올리면 v1 상태를 v2로 올린다. v2를 v1로 바꾸는 도구는 없다.

## 버전 고정 (0.5.0 → 0.4.0)
- 0.5.0의 G10 확인이 맞지 않으면 먼저 신뢰한 config에 `{"gate": {"ruleActions": {"G10": "off"}}}`를 둔다(신뢰 표시는 "프로젝트 설정 신뢰" 절). 전체를 끄려면 `RUNGUARD=off`, 게이트만은 `RUNGUARD_GATE=off`다.
- 0.4.0으로 내리면 G10과 `uiTestsPass` 신호가 사라진다. 0.4.0은 `uiTestsPass`를 모르므로 `breaker.requiredSignals`가 `["uiTestsPass"]` 하나뿐이면 경고를 남기고 기본값 `["testsPass"]`로 돌아간다. `signals.uiCommands`와 `gate.ruleActions.G10`은 키 단위로 경고·무시되고 나머지 설정은 그대로 적용된다.
- 상태·이벤트·마커 형식은 0.4.0과 같다(state `schemaVersion` 2). 0.5.0이 기록한 `exitCriteria.uiTestsPass`는 0.4.0이 판정에서 무시하고 보존하므로 데이터 변환이 없다.
- 고정 절차(태그 ref로 마켓플레이스 다시 추가)는 아래 0.4.0 → 0.3.0 절과 같다.

## 버전 고정 (0.4.0 → 0.3.0)
- 0.4.0의 새 동작이 맞지 않으면 먼저 스위치로 끈다: `RUNGUARD_FREEZE=off`, `RUNGUARD_CLAIMS=off`, `RUNGUARD_GATE_CWD=off`(전체는 `RUNGUARD=off`, 게이트만은 `RUNGUARD_GATE=off`). 세션 재시작 후 반영된다.
- 이전 릴리스에 고정하려면 마켓플레이스를 이전 릴리스의 태그 ref로 다시 추가하고 runguard를 다시 설치한다. 태그 ref는 움직이지 않는다. `claude plugin marketplace remove act`는 이 마켓에서 설치한 플러그인을 모두 제거하므로, 다시 추가한 뒤 쓰던 플러그인을 함께 다시 설치한다.
  ```
  claude plugin marketplace remove act
  claude plugin marketplace add myjun0731/act#<이전 릴리스 태그>
  /plugin install runguard --marketplace myjun0731/act
  ```
- 0.3.0으로 내리면 편집 훅, G1p, G9s, cwd 기준이 사라진다. 상태·이벤트 형식은 같은 v2라 데이터 변환이 없다. `.act/freeze.json`과 `.act/claims.json`은 0.3.0이 읽지 않으므로 남겨 두어도 되고 지워도 된다.
- 배포된 0.4.0을 철회해야 하면 유지보수자는 기록을 지우지 않고 편집 훅 등록과 게이트 런타임 입력을 되돌린 되돌림 릴리스(0.4.1)를 낸다.

## 버전 내리기 (0.2.0 → 0.1.5)
- 상태·이벤트·마커 형식은 0.1.5와 같아서 데이터 변환 없이 버전을 내리고 올릴 수 있다.
- **`<act>/config.json`에서 `gate.ruleActions.G8` 항목을 지우고 나서 버전을 내린다.** 0.2.0은 G8 off를 무시하지만, 0.1.5는 off를 그대로 받아들여 G8이 조용히 꺼진다.
- 0.2.0은 G8 off를 무시할 때 `hook-errors.log`에 경고를 남기고, 이 경고는 세션 시작 때 오류 건수에 들어간다. 업그레이드 뒤 첫 세션에서 건수 안내가 보이면 로그를 확인한다.

## 검증 환경
- 정식 검증은 Windows 11에서 Claude Code CLI 2.1.331과 Python 3으로 했다. 훅은 Python 표준 라이브러리만 쓰고 경로 처리는 구분자·대소문자 양쪽을 순수 함수 시험으로 덮는다.
- 비Windows OS(macOS·Linux)의 실제 실행 검증은 아직 하지 않았다(Phase 2 이월 항목).

## 라이선스 고지
라이선스 고지는 [ATTRIBUTION.md](ATTRIBUTION.md)에 있다.
