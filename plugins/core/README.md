# core

비밀 파일 쓰기를 막는 훅, 상태줄, 초기 설정(`/core:setup`), 장기 메모리 커맨드를 담은 공통 기반 플러그인이다. 여러 마켓플레이스가 함께 쓸 수 있게 만들었고, 원본은 이 저장소(act)에 둔다.

## 들어 있는 것
| 종류 | 이름 | 하는 일 |
|---|---|---|
| 훅 | guard_secrets (PreToolUse) | `.pem`·`.key`·SSH 개인키·`credentials`(AWS)·`*-credentials.json`·`secrets.json`·`.env`(`.env.local` 등, 예시본 `.env.example` 제외)·`.netrc`·`.npmrc` 같은 비밀/키 파일 쓰기를 막는다. 이름 중간에 든 키 이름·credential(`deploy_id_rsa`, `gcpcredentials.json`)도 막는다. 백업 사본(`.pem.bak`, `.env~` 등), `.pgpass`·`.htpasswd`·`*.tfvars`·`kubeconfig`·`.kube/config`·`.docker/config.json`·`service-account*.json`도 막고, 이미 있는 파일은 심볼릭 링크 대상과 Windows 8.3 단축명의 긴 이름까지 본다. 판정은 파일 이름만 보므로 `CredentialService.java` 같은 코드·문서 파일은 통과한다. Edit·Write·MultiEdit 도구에만 적용되며, Bash·PowerShell의 리다이렉션·`cp`·`tee`로 쓰는 것은 검사하지 않는다(Claude Code 권한 확인이 맡는다) |
| 훅 | format_on_edit (PostToolUse) | 워크스페이스 안에 prettier 설정이 있을 때만 편집한 파일을 포맷한다. 설정이 있는 폴더를 기준으로 실행하고, 워크스페이스 밖의 설정은 보지 않으며, 중첩 저장소(clone) 안의 파일은 포맷하지 않는다 |
| 훅 | session_check (SessionStart: startup·resume·clear·compact) | 초기 설정이 안 됐거나 core가 새 버전이면 `/core:setup`을 권하게 한다. 같은 이름의 플러그인이 여러 마켓플레이스에서 켜져 있으면 알린다. 상태줄 스크립트를 최신본으로 맞춘다 |
| 스킬 | `/core:setup` | 권한 허용목록·상태줄·env·규칙 파일과 같은 마켓플레이스 플러그인의 `settings-payload/*.json`을 `~/.claude`에 병합하고 자동 업데이트를 켠다 |
| 커맨드 | `/core:remember`, `/core:recall` | 장기 메모리 저장·조회 |
| 스킬 | config-gc | `~/.claude`의 안 쓰는 스킬·훅·권한·MCP를 찾아 항목마다 확인받고 `_gc_trash/`로 옮김 |
| 스킬 | skill-stocktake | 스킬·커맨드 품질 점검. Bash·Node·`jq` 필요. `~/.claude/skills`와 프로젝트 스킬만 훑고 플러그인 스킬은 대상이 아님 |
| 스킬 | skill-scout | 새 스킬을 만들기 전에 비슷한 기존 스킬을 찾음 |
| 스킬 | mcp-dependency-review | MCP 설정의 버전 미고정 패키지 참조를 실행 없이 검사 |
| 스킬 | config-health | 설정 드리프트·낡은 규칙·연결 안 된 훅을 세션 중에 점검. 동봉한 Python 스크립트는 읽기만 하고 항상 종료 0. dev-toolkit에서 옮겨 옴 |
| 스킬 | terminal-opener | 실행 파일과 인자 배열을 셸 없이 새 터미널 창으로 연다. 기본은 실행하지 않는 계획만 보여 주고 `--launch`일 때만 연다. Node 필요. dev-toolkit에서 옮겨 옴 |
| 스킬 | route | 개발 요청을 sdlc 단계 슬롯마다 설치된 스킬·에이전트·워크플로에 결정적으로 연결하고(`route.py plan`), 역할 플러그인의 설치·부분·누락을 보여 준다(`route.py list`). 출력은 프로젝트의 `.act/route/`에만 쓴다. 기본 꺼짐이며 `ACT_ROUTE=on`으로 켠다 |

## 옮겨 온 요소

다른 플러그인에서 옮겨 온 요소의 이전 호출명과 새 호출명이다. 아래 표는 `scripts/gen_taxonomy.py`가 만든다. 손으로 고치지 않는다.

<!-- gen:moved-in -->
| 종류 | 이전 호출명 | 새 호출명 |
|---|---|---|
| skill | `dev-toolkit:config-health` | `core:config-health` |
| skill | `dev-toolkit:terminal-opener` | `core:terminal-opener` |
<!-- /gen:moved-in -->

## 설치
```
/plugin install core --marketplace myjun0731/act
```
설치한 뒤 `/core:setup`을 한 번 실행한다. 미리보기를 먼저 보여 주고, 동의해야 적용한다.

## 라이선스
포함된 제3자 자료의 라이선스 고지는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)에 있다.
config-gc, skill-stocktake, skill-scout, mcp-dependency-review, config-health, terminal-opener는 ECC(MIT)에서 가져왔다. config-health와 terminal-opener는 3.0.0 분류 개편 때 dev-toolkit에서 옮겨 왔고, 원본 커밋과 고친 내용은 dev-toolkit 시절 고지를 그대로 이어 받는다.

## 필요한 것
- Python 3 (`python3`, `python`, `py -3` 중 하나). 훅과 상태줄이 Python 스크립트다. 훅은 sh 런처(`hooks/run-py.sh`)가 호출마다 PATH에서 `python3` → `python` → `py -3` 순서로 찾아 바로 실행한다(`--version`을 미리 돌리지 않는다). Windows에서는 WindowsApps 폴더 아래 `python3`·`python`(Microsoft Store 스텁)을 건너뛰고 PATH의 다음 항목을 쓰며, 다른 후보가 없을 때만 그 폴더의 후보를 `--version`으로 한 번 확인한다(Store로 설치한 진짜 Python). 하나도 없으면 비밀 파일 가드는 쓰기를 막고(사유 표시), 나머지 훅은 건너뛴다. 찾은 인터프리터가 실행되지 않을 때(종료 코드가 0·2가 아닐 때)도 비밀 파일 가드는 쓰기를 막는다. 상태줄은 setup이 실행될 때 같은 순서·같은 규칙으로 고른 명령으로 `statusLine`을 적는다. PATH에서 Store 스텁이 진짜 인터프리터보다 앞에 있으면 이름 대신 진짜 인터프리터의 전체 경로를 적는다. 나중에 인터프리터를 바꿨다면 setup을 다시 실행한다.
- terminal-opener는 Node(`node` 명령)가 있어야 한다.
- prettier 포맷은 Node/npx와 프로젝트의 prettier 설치가 있을 때만 동작한다. 없으면 아무것도 하지 않는다.

## setup이 건드리는 곳
- `~/.claude/settings.json`: `env`(없는 키만 넣는다. 사용자가 다른 값으로 둔 키는 그대로 두고 미리보기에 알린다), `permissions.allow`(합집합), `statusLine`, `extraKnownMarketplaces.<이름>.autoUpdate`. 고치기 전에 `settings.json.bak-core-<시각>`으로 백업한다.
- `permissions.allow`에서 `settings/base.json`의 `retiredAllow`에 적힌 규칙만 지운다. 예전 setup이 넣었지만 이제 배포하지 않는 `Bash(git branch:*)`·`Bash(git remote:*)`다(`git branch -D`·`git remote set-url` 같은 파괴적 하위 명령까지 묻지 않고 허용했다). 문자열이 똑같은 항목이 있고, `applied.json`의 `allowAdded`에 setup이 넣었다는 기록이 있을 때만 지우고 미리보기에 보여 준다. 기록이 없으면 사용자가 직접 넣은 규칙일 수 있어 지우지 않고 알리기만 한다. 지운 규칙은 `~/.claude/managed/core/applied.json`의 `retired`에 기록하고 다시는 지우지 않으므로, 필요하면 적용한 뒤 다시 넣으면 이후 `--apply`에서도 남는다.
- `~/.claude/managed/core/`: 상태줄 스크립트, 적용 기록(`applied.json`: 적용한 버전, setup이 넣은 허용 규칙 `allowAdded`, 이미 지운 `retiredAllow` 규칙 `retired`, 플러그인별로 setup이 쓴 규칙 파일 `rules`)
- `~/.claude/rules/<플러그인>/`: 같은 마켓플레이스 플러그인의 `rules-payload/` 사본. setup이 쓴 파일(`applied.json`의 `rules`)만 바꾸거나 지우고, 그 폴더에 사용자가 둔 다른 파일은 건드리지 않는다. setup이 쓰지 않은 파일과 경로가 겹치면 `<파일>.bak-core-<시각>`으로 백업한 뒤 바꾼다
- `~/.claude/settings.json`: 같은 마켓플레이스와 `settings/base.json`의 `payloadMarketplaces`에 적힌 마켓플레이스(기본값은 없고 환경변수 `CORE_PAYLOAD_MARKETPLACES`로 지정한다)에서 **사용자 범위로 설치된** 플러그인의 `settings-payload/*.json`을 합침 (`_`로 시작하는 키는 설명용이라 무시). 그 밖의 마켓플레이스는 권한까지 바꿀 수 있어 받아들이지 않는다
