# CHANGELOG

릴리스마다 `## [마켓플레이스 버전] - 날짜` 섹션을 하나씩 추가한다. `scripts/release.py`는 이 섹션이 없으면 태그를 만들지 않는다.

## [3.1.0] - 2026-12-05

**결함 일괄 조치 (ADR-047).** 2026-12-08·12-09 감사에서 남은 결함 272건을 단위별로 고쳤다. 단위마다 회귀 케이스 파일 `scripts/hook_tests/fix_<단위>.jsonl`(통합 단계는 `fix_integ.jsonl`)을 두었다.
- 훅 실행: core·runguard 훅이 플러그인 안의 sh 런처 `hooks/run-py.sh`로 PATH에서 `python3` → `python` → `py -3` 순서로 인터프리터를 골라 바로 실행한다(`--version`을 미리 돌리지 않는다). Windows에서는 WindowsApps 폴더의 `python3`·`python`(Store 스텁)을 건너뛰고, 다른 후보가 없을 때만 그 후보를 `--version`으로 한 번 확인한다. 인터프리터가 없으면 비밀 파일 가드와 runguard 게이트는 막고(종료 코드 2와 사유), 나머지 훅은 조용히 건너뛴다. 찾은 인터프리터가 0·2가 아닌 종료 코드로 끝나면(실행되지 않는 스텁, 런타임 없는 `py -3`, 비정상 종료) 비밀 파일 가드와 게이트는 검사가 돌지 않은 것으로 보고 종료 코드 2로 막는다. core 상태줄은 `python` 고정 대신 setup이 같은 순서·같은 규칙으로 고른 명령으로 `statusLine`을 적는다(Store 스텁이 앞에 있으면 진짜 인터프리터의 전체 경로). 인터프리터를 바꿨다면 setup을 다시 실행한다. 문서의 실행 안내는 `python3`(Windows: `python` 또는 `py -3`)로 맞췄다.
- core: 비밀 파일 가드가 백업 사본·`.pgpass`·`kubeconfig` 등과 기존 파일의 심볼릭 링크·8.3 단축명까지 보고, cp949 콘솔에서도 stdin을 UTF-8로 읽는다. SessionStart 점검이 resume·clear·compact에서도 돈다. prettier 자동 포맷은 워크스페이스 안 설정만 본다. setup·migrate가 BOM이 붙은 settings JSON(UTF-8·UTF-16)을 읽는다. route가 이름 규칙으로 스택·역할을 풀고, pipeline은 `--stage analyze --classified-by session --to report`로 한 번에 계획한다.
- runguard: 게이트가 긴 옵션 약어·pathspec 동치·레지스트리 키 삭제·디스크 cmdlet·래퍼(`su -c`, `pkexec`, `builtin`, `watch`, `parallel :::`, `cmd //c`) 등 같은 뜻의 다른 표기를 같은 규칙으로 판정한다. freeze 중 cmd `del`·`erase`·`rd`와 링크 생성(`ln -s`, `mklink`, `New-Item -ItemType SymbolicLink` 등, 링크 대상 포함)이 G9s다. 한 호출 안에서 같은 중첩 텍스트(치환·`sh -c`·`parallel :::` 등)는 한 번만 평가하고 작업 상한 때문에 판정을 약하게 바꾸지 않으며, 고유 평가량이 수 MB 규모 상한을 넘는 병적 입력만 G0으로 막는다. claims 락이 `store.lockTimeoutMs`를 따른다. `meta.writer`는 `runguard 0.6.3`.
- runguard 게이트 성능·G8 정밀도(5차 회귀 W00·W01): PowerShell 그룹(`(...)`·`$(...)`·`@(...)`)을 여는 괄호에서 한 번만 짝지어 최상위 텍스트 시간이 길이에 선형이다(`$(...)` 4000개 약 10초 → 0.01초, 218KB 중첩 스크립트 약 140초 → 0.5초, 판정 동일). HEAD가 허용하던 명령은 그대로 허용하고, `parallel`·`xargs`·`find -exec`의 명령 이름이 `$(...)`·`$var`에서 오거나 러너 줄이 `maxUnwrapDepth`를 넘을 때만 HEAD가 같은 글을 평범한 명령으로 쓸 때와 같은 G8 ask다. 회귀 케이스 `fix_reg5-rg-gate.jsonl`.
- docs: docs-governance `markdown_links.py`가 목록 항목 안 인용문(`- > ...` 다음 줄 `  > ...`)에서 다음 줄로 넘어간 링크도 찾는다. 컨테이너 표시를 컨테이너 들여쓰기 기준으로 지우고, 컨테이너보다 네 칸 더 들여쓴 코드 블록의 링크는 세지 않는다. 탭은 markdown-it처럼 세고, 펜스·HTML 블록·참조 정의도 컨테이너 안에서 판정한다(5차 회귀 W02, `fix_reg5-domain.jsonl`).
- design-eng: 스킬 7종은 저장소 소유자가 직접 작성했다고 NOTICE·README에 적었다(`license` `UNLICENSED`, core·obsidian과 같음). 상위 출처·라이선스 미확인 지적 V179는 2026-12-13 작성자 확인으로 종결했다.
- 커밋 보안 리뷰 후속(dev.4 이후): runguard 게이트가 `git -c`·`--config-env`·`git config` 쓰기에서 실행 프로그램을 정할 수 있는 키(`core.fsmonitor`·`core.pager`·`core.sshCommand`·`core.hooksPath`·`include.path`·`*.helper` 등)를 허용 목록 밖이면 G8 ask로 보고(`core.fsmonitor`가 불리언 값이거나 `help.autocorrect`이면 허용), `GIT_CONFIG_GLOBAL`·`GIT_DIR`·`GIT_SSH_COMMAND`·`GIT_PAGER` 같은 환경변수 설정이 git 명령과 함께 오면 G8이다(HEAD에서도 통과하던 우회). sdlc review는 축소 번들(`*.min.js`·`*.min.css`)과 소스 맵(`.map`)도 보안 레인에 넘기므로 이런 파일만 바뀐 변경이 리뷰 없이 통과하지 않는다. videodb `ws_listener.py`는 이벤트·PID·ID·락 파일을 0600으로 만들고, `--stop`은 PID 파일이 본인 소유이고 남이 쓸 수 없을 때만 신호를 보낸다(POSIX). 고정값 변경(ADR-037): `fix.sdlc.review.depsec`, `fix.rg-gate.v036.neg.env`(`GIT_DIR`이 G8이 되어 음성 예를 `GIT_AUTHOR_NAME`으로), `p3.int.rel.bump.02`(sdlc 기준 버전을 `<VER:sdlc>`로). 회귀 케이스 `fix_reg6-sec.jsonl`.
- sdlc·워크플로: implement의 의존 계층 웨이브와 상속 베이스라인 체크포인트, 결과 상태 없는 리프·증강 결과를 실패로 집계, 미설치 에이전트의 폴백과 `degraded` 기록. pipeline 스킬은 20KiB 이하로 줄이고 증강 절 제목을 "Role-plugin augmentation chaining"으로 바꿨다.
- 릴리스 도구: `release.py --preflight` 신설, rsr도 플러그인 버전 미증가를 막는다, rsr 접미사가 z 다음 aa로 넘어간다, GA 노트에 건너뛴 베이스 섹션을 넣는다, 노트 파일은 `mkstemp`로 만든다. `promote.py`는 `-X theirs`를 빼고(버전 줄 외 충돌이면 중단), push 전에 해당 단계 사전 점검을 돌리며, 실패하면 로컬 대상 브랜치를 원래 커밋으로 되돌린다.
- 공개 위생: `check_neutral.py --history <범위>`가 커밋마다 추가된 줄을 검사한다. `release.py`는 사전 점검 4.7b로 `origin/<브랜치>..HEAD`를 보고, 금칙어는 모든 채널에서 막는다. 이미 공개된 히스토리는 재작성하지 않는다(V092 보류, 사용자 결정). `.sdlc/`를 `.gitignore`에 넣었다.
- 개발 도구: `taxcheck_meta.hooks`는 사라진 훅 스크립트 참조만 오류로 본다(런처 추가 허용). 하네스가 훅 실행 환경에서 `PYTHONIOENCODING`·`PYTHONUTF8`을 지운다. 마지막 줄의 `(skip N)`을 `tax_gate`가 기록하고, RELEASE.md의 rc·ga 전체 하네스 명령은 `--fail-on-skip`을 쓴다. 고정값을 바꾼 케이스(ADR-037): `docs.decisions.adr.total`(47), `p3.int.rel.bump.02`(sdlc 0.7.14), `p2.docs.wt.implsha`, `p3.3e.retro.readme.01`(스킬 11), `final.gate.mitnotice`, `static.*`·`p2.edit.skel.*`·`p3.3b.stopfail.sync.01`(런처 명령), `pilot.*`(`Agent(Explore)`), `session.resume2`, `tax.refs.shell`, `tax.meta.hooks.rename`, `p2.qa.skel.market.01`, `fix.harness.gatefuzz.optmut`.
- agentic: mcp-builder(Apache-2.0, 원본 수정 고지 대상)의 `SKILL.md`·`reference/evaluation.md`가 평가 하네스를 스킬 디렉터리 기준 `"$SKILL_DIR/scripts/..."`로 안내한다(사용자 프로젝트에 `scripts/`가 있다고 가정하지 않음). skill-comply는 프록시·CA 환경변수(`HTTP(S)_PROXY`·`NO_PROXY`·`NODE_EXTRA_CA_CERTS`·`SSL_CERT_FILE`)를 프록시 URL 안 자격 증명까지 그대로 시나리오 환경에 넘기고, 생성기·분류기의 `claude -p`를 도구·MCP 없이 임시 cwd에서 돌리며, 실행하지 않았거나 실패한 셋업 명령을 보고서의 "Incomplete setup"에 사유와 함께 적는다. 셸 내장 명령(`cd`·`pushd`·`popd`)은 실행하지 않으므로 모든 셋업 명령이 샌드박스 루트에서 돌고, 건너뛴 내장 명령은 보고서의 "Setup working directory"에 따로 적는다. npm 셋업은 허용목록 env로만 돌고, Windows에서는 `npm.cmd`를 찾아 실행한다. 그 밖의 스킬 변경은 agentic `ATTRIBUTION.md` "결함 조치 (2026-12)"에 있다.
- 버전: agentic 0.5.1, allinone 0.5.8, arch 0.1.4, build 0.1.3, core 0.5.18, data-db 0.1.9, design-eng 0.2.5, dev-toolkit 0.12.13, docs 0.1.3, infra-devops 0.1.8, lang-toolkit 0.2.10, media-docs 0.1.10, ml 0.2.7, mobile 0.3.4, overkill 0.1.6, qa 0.2.3, research 0.1.5, review 0.1.6, runguard 0.6.3, sdlc 0.7.15, security 0.1.6, web-frontend 0.2.9, web3 0.1.5.

**컨텍스트 사용량 축소 (ADR-046).** 세션마다 상시 로드되는 비용(Always-on)을 플러그인 전체 23,226 → 20,189토큰(−13.1%), allinone 23,060 → 20,023토큰(−13.2%)으로 줄였다.
- 스킬·에이전트 설명 109개를 300자 이하로 줄였다. "무엇을 한다. Use when …" 두 문장으로 맞추고, 예시 나열과 세부 옵션은 본문에 남겼다.
- 20KB가 넘는 SKILL.md 25개를 본문 12KB 이하와 `references/`로 나눴다. 문장은 고치지 않고 옮겼으며, 원문 줄이 모두 남았는지 스크립트로 대조했다. 16KB가 넘던 references 3개(agent-payment-x402, data-scraper-agent, angular-developer)도 주제별 파일로 나눴다.
- 비용 검사: `cost-measured.json`의 `rebase`(ADR·CLI 버전·새 합계·이전 합계·사유)가 있으면 allinone 밴드를 새 기준에 맞춘다. 줄어든 경우에만 받아들인다. 회귀 케이스 `tax.cost.allinone.rebase.*` 6건.
- 개발 도구: `hooktest_static.py`의 neutral 스캔이 파일을 저장소 기준 상대 경로로 넘긴다(Windows 명령줄 길이 한계). `docs.decisions.adr.total`, `p2.rel.d.version.01`, `p3.int.rel.bump.02`의 고정값을 바꿨다(ADR-037).

**에이전트 설계 기법 (ADR-045).** agentic에 설계 기법 7가지를 반영했다.
- 새 스킬: `blackboard-coordination`(공유 보드로 전문 에이전트를 조율), `lats-tree-search`(언어 에이전트 트리 탐색).
- `agent-harness-construction`: 점진적 공개, 관찰 마스킹, CodeAct 절. `parallel-execution-optimizer`: LLMCompiler 도구 DAG와 투기적 실행 절. `continuous-agent-loop`: 관찰 마스킹 참조.
- 출처는 agentic `ATTRIBUTION.md`에 적었다(논문 개념만 참고, 원문 미반입).

- 버전: agentic 0.5.0, arch 0.1.3, build 0.1.2, core 0.5.17, data-db 0.1.8, design-eng 0.2.4, docs 0.1.2, infra-devops 0.1.7, lang-toolkit 0.2.9, media-docs 0.1.8, ml 0.2.6, mobile 0.3.3, overkill 0.1.5, qa 0.2.2, research 0.1.4, sdlc 0.7.13, security 0.1.5, web-frontend 0.2.8, web3 0.1.4.

**라우터·파이프라인 정합.** 라우터를 켠 sdlc pipeline 실행(RT-17 ②)에서 드러난 라우터·워크플로·pipeline 스킬의 어긋남을 고쳤다.
- core `route`: `route.py plan --to <단계>`로 진입 단계부터 그 단계까지 로스터 `stages` 순서대로 한 번에 계획한다. 계획에 덮은 단계 목록 `stages`가 붙고 `stage`는 진입 단계로 남는다. `--to`가 없으면 출력이 이전과 같고, 진입 단계보다 앞선 `--to`는 입력 오류(종료 코드 2)다. `route.v1` 스키마에 선택 속성 `stages`를 더했다.
- sdlc `pipeline` 준비 단계: 라우터가 켜져 있으면 분석 전에 `route.py list`를 한 번 돌리고, 역할이 `missing`·`partial`이면 설치 명령과 "설치 후 새 세션이 필요하다"를 보여 준 뒤 계속할지 묻는다. 자동으로 설치하지 않는다. 계획은 요청마다 한 번 `--to report`로 만들고 그 `roster`를 단계 워크플로에 넘긴다.
- 웨이브 체크포인트: pipeline의 implement 호출과 `deliver`가 설계의 `testCmd`를 `checkpointCmd`로 넘긴다. `deliver`는 `checkpointCmd`가 없으면 implement에 계획의 `testCmd`를 쓰게 하고(`checkpointCmd: true`), `false`면 끈다. 체크포인트를 끄면 implement가 돌려준 `checkpoints[]`(ran:false)를 세션이 한 번 실행한다.
- 품질 단축형: `analyze`·`design`이 문자열 `quality`를 `{level}`로 읽는다. 모르는 수준은 high로 돌리고 로그와 결과 `notes`에 남긴다. pipeline 예시를 객체 형태로 고쳤다.
- 문서: `args.roster`를 쓰는 단계(design, implement, test, review, report, deliver)를 적고, analyze 단계 슬롯(codemap, impact)은 참고용으로 세션이 필요할 때 부른다고 적었다. `analyze`는 `args.roster`를 읽지 않는다.
- 회귀 케이스 `tax.route.span.*` 4건, `tax.wf.quality.*` 6건, `tax.wf.deliver.checkpoint.*` 5건. `p2.docs.wt.implsha`(implement 변경)와 `p3.int.rel.bump.02`(sdlc 0.7.12)의 고정값을 바꿨다(ADR-037).
- 버전: core 0.5.16, sdlc 0.7.12.

**개발 도구.** `scripts/tax_gate.py`의 validate 단계가 실행마다 새 임시 `CLAUDE_CONFIG_DIR`을 만들어 쓰고 끝나면 지운다(실제 사용자 설정 폴더를 쓰지 않는다). 회귀 케이스 `tax.gate.cfgdir`, `.cfgfault`, `.cfgdir.sentinel`. 라우터를 켠 sdlc pipeline 1회 실행(RT-17 ②)의 결과물이다.

**보안 보강.** 재분류에서 새로 들어간 코드를 검토하고 고쳤다.
- 외부 리뷰어 지적의 제목도 외부 출력으로 감싸고, 파일·줄·심각도·분류 값을 검증한다. review `review-changes`의 검증 프롬프트는 분류 단계의 경로를 쓴다. sdlc `review`의 중복 묶음 프롬프트에도 외부 데이터 안내를 붙인다(sdlc 0.7.11, review 0.1.5).
- sdlc `save_artifact`: 결과의 `artifacts[].path`는 현재 폴더나 `--dir` 안의 상대 경로만 읽는다. 절대 경로, `..`, 밖을 가리키는 링크는 건너뛴다.
- 이름 충돌: act나 공식 마켓이 아닌 곳에서 온 플러그인이 신뢰 목록의 이름(`security`, `review` 등)을 쓰면 라우터가 `route.json`의 `untrusted`에 적고, 워크플로는 `args.untrusted`의 플러그인 출력을 외부 출력으로 감싼다.
- 외부 출력 가드: 외부 에이전트 결과의 모든 문자열 필드를 이스케이프한다(이전에는 정해진 필드만).
- core `route`: `.act/` 경로에 링크·정션이 있으면 쓰지 않고, 임시 파일을 안전하게 만든다. 프로젝트 안의 `--out`은 `<프로젝트>/.act` 아래만 받는다.
- core `migrate --apply`: 프로젝트 밖을 가리키는 설정 파일, 점검 뒤 바뀐 파일은 건너뛴다.
- core SessionStart 공지: 허용된 문자로만 된 플러그인·스킬 이름만 출력한다.
- sdlc `implement`: 줄바꿈이 든 `args.checkpointCmd`는 무시한다.
- 버전: core 0.5.15, review 0.1.4, sdlc 0.7.10.

**파이프라인 슬롯 표기와 태스크 유형 (B6d).** sdlc가 에이전트를 플러그인 접두사 이름 대신 슬롯 id로 가리킨다.
- `pipeline`·`orch-pipeline` 스킬의 에이전트 표가 슬롯 id(`review.lang/agent` 등)로 바뀌었다. 라우터가 켜져 있으면 `/core:route`의 계획으로, 꺼져 있으면 `roster.json`의 기본값으로 슬롯을 푼다.
- `implement` 워크플로가 태스크 유형을 읽는다(`docs/prd-ecosystem/schemas/tasks.v1.schema.json`). 결과에 웨이브마다 `checkpoints[]`를 돌려주며, `args.checkpointCmd`를 주면 웨이브 경계마다 회귀 명령을 한 번 실행하고 실패하면 다음 웨이브를 멈춘다. 주지 않으면 호출 순서는 이전과 같다.
- 버전: sdlc 0.7.9.

**라우터 (B6c).** core에 `/core:route`를 더한다. 설치된 플러그인을 읽어 작업에 맞는 에이전트·워크플로를 슬롯마다 고르고 `args.roster`로 넘길 수 있는 계획을 만든다. 아직 기본으로 켜지지 않는다(B6e에서 판단).
- 레지스트리: `route.py registry`가 `claude plugin list --json`의 활성 플러그인과 요소(스킬·에이전트·워크플로·커맨드)를 `act-registry.v1`로 열거한다. 결과는 `.act/` 또는 저장소 밖에만 쓰고, 설치 집합이 바뀌지 않으면 캐시를 다시 쓴다. 이 PC 기준 생성 시간 중앙값 약 2.3초, 캐시 0.2초.
- 계획: `route.py plan`이 입력 문장과 스택에서 `route.v1` 계획을 만든다. 같은 설치 집합이면 출력이 같고 설치 집합 해시를 함께 적는다. 외부 마켓 요소는 허용 목록에 있을 때만 후보가 되며, 쓰기 권한이 있는 슬롯은 따로 허용해야 한다. 후보가 없는 슬롯은 `degraded`에 남는다.
- 점검: `route.py list`가 역할마다 installed·missing·partial과 설치 명령을 보여 준다.
- Phase 3 스키마 tripwire를 상위집합 검사로 바꿨다(ADR-044).
- 버전: core 0.5.14.

**로스터와 외부 출력 가드 (B6b).** 워크플로가 어떤 에이전트를 쓸지 한 곳에서 정한다.
- 로스터: core `data/roster.json`이 슬롯마다 기본 에이전트를 적는다. 범용 슬롯 5개(analyze.explore, design.writer, implement.writer, review.generic, report.writer)의 기본값은 `general-purpose`다.
- `args.roster`: sdlc 워크플로와 review `review-changes`가 `args.roster`로 슬롯을 바꿔 묶는다. 바꾼 에이전트가 없으면 범용으로 대체하고 결과의 `degraded`에 적는다. `args.roster`를 주지 않으면 동작이 2.x와 같다.
- 외부 출력 가드 수정: sdlc review·design·implement·test·deliver의 가드 이스케이프가 `<<<<`처럼 꺾쇠가 이어지는 입력에서 구분자를 남겼다. 6개 워크플로가 같은 이스케이프를 쓰도록 바꿨다.
- 동시 실행 상한: 한 단계에 투입하는 에이전트를 16개로 묶는다. sdlc `review`의 검증 단계와 `test`의 수정 라운드, review `review-changes`의 단계별 실행에 상한을 걸었다. 변경 파일 유형이 8개 이상이면 전문 레인을 7개까지만 띄우고 나머지는 일반 검토로 돌리며 결과의 `lanesCapped`에 남긴다.
- 버전: core 0.5.13, review 0.1.3, sdlc 0.7.8.

**워크플로 구조화 결과 (B6a).** 역할 플러그인과 sdlc 워크플로가 보고서 문자열 대신 `wf-result.v1` 객체를 돌려준다(`docs/prd-ecosystem/schemas/wf-result.v1.schema.json`). 공통 필드는 `status`(ok·degraded·error), `report`, `artifacts`, `signals`, `degraded`, `error`다.
- 동작 변경: 결과를 문자열로 받아 쓰던 호출부는 `report` 필드를 읽는다. sdlc `deliver`의 관문 결과(completed·partial·blocked)는 `outcome` 필드로 옮겼다.
- 큰 결과: sdlc 워크플로 결과가 알림 한도(64KiB)를 넘으면 보고서를 파일로 쓰고 `artifacts[].path`만 돌려준다. 쓰기가 막힌 경우에는 `report`를 잘라 `truncated: true`로 표시한다.
- 도구: 세션에서 워크플로 결과를 파일로 남기는 저장 도구를 더한다.
- 버전: arch 0.1.2, data-db 0.1.7, qa 0.2.1, research 0.1.3, review 0.1.2, sdlc 0.7.7.

## [3.0.0] - 2026-12-05

**역할별 재분류 마무리 (B5).** dev-toolkit을 요소가 없는 껍데기로 확정하고 폐기 공지·이행 점검기·비용 측정을 더한다. 2.x에서 올라오는 사용자는 아래 "호환성이 깨지는 변경"과 `docs/taxonomy/MIGRATION-3.0.md`를 먼저 본다.

**호환성이 깨지는 변경.** 3.0.0은 요소 99개의 호출명을 바꾼다. 구 이름 별칭은 없다.
- 옮긴 스킬·에이전트·워크플로·커맨드는 새 이름(`<옮긴 곳>:<이름>`)으로만 부를 수 있다. `/dev-toolkit:<이름>`, `workflow('dev-toolkit:<이름>')`, `agentType: "dev-toolkit:<이름>"`, `Skill(dev-toolkit:<이름>)` 권한 규칙은 더 이상 맞지 않는다. 전체 표는 `docs/taxonomy/RENAMES.md`에 있다.
- dev-toolkit은 폐기됐고 3.2.0에서 마켓에서 제거한다. 지금은 요소 0개 껍데기이며 역할 플러그인 13개(agentic, arch, build, core, data-db, docs, infra-devops, lang-toolkit, qa, research, review, security, web-frontend)를 하드 의존으로 설치한다. allinone에는 들어 있지 않다.
- sdlc는 dev-toolkit 하드 의존을 버리고(`dependencies` 빈 배열) 역할 플러그인 11개를 선택 의존으로 둔다. sdlc 스킬 8개가 docs·research·review로, agentic의 `agent-security-hardening`이 security로 옮겨 갔다.
- 규칙 페이로드는 `<설정 폴더>/rules/security/common/security.md`와 `<설정 폴더>/rules/lang-toolkit/java/`(4개)에 설치된다. 예전 `rules/dev-toolkit/`은 `/core:setup`이 보고만 하고 지우지 않는다.

**업데이트 뒤 수동 설치 (S-2).** 업데이트 경로에서는 새로 생긴 선택 의존이 설치되지 않는 환경이 있다(ADR-043). sdlc를 쓰면 옮겨 간 스킬의 목적지를 직접 설치한다. core의 SessionStart 공지도 같은 명령을 매 세션 보여 준다.

```
claude plugin install docs@act
claude plugin install research@act
claude plugin install review@act
```

비필수 트래픽을 끈 환경(`CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`)에서는 `claude plugin update dev-toolkit@act`가 껍데기 버전만 올리고 13개 하드 의존을 설치하지 않는다("13 dependencies still unresolved"). 그때는 쓰는 역할을 `claude plugin install <플러그인>@act`로 직접 설치한다.

**비용 (상시 토큰, `claude plugin details`의 Always-on, CLI 2.1.332, `docs/taxonomy/cost-measured.json`).**
- dev-toolkit만 쓰던 사용자: 2.1.0의 dev-toolkit 6,190 → 업데이트 뒤 껍데기(0)와 13개 의존 합 18,626. 전환 기준값 30,800 아래라 9개안으로 바꾸지 않는다. 가장 큰 의존은 lang-toolkit 4,849, agentic 3,605다. 줄이려면 `claude plugin uninstall dev-toolkit@act`로 껍데기를 먼저 지운 뒤 쓰지 않는 역할을 지운다(껍데기를 지워도 의존은 남는다, S-4).
- sdlc 단독 새 설치: sdlc 1,041과 선택 의존 11개 합 14,417.
- 3.1.0 재측정(ADR-046 설명 축소 뒤, CLI 2.1.340): dev-toolkit 업데이트 비용은 껍데기와 13개 의존 합 16,660, sdlc 단독 새 설치는 sdlc 779와 선택 의존 11개 합 12,703이다. 3.0.0 당시에는 data-db·research가 dev-toolkit을 선택 의존으로 두어 sdlc 단독 설치에도 dev-toolkit과 그 의존이 따라 설치됐다. 3.1.0에서 이 선택 의존을 뺐다.
- allinone 멤버 합 22,740(기준선 22,811의 0.997배). 역할 플러그인은 research 877, arch 401, build 964, qa 1,038, review 267, docs 750으로 모두 2,000 이하다. 분석 추정(설명 글자 수 × 0.37)보다 모든 플러그인이 약 30% 작게 나와, 편차 사유를 측정 파일에 적었다.

**도구와 데이터.**
- core: SessionStart에서 dev-toolkit 폐기 공지, sdlc·agentic 부분 이동의 설치 안내, 같은 스킬을 두 플러그인이 싣는 중복을 알린다(`hooks/session_check.py`, 실패해도 세션을 막지 않음). `/core:setup`에 이행 점검기 `migrate.py`(기본 읽기 전용, `--apply`는 백업 뒤 권한 규칙만 새 이름으로 바꿈)를 더하고, setup은 남은 `rules/dev-toolkit/`을 보고한다.
- core `data/deprecated-plugins.json`(폐기 플러그인, 부분 이동, 이동 99행)을 `scripts/gen_taxonomy.py`의 `deprecated` 대상이 `taxonomy.json`·`mapping.json`·`spikes.json`·`cost-measured.json`에서 생성한다.
- dev-toolkit: README를 변환표·축소·롤백 안내로 바꾸고 `workflows/README.md`를 지웠다. `mapping.json` 행에 지운 묶음을 적는 `removed` 필드를 더했다.
- lang-toolkit: `java/security.md`가 가리키는 공통 보안 규칙 링크를 설치 위치(`../../security/common/security.md`)로 고쳤다.
- E2E(`scripts/tax_e2e.py`, 임시 설정 폴더와 로컬 폴더 마켓만 사용): `setup-rules`, `shell-update`, `s3b-rollback-real`과 qa·sdlc 단독 설치를 더했다.
- 버전: core 0.5.12, sdlc 0.7.6, lang-toolkit 0.2.8, dev-toolkit 0.12.12, allinone 0.5.7.

**롤백 (Rollback).** 3.0.0에서 막히면 마지막 2.x GA 태그 `v2.1.0`으로 돌아간다. 절차 B(로컬 클론)를 먼저 쓴다(ADR-043). 명령은 `docs/taxonomy/MIGRATION-3.0.md`, dev-toolkit README와 같다. `<dir>`은 클론할 로컬 경로다.

절차 B(로컬 클론, 주 경로)

```
git clone --branch v2.1.0 --depth 1 https://github.com/myjun0731/act <dir>
claude plugin uninstall dev-toolkit@act
claude plugin marketplace remove act
claude plugin marketplace add <dir>
claude plugin install dev-toolkit@act
```

절차 A(원격 태그 고정, 대안). 플러그인 캐시 때문에 구버전이 깔리지 않으면 절차 B로 돌아간다.

```
claude plugin uninstall research@act
claude plugin uninstall arch@act
claude plugin uninstall build@act
claude plugin uninstall review@act
claude plugin uninstall docs@act
claude plugin uninstall dev-toolkit@act
claude plugin marketplace remove act
claude plugin marketplace add myjun0731/act#v2.1.0
claude plugin install dev-toolkit@act
```

어느 절차든 그다음 전에 쓰던 플러그인을 다시 설치하고 `/core:setup`으로 `rules/dev-toolkit/` 페이로드를 되살린다. `migrate.py --apply`를 썼다면 `settings.json.bak-*`를 복원한다.

**역할별 재분류 3차 이동 (B4).** 구현·시험·리뷰 요소 34개를 build·qa·review로 옮긴다. dev-toolkit에는 옮길 요소가 남지 않는다.
- build: `backend-patterns`·`coding-standards`·`error-handling`·`git-workflow`·`systematic-debugging`·`using-git-worktrees` 등 스킬 12개, `build-error-resolver`·`legacy-modernizer` 에이전트.
- qa: `e2e-testing`·`test-driven-development`·`verification-before-completion`·`pypict`·`module-regression` 등 스킬 11개, `test-automator` 에이전트, `test-coverage-boost` 워크플로, `/qa:test-coverage` 명령. lang-toolkit을 선택 의존으로 둔다(`test-coverage-boost`가 `springboot-tdd`를 쓸 수 있을 때 안내).
- review: `codehealth-mcp`·`conventional-commit-review`·`plankton-code-quality`·`production-audit`, `pre-merge-gate`·`review-changes` 워크플로.
- sdlc: `implement`·`test` 워크플로가 `build:build-error-resolver`·`qa:test-automator`를 부른다.
- 영향: `/dev-toolkit:test-coverage` 등 옛 이름은 새 이름(`/qa:test-coverage`)으로 바꿔야 한다. dev-toolkit은 3.0.0에서 역할 플러그인을 묶는 셸이 된다.
- 버전: agentic 0.4.9, allinone 0.5.6, build 0.1.1, data-db 0.1.6, dev-toolkit 0.12.11, infra-devops 0.1.6, lang-toolkit 0.2.7, media-docs 0.1.7, ml 0.2.5, qa 0.2.0, research 0.1.2, review 0.1.1, sdlc 0.7.5, web-frontend 0.2.7.

**역할별 재분류 2차 이동 (B3).** 조사·문서·설계 요소 27개를 역할 플러그인으로 옮긴다.
- research: `change-impact`·`codebase-onboarding`·`documentation-lookup`·`exa-search`·`intent-driven-development`·`jira-integration`·`web-research-mcp`(dev-toolkit), `issue-review`·`product-capability`·`search-first`(sdlc), `codebase-map`·`impact-analysis`·`onboard-pack` 워크플로.
- docs: `code-tour`·`knowledge-ops`·`living-docs-governance`·`doc-updater`(dev-toolkit), `context-and-decisions`·`docs-governance`·`growth-log`·`module-governance`(sdlc).
- arch: `api-design`·`architecture-decision-records`·`contract-first`·`hexagonal-architecture`, `architect` 에이전트, `design-approaches` 워크플로.
- sdlc·dev-toolkit: research·arch·docs를 선택 의존으로 둔다. sdlc `design` 워크플로는 `arch:architect`를 부른다.
- 영향: 옮긴 요소를 옛 이름으로 부르던 설정은 새 이름으로 바꿔야 한다. sdlc만 설치한 경우 이 기능을 쓰려면 research·arch·docs를 함께 설치한다.
- 버전: agentic 0.4.8, arch 0.1.1, core 0.5.11, data-db 0.1.5, dev-toolkit 0.12.10, docs 0.1.1, lang-toolkit 0.2.6, research 0.1.1, sdlc 0.7.4.

**역할별 재분류 1차 이동 (B2).** dev-toolkit·agentic의 요소 44개를 역할이 맞는 플러그인으로 옮긴다. 옛 이름(`dev-toolkit:<이름>`)으로 부르던 곳은 새 이름으로 바꿨다. 각 플러그인 README의 "옮겨 온 요소"·"옮겨 간 요소" 표와 `docs/taxonomy/RENAMES.md`에 전후 이름이 있다.
- data-db: DB 설계·최적화·리뷰 에이전트 4개, DB 스킬 7개, `db-diff`·`migration-readiness`·`migration-verify`·`sql-db-audit` 워크플로.
- lang-toolkit: Java·Spring·JPA·MyBatis 스킬 7개, Java·TypeScript 에이전트 4개, Java 규칙 페이로드 4개.
- infra-devops: `canary-watch`·`dashboard-builder`·`deployment-patterns`·`docker-patterns`.
- web-frontend: `web-artifacts-builder`, React·Vue 리뷰어.
- security: `security-reviewer`(dev-toolkit), `agent-security-hardening`(agentic), 공통 보안 규칙 페이로드.
- core: `config-health`·`terminal-opener`(고지 항목을 core `THIRD_PARTY_NOTICES.md`로 옮김). agentic: `mcp-builder`.
- 영향: 옮긴 요소를 옛 이름으로 직접 부르던 사용자 설정·프롬프트는 새 이름으로 바꿔야 한다. 규칙 페이로드는 `rules/security/`, `rules/lang-toolkit/` 아래로 복사된다.
- 버전: agentic 0.4.7, core 0.5.10, data-db 0.1.4, dev-toolkit 0.12.9, infra-devops 0.1.5, lang-toolkit 0.2.5, ml 0.2.4, mobile 0.3.2, sdlc 0.7.3, security 0.1.4, web-frontend 0.2.6.

## [2.2.0] - 2026-12-05

**역할 플러그인 골격 (B1).** 빈 역할 플러그인 5개 `research`·`arch`·`build`·`review`·`docs`(0.1.0)를 마켓에 더한다. 요소는 3.0.0 개편에서 옮겨 온다. 각 README에 이동해 온 요소 표(생성 영역)를 둔다.
- README: 설치 표에 새 플러그인 5개 행과 runguard·obsidian의 allinone 미포함 사유, `core` 이름 중복 안내를 더한다.
- 도구: `tax_e2e.py`에 플러그인 하나만 설치하는 시나리오(`single-install-<p>`)를 더한다. `check_refs.py`는 `docs:guide.md` 같은 파일 이름 예시를 참조로 세지 않는다.

**플러그인 역할별 재분류 준비 (B0).** 동작 변경은 없다. 요소를 옮기기 전에 판정·생성·관문 도구와 기준 데이터를 먼저 둔다.
- 도구: 요소 인벤토리(`scripts/act_inventory.py`, `plugins/core/scripts/act_elements.py`), 분류·매핑 판정기(`scripts/check_taxonomy.py`와 `taxcheck_*` 모듈), 생성 엔진(`scripts/gen_taxonomy.py`와 `taxgen_*` 대상), 이동 스크립트(`scripts/taxonomy_move.py`), 이름 충돌 검사(`scripts/check_names.py`), 묶음 관문 실행기(`scripts/tax_gate.py`), 워크플로 mock 러너(`scripts/wfmock.cjs`), 설치 스파이크 E2E(`scripts/tax_e2e.py`).
- `check_refs.py`: 선언되지 않은 참조, 워크플로 리프 표, 중첩 깊이, 셸 참조, 문서 토큰 검사를 더한다.
- 데이터: `docs/taxonomy/`에 분류(`taxonomy.json`)·매핑(`mapping.json`, 419행)·오라클·스파이크 결과·비용 기준선·앵커를 둔다. `MAPPING.md`·`RENAMES.md`와 README의 역할 표는 생성 결과다.
- 워크플로: dev-toolkit `pre-merge-gate`·`migration-readiness`·`onboard-pack`, sdlc `deliver`·`report`가 하위 워크플로 이름을 리프 표(`LEAF`)에서 읽는다. 호출 순서와 동작은 같다.
- 결정: `docs/prd-ecosystem/DECISIONS.md`에 ADR-035~043(분류 ADR-T1~T9)을 더한다. ADR-043은 설치 스파이크 결과다. 업데이트로 새 선택 의존이 설치되지 않는 환경이 있어 3.0.0에서는 필수 안내와 수동 설치 명령을 함께 둔다.
- 버전: core 0.5.8 → 0.5.9, dev-toolkit 0.12.7 → 0.12.8, sdlc 0.7.1 → 0.7.2.

## [2.1.0] - 2026-11-29

**공개 위생 검사 허용 목록 (GA 준비).**
- 도구: `scripts/check_neutral.py`에 허용 목록 `scripts/neutral-allow.txt`를 더한다. 항목은 `<규칙> <경로> max=<n>  # <사유>` 형식이고 `private-ip`·`home-path`만 허용할 수 있다(사내 금칙어는 허용 불가). 파일별 상한을 넘으면 그 파일의 해당 규칙 발견이 모두 다시 보고된다. 허용된 수는 `INFO allowed=<n>` 줄로 따로 센다. `--no-allow`로 목록을 무시한다.
- 허용 대상: 사설 IP 대역 자체가 주제인 홈랩 네트워크·VPC·프록시 문서 8개, 홈 경로 마스킹·정리 기능의 시험과 문서 4개(81건). v2.0.1 이후 변경분에서 84건이 걸려 `release.py`의 rc·ga 공개 위생 검사가 막히던 문제가 풀린다.
- 문서: 예시일 뿐인 홈 경로 3곳을 중립 경로로 바꿨다(flox-environments, config-health). 버전 dev-toolkit 0.12.6 → 0.12.7, infra-devops 0.1.3 → 0.1.4.

**문서 정리: 출처 서술 제거와 문장 다듬기.**
- 문서: 루트·플러그인 README, CHANGELOG, RELEASE.md, `docs/`에서 스킬을 어디서 가져왔는지 적은 서술(원본 저장소 이름, 커밋 해시, 반입 경위)을 지웠다. 라이선스 이름과 고지 파일(`ATTRIBUTION.md`·`THIRD_PARTY_NOTICES.md`·`NOTICE.md`) 링크는 남겼다. 기계적인 말투를 걷어 내고 표·명령·수치는 그대로 뒀다.
- README: 플러그인 설명을 기능과 용도 위주로 두 문장 이내로 줄였다. `plugin.json`·`marketplace.json` 설명에서도 출처 문구를 뺐다.
- 이동: `docs/ecc-internalization/` → `docs/skill-intake/`. 제3자 스킬을 받아들이는 기준 문서로 다시 썼다.
- 버전: 문서가 바뀐 플러그인 18개 패치 버전을 올렸다(runguard 0.6.0 → 0.6.1, sdlc 0.7.0 → 0.7.1 등). runguard 기록자 문자열도 `runguard 0.6.1`. 동작 변경은 없다.

**runguard StopFailure 기록·레지스트리 비교·freeze strict·8.3 짧은 이름, sdlc HITL 템플릿·회고 스킬 (Phase 3).**
- 동작 변경(StopFailure): `StopFailure` 훅을 등록한다(`record.py stopfail`). API 오류로 턴이 끝나면 이벤트 1줄과 세션 상태의 오류 코드별 횟수만 기록한다. 오류 본문과 마지막 응답 내용은 저장하지 않고 길이만 남긴다. 재시도·모델 전환·중단 차단은 하지 않는다. `RUNGUARD_STOPFAIL=off`로 끈다. 폴백 정책은 `docs/prd-ecosystem/FALLBACK.md`.
- 동작 변경(레지스트리 비교): act 마커가 있고 세션 source가 `startup`일 때만, opt-in 파일 `<act>/registry.json`의 기대 플러그인 목록을 켜진 플러그인과 비교해 최대 5줄(`missing`·`version`, `exhaustive: true`면 `extra`)을 출력한다. 디스크에 쓰지 않는다. `RUNGUARD_REGISTRY=off`나 파일 삭제로 끈다(ADR-033).
- 동작 변경(freeze strict): 새 설정 키 `freeze.strict`(기본 `false`). 켜면 freeze 중 셸 쓰기 확인(G9s)과 보호 경로 확인(G1p)이 거부가 된다. 정확한 해제 명령은 확인으로 남는다. 비대화형 자동 판별은 넣지 않았다(S3-02 보수적 보류).
- 동작 변경(8.3 짧은 이름): `CLAUDE~1` 같은 Windows 8.3 경로 구성 요소를 알 수 없는 대상으로 보고 확인한다(재귀 삭제 G1p, freeze 중 셸 쓰기 G9s, freeze 중 편집 G9). Win32 장치 접두(`\\?\`, `//?/`) 경로도 일반 경로로 판정한다.
- 동작 변경(node 백스톱·마스킹): 인라인 node 프로그램의 `fs.rm`·`fs.promises.rm`·구조 분해한 `rm`을 재귀 삭제 후보로 본다. `curl -b`·`--cookie` 값과 공백 포함 따옴표 쿠키 값을 가린다.
- 동작 변경(sdlc): 선택형 HITL 관문 템플릿 `pipeline/hitl-gate.md`와 회고 스킬 `/sdlc:retro`(파일을 쓰지 않음, 도구 제한은 권고)를 더한다. 배치는 잠정(ADR-034).
- 정리: Phase 2 리뷰 low 40건 처분(`.sdlc` 기록), 상태·이벤트 스키마와 `registry.v1.schema.json`, 0.4.0·0.5.0 호환 고정 자료. 기본값(`freeze.strict` false, `breaker.mode` observe)은 바뀌지 않는다.
- 버전: runguard 0.5.0 → 0.6.0, sdlc 0.6.4 → 0.7.0. runguard 세부 기록은 `plugins/runguard/CHANGELOG.md`.

**runguard 시각 기준선 갱신 확인(G10)·UI 시험 신호, 새 opt-in 플러그인 qa (Phase 2d).**
- 동작 변경(G10): `playwright test -u`·`--update-snapshots[=…]`(직접 실행, `npx`·`bunx`·`pnpx`·`pnpm [exec|dlx]`·`yarn [exec|dlx]`·`npm exec|x` 경유)가 확인(ask)으로 바뀐다. 이전에는 판정이 없었다. 신뢰한 config의 `gate.ruleActions.G10`으로 off·deny를 고를 수 있고, `gate.escalateAskModes`의 승격 대상은 아니다. 비대화형 실행에서 기준선을 갱신하려면 신뢰한 config의 G10 off 또는 `RUNGUARD=off`를 쓴다.
- 동작 변경(UI 시험 신호): 새 설정 키 `signals.uiCommands`(기본 `[]`, 신뢰 대상)와 신호 `uiTestsPass`. `breaker.requiredSignals`는 1~7개를 받는다. 설정하지 않으면 동작 변화가 없다. 설정하면 실패한 UI 시험도 다른 신호처럼 미충족(unmet) 판정에 들어간다. 목록·도움말·버전·기준선 갱신 실행은 신호로 세지 않는다. 신호는 관측될 때만 상태에 생기며 state `schemaVersion`은 2 그대로다.
- 동작 변경(qa 플러그인): opt-in 플러그인 `qa` 0.1.0을 더한다(문서만, 훅·스킬 없음, allinone 미포함). 역할 표, 브라우저 계층 문서, 시각 기준선 정책(보관 위치·갱신 승인·flaky)과 외부 QA 플러그인 설치 안내를 담는다.
- 동작 변경(마스킹 보완): URL 자격 증명에서 첫 `/` 앞에 `@`가 없으면 비밀번호에 `/`가 든 것으로 보고 첫 `@`까지(최대 256자) 가린다(`postgres://user:pa/ss@host`). 줄 중간 대문자 `KEY="공백 포함 값"`·`KEY='…'`는 닫는 따옴표까지 통째로 가린다. `host:port/path@x` 형태가 함께 가려지는 것은 허용한다.
- 알려진 한계: G10은 실수 방지용 확인이며 보안 경계가 아니다. package.json 스크립트 간접 실행, Playwright 설정의 `updateSnapshots`, `node …/cli.js test -u`, `npx -c` 문자열, `xargs`·`Start-Process` 경유는 판정하지 않는다(README 한계 표와 시험 케이스로 고정).
- 문서: runguard README에 G10 절과 한계 표, `signals.uiCommands` 설정 행, 버전 고정(0.5.0 → 0.4.0)·검증 환경 절, ATTRIBUTION에 freeze 개념 참고 행, `docs/prd-ecosystem/DECISIONS.md`에 ADR-029~031과 D4·D5 결정, ROADMAP 선별표 갱신.
- 버전: runguard 0.4.0 → 0.5.0, qa 0.1.0(신규).

**runguard 편집 범위 freeze·편집 claims·보호 경로·worktree 기록 (Phase 2c).**
- BC-1 동작 변경(G1p): `.claude`, `.claude/worktrees`, act 디렉터리(`.act` 또는 `RUNGUARD_DIR`) 자체를 재귀 삭제하면 확인(ask, 이전에는 판정 없음). worktree 안에서 상위 컨테이너나 다른 worktree를 지울 때도 확인한다. 설정으로 바꿀 수 없다.
- BC-2 동작 변경(cwd 기준): 훅 입력 cwd가 프로젝트 루트 아래면 게이트가 상대 경로를 그 cwd 기준으로 판정한다. worktree에서 `rm -rf .`·`rm -rf ./build`는 그 worktree 안 삭제로 보아 판정 없음(이전 G1 거부). 하위 디렉터리에서도 cwd 자신·조상 삭제는 그대로 거부(G1)다. root 안 다른 경로를 가리키는 상대 경로는 실제 대상의 판정을 받는다(예: cwd `src`에서 `rm -rf ../lib`는 이전 G1o 확인, 이제 root에서 `rm -rf lib`와 같은 판정). `RUNGUARD_GATE_CWD=off`로 끈다.
- BC-3 동작 변경(편집 훅): PreToolUse `Edit|Write|MultiEdit|NotebookEdit`에 `edit.py check` 훅 1개를 더 등록한다(실패해도 편집을 막지 않음, ` || true`). 마커가 있는 레포의 기본 상태(freeze 없음, claims observe)에서 편집마다 `.act/claims.json`에 락 1회·원자 쓰기 1회가 생기고 출력은 없다. 다른 owner가 120초 안에 같은 파일을 편집하면 `claim_conflict` 이벤트가 파일당 120초에 최대 1줄 남는다. `RUNGUARD_CLAIMS=off`로 끈다.
- BC-4 동작 변경(freeze 명령): `/runguard:freeze`·`/runguard:unfreeze`·`/runguard:rollback`을 더한다. freeze 중에는 범위 밖 편집 거부(G9), 범위 밖 셸 쓰기·삭제 확인(G9s), 세션 시작 때 freeze 안내 줄 1개(`T_SESSION_FREEZE`). `RUNGUARD_FREEZE=off`로 끈다.
- BC-5 동작 변경(이벤트 action): v2 이벤트 action에 `claim_conflict`가 추가된다(`v`는 2 그대로). 외부 소비자는 모르는 action 값을 불투명한 값으로 다뤄야 한다.
- BC-6 동작 변경(승격): 신뢰한 config에 `gate.escalateAskModes`를 둔 사용자는 그 권한 모드에서 G9s·G1p 확인도 거부가 된다. 기본값(`[]`)은 변화 없다.
- 스파이크(CLI 2.1.331): 서브에이전트의 편집 PreToolUse에 SubagentStart와 같은 `agent_id`가 있고 메인 세션 편집에는 없음을 관측해 `EDIT_PRE_AGENT_ID`를 True로 바꿨다(claims owner가 서브에이전트별). 두 훅이 같은 편집을 막으면 exit 2 쪽 메시지만 보였으므로 runguard 메시지만 판정 근거로 문서화했다. WorktreeCreate 등록과 Workflow worktree 옵션은 보수적으로 미룬다.
- 알려진 한계: G9s 표 밖 쓰기 명령(`rsync`·`dd`·`curl -o`·`tar -x`·`git checkout` 등), Windows 8.3 짧은 이름(`CLAUDE~1`), 기본값에서 비대화형 실행의 확인 통과. README 한계 표와 시험 케이스(xfail)로 고정했다.
- 문서: runguard README에 규칙 표(G1p·G9·G9s·CL), freeze·헤드리스·claims·버전 고정 절과 한계 표, `docs/prd-ecosystem/DECISIONS.md`에 ADR-023~028과 Phase 2 spike verdicts 표, ROADMAP 2c 상태와 2d 후속 행.
- 버전: runguard 0.3.0 → 0.4.0.

**runguard 호출 체인·캐시·토큰·컴팩트 관측, 상태·이벤트 v2 (Phase 2b).**
- 동작 변경(상태 v2): 세션 상태 `state.json`을 처음 기록할 때 `schemaVersion 2`로 올린다(필드 추가만, 기존 내용 유지). resume 세션이면 안내 줄 1회(`T_SESSION_MIGRATED`). 그 뒤 같은 세션을 0.1.x·0.2.0 훅이 이어 받으면 경고를 내고 그 세션 기록을 멈춘다(게이트는 영향 없음). 마커 `runguard.json`의 `schemaVersion`은 1 그대로다. 복구는 그 세션의 `state.json`만 지우면 된다(README "버전 혼용").
- 동작 변경(이벤트 v2): 이벤트 줄이 `"v": 2`이고 `promptId` 키가 생긴다. 한 이벤트 파일에 v1·v2 줄이 섞일 수 있다. v1 스키마(`event.schema.json`)는 그대로이고 `event.v2.schema.json`·`event-line.schema.json`을 더했다. v1만 아는 외부 소비자는 v≠1 줄을 건너뛰어야 한다.
- 동작 변경(훅 등록): 훅 3개를 더 등록한다. PreToolUse `Agent|Task|Workflow`(`record.py pre`), SubagentStart(`record.py start`), PreCompact(`record.py compact`). 모두 실패해도 도구를 막지 않고(` || true`) 출력이 없다. PreCompact만 현재 run 요약 줄을 출력해 컴팩트 요약에 남긴다(`RUNGUARD_COMPACT=off`로 출력만 끔).
- 동작 변경(would_block 안내): observe 모드에서 block이었다면 막았을 판정을 run마다 센다(`counters.wouldBlock`). resume 때 0보다 크면 안내 줄 1개(`T_SESSION_WOULDBLOCK`). block 기본화는 제안 상태다(ADR-020).
- 관측(기록만): 서브에이전트 호출 체인(parentId·depth, 병렬 호출은 ambiguous), 순환(`cycle`)·깊이 경고(`depth_warn`, `chain.warnDepth`), 같은 입력·같은 HEAD·부수 효과 0인 이전 호출의 `cache_hit`(프롬프트는 해시만 저장), 서브에이전트 토큰 근사 합과 `budget_warn`(`tokens.warnAt`), 워크플로 알림의 inline `<result>`에서 신호 값만 읽기(문자열 미저장).
- 설정: `gate.escalateAskModes`(신뢰한 config에서만, 기본 `[]`이면 변화 없음). 훅 입력 `permission_mode`가 목록에 있으면 G8 ask를 deny로 올린다. `chain.warnDepth`(기본 3), `tokens.warnAt`(기본 없음). 스위치 `RUNGUARD_CHAIN`·`RUNGUARD_COMPACT`.
- 스파이크(CLI 2.1.331): PreCompact 출력이 컴팩트 요약에 들어감(요약 출력 켬), 병렬 Agent 3개의 Pre·Start 순서 관측(ambiguous 규칙은 보수적으로 유지), `claude -p`에서 G8 ask는 거부로 처리됨. README에 비대화형 실행 경고를 둔다.
- 문서: runguard README에 버전 혼용 절·새 훅·설정·안내 줄, `docs/prd-ecosystem/DECISIONS.md`에 ADR-016~022, ROADMAP Phase 2 상태 열.
- 버전: runguard 0.2.0 → 0.3.0.

**runguard 게이트 위협 모델·인라인 프로그램 백스톱·마스킹 보강 (Phase 2a).**
- 동작 변경(G8): `gate.ruleActions.G8` 은 deny·ask 만 받는다. `"off"` 는 무시하고(G8 은 기본 ask 유지) `hook-errors.log` 에 `ConfigWarning gate.ruleActions.G8` 경고를 남긴다. 다른 조정 규칙(`G1o`·`G2o`·`G4`~`G7`)의 off 는 그대로다.
- 동작 변경(인터프리터): `python3.12`·`py`·`pypy3` 같은 이름도 python 으로 보고, node·perl·ruby 는 각자 옵션 표로 프로그램 출처를 판정한다(파이프 입력·`-i` 대화형·해석이 모호한 옵션은 확인(G8)). 이 인터프리터들에 히어독으로 프로그램을 넘기면 G8, `<(curl …)` 프로세스 치환 실행은 G7. 인라인 프로그램(`python -c`·`node -e`·`perl -e`·`ruby -e`) 안의 파괴 파일 API(`rmtree`·`unlink`·`rmSync` 등)·파괴 SQL(`DROP TABLE`·`TRUNCATE`)과, 실행 호출(`os.system`·`subprocess.run`·`execSync`·`system` 등)에 넘긴 문자열을 셸 명령으로 판정해 확인(G8)으로 올린다. 실행 시점에 조립한 이름(변수·문자열 연결·인코딩)은 알려진 한계로 남겼다(xfail 3).
- 동작 변경(오류 건수): 세션 시작 때의 `hook errors since last session` 건수는 실제 오류 줄만 센다. 설정 경고(`ConfigWarning`)와 안내 기록(`NoSessionId`)은 빼고, G8 off 무시 경고만 1건으로 센다.
- 동작 변경(마스킹): 기록 요약에서 줄 중간의 대문자 `…_TOKEN=`·`…_KEY=`·`…_PASSWORD=` 류 값, `sshpass -p` 비밀번호, `docker`·`podman`·`helm`·`nerdctl` `login -p` 비밀번호, `Cookie:`·`Set-Cookie:` 헤더 값을 가린다. URL 자격 증명은 첫 `/` 앞 마지막 `@` 까지 가린다(비밀번호에 `@` 가 든 경우). `MONKEY=`·`Path=` 처럼 비밀이 아닌 값이 함께 가려지는 것은 허용한다.
- 다운그레이드: `.act/config.json` 에서 `gate.ruleActions.G8` 항목을 지우고 나서 0.1.5 로 내린다(0.1.5 는 off 를 받아들여 G8 이 조용히 꺼진다). 상태·이벤트·마커 형식은 그대로라 데이터 변환은 필요 없다.
- 코퍼스 변화: 정상 명령 코퍼스 1,287행 중 판정이 바뀐 행 0(더 엄격해진 행 0), 정상 인라인 프로그램 17행 모두 판정 없음 유지.
- 문서: runguard README 에 위협 모델 T1~T4 표와 버전 내리기 절, `docs/prd-ecosystem/DECISIONS.md` 에 ADR-012(위협 모델)·ADR-013(판정 불가 명령)·ADR-014(G8 off 불가)·ADR-015(상태 스키마 v2 계획) 를 더했다.
- 검증: 회귀·속성·돌연변이·퍼징 케이스를 `scripts/hook_tests/p2_*.jsonl` 에 더했다(위 xfail 3 포함). 릴리스 도구는 4.7 사전 점검(공개 위생·`-k static.`)을 실행한다(`RELEASE.md`).
- 버전: runguard 0.1.5 → 0.2.0.

**runguard 짧은 옵션 묶음 값 개수 (7차 보안 리뷰 반영).**
- `bash -oo posix vi` 처럼 한 묶음에 값 옵션 글자가 여러 개면 그 수만큼 뒤 인자를 값으로 소비한다(값을 스크립트 이름으로 오인하던 우회 차단). 값이 인자 끝을 넘으면 fail-closed(G8).
- 회귀 케이스 9개(우회 4 + 오탐 음성 5). 버전: runguard 0.1.4 → 0.1.5.

**runguard 인터프리터 옵션 fail-closed (5차 보안 리뷰 반영).**
- 파이프 입력 인터프리터의 긴 옵션을 인터프리터별 표(bash·zsh·python)로만 인정하고, 표에 없는 긴 옵션은 프로그램 출처를 알 수 없다고 보고 확인(G8)한다(`zsh --emulate sh` 처럼 값이 스크립트 이름으로 오인되던 우회 차단). 짧은 값 옵션도 셸별로(`ksh -R`) 처리.
- sh 계열 `-o`/`-O` 는 값을 항상 다음 인자에서 읽고 같은 묶음의 나머지 글자(`-os` 의 `s`)도 계속 읽는다. python `-i`(프로그램 실행 뒤 대화형), PowerShell `-NoExit` 는 파이프 입력을 계속 읽으므로 G8.
- 회귀 케이스 18개(우회 10 + 오탐 음성 8). 버전: runguard 0.1.3 → 0.1.4.

**runguard 게이트 판정 보강 2 (dev.17, 3차 보안 리뷰 반영).**
- `flock FILE -c '…'` 문자열을 공백 분할 대신 `sh -c` 와 같은 경로로 전체 파싱한다(`echo x; rm -rf /` 처럼 구분자가 든 본문 우회 차단).
- 파이프 입력 인터프리터의 표준입력 판별을 인터프리터별 옵션 해석으로 바꿨다. 옵션은 첫 피연산자나 `--` 까지만 읽고, sh 계열은 `c` 가 든 짧은 옵션만, python 은 `-c`·`-m` 만, PowerShell 은 `-Command`·`-File` 류만 프로그램 출처로 본다(`bash -e`·`sh -f`·`python -E` 가 더는 판정을 피하지 못함). `pwsh -Command -` 는 표준입력.
- 옵션 해석을 각 인터프리터 방식대로 정밀화: sh 계열·python 은 짧은 옵션 묶음을 글자 단위로 읽고(`-o`/`-O`, `-W`/`-X` 는 값을 소비), PowerShell 호스트 매개변수는 별칭·고유 접두어로 맞추며 값 매개변수(`-ExecutionPolicy`·`-WindowStyle`·`-WorkingDirectory` 등)의 값을 소비한다. `-File -` 도 표준입력, 모르는 PowerShell 매개변수는 표준입력으로 보고 확인(G8, fail-closed).
- 회귀 케이스 34개(우회 19 + 오탐 음성 15). 버전: runguard 0.1.2 → 0.1.3.

**runguard 게이트 판정 보강 (dev.16, 2차 보안 리뷰 반영).**
- 파이프 입력 인터프리터: `bash -s`(인자 포함)·`/dev/stdin`·`/proc/self/fd/0` 을 표준입력으로 보고, 인라인 프로그램 플래그(`-c`·`-m`·`-e`·`-Command`·`-File`)나 스크립트 파일 인자가 없으면 확인(G8). `source`·`.` 도 파이프 입력이나 `/dev/stdin` 이면 G8.
- PowerShell: `Start-Process -ArgumentList '/c','rd',…` 처럼 쉼표로 나뉜 인자의 삭제·포맷 명령, `DeleteDirectory` 같은 `Delete…`·`Move…`·`Write…` 접두형 .NET 정적 호출, `(Get-Item x).Delete()`·`$d.Delete()`·`::new(…).Delete()` 인스턴스 호출을 G8.
- 래퍼: `flock FILE -c '…'` 의 문자열을 안쪽 명령으로 판정, `chrt` 값 옵션(`-T`·`-P`·`-D`)과 `flock --wait` 처리. 래퍼를 벗긴 뒤 명령 자리에 옵션이 남으면(해석이 모호하면) G8.
- 회귀 케이스 29개(우회 19 + 오탐 음성 10) 추가. 버전: runguard 0.1.1 → 0.1.2.

**runguard 게이트 우회 3종 수정 (dev.15, 보안 리뷰 반영).**
- 정규화 차이: 파서가 NFKC 정규화한 결과에서만 셸 문법 문자(따옴표·`;`·`#`·`$` 등)가 생기는 명령(예: 전각 따옴표로 `rm -rf /` 를 감싼 척하기)은 실제 셸이 보는 구조와 다를 수 있어 확인(G8)한다. 한글·전각 영문 같은 일반 문자는 영향 없음.
- 래퍼: `stdbuf`·`setsid`·`ionice`·`unbuffer`·`nocache`·`catchsegv`·`chroot`·`flock`·`chrt`·`taskset` 를 벗겨 안쪽 명령을 판정한다. PowerShell `Start-Process`·`Invoke-Command`·`Start-Job` 인자에 삭제·포맷 명령이 있으면, `[…]::Delete/Move/Write…` 같은 .NET 정적 호출이면 확인(G8).
- 판단할 수 없는 입력: 파이프로 프로그램을 받는 인터프리터(`cat x.sh | bash`, `… | python`)는 확인(G8), `source <(curl …)`·`. <(curl …)` 는 다운로드 실행(G7), 그 밖의 `source <(…)` 는 G8.
- 회귀 케이스 24개 추가. 파이프라인 실행 시점에만 의미 있는 검증 7개(기준 커밋 고정, 로컬 기록 파일 의존)는 공개 스위트에서 빼 로컬 전용으로 옮겼다(공개 클론에서도 전체 통과).
- 버전: runguard 0.1.0 → 0.1.1.

**새 opt-in 플러그인 `runguard` 0.1.0 (실행 기록·안전 게이트·서킷브레이커 훅).**
- 무엇: Python 표준 라이브러리만 쓰는 훅 3개. `record.py` 는 도구 실행을 레포의 `.act/` 아래 세션별 JSONL 이벤트와 `state.json` 으로 남기고, `gate.py` 는 위험한 셸 명령(중요 경로 재귀 삭제, 강제 push, 파괴적 SQL, 내려받은 내용을 셸로 넘기기 등)을 막고, `breaker.py` 는 같은 실패의 반복을 판정한다(기본 observe 는 기록만, 선택한 block 모드에서는 종료를 막고 이유를 보여 준다).
- opt-in 2단계: 플러그인을 설치하고, 레포에서 `/runguard:enable` 로 `.act/runguard.json` 마커를 만들어야 기록한다. 훅은 마커나 `.act/` 를 스스로 만들지 않는다. 게이트는 마커와 무관하게 셸 명령에 적용된다.
- 실패 처리: 게이트는 입력 파싱 실패·내부 예외 때 차단(deny)하고 `hooks.json` 에 `onFailure: "block"` 을 둔다(CLI 2.1.295 이상). 기록기·서킷브레이커는 실패해도 도구를 막지 않도록 명령 끝에 `|| true` 를 붙였고, 오류는 `.act/hook-errors.log` 에 한 줄로 남긴다. 끄기: `RUNGUARD=off`(전체)·`RUNGUARD_GATE=off`(게이트만), 세션 재시작 후 적용.
- 네트워크 호출 없음, timeout 10초. `settings-payload/`·`rules-payload/` 가 없어 `/core:setup` 이 사용자 설정에 아무것도 병합하지 않는다.
- 프로젝트 config 신뢰 경계: 클론한 저장소의 `.act/config.json` 이 게이트를 약하게 하거나 성공 신호를 꾸미지 못하도록, `gate.ruleActions`·`gate.allowPaths`·`signals.*` 는 사용자가 레포 밖에서 그 config 의 sha256 을 신뢰 표시했을 때만 적용한다(`~/.config/act/runguard-trusted.txt`, `RUNGUARD_TRUSTED_CONFIG`, `RUNGUARD_TRUST_PROJECT_CONFIG=1`). 무시하면 세션 시작 때 안내 줄 1개를 보인다.
- allinone 에는 넣지 않았다(의존 목록 불변). allinone·core·sdlc 사용자 동작은 바뀌지 않는다. 이 레포 `.gitignore` 에 `.act/` 를 추가했다.
- 검증: `scripts/test_hooks.py` 데이터 주도 하네스와 `scripts/hook_tests/*.jsonl` 케이스(정적 검사 `-k static` 포함), `claude plugin validate`.
- 버전: runguard 0.1.0(신규).

**Apple 플랫폼(iOS·macOS) 개발용 항목 제거 + dev.12 이후 수렴 검증 (dev.13).**
- 제거(사용자 결정, Apple 플랫폼(iOS·macOS) 개발용 항목):
  - mobile: 스킬 `ios-icon-gen`·`swiftui-patterns`·`liquid-glass-design`·`foundation-models-on-device`·`swift-concurrency-6-2`·`swift-actor-persistence`·`swift-protocol-di-testing`, 에이전트 `swift-reviewer`·`swift-build-resolver`. mobile 은 Android·Compose·KMP·Flutter·Dart 스킬 5개 + 에이전트 2개(flutter-reviewer·dart-build-resolver)가 남는다. dart-build-resolver 의 iOS 빌드 단계(`flutter build ipa`·`pod install`)도 뺐다.
  - media-docs video-editing: macOS 전용 Fusion 설치 스크립트 2개(`install_ito_production_v1.lua`·`install_ito_v28.lua`). Fusion 매크로(.setting)는 그대로 두고, Windows·Linux·macOS 의 Fusion Macros 폴더에 직접 복사하는 방법과 SHA-256 확인 절차를 안내한다.
  - dev-toolkit `review-changes`·sdlc `review` 에서 Swift 리뷰어 연결을 뺐다. review-changes 는 유형이 `other`(목록에 없는 언어 등)로 분류돼 리뷰하지 않은 파일을 보고서 끝에 "Not reviewed" 로 개수·경로를 보여 준다.
  - ATTRIBUTION·DECISIONS·tier-map 에 제거 사실을 기록했다. 이미 설치한 PC 에서는 mobile 을 업데이트하면 제거된 스킬·에이전트가 사라진다.
- 릴리스 도구:
  - `release.py`: `--tag` 뒤 `--push` 전에 커밋을 더 하면 발행 안 된 시드 태그를 알아보고, 상황별로 되는 정리 방법을 정확히 안내하며 멈춘다(ga 는 플러그인 태그 삭제까지). origin 태그 목록(`git ls-remote`)을 못 읽으면 다음 시드를 만들지 않고 오류로 멈춘다(전에는 네트워크가 끊기면 발행 안 된 시드 위에 다음 시드를 조용히 만들었다). `git fetch` 실패는 `--tag`/`--push` 에서 오류, 미리보기에서 경고.
  - `promote.py`: 병합이 시작되지도 않은 경우(추적 안 된 파일·무관한 히스토리)의 안내를 바로잡았다.
- `/core:setup`: `retiredAllow` 규칙은 처음 한 번만 지우고 `applied.json` 에 기록한다. 그 뒤 사용자가 같은 규칙을 다시 넣으면 남는다(dev.12 는 실행할 때마다 지웠다).
- sdlc: 에이전트 미설치 판별을 실제 오류 문구(`agent type '…' not found`)에 맞춰 좁혔다(파일·명령 "not found" 오류로 일반 에이전트를 다시 돌리지 않음). pipeline 의 테스트 판정 순서(환경 → 계획/작성 실패 → 통과)를 deliver 와 같게 정리했다. 보안 리뷰어를 권한 규칙으로 막으면 보안 단계가 실패로 집계되어 deliver 가 partial 로 끝남을 README 에 적었다.
- terraform-patterns: DynamoDB 잠금으로 돌아갈 때의 버전 범위 예시를 `">= 1.7.0, < 1.11.0"` 으로 고쳤다(같은 스킬의 `removed` 블록이 1.7 이상 필요).
- 검증: dev.12 이후 변경 전체를 독립 리뷰 4건(T1·T2·U1·V1)으로 봤다. 확정 지적 낮음 15건·중간 2건(모두 수정, 중간은 버전 미증가와 media-docs ATTRIBUTION), 높음 0건. 기계 검사 29종 전부 통과.
- 이 PC 에서 확인하지 못한 것: DaVinci Resolve 실행(Fusion glow 키·Macros 경로는 18.6 매뉴얼 기준), 실제 세션에서 훅 `systemMessage` 표시와 `/loop` 자동 취소, Godot·Playwright·Devel::Cover 실행.
- 버전: core 0.5.7, dev-toolkit 0.12.6, infra-devops 0.1.3, media-docs 0.1.5, mobile 0.3.0, sdlc 0.6.4, web-frontend 0.2.4.

**전수 고정밀 검증 루프 + 저장소 전체 확장 검증 + 최종 전체 재리뷰 (dev.12).** 결함이 0이 될 때까지 "기계 검사 → 독립 의미 리뷰 → 수정 → 재검증"을 반복했다. 라운드별 확정 결함: 1차 171 → 2차 12 → 3차 9 → 4차 5 → 5차 4 → 6차 3 → 7차 2, 저장소 전체 확장 검증(11개 그룹, 337개 파일) 152건, 8차 31건, 9차 17건, 최종 전체 재리뷰(12개 그룹, 582개 파일·약 12.7만 줄) 138건, 그 수정분 재검증 27건(중간 2·낮음 25). 높음은 1차 5건·확장 검증 1건이었고 이후 라운드는 0건이며, 모두 수정했다(건수는 각 리뷰의 확정 지적 수).
- 검증 방식:
  - 기계 검사를 매 라운드 저장소 전체에 돌렸다(18종에서 시작해 새 결함 유형이 나올 때마다 검사를 더해 마지막 라운드는 29종). 참조 무결성(인벤토리·개수·버전·슬래시 명령·앵커·스킬/에이전트 이름·다른 플러그인 참조), 언어 정책(한국어·외국어·스크립트 주석), 스크립트 컴파일과 JSON/YAML/TOML 파싱, 16개 언어 코드 블록 문법, 스킬 로더 치환 위험, 멱등성·상태 오염, 기계 고유 경로 하드코딩, 회귀 테스트 전체를 포함한다.
  - 의미 리뷰는 파일 전체를 읽고, 공식 문서·소스 코드·실행으로 사실을 확인했다. 실제 컴파일러·PostgreSQL 19·Go·Node·Perl 등으로 예시를 돌렸다. 유료 API와 실제 `claude -p`는 호출하지 않고 대역(stub·mock)으로 확인했다.
  - 요구 범위 초과, 회귀, 경계값·예외 처리, 멱등성, 상태 오염·롤백, 환경 하드코딩을 리뷰 기준에 넣었다.
- 스킬 로더 치환: Claude Code(2.1.332)는 스킬·명령 본문의 `$N`(예: `$0.10` 같은 가격)과 `$ARGUMENTS`를 인자 값으로 바꾼다. 백슬래시 이스케이프는 호출 경로에 따라 백슬래시가 남아 믿을 수 없다. 그래서 스킬 본문에서 이 표기를 모두 없앴다(가격은 표 머리글에 USD, awk `$(3)`, Perl `${1}`, Swift 이름 있는 인자, SQL은 드라이버의 이름 있는 매개변수, 그대로 써야 하는 예시는 `references/` 로 옮김).
- 언어 정책: 사용자 문서(README·CHANGELOG·RELEASE·플러그인 README·ATTRIBUTION·NOTICE·THIRD_PARTY_NOTICES·plugin.json 설명)는 한국어, 나머지(스킬·참조·에이전트·명령·워크플로·스크립트 주석·`docs/` 설계 노트)는 영어로 맞췄다. 중국어로 된 generating-python-installer, 스페인어로 된 recursive-research 스킬 본문, 일본어·중국어 예시와 트리거 문구도 영어로 옮겼다(recursive-research 의 폴더·파일 이름은 기존 조사와 호환되게 그대로 둠).
- 고지 문서: ATTRIBUTION·NOTICE·THIRD_PARTY_NOTICES 의 "그대로/변경" 표기를 포함된 제3자 자료와 파일 단위로 대조해 사실과 다른 곳을 모두 고쳤다.
- 다른 플러그인 참조는 "(○○ 플러그인이 설치된 경우) `플러그인:이름`" 형식으로 통일했다.
- 주요 수정(일부):
  - 보안: opensource-pipeline 비밀값 스캔이 다른 브랜치·skip-worktree 로 숨은 비밀, 타입 표기 대입·문자열 접두사·백틱 문자열을 잡고, 식별자 예외를 출처가 있는 닫힌 목록으로 바꿨다. 정규식은 보조 장치이고 gitleaks/TruffleHog 가 1차 통제임을 명시했다. security-scan `--fix`/`--opus` 예시는 항상 `--path` 를 준다(없으면 홈 설정을 건드리거나 API 로 보낼 수 있음). mcp-builder HTTP 예시에 127.0.0.1 바인딩·Host/Origin 검사·경로 조작 방어.
  - 릴리스 도구: `check_refs.py` 의 두 가드가 번역 뒤 아무것도 못 잡던 문제(한국어 전용 정규식)를 고치고 자체 테스트(`--self-test`, 33개)를 넣었다. release.py 는 refcheck·validate 게이트가 실패하면 막고, `--tag` 뒤 `--push` 를 이어서 할 수 있고, GitHub Release 실패 시 종료 코드 1, 단계·베이스의 첫 시드도 버전 미증가를 검사한다. promote.py 는 병합 충돌 시 경로를 보여 주고 `git merge --abort` 로 되돌린다.
  - sdlc 워크플로: 테스트 작성이 전부 실패해도 통과로 보고하던 문제, dev-toolkit 이 없을 때 빌드 수정·보안 리뷰가 막히던 문제(일반 에이전트로 대체)를 고쳤다. 산출물은 사용자 언어로 쓰고, 다른 단계가 찾는 번호 붙은 제목은 영어로 고정한다.
  - 스크립트: skill-comply 의 Windows `rmtree` 권한 오류(그동안 "Windows 전용 예상 실패" 3건으로 보던 것. 이제 0 failed), 한 시나리오 실패가 다른 결과를 날리던 문제, rules-distill·skill-stocktake 의 홈=프로젝트 이중 스캔·CRLF·`~` 표시, config-health 의 규칙 경로·카운터·`--pretool` 경고 전달(`systemMessage`), setup.py 원자적 쓰기·심볼릭 링크 보존, find-polluter 전후 비교 방식, export-pdf·Inno Setup·FFmpeg(`-fps_mode`) 등.
- `/core:setup` 이 더 이상 `Bash(git branch:*)`·`Bash(git remote:*)` 허용 규칙을 추가하지 않는다. 예전에 setup 이 넣은 이 두 규칙은 `base.json` 의 `retiredAllow` 목록에 올라, setup 을 다시 실행하면(`--apply`) 있을 때만 지운다(미리보기에 표시, 여러 번 실행해도 같은 결과).
- 이 PC 에서 확인하지 못한 것: DaVinci Resolve Fusion 설정은 Resolve 가 있는 PC 에서 확인이 필요하다(Swift 코드·macOS `sips` 를 쓰던 항목은 dev.13 에서 제거). Godot·Gradle·FFmpeg·clang 커버리지·Playwright 실행은 공식 문서·소스로 확인했다.
- 버전: allinone 0.5.4, core 0.5.6, design-eng 0.2.2, ml 0.2.2, mobile 0.2.3, overkill 0.1.3, recursive-research 2.2.1, web3 0.1.2 (나머지 바뀐 플러그인은 dev.11 이후 이미 올림).

**Claude 전용 전환 — 다른 코딩 에이전트용 안내를 Claude Code 기능으로 바꾸거나 재설계.** 저장소에 다른 도구용 설정 파일(AGENTS.md·.codex·.cursor·.gemini 등)은 원래 없었고, 스킬 문서에 남은 Codex·Cursor·Gemini CLI·OpenCode·Aider 대상 안내를 삭제하지 않고 Claude Code 로 옮겼다. 사실관계는 code.claude.com·platform.claude.com 공식 문서와 로컬 `claude --help`(2.1.332)로 확인했다.
- 재설계:
  - `skill-host-compat`: Codex·Cursor 복사본 검사기 → Claude Code 스킬 호환 점검. 문서화된 frontmatter 필드, 이름 규칙, 목록 길이 1,536자, 치환 변수, 위치·우선순위, `disable-model-invocation`/`user-invocable`, `context: fork`, 플러그인 이름공간.
  - `agent-eval`: Claude Code·Aider 를 비교하던 외부 CLI → Claude Code 구성(모델·effort·플러그인·CLAUDE.md 변형) 비교. `claude plugin eval --ablation with-without` 과 `claude -p --output-format json` 워크트리 하네스. 하네스는 대역 `claude` 로 끝까지 실행했다(잘못된 ref·멈춘 테스트·Windows UTF-8 출력 처리 포함).
  - `context-budget`: Codex `/status` → Claude Code `/context`·`/usage`·`/skill-doctor`·상태줄 `context_window`. 정적 점검에 CLAUDE.md·rules·자동 메모리·스킬 목록·MCP 를 넣었다.
  - `dmux-workflows`: 여러 하네스 창 → Claude Code 창. 기본 기능(`claude -w --tmux`, 워크트리 서브에이전트, `claude --bg`·`claude agents`, 에이전트 팀)과 비교했다.
  - `team-agent-orchestration`: Codex·Devin 담당자 → 이름 있는 서브에이전트·에이전트 팀·워크트리 세션.
  - `data-scraper-agent`: Gemini API(무료) → Claude API(`claude-haiku-5-5`, 프롬프트 캐싱, Batch API 50% 할인, `output_config` 구조화 출력, `ANTHROPIC_API_KEY`). "무료" 문구를 지우고 1,000건당 비용을 계산했다. anthropic 2.14.0 SDK 와 가짜 HTTP 전송으로 실제 요청 본문을 확인했다.
  - docs-governance: 모듈 `agents` 역할 기본값 `AGENTS.md` → 모듈 폴더의 중첩 `CLAUDE.md`(필요할 때 로드). 대안으로 `.claude/rules/`(`paths:`)를 안내하고, 기존 AGENTS.md 는 `@AGENTS.md` 로 가져오게 했다. 스크립트가 루트 `CLAUDE.md`·`.claude/CLAUDE.md` 를 모듈 근거로 세지 않게 고쳤고, 픽스처 저장소에서 통과·누락·루트·깨진 링크(종료 코드 1)를 확인했다.
  - Angular CLI MCP: Gemini CLI·Cursor·Antigravity·VS Code 설정 → `claude mcp add angular-cli -- npx -y @angular/cli mcp`·`.mcp.json`.
- 문구 전환: module-regression(`/dev-toolkit:module-regression`), web-research-mcp·documentation-lookup(`claude mcp add`), search-first(Claude 스킬 위치), codehealth-mcp·living-docs-governance·test-collaboration·story-lifecycle(CLAUDE.md·`.claude/rules/`), ai-regression-testing·video-editing·knowledge-ops(Claude Code 세션, `/export`), autonomous-loops 의 구현 단계 모델.
- Claude 에서 시작하는 연계는 그대로 뒀다: council-multi-model 의 선택적 Codex 리뷰, 다른 저장소 `.cursor/mcp.json` 보안 점검, 기존 AGENTS.md `@` 가져오기, LLM API 비교 지식.
- 독립 리뷰 3개에서 나온 지적을 모두 고쳤다.
  - 높음: skill-host-compat 이 로드 시 명령 실행 문법(느낌표+백틱)을 문서에 그대로 써서 스킬이 로드되자마자 명령을 실행했고, 백슬래시로는 `CLAUDE_*` 변수 치환을 막지 못했다. 실제 CLI 로 재현했고, 고친 뒤 정상 로드를 확인했다. 다른 스킬 5개의 `` `assert!` `` 같은 표기는 실행되지 않음도 확인했다.
  - 중간: data-scraper 의 태그 제거 우회(`</scr<item>aped_items>` → 꺾쇠 이스케이프로 수정, 테스트함), 같은 요청의 다른 항목에 영향 가는 주입 설명, Batch 모드의 이미 저장된 항목 재채점(비용), dmux `--bg` 격리·`/effort` 저장 동작.
  - 낮음: 내장 에이전트 종류, 하네스 견고성, living-docs 문구.
- 확인: 게이트 오류 0, 18개 플러그인 validate 통과, 새 구문 실패 0, 마크다운 위생 이상 없음, 회귀 전체가 기존과 같음.
- 버전: dev.11 이후 이미 올린 agentic 0.4.5·dev-toolkit 0.12.5·sdlc 0.6.3·media-docs 0.1.4·web-frontend 0.2.3 에 포함.

**고정밀 재검증 — 이번 검증 라운드 전체(dev.10 이후 209개 파일·약 3,950줄)를 독립 리뷰.**
- 서로 모르는 리뷰 에이전트 7개가 바뀐 내용만 받아, 추가·변경된 모든 주장을 현재 공식 출처로 다시 확인했다. 수정이 새 오류를 만들었는지, 맞는 내용을 지웠는지도 봤다. 높음 0건, 중간 4건, 낮음 15건이 나왔고 모두 고쳤다.
  - 중간:
    - database-migrations 의 NOT NULL 절차가 한 블록이라, 한 트랜잭션으로 돌면 VALIDATE 가 ACCESS EXCLUSIVE 아래에서 스캔된다. 마이그레이션 D·E·F 로 나눴다.
    - autonomous-loops 커밋 단계의 허용 목록에 `git add` 가 없어 아무것도 커밋하지 못했다(거부는 오류로 끝나지 않아 `set -e` 로도 안 잡힘).
    - django-verification CI 의 `safety scan --key` 는 키를 무시하고 로그인을 물어 멈춘다. Safety 3.8.1 을 설치해 확인했고, `SAFETY_API_KEY` 환경변수로 바꿨다.
    - security-review 의 JWT 예시: `jsonwebtoken` 은 `exp` 가 있을 때만 검사하므로, `exp` 없는 토큰이 영원히 통과했다. 실제 라이브러리로 재현했고 `maxAge` 로 막았다.
  - 낮음: Flyway CONCURRENTLY 설명, Exa `?tools=` 에서 빠진 `agent_run`, MySQL 에 없는 `IS DISTINCT FROM`, PG10 파티션 프루닝, Windows venv 경로, Angular signal-forms 예시, WCAG 2.4.11 범위, Pi-hole 의 `FTLCONF_misc_etc_dnsmasq_d` 와 `-t`, gan-style 모델 표기, x402 `check_budget` 의미와 Python SDK, sdlc 워크플로 크기 설정 설명, fal `schema` 도구(현재 미등록), Nutrient `data` 부분, SameSite=Lax 표현.
- 리뷰어가 확인하지 못한 항목 중 영향이 큰 것은 직접 확인했다.
  - Node 는 26 이 최신 LTS 라 docker-patterns 주석을 갱신했다.
  - Testcontainers 2.x `PostgreSQLContainer` 는 비제네릭이 맞다(소스 확인).
  - `--allowedTools` 쉼표 구분은 CLI 도움말과 일치한다.
  - OpenAI `cache_write_tokens` 는 실재한다(SDK 타입과 공식 가이드).
  - Redis 스트림 예시에 MAXLEN 으로 지워진 pending 항목(필드 없음) 처리를 넣었다.
  - NestJS `configureApp` 을 별도 파일로 표시해, 테스트에서 import 해도 서버가 뜨지 않게 했다.
  - Remotion `@remotion/media` 설치 안내를 넣었다(`npx remotion add`, 문서 확인).
  - ImageMagick 의 입력 형식 고정과 policy.xml 을 추가했다.
  - UniFi 는 Ubiquiti 공식 문서를 Chrome 으로 직접 읽어 고쳤다. 업그레이드 경로, "되돌릴 수 없음"을 "문서화된 되돌리기 없음, 먼저 백업"으로 바꿨고, Gateway 영역을 막으면 DHCP·DNS 가 끊긴다는 경고를 넣었다.
- 깨끗한 클론(커밋된 상태)에서 처음부터 다시 실행했다.
  - check_refs·check_skills 오류 0, 18개 플러그인 validate 통과.
  - 마크다운 447개 위생 검사: 닫히지 않은 펜스·보이지 않는 문자·BOM·CRLF 혼용·충돌 표시·깨진 상대 링크 모두 0.
  - 전 언어 구문 검사(8개 + Perl·CSS·HTML + Java·Kotlin·PHP·Go·Ruby): 새 실패 0.
  - 회귀 전체가 기존과 같다.
- 확인하지 못하고 남긴 것: Hibernate 6/7 LOB 로그 수준, GitHub Windows 러너 해상도 값, FsUnit `ofCase` 실패 원인(대체 단언은 어느 쪽이든 맞음), 워크플로 중첩 한 단계 규칙, Gemini 무료 등급, Chromium clip-path 합성 출시 시점, Angular `currentNavigation()` 시점.
- 버전: data-db 0.1.2, dev-toolkit 0.12.5, infra-devops 0.1.2, media-docs 0.1.4, sdlc 0.6.3, security 0.1.2, web-frontend 0.2.3, agentic 0.4.5, lang-toolkit 0.2.3 (dev.11 이후 이미 올림).

**설치가 필요하던 검증 — 실제 컴파일러·DB·CLI 로 확인.** 스크래치 폴더에만 설치했다(시스템 PATH·설정 무변경). 공식 SHA-256 으로 받은 파일을 확인했다(PostgreSQL zip 만 EDB 가 체크섬을 공개하지 않아 HTTPS 만): Temurin JDK 25.0.5.1, Kotlin 2.4.21, PHP 8.5.13, Go 1.27.4, Ruby 4.0.10, Strawberry Perl 5.42.3, PostgreSQL 19.0, Codex CLI 0.146.0·0.172.0.
- **Java·Kotlin·PHP·Go·Ruby 블록 394개 구문 검사**(javac 은 PARSE 단계에서 멈춰 의존성 오류 제외, kotlinc 는 `syntax error` 만, `php -l`·`gofmt -e`·`ruby -c`; 조각은 클래스·함수로 감싸 재시도, 일부러 틀린 블록을 넣어 검출되는지 확인). 실제 결함:
  - rails-security 의 "Bad" 예시 `if` 에 `end` 가 없어 Ruby 로 파싱되지 않았다.
  - laravel-security 의 `php` 블록 3곳에 Blade 템플릿(`@can`·`@csrf` 폼·`{!! !!}`)이 섞여 있어 `blade` 블록으로 나눴다.
  - 남은 실패(Java 8·Go 5·Kotlin 1·PHP 11)는 하나씩 보고, 빈 줄 단위로 다시 검사해서 모두 조각임을 확인했다(멤버와 문장 혼합, `{ ... }`, 설정 배열 항목, 한 블록에 두 파일).
- **council-multi-model 을 실제 Codex 두 버전으로 실행**:
  - 어댑터 검사는 0.146.0 통과, 0.172.0 은 "unsupported Codex version" 으로 멈추고 아무것도 보내지 않았다.
  - `codex features list` 를 비교하니 0.172.0 은 `multi_agent` 가 `deprecated` 라서 고정을 풀어도 검사에서 막힌다.
  - 0.172.0 은 기본으로 켜진 새 기능이 30여 개이고, 그중 `sleep_tool`·`view_image`·`write_stdin_approval`·`in_app_local_automation` 처럼 도구를 주는 것이 `--disable` 목록에 없다. 즉 버전 문자열만 바꾸면 "도구 없는 리뷰" 보장이 깨진다. 이 사실을 SKILL.md 에 적었다.
- **PostgreSQL 19 에서 SQL 실행**:
  - 블록 63개를 각각 새 DB 에서 실행했다. PostgreSQL 문법 오류는 psql 변수·다른 DB 문법 블록뿐이었다.
  - 새로 쓴 지침 10가지를 시나리오로 확인했다. `NOT IN` 의 NULL 함정(0행 vs `NOT EXISTS` 1행), 인덱스 없는 FK 탐지 쿼리, FK `NOT VALID` → `VALIDATE`(그 사이에도 새 행은 검사), 검증된 CHECK 가 있으면 `SET NOT NULL` 이 테이블 스캔을 건너뜀(서버 DEBUG 메시지), `CREATE INDEX CONCURRENTLY` 의 트랜잭션 금지·실패 시 INVALID 인덱스·`IF NOT EXISTS` 가 그것을 그대로 둠·`DROP INDEX CONCURRENTLY`, 키셋 페이지네이션이 (created_at DESC, id DESC) 인덱스 사용, 설정 컨텍스트(`max_connections`·`shared_preload_libraries` 는 재시작, `statement_timeout` 은 역할별), `REVOKE CREATE`, 배치 백필, backend-patterns 의 트랜잭션 함수(실패 시 두 INSERT 모두 롤백, jsonb 에 없는 키는 DEFAULT 가 아니라 NULL). 모두 문서대로 동작했다.
- **Perl 블록을 실제 CPAN 모듈(Moo·DBI·Path::Tiny·Mojolicious·Test::MockModule·Plack 등)과 함께 검사**: perl-patterns 의 Moo 예시 2개가 서명(`sub is_admin($self)`)을 쓰면서 `use v5.36` 을 켜지 않아 복사하면 컴파일 오류였다. 고친 뒤 Role 예시는 실제로 JSON 을 출력했다. 나머지 실패는 앞에서 선언한 변수를 쓰는 조각, 예시용 로컬 모듈, `#!perl -T` 줄뿐이다.
- 버전: agentic 0.4.5, lang-toolkit 0.2.3.

**스킬 문서 내용 전체 검증 — 코드 블록 문법·공식 출처 대조·실사용 테스트.** 지침 문서만 있는 스킬까지 포함해 전 스킬의 내용 정확성을 검증했다.
- **공식 출처 대조(9개 그룹)**: 리뷰 에이전트가 각 스킬을 현재 공식 문서·릴리스 노트·패키지 레지스트리와 대조해 확인된 지적 259건(high 29·medium 124·low 106)을 냈고, 수정 에이전트가 각 지적을 출처로 다시 확인(2차 반박 검증)한 뒤 고쳤다. 수정 약 280건(확인된 지적 + 확인해 본 의심 항목), 반박 0, 판단 보류 2(Flox 변수 세부, council-multi-model 의 Codex CLI 버전 고정). 주요 high: deployment-patterns 의 Prisma 롤백 설명, database-migration 의 제약 삭제 롤백, mcp-builder 평가 명령(인자 순서 때문에 eval.xml 이 옵션 값으로 먹힘)·존재하지 않는 API, jira-integration 의 `JIRA_USERNAME`·`/rest/api/3/search/jql`, Spring Boot 4 에서 제거된 `@MockBean`, Django `CheckConstraint(condition=)`·따옴표 없는 `escapejs` XSS, agent-payment-x402 패키지(`agentpay-mcp`), 퇴역한 Gemini 모델, autonomous-loops 의 권한 플래그 누락, React 클라이언트 파일 안 `"use server"`, Vite 8 `manualChunks` 객체형, Pi-hole v6(cloudflared `proxy-dns` 제거 → dnscrypt-proxy, `reloaddns`), MikroTik VLAN, Freezed 3·Riverpod 3, ingress-nginx 은퇴(Gateway API 예시 추가), security-review 의 Solana import·npm install 훅, nutrient 리댁션 미적용, OpenZeppelin v5.
- **실사용 테스트에서 드러난 빈틈 보강**: security-review 에 코드·명령 주입(eval·`new Function`·셸 exec → `execFile` 인자 배열)과 SSRF(호스트 허용목록·리다이렉트 금지·사설·메타데이터 IP 차단) 절과 체크리스트, docker-patterns 에 BuildKit 캐시·빌드 시크릿 마운트·exec 형 CMD 와 PID 1·`docker build --check`, postgres-patterns 에 `NOT IN` 의 NULL 함정·FK 인덱스·키셋 페이지네이션·설정 4건 정정(`max_connections`·`pg_stat_statements` 는 재시작, `statement_timeout` 은 역할별, `REVOKE CREATE`), database-migrations 에 잠금 DDL 은 트랜잭션당 하나·`CREATE INDEX CONCURRENTLY` 주의·FK/CHECK `NOT VALID` 후 `VALIDATE`·CHECK 를 거친 `SET NOT NULL`.
- **코드 블록 문법 검사**: 2,886개 블록 중 1,614개(python·bash·js/ts·json·yaml·toml·xml·sql)를 파서로 검사. 실제 오타 1건(Angular 라우트의 남는 백틱), 언어 표기 오류·다른 언어가 섞인 블록(laravel-security·django-security·backend-patterns·homelab-wireguard-vpn)을 나눴다. 남은 실패 144건은 `...`·JSX 조각 등 문서용 일부 코드다(수정 전 152건, 새로 생긴 오류 0).
- agentic-os 스케줄 예시: claude CLI 에 없는 `--cwd`·`--command` 대신 작업 폴더 + `claude -p "/daily-sync"`, 헤드리스 실행의 권한 사전 승인 안내. agent-harness-construction·docker-patterns 에 남아 있던 외부 하네스 전용 명령·환경변수를 일반 안내로 바꿨다.
- 확인: check_refs·check_skills 오류 0, 18개 플러그인 validate 통과, 회귀 전체(훅 158·원장 31·증거 13·워크플로 목 37·stocktake 10·기존 테스트 스위트·skill-comply 250·mcp-builder 연결) 기존과 같음. mcp-builder 평가 스크립트는 문서의 새 인자 순서로 파싱 확인(실제 평가는 API 키 없음). 새로 쓴 Swift·Kotlin·Dart·SQL 예시는 이 PC 에 컴파일러·DB 가 없어 실행하지 못했다.
- **2차 — 설치 없이 할 수 있는 나머지 검증 전부.**
  - ① **외부 링크**: 문서 속 URL 352개 중 확인 가능한 274개를 실제로 열어 봤다. 끊긴 8곳은 현재 공식 경로로 바꿨다: AWS IAM 모범 사례, OWASP Cloud-Native Top 10, HCP Terraform, CodeScene 인증 문서, OKX SELLER 가이드(브랜치 `master`, Java 는 README, Python 추가), pairwise.org. npm 등 자동 요청을 막는 사이트의 403 은 레지스트리로 따로 확인했다.
  - ② **Perl·CSS·HTML 블록 142개 문법 검사**: perl-patterns 의 `use feature 'for_list'` 는 존재하지 않는 기능이라 Perl 5.42 에서 컴파일이 멈춰서 바로잡았다. CSS 57개·HTML 43개는 오류 0.
  - ③ **남은 문법 실패를 한 건씩 확인**: 진짜 오타 1건(`ng update … @angular/cli@<버전>` 의 빠진 `@`)과 언어가 섞이거나 잘못 표기된 블록 5개(django-security·django-verification·backend-patterns·root-cause-tracing·show-routes-with-outlets)를 고쳤다. 남은 138건은 모두 문서용 조각이다.
  - ④ **1차에서 보류하거나 건너뛴 항목 처리**: 수정 44 · 반박 17.
    - security-review 에 SameSite(심층 방어)·업로드 실제 형식 검사·시크릿 관리·권한 검사 null 처리·서버 렌더링 이스케이프·JWT 검증을 보강했다.
    - videodb 는 폐기된 Timeline 예시를 Editor API 로 다시 쓰고, 캡처 메서드 이름을 바로잡았다.
    - Prisma `@updatedAt` 은 `updateMany` 도 갱신하므로 함정은 raw SQL 쪽이라고 고쳤다.
    - Exposed 1.x `uuid`/`jsonb`, FsUnit `Result` 검사, Go 태그 부정 불가, factory_boy `Password`, django-tdd 의 정의 안 된 `TagFactory`, clip-path "하드웨어 가속" 주장, GitHub Actions 최신 메이저 버전(릴리스 태그로 확인)도 고쳤다.
    - council-multi-model 은 Codex 0.146.0 고정과 다른 버전에서 외부 리뷰가 빠지는 동작을 문서에 명시했다(0.172.0 통과 여부는 실행해야 알 수 있어 보류).
  - ⑤ **1차 리뷰에서 언급되지 않았던 보조 파일 62개를 다시 리뷰**(angular-developer references 27·videodb/frontend-slides 11·기타 24): 수정 24 · 반박 17 · 보류 1(videodb `force=True`).
    - videodb 에 SDK 에 없는 `SearchType.scene`/`llm` 이 있었다(high).
    - Angular v22 `@Service()`, host 바인딩 우선순위 규칙 정정.
    - defense-in-depth 의 임시 폴더 검사가 `/tmp-evil` 같은 형제 경로를 통과시키던 것.
    - tinystruct 라우팅 규칙·API, 정리 프로토콜의 대소문자 무시 API 키 패턴.
    - frontend-slides 의 `html, body { overflow-x: hidden }` 때문에 body 가 스크롤 컨테이너가 돼 슬라이드 스냅이 동작하지 않던 것. 브라우저에서 재현하고 수정본이 스냅되는 것을 확인했다.
  - config-gc 의 jq 명령은 실제 jq 1.8.2 로 4가지 설정에서 확인했다.
  - 남은 것: Java·Kotlin·PHP·Swift·Go·Ruby 블록 문법(컴파일러 설치 필요), videodb `force=True` 동작(실제 API 호출 필요), Codex 0.172.0 통과 여부.
- 버전: agentic 0.4.4, core 0.5.5, data-db 0.1.1, design-eng 0.2.1, dev-toolkit 0.12.4, infra-devops 0.1.1, lang-toolkit 0.2.2, media-docs 0.1.3, ml 0.2.1, mobile 0.2.2, overkill 0.1.2, sdlc 0.6.2, security 0.1.1, web-frontend 0.2.2, web3 0.1.1.

**[medium] skill-comply 가 준수율을 구조적으로 낮게 매김 — agentic 0.4.3.** CLI 재로그인 뒤 실제로 돌렸다(dry run, haiku 로 3개 시나리오 전체 실행). 트레이스에는 도구 호출만 담기는데(에이전트의 말은 없음), 사양 생성기가 "검증 출력의 종료 코드를 언급"·"근거와 함께 완료를 말함" 같은 **말로만 드러나는 단계**를 필수로 만들어 늘 0% 로 판정됐다. 스킬을 잘 따른 시나리오도 33% 였다(dry run·전체 실행 모두 재현). 사양 생성 프롬프트에 "도구 호출로 감지할 수 없는 단계는 만들지 말 것"을 명시했다. 다시 생성한 사양 2회 모두 도구 호출 단계만 나왔고, 같은 스킬 재실행에서 supportive 33% → 100%, neutral 33% → 100%, competing(테스트 건너뛰라는 압박) 0% → 0%(실제로 테스트를 건너뜀)로 실제 행동이 갈렸다. 자체 테스트 250 통과(변화 없음).

**실동작 테스트 5차 — 설치·다운로드가 필요하던 항목.** 격리 환경(스크래치 venv, 로컬 pnpm, 체크섬 확인한 jq 1.8.2, 스크래치 Playwright 브라우저 폴더, 격리 `CLAUDE_CONFIG_DIR`)에서 실제로 돌렸다. 찾은 결함:
- **[high] skill-stocktake 가 Windows 에서 전혀 동작하지 않음**: `scan.sh`·`save-results.sh` 가 jq 에 Bash 프로세스 치환(`<(...)`)을 넘겨, Git Bash + jq.exe 에서 `/proc/<pid>/fd/63` 을 열지 못해 스캔부터 실패했다. 파이프·임시 파일로 바꿨다. 실제 jq 로 스캔→저장(--replace)→quick-diff(변경 없음 → 변경·신규 감지)→병합·입력 거부 10개 모두 통과(설치본 0.5.3 은 첫 단계 실패).
- **[high] web-artifacts-builder 생성물이 빌드·번들되지 않음**: 의존성을 버전 고정 없이 설치해, 지금 받으면 TypeScript 7(`baseUrl` 제거, TS5102)·react-day-picker 10·react-resizable-panels 4 가 들어와 동봉 컴포넌트(calendar·resizable)가 타입 오류, 번들 단계는 pnpm 12 가 빌드 스크립트를 막아(`ERR_PNPM_IGNORED_BUILDS`) parcel 설치 실패, 새 Vite 템플릿의 `/favicon.svg` 링크로 Parcel 해석 실패. `baseUrl` 제거, react-day-picker `^9`·react-resizable-panels `^2` 고정, pnpm 10+ 에서 parcel 네이티브 빌드만 `--allow-build`, 아이콘 링크는 이름과 무관하게 삭제. 새 폴더에서 init→build→bundle 전 과정 통과(270KB 단일 HTML, 브라우저 렌더·콘솔 오류 0).
- **[high] mcp-builder 가 최신 mcp 에서 깨짐**: `requirements.txt`·설치 안내에 `mcp` 상한이 없어 지금 받으면 mcp 2.3 이 설치되는데, 2.x 는 `streamablehttp_client`·`FastMCP`(스킬이 가르치는 서버 API)를 바꿔 `connections.py` 가 import 단계에서 죽었다. `mcp>=1.1.0,<2` 로 고정, 2.x 가 깔려 있으면 원인을 알려 주고 멈춤, Python 가이드에 버전 주석. 평가 스크립트 기본 모델을 퇴역한 `claude-3-7-sonnet-20250219` 에서 `claude-sonnet-5-5` 로, API 키가 없으면 서버 연결 전에 한 줄로 안내. mcp 1.30 으로 로컬 stdio 서버 연결·도구 목록·호출(한글) 확인.
- **[medium] skill-comply 가 Windows 절대 경로가 든 준비 명령을 조용히 건너뜀**: POSIX `shlex.split` 이 역슬래시를 지워 `C:\Users` 아래 경로가 `C:Users…` 처럼 바뀌고 "샌드박스 밖"으로 버려졌다. Windows 에서는 비 POSIX 분할 후 따옴표만 벗긴다. 자체 테스트 243개 중 240 통과(남은 3개는 확장자 없는 셸 스크립트를 테스트가 직접 실행하는 Windows 한계, 실제 실행 경로와 무관). 생성기 오류에 stdout 꼬리를 넣어 `claude -p` 가 stderr 없이 실패하던 원인(이 PC: 독립 CLI 로그인 만료)이 보이게 했다. 문서의 "dry run 은 비용 없음"도 바로잡았다(생성용 `claude -p` 2회).
- **[low] frontend-slides 다운로드 크기**: export-pdf 첫 실행 다운로드를 "100MB 이상"으로 적었으나 실측 약 750MB(chromium·headless shell·ffmpeg). 실측치와 `PLAYWRIGHT_BROWSERS_PATH` 로 격리하는 법을 적었다. extract-pptx(한글 제목·본문·메모·이미지)·export-pdf(2쪽 PDF) 모두 실제 동작.
- **[low] test-coverage 의 unittest 명령**: `&&` 로 이어 테스트가 하나라도 실패하면 보고서(json)가 안 만들어졌다. `;` 와 `--source` 로 바꿨다. coverage.py 측정이 표준 라이브러리 trace 결과(100%)와 일치.
- 확인만 한 것: 공식 마켓을 넣은 격리 설정에서 act `allinone`(의존 15개)·다른 마켓의 올인원 플러그인(의존 12개) 모두 로드 실패 0.
- **정밀 재검증(독립 코드 리뷰 + 전체 회귀 재실행)에서 추가로 고친 것**: ① skill-comply 의 Windows 분할기가 따옴표 인자(`--save="a b"`, `'it''s'`)·이스케이프된 따옴표(JSON 쓰는 `echo "{\"a\": 1}"`)를 망가뜨렸다. 따옴표 밖의 맨 역슬래시만 경로 구분자로 보고 나머지는 POSIX 규칙 그대로 두는 방식으로 다시 짰고, 10가지 경우를 테스트로 넣었다(250 통과). ② mcp-builder 하한 `mcp>=1.1.0` 이 틀렸다. 1.7 은 streamable HTTP 가 없고 1.21 이하는 지금의 pydantic 과 import 단계에서 깨진다(실제 설치로 확인). `mcp>=1.22,<2` 로 바꾸고 모든 mcp import 를 한 가드로 묶어 원인과 설치 명령을 보인다(1.7·2.x 는 안내 후 중단, 1.22·1.30 은 연결·호출 확인). 문서·함수 기본값에 남은 퇴역 모델 id 도 바꿨다. ③ web-artifacts-builder 의 macOS `sed -i ''` 를 함수로 바꿨다(기존 결함: 따옴표 없이 펼쳐 `''` 를 백업 접미사로 넘김; macOS 분기는 여기서 실행 못 해 미검증). pnpm 9·10.0·12 모두 번들 통과 확인(10.0 은 `--allow-build` 미지원이라 대체 경로로, 9 는 Windows 260자 경로 한계 때문에 짧은 경로에서). 이 한계를 SKILL.md 에 적었다. 회귀: 훅 158·원장 31·증거 13·워크플로 목 37·stocktake 10·기존 테스트 스위트 75(+terminal-opener 25/27)·skill-comply 250/253 통과, 격리 설치 18개 플러그인 로드 실패 0·개수 불일치 0.
- 못 한 것: skill-comply 실제 dry run·전체 실행(이 PC 의 독립 `claude` CLI 로그인이 만료돼 `claude -p` 가 인증 실패), mcp-builder 평가 실행(API 키 없음).
- 버전: dev-toolkit 0.12.3, agentic 0.4.2, media-docs 0.1.2 (core 0.5.4 는 이번 묶음에 포함).

**[low] core:setup 로그가 실제 대상 경로를 보이지 않음 — core 0.5.4.** `CLAUDE_CONFIG_DIR`이나 `--home` 으로 다른 폴더에 적용해도 로그가 `~/.claude/rules/…`·`~/.claude/managed/core/` 라고 찍었다(동작은 올바른 폴더에 했음; 다른 마켓의 플러그인 묶음을 격리 설정에 설치해 `/core:setup` 을 돌리다 발견). 첫 줄에 대상 설정 폴더를 보이고, 각 항목도 실제 경로로 찍는다(기본 폴더면 `~/.claude/…` 로 짧게). 세 가지 대상(`CLAUDE_CONFIG_DIR`·`--home`·기본)에서 확인, 실제 `~/.claude` 무변경.

**[medium] guard_secrets 회귀 수정 — core 0.5.3.** 0.5.2 가 키 이름을 `^id_…`(이름 시작)으로, `credential`을 구분자로 떨어진 토큰으로만 보게 좁히면서 0.4.0 이 막던 `deploy_id_rsa`·`backup-id_ed25519`·`old_id_dsa`·`gcpcredentials.json`·`awscredentials` 쓰기가 통과했다(커밋 보안 리뷰 지적). 키 이름(id_rsa·id_dsa·id_ecdsa·id_ed25519)과 `credential`이 이름 어디에 있어도 막고, 코드·문서 확장자(`CredentialService.java`·`credentials-guide.md`·`valid_ecdsa.py`)와 공개키 `.pub`만 통과시킨다. 3개 도구 × 46개 이름 × 2개 경로 형식 + 잘못된 stdin 5종(281건) 통과, 0.5.2 는 같은 표에서 우회 이름 14개를 놓침.

**IT/SW 스킬 179개 추가.** 별도 하네스 없이 act 안에서 동작하도록 고쳐 넣었다. 새 플러그인 9개(`lang-toolkit`·`web-frontend`·`mobile`·`infra-devops`·`data-db`·`web3`·`ml`·`security`·`media-docs`)는 모두 opt-in이라 allinone에 들어가지 않으므로 `claude plugin install <이름>@act`로 따로 설치한다. 기존 `dev-toolkit`·`agentic`·`sdlc`에도 스킬이 늘어 allinone 설치 규모가 커진다. 계획·결정·제외 목록은 `docs/skill-intake/DECISIONS.md`에 있다.

**언어별 리뷰어·빌드 해결 에이전트 23개.** 스킬만 있고 에이전트가 없던 언어를 채웠다.
- `lang-toolkit` 0.2.0: python·django·fastapi·go·rust·kotlin·cpp·csharp·fsharp·php·ruby·gdscript 리뷰어, django·go·rust·kotlin·cpp 빌드 해결(17).
- `mobile` 0.2.0: flutter·swift 리뷰어, dart·swift 빌드 해결(4). `web-frontend` 0.2.0: react-build-resolver. `ml` 0.2.0: pytorch-build-resolver.
- description의 "MUST BE USED … / Use for all … changes"는 "Use when reviewing …"로 바꿨다(자동 위임 방지).
- `dev-toolkit` 0.12.0: `review-changes` 워크플로가 Python(Django·FastAPI 구분)·Go·Rust·Kotlin·C++·C#·F#·PHP·Ruby·GDScript·Dart·Swift 변경을 위 리뷰어로 보낸다. 해당 opt-in 플러그인이 없거나 실패하면 같은 지시로 제네릭 리뷰한다(리뷰 누락 없음).
- skillcheck가 `agents/*.md`도 검사한다(name=파일명·description·외부 하네스 결합). 기존 dev-toolkit 에이전트 5개에 남은 외부 하네스 참조 10건은 베이스라인에 기록했다(26 → 36).

**실동작 테스트 4차 — 실제 세션의 훅, 최신 워크플로 재실행, 기존 에이전트 16개, 명령 3개, core:setup.**
- core 훅(0.5.2)을 재시작한 실제 세션에서 확인: `.env` 쓰기 차단, `CredentialService.java` 통과(오탐 해소), 편집 후 prettier 실행, `node_modules` 안 파일은 미실행. session_check 는 setup 재실행을 정확히 권했다.
- dev-toolkit 기존 에이전트 16개(architect·build-error-resolver·database-architect·database-optimizer·database-reviewer·doc-updater·java-build-resolver·java-pro·java-reviewer·legacy-modernizer·react-reviewer·security-reviewer·sql-pro·test-automator·typescript-reviewer·vue-reviewer)를 결함 심은 샘플로 호출: 모두 심은 결함 전부 검출, 쓰기 권한 있는 에이전트도 파일 수정 0.
- `/core:recall`(인덱스 → 파일, 가리키는 경로 존재 확인)·`/core:remember`(한 파일 한 사실 + 인덱스 한 줄; 시험 메모는 확인 후 삭제)·`/dev-toolkit:test-coverage` 실행. `/core:setup` 을 실제 설정에 적용(규칙 파일 3개 동기화, settings.json 무변경, 재실행 시 "이미 모두 적용").
- pre-merge-gate 를 dev.6 설치본으로 재실행: 에이전트 70개, NO-GO 판정, 새 미검증·병합 절이 리포트에 정상 표시.
- **[high] deliver 재시도 경로가 TypeError 로 죽음**: implement 가 일부 작업을 실패(partial)로 돌려주면 재시도 후 결과를 합치면서 개수(`done`)를 배열로 보고 `concat` 해 deliver 전체가 중단됐다(이전 실행은 실패 작업이 없어 이 경로를 안 탔다). 작업 id 로 병합하고 `done` 을 다시 센다. 목 런타임에서 설치본은 같은 오류로 실패, 수정본은 통과. 실제 재실행(에이전트 88개)에서 재시도 후 `partial` 로 정상 종료.
- **[medium] 보고서 파일 미작성 시 본문 보존 절차 누락**: 실제 재실행에서 워크플로 안의 에이전트가 REPORT.md 쓰기를 거부당했다("Subagents should return findings as text…"). 2차에서 넣은 작성 결과 계약대로 `reportPath: null`·`reportError`·본문을 돌려줬지만, 호출자가 본문을 저장하라는 안내가 없었다. sdlc `pipeline` 스킬에 "본문을 `<dir>/REPORT.md` 로 직접 저장" 절차를 넣었다.
- **[low] test-coverage 명령이 unittest·도구 미설치를 다루지 않음**: 탐지표에 pytest 만 있고 coverage 도구가 없을 때의 지침이 없었다. unittest 행과, 도구가 없으면 설치 전에 묻고 표준 라이브러리 `trace`(`--module`; `-m` 은 `--missing`)로 줄 커버리지를 재는 대안을 넣었다.
- 확인만 한 것: deliver 재실행에서 리뷰가 SQL 인젝션을 바인딩으로 고친 것이 설계의 "기존 함수 불변"(AC-008-3) 요구와 충돌해 테스트 1건이 실패했고, deliver 는 이를 `unresolvedHigh 1`·결정 필요로 보고했다(설계 산출물의 충돌, 워크플로 결함 아님).
- 검증 중 실수 기록: 워크플로 실행 중 셸 `cd` 로 주 작업 폴더를 두 번 잠깐 바꿨다. pre-merge-gate 검증 에이전트 1개가 "git 저장소가 아님"으로 diff 없이 판정했고(판정 결과는 유지), deliver 실행 중 act 저장소로 바뀐 동안의 변경은 없음을 확인했다.
- 버전: sdlc 0.6.1, dev-toolkit 0.12.2.

**배포 — core 0.5.2(2.1.0-dev.6).** core 는 2.1.0-dev.4 와 dev.5 에서 내용이 바뀌었는데 version 이 둘 다 0.5.1 이라, dev.4 를 받은 PC 는 dev.5 로 갱신해도 "이미 최신"으로 보고 format_on_edit 수정(npx → node 직접 실행)을 받지 못했다. core 를 0.5.2 로 올렸다. 재발 방지로 `release.py` 에 프리릴리스(dev·beta·rc) 검사를 추가했다. 같은 채널의 이전 시드 태그 이후 내용이 바뀐 플러그인이 version 을 그대로 두면 발행을 막는다(이전엔 ga 에서만 검사). 실제 dev.4→dev.5 이력에 대해 core 를 잡는 것을 확인.

**실동작 테스트 3차 — core 훅 3개와 스크립트가 있는 스킬 12개.** 훅은 실제 stdin 페이로드로, 스킬 스크립트는 격리 폴더에서 직접 실행했다. 가능한 곳은 스킬에 딸린 기존 테스트 스위트를 그대로 돌렸다(story-lifecycle 65/65, frontend-design-direction 6/6, frontend-slides export-pdf 2/2(네트워크 스텁), terminal-opener 25/27. 실패 2건은 frontmatter `metadata` 추가와 `agents/openai.yaml` 제외에 따른 의도한 차이다). 찾은 결함:
- **[high] guard_secrets 가 `.env`를 막지 않음**: `.env`·`.env.local`·`.env.production`, SSH 개인키 `id_ecdsa`·`id_dsa`, `.netrc` 쓰기가 통과했다. 패턴을 보강했다(예시본 `.env.example`·`.sample`·`.template` 은 통과, 공개키 `.pub` 통과).
- **[medium] guard_secrets 오탐**: 이름에 `credential`만 들어가면 막아 `CredentialService.java`·`credential_validator.py`·`credentials-guide.md` 같은 일반 코드·문서 편집이 차단됐다. 자격 증명 파일 형태(`credentials`, `*-credentials.json` 등)만 막도록 좁혔다. 3개 도구(Write·Edit·MultiEdit) × 30개 경로 + 잘못된 stdin 4종으로 확인.
- **[medium] format_on_edit 가 조용히 아무것도 안 함**: `npx --no-install prettier`는 현재 디렉터리의 node_modules 에서만 prettier 를 찾는데 cwd 를 지정하지 않아, 세션 폴더와 다른 하위 패키지·모노레포 파일은 설정과 prettier 가 있어도 포맷되지 않았다. prettier 가 설치된(없으면 설정이 있는) 상위 폴더에서 실행한다. 설정 파일 이름(`.prettierrc.toml`·`.mjs`·`.json5`·`prettier.config.mjs`·`.ts` 등)과 package.json `"prettier"` 키도 인식한다. 가짜 로컬 prettier 패키지로 확인.
- **[medium] session_check·setup 이 `CLAUDE_CONFIG_DIR`를 무시**: 둘 다 항상 `~/.claude`를 읽고 써서, 설정 폴더를 옮긴 환경에서는 Claude 가 읽지 않는 곳에 설정을 병합했다. `CLAUDE_CONFIG_DIR`가 있으면 그곳을 쓴다(setup `--home`은 테스트용으로 유지). 임시 폴더로 미리보기·적용 확인, 실제 `~/.claude` 무변경.
- **[medium] pypict `pict_helper.py`가 한국어 Windows 에서 전부 실패**: 인코딩 없이 `open()`해 한글 값이 든 설정·출력에서 generate·format·parse 3개 명령이 모두 cp949 디코드 오류로 실패했고, 실패해도 exit 0 이었다. UTF-8(BOM 허용) → 시스템 인코딩 순으로 읽고, 출력은 UTF-8, 오류는 exit 1, 끝의 빈 칸 보존, 값 속 `|` 이스케이프.
- **[medium] ios-icon-gen 이 실패를 성공으로 보고**: sips 변환이 실패하면(macOS 아님 등) 경고만 찍고 SVG 를 지운 뒤 없는 PNG 를 가리키는 `Contents.json`을 쓰고 exit 0 으로 끝났다. 다운로드 전에 sips 를 확인하고, PNG 가 실제로 생기지 않으면 SVG 를 남기고 exit 1. `python3`가 없으면 `python`으로 대체.
- **[medium] web-artifacts-builder 가 묻지 않고 전역 설치**: pnpm 이 없으면 `npm install -g pnpm`을 실행했고, 그것도 프로젝트 이름 확인보다 먼저라 인자 없이 불러도 시스템을 바꿨다. 이름 확인을 먼저 하고, pnpm 이 없으면 설치 방법을 안내하고 멈춘다.
- **[low] terminal-opener `--help`가 죽음**: 경로 치환이 JS 템플릿 리터럴 안의 사용법 문구까지 `${CLAUDE_PLUGIN_ROOT}`로 바꿔 ReferenceError 가 났다. 이스케이프했다. 같은 패턴을 다른 스크립트 전체에서 찾았으나 없음.
- **[low] skill-stocktake 스크립트 3개**: jq 가 없으면 `command not found`(scan)나 "stdin is not valid JSON"(save-results, 잘못된 원인)으로 실패했다. jq·node 사전 확인(exit 2)을 넣었다(rules-distill 과 같은 방식).
- **[low] frontend-slides 문서 누락**: 동봉 스크립트 `extract-pptx.py`·`export-pdf.sh`를 SKILL.md 가 언급하지 않았다. 사용법과, export-pdf 가 매 실행 Playwright 를 받고 처음엔 Chromium(100 MB+)을 내려받는다는 점·첫 실행 전 사용자 동의를 적었다.
- **[medium] 위 훅 수정에 대한 보안 검토 반영**(커밋 전 자동 보안 검토가 찾음): ① guard_secrets 가 Windows 경로 정규화로 우회될 수 있었다. `.env.`·`.env `·`.env::$DATA`·`id_rsa.`처럼 끝의 점·공백·대체 데이터 스트림을 붙이면 같은 파일이 열리는데 이름 검사는 통과했다. 이름을 정규화(스트림 접미사 제거, 끝의 점·공백 제거)한 뒤, 정규화 전·후 이름 중 하나라도 걸리면 막는다. 패턴을 좁히면서 생긴 회귀(`id_rsa.bak`·`id_ed25519_old`·`credentials.bak`·`my-credentials.txt` 통과)도 고쳤다. 키 이름은 접두사로, `credentials` 는 토큰으로 보고 코드·문서 확장자만 통과. ② format_on_edit 가 편집 파일 상위의 prettier 설치 폴더에서 npx 를 실행하므로, 받아 둔 저장소·의존성 트리 안의 파일을 편집하면 그 안의 `node_modules/.bin/prettier` 가 실행될 수 있었다. 실행 폴더와 편집 파일이 세션 작업 폴더 안이고 `node_modules` 밖일 때만 실행한다. 훅 테스트 156개(우회 이름 10종·공개키·작업 폴더 밖·node_modules 안·정상 대조군 포함) 통과. ③ (2.1.0-dev.4 발행 뒤 보안 검토가 추가로 찾음) Windows 에서 `npx`는 `.cmd` 셈이라 cmd.exe 가 인자를 다시 해석해, 공백 없는 파일 이름의 `&`·`|`가 명령으로 주입될 수 있었다. npx 대신 `node`로 `node_modules/prettier` 의 bin 진입점(패키지 폴더 안인지 확인)을 직접 실행한다(셸 없음). `&`가 든 파일 이름 테스트 포함 158개 통과.
- 확인만 한 것: story-lifecycle 원장(초기화·발급·전이 규칙·드리프트 재조정·충돌 주입 후 복구·경로 탈출 거부, 자체 33개 + 기존 65개), frontend-design-direction 증거 검사기(13개), council-multi-model 어댑터(동의 없으면 거부·입력 검증·codex 없음·빈 입력), terminal-opener 실행 계획(인자를 셸 문자열로 합치지 않음). 존재하지 않는 `--cwd`도 계획은 만드는데, 기존 테스트가 계획을 순수 함수로 보므로 그대로 뒀다.
- 의존성이 없어 실행 못 한 것: mcp-builder(`anthropic`·`mcp`), skill-comply(`pyyaml`+`claude` CLI), videodb(API 키·`videodb`), extract-pptx(`python-pptx`), skill-stocktake 본 동작(jq), web-artifacts-builder 본 동작(pnpm+네트워크), ios-icon-gen `generate_icons.swift`(macOS). 모두 문서에 필요 조건이 적혀 있고, 의존성이 없을 때 명확히 멈추는 것까지는 확인했다(파이썬 스크립트는 import 오류 traceback).

**실동작 테스트 2차 — 남은 워크플로 전부.** 결함을 심은 샘플 저장소(Python·SQLite + MariaDB 마이그레이션·MyBatis 매퍼·PG 스냅샷)에서 이전에 실제로 돌리지 않은 워크플로를 모두 실행했다: dev-toolkit `migration-readiness`(migration-verify·impact-analysis·db-diff 포함)·`onboard-pack`(codebase-map·sql-db-audit)·`pre-merge-gate`(review-changes·sql-db-audit·impact-analysis)·`design-approaches`·`test-coverage-boost`, sdlc `analyze`→`design`→`deliver`(implement·test·review·report). 에이전트 약 450개 실행, 오류 0. 찾은 결함:
- **[high] sql-db-audit 중복 폭증**: 파일마다 5개 차원(정확성·방언·PG 함정·최적화·스키마)이 같은 결함을 각자 보고해 2개 파일에 확정 22~26건(high 15~17, `LIMIT a,b` 한 결함이 최대 13회)이 나왔다. sdlc review 와 같은 **의미 중복 병합**을 넣었다(묶음이 모든 번호를 정확히 한 번씩 포함하지 않거나 실패하면 병합 안 함). 실제 재실행에서 13건(high 7), 심은 결함 모두 유지. migration-verify 에도 같은 병합을 넣었다.
- **[high] 없는 보고서 경로를 성공으로 보고**: sdlc `report`가 REPORT.md 쓰기가 거부돼도 `path`를 돌려줘, `deliver`가 존재하지 않는 `reportPath`로 completed 를 보고했다. analyze·design 이 쓰던 작성 결과 계약(`{written, path, bytes, reason}`, 다시 읽어 확인)을 report·implement·test·review 의 기록 단계에도 적용했다. 저장 안 되면 `path: null`과 `error`/`recordError`, report 는 본문을 반환값에 보존, deliver 는 `reportError`·`report`를 함께 돌려준다. 실제 재실행에서 written=true·파일 존재 확인.
- **[medium] 검증 단계가 지적을 조용히 버림(나머지 3개 워크플로)**: review-changes 에서 고친 것과 같은 결함이 sql-db-audit·migration-verify·impact-analysis 에 남아 있었다. 검증 에이전트 실패(null)·파일 읽기 실패(`unreadable`)를 오탐과 구분해 '미검증'으로 보존하고, 검증 프롬프트에 범위·수집 경로를 준다. 리포트는 미검증을 별도 절로 표시.
- **[medium] db-diff 가 자동 증가(identity) 소실을 못 잡음**: 스냅샷 계약에 자동 증가 필드가 없어 `orders.id` AUTO_INCREMENT → PG 일반 컬럼(컷오버 후 INSERT 실패)이 차이에서 빠졌다. 계약에 `identity`(`autoIncrement` 별칭 허용)를 추가하고 `identity_dropped`=high 로 결정적 계산. 실제 재실행에서 차이 9 → 10건(high 2 → 3).
- **[low] 리포트 본문 오염**: 리포트 에이전트가 드물게 도구 호출을 본문으로 흘렸다(`SubagentHandback({message: …})` + 꼬리말, 실제 관측). dev-toolkit 워크플로 11개의 최종 반환에 래퍼 제거를 넣었다(정상 본문은 그대로).
- 확인만 한 것: deliver 는 9개 작업 구현·테스트 39개 통과·리뷰 low 7건으로 정상 수렴, 기존 인젝션(기준선 커밋에 있던 줄)은 변경 범위 밖이라 리뷰 대상이 아님(정상). test-coverage-boost 는 기존 파일을 고치지 않고 새 테스트 3개 파일(29개)을 만들었고, 실패 2건은 심은 SQL 인젝션을 정확히 잡은 것. 목 런타임으로 병합 유효·무효·예외, null·unreadable 보존, 쓰기 거부 전파, identity 계산을 검증.
- 범위 밖: 외부 키·MCP 가 필요한 스킬, macOS·Linux 는 이번에도 실행하지 않았다. pre-merge-gate·deliver 는 설치본(dev.3)으로 돌려 하위 review-changes·review 는 이전 버전이었다(수정본은 따로 실제 실행).

**정밀 검증 3차.** 고친 것들이 실제 흐름에서 동작하는지 다시 돌려 봤다.
- review-changes 수정본을 실제 저장소(Swift·Python·Go 변경)에서 실행: 지난 실행에서 검증 단계가 버리던 `worker.go` high 4건이 모두 반박 검증을 통과해 리포트에 남음(확정 16건, 미검증 0).
- 격리 설정(`CLAUDE_CONFIG_DIR`)에 로컬 저장소를 디렉터리 마켓으로 붙여 설치: 로더가 센 스킬·에이전트 수가 18개 플러그인 모두 저장소와 일치(skills = 스킬 폴더 + commands). allinone 은 공식 마켓 의존(`pr-review-toolkit`)이라 공식 마켓이 없는 격리 환경에서는 로드에 실패한다(의도된 동작).
- 일회용 클론(push 차단)에서 `release.py --stage dev-beta --tag` → `promote.py dev-to-beta --run` 을 끝까지 실행: 새 skillcheck 게이트 통과(WARN 14, 공식 플러그인 조건부 언급), 버전 2.1.0-dev.4 → 2.1.0-beta.1 머지·커밋 정상, push 실패 시 종료 코드 1.
- **[low] orch-pipeline 에이전트 맵**: Review 행이 dev-toolkit 리뷰어 5개만 적고 있어, `sdlc:review`가 자동 라우팅하는 lang-toolkit·mobile 언어 리뷰어 14개를 추가했다.

**정밀 검증 2차.** 나머지 에이전트 16개(리뷰어 8·빌드 해결 8)를 결함을 심은 샘플·실제 형식의 빌드 오류 로그로 호출했다(23개 모두 검출·진단 정확, 쓰기 권한 있는 빌드 해결 에이전트도 '수정 금지' 지시 준수). sdlc `review`를 로컬 수정본으로 실제 저장소에서 실행해 Python·Go 변경이 `lang-toolkit:python-reviewer`·`go-reviewer`로 라우팅되는 것을 확인했다.
- **[high] sdlc review 중복 폭증**: 제네릭 4차원·전문 리뷰어·보안 레인이 같은 결함을 다른 제목·언어로 보고해, 30줄 변경에 확정 지적 51건(critical 10·high 22, 같은 SQL 인젝션 5회)이 나왔다. 키 dedup(`파일:줄:제목`) 뒤에 **의미 중복 병합** 단계를 추가했다. 에이전트가 같은 근본 결함을 번호로 묶고, 묶음이 모든 번호를 정확히 한 번씩 포함하지 않거나 실패하면 병합하지 않는다. 대표는 최고 severity·검증 통과 항목, `mergedCount`·`alsoReportedAs`로 출처 보존. 같은 실행에서 51 → 20건(critical 4·high 7), 심은 결함 9종 모두 유지.
- **[high] config-health 스킬이 act 에서 동작하지 않음**(기존 부채): 실행 스크립트 4개가 동봉되지 않았고 설치 안내가 외부 설치기를 전제로 했다. 스크립트(MIT, 표준 라이브러리만, 읽기 전용)를 스킬에 동봉하고 안내를 고쳤다. `--check`·`--pretool`·`--startup` 모두 이 PC에서 실행 확인.
- **[medium] docker-patterns**: act에 없는 `docker/plugin-setup/`을 전제로 한 하위 섹션 3개를 지웠다.
- skillcheck 런타임 마커에 '외부 설치기'(`npx ecc-universal install`·`ecc install --`·`docker/plugin-setup/`)를 추가했다. 수정 전 config-health 본문을 잡는 것을 확인했다.
- 점검만 한 것: 스킬 본문의 `${CLAUDE_PLUGIN_ROOT}/…` 경로 30개(예시 2개 외 모두 존재), 본문 속 `scripts/`·`references/` 경로, 트리거 문구 없는 description 19개(대부분 무엇을 하는지는 명확해 유지), 40KB 넘는 SKILL.md 없음.

**실동작 테스트에서 찾은 결함 수정.** 언어 리뷰어 6개·pytorch-build-resolver를 결함을 심은 샘플로 실제 호출(심은 결함 모두 검출), `review-changes`를 실제 저장소에서 실행, 동봉 스크립트를 실제 입력으로 실행했다.
- **[high] review-changes 검증 단계가 지적을 조용히 버림**: 리뷰어가 상대 경로(`worker.go`)로 보고하면 검증 에이전트가 파일을 못 찾아 real=false 로 판정해, 실제 critical 결함 6건이 리포트에서 사라졌다. 검증 프롬프트에 리뷰 범위와 분류 단계 경로를 넘기고, 판정 스키마에 `unreadable`을 추가해 파일을 못 연 지적·검증 에이전트 실패(null)는 '미검증'으로 보존한다(리포트에 별도 절, 미검증 high 가 있으면 PASS 아님). sdlc `review`의 반박 검증도 같은 `unreadable` 구분을 넣었다(dev-toolkit 0.12.1, sdlc 0.6.0에 포함).
- **[medium] Windows 한국어 콘솔(cp949)에서 스크립트가 죽음**: agent-self-evaluation `evaluate.py`(막대 문자 █ 출력에서 UnicodeEncodeError). 같은 위험이 있는 frontend-slides `extract-pptx.py`, mcp-builder `evaluation.py`와 함께 UTF-8 출력 설정을 넣었다.
- **[medium] rules-distill `scan-skills.sh`·`scan-rules.sh`**: jq 가 없으면 `command not found`를 반복하며 진행하던 것을, 시작 시 jq 를 확인해 안내 후 종료(코드 2)하게 했다.
- **[low] docs-governance `audit-docs.py`**: `python -I`(격리 모드)로 실행하면 같은 폴더 헬퍼 모듈을 못 찾던 것을 고쳤다.
- **[low] 에이전트 3개(ruby-reviewer, swift-reviewer, swift-build-resolver)에 외부 규칙 파일 참조**("see rules: swift/coding-style" 같은 문구)가 남아 있었다. 실제 호출한 swift-reviewer가 "규칙을 찾을 수 없다"고 보고해 발견. 지우고, skillcheck 런타임 마커에 '외부 규칙 파일'("see rules: 언어/…" 형태와 `rules/ecc/`)을 추가했다.
- 확인만 한 것: 스킬 본문의 `${CLAUDE_PLUGIN_ROOT}`가 로드 시 실제 설치 경로로 치환됨, story-lifecycle `ledger.js` init/status, terminal-opener `--detect`, yoruba 예제 테스트 6/6, docs-governance 감사(act 전체 통과).
- 버전: lang-toolkit 0.2.1, mobile 0.2.1, media-docs 0.1.1.

**전체 점검 후 정비(부채 해소).** dev 2.1.0-dev.3 기준 전수 점검에서 나온 결함과 기존 부채를 정리했다.
- **기존 외부 하네스 참조 부채 36건 → 0**(`skillcheck_baseline.json` 비움): core(config-gc·mcp-dependency-review·skill-scout·skill-stocktake), dev-toolkit(config-health의 delivery-gate 전제 → 일반 Stop 훅 게이트, contract-first, dashboard-builder, build-error-resolver·doc-updater·react·typescript·vue-reviewer의 외부 커맨드·규칙 경로), agentic(agent-introspection-debugging, agent-architecture-audit, benchmark-optimization-loop, blueprint의 외부 설치 안내, continuous-agent-loop의 NanoClaw·`/quality-gate`·`/harness-audit`, iterative-retrieval).
- `pypict` 스킬 name을 디렉터리와 같은 `pypict`로 바꿨다(이전 `pict-test-designer`). 호출 이름이 `/dev-toolkit:pypict`가 된다.
- **깨진 상대 링크 정리**: web-frontend i18n-sync(없는 `hooks/README.md`), pypict 3곳(`CONTRIBUTING.md`), dev-toolkit rules-payload java 3곳(없는 `common/*.md`), agentic benchmark-optimization-loop(다른 플러그인 스킬). skillcheck에 **상대 링크 검사**를 추가했다(코드 블록·인라인 코드 제외, 대상이 없으면 ERROR).
- **sdlc 0.6.0**: `review` 단계 2계층 전문 리뷰가 13개 언어 유형을 lang-toolkit·mobile 리뷰어로 보낸다(dev-toolkit `review-changes`와 같은 라우팅). 미설치면 기존처럼 1계층 제네릭 5차원이 커버한다.
- **문서**: 신규 플러그인 9개 README에 설치 명령과 스킬·에이전트 표(프론트매터에서 생성, `<!-- inventory -->` 블록), agentic README 신설, sdlc·dev-toolkit README에 추가 스킬 반영, overkill·recursive-research README 설치 줄. 루트·allinone README와 마켓 설명의 옛 수치(core 스킬 4→5, dev-toolkit 워크플로 10→11·스킬 48→62, agentic 12→41, 공식 플러그인 7→8종) 정정, allinone 설명에 agentic 추가.
- 프론트매터: 스킬 3개의 무의미한 `tools:` 키 삭제, overkill description을 1,024자 이하로 줄임(플래그 설명은 본문에 남김).
- 버전: core 0.5.2, dev-toolkit 0.12.2, agentic 0.4.1, sdlc 0.6.1, web-frontend 0.2.1, overkill 0.1.1, allinone 0.5.3.

**act 단독 동작.** 외부 저장소를 가리키던 플러그인을 정리했다. 공식 마켓(claude-plugins-official) 의존은 그대로 둔다.
- `overkill`·`recursive-research`: 외부 git 소스 대신 act 안의 `plugins/overkill`·`plugins/recursive-research`(MIT, LICENSE·NOTICE 포함)를 배포한다. recursive-research는 SKILL.md 최상위 `version`·`author`·`repository` 키를 `metadata`로 옮겼다.
- `design-for-ai`: 마켓에서 뺐다. 라이선스가 없어 act에 넣어 배포할 수 없다. `design-eng` 0.1.2 → 0.2.0은 이 의존을 없앴다(스킬 7종은 그대로).
- `allinone` 0.5.1 → 0.5.2: 설명만 바뀌었다(의존 목록은 같은 이름의 act 로컬 플러그인으로 이어진다).
- **기존 설치 환경**: 이미 design-for-ai를 설치했다면 그대로 남는다. 마켓 업데이트 후 더 이상 갱신되지 않으니 필요 없으면 `claude plugin uninstall design-for-ai@act`.

독립 동작 게이트와 새 플러그인 뼈대. 기존 플러그인의 동작은 바뀌지 않는다. 계획·결정은 `docs/skill-intake/DECISIONS.md`에 있다.
- `scripts/check_skills.py`(skillcheck) 추가: SKILL.md 프론트매터 규칙(name=디렉터리명·kebab-case, description 필수, 알 수 없는 키 경고)과, SKILL.md 본문·동봉 파일에 남은 **외부 하네스 전용 참조**(act에 없는 스킬·에이전트·커맨드, `~/.dsh`·hermes·nanoclaw·`/ck`·gateguard 같은 런타임)를 검사한다. `check_refs.py`는 워크플로 `.js`만 보므로 이 참조는 지금까지 검사되지 않았다. 공식 플러그인(feature-dev·pr-review-toolkit·hookify)에만 있는 이름은 WARN.
- 처음 돌렸을 때 기존 스킬 73개에서 ERROR 55건이 나왔다. 이 부채는 `scripts/skillcheck_baseline.json`에 기록하고 WARN으로 낮춰, 새로 생기는 ERROR만 막는다. 해소된 항목은 INFO로 알린다.
- `scripts/release.py`: 모든 단계에서 skillcheck를 실행한다. 베이스라인 밖 ERROR는 릴리스를 막고, WARN과 베이스라인 부채 건수는 경고로만 출력한다.
- skillcheck 보강(리뷰 반영): 린트 자체가 실패하거나 `ecc_refs.json`이 없으면 통과가 아니라 실패로 처리한다(fail closed). 경로·링크 안의 참조(`../name/SKILL.md`)와 문장 끝 커맨드(`/x.`)도 잡는다. `hermes` 마커는 외부 하네스 전용 형태로 좁혔다(React Native Hermes 엔진 오탐 방지). 런타임 마커의 베이스라인 키를 매칭 문구 대신 마커 종류로 바꿨다. 심볼릭 링크는 따라가지 않고, 2MB 이상 파일은 INFO로 알린다. `gen_ecc_refs.py`는 커밋하지 않은 변경이 있는 대조용 체크아웃을 거부한다.
- skillcheck가 `.lua`·`.rb`·`.bash`·`.zsh`·`.tsx`·`.jsx` 파일도 검사한다(video-editing에 동봉된 DaVinci Resolve Lua 설치 스크립트가 빠져 있었다).
- `scripts/gen_ecc_refs.py`·`scripts/ecc_refs.json`: 검사에 쓰는 외부 스킬·에이전트·커맨드 이름 목록. 분기마다 다시 대조할 때 새로 만든다.
- 신규 플러그인 9개 뼈대(`lang-toolkit`·`web-frontend`·`mobile`·`infra-devops`·`data-db`·`web3`·`ml`·`security`·`media-docs`, 각 0.1.0, MIT, NOTICE 포함). 아직 스킬이 없어 **마켓플레이스에는 등록하지 않았다**. 스킬을 넣을 때 등록한다. 모두 opt-in이며 allinone에 넣지 않는다.

Tier A 스킬 53개 추가.
- **신규 플러그인 3개를 마켓플레이스에 등록**(opt-in, allinone 미포함): `lang-toolkit` 0.1.0(언어·백엔드 프레임워크 스킬 40), `security` 0.1.0(스킬 5), `data-db` 0.1.0(스킬 2). 설치: `claude plugin install <이름>@act`.
- `dev-toolkit` 0.10.6 → 0.11.0: coding-standards, error-handling, content-hash-cache-pattern, latency-critical-systems, code-tour, terminal-opener 추가(스킬 48 → 54).
- 디커플링: 외부 규칙 파일(`rules/ecc/...`) 안내 삭제, `tdd-workflow` → `test-driven-development`, 아직 넣지 않은 스킬(`frontend-patterns`)은 web-frontend 플러그인 조건부 안내로, act에 없는 `council` 참조 삭제, 최상위 `origin:` → `metadata.origin`. terminal-opener는 Codex 메타 파일을 빼고 스크립트 경로를 `${CLAUDE_PLUGIN_ROOT}` 기준으로, 환경변수 `ECC_TERMINAL` → `TERMINAL_OPENER`로 바꿨다. 스킬별 변경은 각 플러그인 `ATTRIBUTION.md`에 있다.
- 기존 스킬의 외부 하네스 참조 부채 55 → 42건: 새로 들어온 `security-review`·`coding-standards`·`python-patterns`·`cpp-*`·`clickhouse-io`·`terminal-opener`가 core·dev-toolkit·agentic 스킬의 참조를 풀었다. 단, 이 스킬들은 opt-in 플러그인에 있어 설치하지 않으면 참조는 건너뛴다.

Tier A 62개와 네트워크 묶음 Tier B 3개 추가.
- **신규 플러그인 6개를 마켓플레이스에 등록**(opt-in, allinone 미포함): `web-frontend`(스킬 15), `mobile`(12), `infra-devops`(14), `web3`(5), `ml`(4), `media-docs`(3), 각 0.1.0.
- `agentic` 0.3.0 → 0.4.0: agentic-engineering, ai-first-engineering, agent-eval, eval-harness, recursive-decision-ledger, regex-vs-llm-structured-text, token-budget-advisor, data-scraper-agent, agent-payment-x402, santa-method(스킬 12 → 22).
- `sdlc` 0.4.1 → 0.5.0: production-audit, search-first.
- agentic·sdlc는 allinone에 포함되므로 allinone 설치에 스킬 12개가 늘어난다(앞 묶음의 dev-toolkit 6개 포함 누적 18개).
- infra-devops: Tier B로 분류했던 `cisco-ios-patterns`·`network-config-validation`·`network-interface-health`를 이번 묶음으로 당겼다. 네트워크 스킬들이 서로 참조해 따로 두면 참조를 지웠다 되살려야 했다. 외부 에이전트 참조만 지웠다.
- **`remotion-video-creation`은 제외했다**: 라이선스가 없어 재배포할 근거가 없다.
- `angular-developer`에 맞춰 web-frontend THIRD_PARTY_NOTICES에 해당 라이선스(MIT) 고지를 추가했다.
- 디커플링: `tdd-workflow`·`verification-loop` → act 이름, 외부 규칙 파일(`rules/dart/`) 안내 삭제, 외부 하네스의 관련 스킬·영상 도구 묶음을 가리키던 표현 정리, 아직 넣지 않은 스킬(`mle-workflow`·`context-budget`)과 제외 스킬(`prompt-optimizer`·`content-engine`·Continuous Learning v2) 참조 정리, motion-* 등의 비표준 최상위 키를 `metadata`로. 스킬별 변경은 각 플러그인 `ATTRIBUTION.md`에 있다(sdlc는 새로 추가).
- 동봉 스크립트 중 네트워크를 쓰는 것: ios-icon-gen(`api.iconify.design`), frontend-slides PDF 내보내기(임시 폴더에 playwright 설치). 각 ATTRIBUTION에 적었다.
- ios-icon-gen 보안 수정: 미리보기 파일을 예측 가능한 `/tmp` 경로 대신 `mktemp -d` 개인 폴더에 쓰고(심볼릭 링크 공격 방지), 기본 출력을 `./icons`로, 경로·URL에 들어가는 입력(아이콘 ID·에셋 이름·색·크기)을 검증한다.

Tier B 45개 추가(외부 에이전트·커맨드·런타임 참조를 고쳐 넣음).
- `agentic` +19 (스킬 41), `sdlc` +15 (스킬 18), `web-frontend` +7 (22), `lang-toolkit` +3 (43), `infra-devops` +1 (15), `ml` +1 (5). 플러그인 버전은 앞 묶음에서 올린 값(미릴리스)을 유지한다.
- **orch-* 6개**를 act sdlc 파이프라인 위에 다시 썼다: 조사→`sdlc:analyze`, 계획→`sdlc:design`, TDD 구현→`sdlc:implement`+`sdlc:test`, 리뷰→`sdlc:review`, 커밋→`sdlc:report`+게이트(act는 자동 커밋하지 않음).
- **opensource-pipeline**: 공개 전 비밀값·개인정보 정리 절차(MIT)를 `references/*-protocol.md`에 두고 각 단계 서브에이전트가 먼저 읽게 했다.
- **보안 수정**: skill-comply 러너가 시나리오 에이전트에 호스트 환경변수 전체와 무제한 Bash를 넘기던 것을 허용목록 환경변수·범위 제한 Bash·네트워크 도구 차단으로 바꿨다. 셋업 명령 검사에서 `tar --file=host:…`(원격 셸)와 sandbox에 심은 `.npmrc`·`package.json`(git·URL·file 의존성)·lockfile로 `npm install`이 다른 코드를 가져오거나 실행하는 경로도 막았다. docs-governance 감사 스크립트는 대상 저장소의 git 설정이 헬퍼를 실행하지 못하게 했다.
- **C로 재분류해 제외**: `plan-canvas`·`ui-canvas`(act에 없는 캔버스 서버 스크립트가 있어야 동작).
- **제외**: `roundhouse-x402`(외부 서비스로 실제 자금(Base 메인넷 USDC) 결제를 안내하는 업체 작성 스킬).
- 디커플링 세부는 각 플러그인 `ATTRIBUTION.md`에 있다.

외부 MCP·API가 필요한 Tier B 15개 추가.
- `dev-toolkit` +8 (스킬 62): api-connector-builder, codehealth-mcp, web-research-mcp, exa-search, jira-integration, knowledge-ops, mailtrap-email-integration, plankton-code-quality.
- `media-docs` +6 (9): fal-ai-media, videodb, video-editing, nutrient-document-processing, google-workspace-ops, blender-motion-state-inspection.
- `security` +1 (6): security-scan(AgentShield CLI).
- 외부 의존 스킬은 제목 아래 `> **Requires:**` 줄에 필요한 MCP·API 키·도구와, 데이터가 외부 서비스로 나가는지를 적었다.
- dev-toolkit은 allinone에 포함되므로 allinone 설치에 스킬 8개가 더 늘어난다(누적 26개). 이 스킬들은 MCP·키가 없으면 동작하지 않고 그 사실을 알리도록 썼다.

## [2.0.1] - 2026-11-27

문서 정리만 했다. 플러그인 버전은 그대로다.
- README를 설치하는 사람 기준으로 정리했다(설치, 채널, 채널별 안정성, 플러그인). 릴리스·승격 명령과 태그 규칙은 `RELEASE.md`로 옮겼다.
- 제목 표기를 `ACT : Agentic Claude Toolkit`으로 통일했다(README, 마켓 설명).
- 채널 설명에서 다른 회사 OS 출시 단계에 빗댄 표현을 없애고, 단계 이름을 개발자 베타·공개 베타·RC·정식·긴급 보안 핫픽스로 정리했다.

## [2.0.0] - 2026-11-27

**저장소·마켓플레이스 이름 변경과 공개 전환.** `myjun0731/claude-pro` → `myjun0731/act`(ACT, Agentic Claude Toolkit), 마켓 이름 `claude-pro` → `act`.

**호환성이 깨지는 변경**: 플러그인 설치 ID가 `<플러그인>@claude-pro`에서 `<플러그인>@act`로 바뀐다. 이미 설치한 환경은 다시 등록해야 한다.
```
claude plugin marketplace remove claude-pro
claude plugin marketplace add myjun0731/act
claude plugin install allinone@act
```
- GitHub이 옛 저장소 주소를 새 주소로 넘겨 주지만, 마켓 이름이 바뀌었으므로 다시 등록해야 업데이트를 받는다.

공개 전 정리:
- 문서·워크플로 설명에서 특정 회사·제품·고객사 표현을 중립 표현으로 바꿨다(예: 도메인 플러그인, 외부 DB 조회 도구, 운영 원본 대조). 동작은 바뀌지 않는다.
- `core` 0.4.0 → 0.5.0: `settings/base.json`의 `payloadMarketplaces` 기본값을 비웠다. settings·rules 조각을 받아들일 다른 마켓플레이스는 이제 PC별 환경변수 `CORE_PAYLOAD_MARKETPLACES`(쉼표 구분)로 지정한다. 공개 기본값이 특정 이름의 마켓을 신뢰하면, 같은 이름으로 마켓을 등록한 누구든 권한 설정을 주입할 수 있기 때문이다.
- 이름 변경에 따라 README가 바뀐 플러그인의 버전을 올렸다: `allinone` 0.5.1, `design-eng` 0.1.2, `dev-toolkit` 0.10.6(워크플로 설명 포함), `obsidian` 0.1.3.
- `scripts/release.py`·`promote.py`: 태그 메시지, Release 제목, 설치 안내를 새 이름으로 바꿨다.

## [1.12.1] - 2026-11-27

긴급 포인트 릴리스. `sdlc` 0.4.0 설계 단계가 항상 실패하던 결함을 고친다(결함 리포트 `docs/defects/sdlc-0.4.0-design-writer-readonly.md`).

`sdlc` 0.4.0 → 0.4.1
- **[high] design 작성 에이전트가 설계서를 쓰지 못함**: `design.js` 작성 단계가 `dev-toolkit:architect`(tools: Read·Grep·Glob)를 지정해 `02-design.rN.md`를 한 번도 쓰지 못했다. 그런데도 실패 문장이 반환되면 성공으로 처리돼, 심사 패널이 없는 파일에 0~5점을 주고 `maxRounds`/`patience`까지 비용만 썼다. 이제 작성은 `agentType`을 지정하지 않는다(general-purpose, 쓰기 도구 있음). architect는 읽기 전용인 **접근안** 단계로 옮겼다. 미설치나 오류가 나면 제네릭 에이전트로 이어서 실행한다.
- **작성 결과 검증**(analyze·design): 작성 에이전트는 파일을 쓴 뒤 다시 읽어 확인하고 schema `{ written, path, bytes, reason }`로 반환한다. `written=true`가 아니면 심사 없이 즉시 `stopReason:"error"`로 멈추고, 원인을 새 `error` 필드에 담아 반환한다.
- **심사 전 차단**(analyze·design): 심사자가 과반수로 `targetMissing`(대상 파일 없음/빈 파일)을 보고하면 0점으로 루프를 계속 돌지 않고 `error`로 끝낸다.
- `/sdlc:pipeline`: `stopReason:"error"`이면 재시도 전에 `error`를 사용자에게 보여 준다.

`scripts/check_refs.py`: **쓰기 능력 검사**(ERROR)를 추가했다. 프롬프트가 파일 쓰기(`에 쓰고`·`저장하라`·`덮어쓰기` 등)를 요구하는 `agent()` 호출에 `agentType`이 지정돼 있고, 그 에이전트 frontmatter `tools`에 쓰기 도구(Write·Edit·Bash 등)가 없으면 실패한다. `release.py`가 모든 단계에서 실행하므로 릴리스가 막힌다. 0.4.0 `design.js`는 이 검사에서 ERROR로 잡힌다.

검증: 모의 런타임으로 analyze·design 각 4개 시나리오(정상 통과, `written=false`, 0.4.0식 실패 문자열 반환, 심사 `targetMissing`)를 돌려 8/8 통과. 실패 시나리오에서는 심사 호출 0회(대상 없음 시나리오는 1회 심사 후 중단). 워크플로 7종 구문 검사 통과.

## [1.12.0] - 2026-11-25

`dev-toolkit` 0.10.2 → 0.10.3: 새 동적 워크플로 `db-diff` 추가(동적 워크플로 10 → 11).
- `/dev-toolkit:db-diff` — 2개 이상 DB의 정규 스키마 스냅샷(계약)의 구조 차이를 **결정적으로 계산**하고, 에이전트가 이관 심각도·방언 함정을 분류해 심각도순 이관 리포트+ADR로 합친다. **DB에 직접 접속하지 않는다**(스냅샷 없으면 읽기 전용 조회 지시서 출력 → 외부 DB 조회 도구로 떠서 재투입). 실제 접속 어댑터는 도메인 플러그인이 맡는다.
  - 설계는 `dev-toolkit:design-approaches` 워크플로로 생성(`docs/design/db-diff.md`). 1차(스키마·방언 diff) → 2차(data_profile opt-in: 값 없는 집계 계약으로 행수·NULL비율·distinct 차이).
  - 보안(security-guidance 리뷰 4건 반영): 허용목록 투영(계약 외 필드 폐기), 간접 프롬프트 주입 방어(신뢰불가 데이터 delimit 블록·구분자 위조 방지·라벨 strict charset), 집계 계약은 실제 값·min/max·샘플 미반입.
  - 완전성: 적대적 verify 대신 **결정적 계산 + 백필**(스모크에서 verify가 진짜 차이를 삭제하는 역효과 확인 후 재설계). 방언 등가 노이즈는 삭제 않고 low "방언 등가"로 표시.
  - `migration-readiness` 리프에 합류(복합 args로 스냅샷 제공 시 실제 비교).
- 오케스트레이터 3종(`pre-merge-gate`·`migration-readiness`·`onboard-pack`) 리프 결과를 신뢰불가 데이터 가드로 일괄 하드닝(간접 프롬프트 주입 방지).

`dev-toolkit` 0.10.3 → 0.10.4: 워크플로 토큰 최적화 2차(모델 라우팅). fork-3의 `effort:low`(1차)에 이어 **per-agent `model` 라우팅**을 전 워크플로에 도입.
- **원칙**: `agentType` 디스패치 에이전트(리뷰어·architect·DB·test-automator·java-build-resolver 등 — 실제 지적/설계를 하는 단계)는 **세션 모델(opus) 유지**. 제네릭 저부가 단계만 하향.
  - 수집·분류·구획·스코프(기계) → `haiku`+`effort:low`
  - 채점(design-approaches 렌즈) → `haiku`+`effort:low`, **4렌즈를 접근안당 1호출로 배칭(렌즈 호출 12 → 3)**
  - 검증(반박) → `sonnet`+`effort:low`
  - 제네릭 리포트/합성(agentType 없음) → `sonnet`
- **보존**: 발견/탐색 제네릭 단계(impact 스위프, migration 차원·완전성, sql 방언·함정, db-diff 결정적 계산·분류)는 opus 유지 — 품질 핵심. `pre-merge-gate`의 GO/NO-GO 판정도 opus 유지(병합 차단 결정이라 오판 회피).
- 효과: 최대 소비처 design-approaches의 채점 12호출→3, review/sql/migration의 무한 팬아웃 검증을 sonnet로. 리뷰 품질 저하 없이 토큰 절감.

`dev-toolkit` 0.10.4 → 0.10.5: 스모크 실측 기반 채점 모델 교정. design-approaches를 실행해보니(7에이전트·410k 토큰, 1.24M 대비 ~67%↓) **haiku 배칭 채점이 3회 중 2회 실패**(렌즈 환각 'smoke_probe', 빈 결과)해 순위가 채점 실패의 산물이 됨.
- 채점 모델 `haiku` → `sonnet`(배칭은 유지 — 여전히 opus×12 대비 큰 절감). 다렌즈 1~5점 매핑은 추출이 아니라 판정 작업이라 haiku엔 부적합.
- 환각 방어: 프롬프트에 "주어진 렌즈 키만 사용·새 기준 금지" 명시 + 집계 시 알려진 LENSES 키의 점수만 반영(환각 렌즈·결측 배제). 수집·분류 등 순수 추출 단계는 haiku 유지(판정 아님).

새 플러그인 `sdlc` 0.1.0을 추가했다. 분석 → 설계 → 구현 → 테스트 → 리뷰 → 완료 보고서를 동적 워크플로 단위로 잇는다.
- `/sdlc:pipeline` 스킬: 진행 규약. 분석·설계는 **사용자 관문**(품질 루프 후 승인), 설계 승인 뒤 구현·테스트·리뷰·보고서는 Claude가 묻지 않고 게이트 규칙에 따라 호출. 산출물·재개 상태는 대상 레포 `.sdlc/<slug>/`.
- 워크플로 7종: `analyze`·`design`(품질 루프), `implement`(의존·파일 비중첩 웨이브 병렬 구현 + 빌드 수정), `test`(AC→TC 작성, 실행↔수정 루프, `verify` 모드), `review`(5차원 리뷰 → 반박 검증 → 확정 지적 수정·재테스트), `report`(요구 추적 매트릭스), `deliver`(오케스트레이터: implement → test↔review 최대 N사이클 → report).
- 품질 루프: 심사 패널(관점별 독립 채점, 기준별 0~100) 가중 평균이 `target` 이상이고, 모든 기준이 `floor` 이상이며, `mustHave` 과반을 충족할 때 통과한다. 미달이면 최고본에서 약한 기준부터 보강 반복, `patience` 연속 무개선 시 정체 종료, `maxRounds` 상한. 수준 프리셋 standard 75/60 · high 85/70 · strict 92/80.
- `deliver.js` 는 `LEAVES` 배열로 리프를 선언해 `scripts/check_refs.py` 가 `sdlc:<리프>` 참조를 검증한다.
- `allinone` 0.4.1 → 0.5.0: 의존성에 `sdlc` 추가. 기존 설치는 `claude plugin install sdlc@claude-pro` 로 따로 설치.

`sdlc` 0.1.0 → 0.2.0: dev-toolkit 전문 에이전트/스킬 연계(구현 전 `design-approaches` 워크플로로 접근안 비교·검증 → risk-minimal 안 채택).
- **전문성 주입 이원화**: 페르소나=`agentType`(설치 안전·ERROR급 검증), 방법론·지식=소프트 스킬참조("있으면 적용"). 반박검증·심사 패널·종료 가드는 제네릭 유지(독립 평가자 보존).
- `review` 2계층화: 1계층=제네릭 5차원(설계준수·요구추적은 제네릭 전담 — dev-toolkit 리뷰어는 설계서/AC 모름), 2계층=변경 파일 유형별 전문 리뷰어(java-reviewer·sql-pro·typescript/react/vue-reviewer·database-architect) + `security-reviewer` **보안 상시 레인**(유형 무관 전 변경 1회). 전 디스패치 try/catch → 미설치·오류 시 제네릭으로 완주. findings에 `dim` 부여(5차원 투영).
- `test`→`test-automator`, `implement` 빌드수정→`build-error-resolver`, `design`→`architect`; 각 단계에 test-driven-development·systematic-debugging·설계 스킬 소프트 참조.
- `plugin.json`에 `dependencies: ["dev-toolkit"]` 선언(allinone 번들 전제, 단독 설치 시 자동 동반). 심사 패널·qualityLoop·종료 가드는 불변.

`scripts/check_refs.py`: **선언된 의존성 인식**을 추가했다. 플러그인이 `dependencies`로 선언한 다른 로컬 플러그인의 스킬을 프롬프트에서 참조하면 더는 WARN이 아니다(동반 설치 보장). sdlc의 dev-toolkit 소프트 스킬 참조 9건이 WARN 0으로 정리(rc/ga strict 통과). 의존성 미선언 cross-plugin 스킬 참조만 WARN 유지.

`sdlc` 0.2.1: 연계 review 스모크(32에이전트)가 포착한 pre-existing 버그 수정.
- `review`: ① 범위 수집 에이전트 실패(null)를 "변경 없음(PASS)"과 구분한다. 실패 시 `blocked`+`unresolvedHigh:1`로 게이트가 미해결 취급(거짓 PASS 방지). ② 반박검증 에이전트 실패 시 critical/high 지적을 조용히 폐기하지 않고 "미검증 보존"으로 남김(제네릭·전문 레인 양쪽).
- `deliver`: `maxCycles`를 최소 1로 클램프(0/음수면 검증 사이클 생략→거짓 completed). 빌드는 통과하나 작업 실패가 남으면 `partial` 반영.
- `test`: 실패 그룹화가 겹치는 그룹을 전부 병합(첫 그룹만 합쳐 병렬 수정이 같은 파일을 동시에 건드리던 문제 수정).
- `analyze`: 확정본 복사 에이전트 실패 시 없는 FINAL 경로를 성공으로 반환하지 않고 라운드 본 경로로 폴백.
- 남은 지적(review 수정완료 title 일치, analyze mustHave 정확일치, test 계획 실패 시 기존 테스트만으로 통과)은 후속 과제.

`sdlc` 0.2.2: 남은 후속 지적 3건 수정.
- `review`: 수정 완료 판정을 title 문자열 일치 대신 **번호(n) 기반 매칭**으로 바꿨다. 에이전트가 title을 바꿔 적어도 fixed 판정이 어긋나지 않음(출력 title은 원본 보존).
- `analyze`·`design` qualityLoop: mustHave 판정을 **정규화 후 부분일치**로(심사자 패러프레이즈 허용), 아무도 판정 못 한 항목은 통과를 막지 않고 '불명' 표기(정확 불일치로 영원히 미통과 되던 문제 방지).
- `test`: full 모드에서 테스트 계획 실패 시 `planFailed` 플래그·경고 로그(새 테스트 없이 기존 테스트만으로 passed가 되는 상황을 가시화).

`sdlc` 0.2.3: 스모크 low 지적 + 수정 중 드러난 잔여 약점 정리(견고성).
- **프로토타입 오염 방지**: 에이전트 반환 key 로 인덱싱하던 plain object를 `Object.create(null)`로 바꿨다(qualityLoop `per`/`gaps`(analyze·design), review `byType`/`byFile`, test `byFile`). `constructor`/`__proto__` 등이 와도 `.push` TypeError·루프 중단 없음.
- `review`: 제네릭·전문/보안 반박검증을 **단일 `verifyFinding()` 헬퍼**로 통합(복제 제거, 한쪽만 고쳐 어긋날 위험 제거). dedup 키의 title 을 정규화(소문자·공백/구두점 제거 후 30자)해 레인 간 유사 중복을 더 묶음.
- `test`: 실행 에이전트 실패(run=null)를 `stopReason='run-error'`로(이전엔 'maxFixRounds'로 원인 가림, analyze/design의 'error'와 일관).
- `deliver`: 게이트 `clean` 조건에 `!test.planFailed`를 추가했다. 계획 실패로 새 테스트가 없으면 기존 테스트 통과만으로 통과시키지 않음.

`sdlc` 0.3.0: 토큰 비용 최적화(모델 라우팅). dev-toolkit과 같은 원칙으로, 실질 작업은 강한 모델에 두고 부가가치가 낮은 단계만 내렸다. review 스모크가 2.9M까지 가던 비용을 줄인다(실측은 아래 0.3.1 항목: 2.06M·-29%·4.7배, 무거운 단계가 cheaper 모델로 이동해 실비용은 더 큰 절감).
- **유지(기본 모델)**: agentType 전문가(각자 설정)·구현 에이전트(코드 작성)·수정 에이전트(코드 수정).
- **sonnet**: 심사 패널 judges(채점·근거검증 — haiku는 환각으로 부적합), 제네릭 리뷰어(verify가 오탐 거름), 반박검증, 조사, test plan/run, report·record 작성, design 작업목록 추출(확정).
- **haiku**: 순수 기계(scope·load·분류, analyze 확정본 복사). design의 확정(tasks 추출)은 판정이라 sonnet.
- 최대 절감처: analyze/design judges(라운드 곱셈)와 review 제네릭 4차원+verify+report.

`sdlc` 0.3.1: 최적화 스모크(25에이전트·2.06M, 직전 2.9M 대비 -29%·4.7배 빠름)가 포착한 버그 2종.
- `review`: dedup 키의 title 정규화가 `/\W/`로 **한글을 전부 지워**(한글=비단어문자) 한글 제목이 빈 문자열이 되면 서로 다른 지적이 하나로 합쳐지던 회귀(dev.7 도입분) → 공백만 제거하고 글자 보존.
- `test`: full 모드에서 실행된 테스트가 0건인데 `passed=true`로 보고되던 '빈 통과' → full 모드 0건은 통과로 보지 않음.

`sdlc` 0.3.2: 최적화 스모크 low 지적 9건 정리.
- `design`: 확정본 복사+추출 에이전트 실패 시 없는 FINAL 대신 라운드 본 경로 반환(analyze.js의 dev.6 수정과 짝 — 놓쳤던 쌍둥이).
- `review`: verify에 `effort:'low'` 추가(dev-toolkit 관례 일치·추가 절감). 수정 그룹핑을 **경로 정규화**(`./foo` vs `foo`) 후 묶어 같은 파일 병렬 수정 충돌 방지(implement·test 그룹핑도 동일 적용).
- `test`: 작성 실패한 테스트 파일을 `testFiles`에서 제외.
- `analyze`·`design` qualityLoop: 심사자가 판정 못 한(투표 0) 필수 항목을 gapText에 "판정 불가(통과엔 미반영)"로 **노출**(무음 통과 가시화).
- 문서: README 플러그인 표 버전 동기화, CHANGELOG 절감 실측·haiku/sonnet 서술 정합.

`sdlc` 0.4.0: dev-toolkit **풀 워크플로** 깊은 연계(에이전트에 더해 완성 워크플로 재사용). `design-approaches`로 검증한 "가장 깊은 안전 층 3층 배치".
- **deliver 보강 phase(opt-in `augment:true`)**: test↔review 수렴 뒤 1회, dev-toolkit **리프 워크플로**(impact-analysis; SQL/매퍼면 sql-db-audit; 이관이면 migration-verify; `coverage:true`면 test-coverage-boost)를 1단 형제로 호출해 **report "보강 분석" 절**로 싣는다. 변경셋 유형으로 조건 디스패치. 결과는 **게이트에 미반영**(결정성 보존 — 자율 사이클 판정은 sdlc 리프 구조화 반환만). 오케스트레이터 호출 금지(2단 중첩).
- **세션/스킬 층**(`/sdlc:pipeline`): 분석 전 `codebase-map`·이관 `migration-readiness`·병합 전 `pre-merge-gate` 등 **오케스트레이터까지** 호출 가능(중첩 제한 없음). SKILL.md에 선·후행 단계 명시.
- `review-changes`는 deliver에 미투입(sdlc:review와 같은 리뷰어·diff 중복 = 순손실).
- 보강 마크다운은 외부 코드/DB 파생 신뢰불가라 가드(delimit·`<>` 이스케이프)로 report에 투입.

`scripts/check_refs.py`: 워크플로 참조 검증 강화. **대상이 오케스트레이터(workflow() 호출)면 ERROR**(workflow()로 부르면 그 자식이 또 workflow()를 불러 2단 중첩 런타임 throw). 템플릿 `workflow(\`ns:${}\`)` 크로스곱 추정은 다중 네임스페이스 오탐을 막기 위해 미해석을 ERROR로 보지 않고(리터럴만 엄격) 해석되는 오케스트레이터만 잡는다.

`dev-toolkit` db-diff: 완전성·견고성 보강(rc 승격 전 런타임 리뷰가 포착한 high 1·medium 1 수정).
- [high] 룩업 맵을 `Object.create(null)`로(`byName`·`diffNames`) — `__proto__`·`constructor`·`toString`·`hasOwnProperty` 이름의 테이블·컬럼·인덱스가 상속 프로퍼티 오탐·프로토타입 변조로 조용히 누락되던 문제 수정(결정적 완전성이 계약이고 입력이 신뢰불가 외부 DB라 중요).
- [medium] 투영만 하고 비교하지 않던 diff 추가: 같은 이름 인덱스의 **unique·컬럼 변경**, **FK 존재**(이름 없어 columns→refTable 시그니처로), **제약 존재·kind/expr 변경**. 이관 핵심인 UNIQUE 해제·FK/CHECK 삭제를 놓치던 공백 보강.
- 합성 테스트(프로토타입 이름 + FK/인덱스/제약 시나리오) 7/7 통과.

`sdlc` analyze·design·report·review: rc 승격 전 2차 검증(런타임 리뷰 50에이전트, high 0·medium 6·low 3) 포착 결함 중 명확·안전한 것 수정.
- [medium] analyze·design qualityLoop의 `LEVELS[q.level]`가 프로토타입 키(`constructor`·`toString`·`__proto__`)를 통과시켜 lv=함수 → `|| LEVELS.high` 폴백 미동작 → target/floor undefined → `score >= target` 영구 false로 루프가 영원히 미통과하던 문제 → `Object.create(null)`(폴백 테스트 8/8).
- [medium] report의 outcome/history 프롬프트 JSON에 이스케이프·길이제한·객체검사가 없던 것 → `<>` 무력화·12000자 상한·outcome 객체 가드(간접 프롬프트 주입·비대화·문자열 outcome의 문자인덱스 펼침 방지).
- [medium] review의 차원·보안·전문·분류 에이전트가 throw 아닌 null 반환 시 '커버 공백'이 '지적 없음'으로 조용히 처리되던 것 → null 결과 경고 로그(관측성). 게이트(unresolvedHigh) 반영은 후속 과제.
- 2차 재설계로 나머지도 해결(게이트/매칭 로직 테스트 11/11):
  - mustHave: 심사자 판정을 **번호 기반 매칭**으로 전환(부분일치 'API'↔'API 인증' 오매칭 제거, 번호 없으면 정규화 정확일치 폴백). **'미평가=자동통과' 구멍 제거**: 평가된 항목이 과반 미충족이면 차단, 필수항목이 있는데 절반 넘게 미평가면 '심사 누락'으로 차단, 미평가가 소수일 때만 허용(정확불일치로 영원히 미통과하던 회귀는 회피).
  - review: 차원·보안 리뷰 에이전트가 null(미실행) 반환 시 `laneFailures`로 모아 `unresolvedHigh`에 가산(실패 레인을 '지적 없음'으로 두지 않아 거짓 PASS 방지). dedup 키에 경로표기 정규화 적용(주석/코드 정합).
  - implement: `only`-필터 후 빈 작업을 빈 빌드/기록으로 흘리지 않도록 재검사·미존재 id 보고, `normPath`를 실제 경로 정규화(`..`·`.`·중복슬래시 해소)로 재설계.

`sdlc` review·deliver·analyze·design: 최종 pre-merge-gate(오케스트레이터, 91에이전트 → NO-GO) 포착 결함 수정. 거짓 PASS 연쇄와 2차 재설계 자체 버그다.
- [P0·거짓 PASS 연쇄] review 의 `fixedTitles`/`unresolved` 매칭 키가 `file:title`(line 누락)이라 dedup 키(`file:line:title`)와 불일치 → 같은 파일·제목·다른 line 2건 중 1건만 고쳐도 둘 다 fixed 로 과소집계 → `unresolvedHigh=0` 거짓 clean → `deliver` 거짓 `completed` 로 전파되던 교차모듈 결함. 키를 `file:line:title`(경로정규화)로 통일하고 수정 결과에 `line` 보존. `unresolvedHigh` 에 재테스트 실패(`testsPass===false`)도 가산.
- [P1·자체 버그] mustHave 번호 매칭을 `/^\d+$/`(순수 숫자)로 한정했다. 2차 재설계의 `parseInt` 가 '2FA 지원' 류를 2번으로 오매칭하던 것 수정(번호는 유지, 텍스트는 정확일치). `deliver` 의 `testCmd: undefined` 가 leaf 의 `Object.assign` 으로 호출자 `A.testCmd` 를 덮던 것 → 값 있을 때만 키 포함. 검증 실패(미검증) 지적은 자동 코드수정 대상에서 제외(미해결 집계엔 유지).
- 로직 테스트 5/5(+이전 11/11·8/8). 남은 P2(저위험): catch `e.message` 로깅, `dir` 경로검증, `crit` null-proto, `maxBuildFixes` clamp, test 기록 실패 플래그 등.

`sdlc` review·analyze·design·deliver: 게이트 재실행(NO-GO, high 3→1)이 남긴 집계 엣지케이스 수렴 수정.
- review: ① 재테스트 null(에이전트 실패)도 수정 시도가 있었으면 `unresolvedHigh` 가산(이전엔 `passed===false`만 봐 null 경로가 뚫림). ② 보안 레인 `catch`(throw)도 null 경로처럼 `laneFailures` 반영(보안 커버 공백 은폐 제거). ③ dedup 을 Map 기반으로 바꿔 충돌 시 '최고 severity' 유지(dedup 이 정렬보다 먼저라 같은 키의 high 가 medium 사본에 버려져 과소집계되던 것 제거).
- analyze·design `resolveQuality`: criteria 에 null/숫자 등 비정상 요소가 와도 TypeError 없이 수용, key 중복 제거, weight 양수·target/floor 0~100 클램프.
- deliver: 사이클 한도 blocker 가 구현단계 partial blocker 를 덮지 않고 누적. `plugins/sdlc/README.md` mustHave 설명을 현재 동작(번호매칭·정확일치·과반미평가 차단)으로 정정.
- 로직 테스트 9/9.

`sdlc` test·review: 게이트 3라운드(조건부 GO, high 0)가 남긴 확정 결함 수정: 테스트 파일 키 경로 미정규화.
- `test.js`: 작성 단계 `byFile` 키가 `u.testFile` 원문이라 `./a`·`a`·`a/../b` 가 서로 다른 키 → 같은 파일을 병렬로 쓰는 에이전트가 둘 생길 여지. `normPath`(`..`·`.`·중복슬래시 실제 해소) 적용 + 빈/undefined `testFile` 단위 제외('undefined' 키로 뭉치지 않도록).
- `test.js`(수정 단계)·`review.js`(수정 단계)의 약한 `normPath`(접두만 처리)를 `..` 해소 정식 버전으로 통일해 3파일(implement 포함)이 같게 동작한다.
- 게이트 수렴: NO-GO → NO-GO → **조건부 GO(high 0)**. 잔여 '조건부'는 코드 결함이 아니라 REGRESSION.md 원장·회귀 실행 등 프로세스 권고이며, review→deliver 반환 계약은 단위 테스트(9/9·5/5·11/11)로 검증됨.

## [1.11.0] - 2026-11-24

`dev-toolkit` 0.9.0 → 0.10.0: 스택을 깊게 다루는 에이전트와 스킬을 추가했다.
- 에이전트 6개: java-pro, sql-pro, database-architect, database-optimizer, legacy-modernizer, test-automator
  - 기존 리뷰어(java-reviewer·database-reviewer)를 보완하는 "구현/설계 전문" 에이전트. 메이저 버전 이관엔 legacy-modernizer.
- 스킬 3개: postgresql-table-design, sql-optimization-patterns, database-migration (각 references/details.md 포함)
- 라이선스(MIT) 고지는 `plugins/dev-toolkit/ATTRIBUTION.md`·`THIRD_PARTY_NOTICES.md`에 있다.
- 참고: `database-migration`(단수, ORM 마이그레이션)은 기존 `database-migrations`(복수, 범용 패턴)와 이름이 비슷하다.

릴리스 도구에 `scripts/check_refs.py`(이름 참조 무결성 검증)를 추가했다. marketplace.json 로컬 플러그인만 스캔해 워크플로의 `workflow('ns:name')`·`agentType:'ns:name'`·프롬프트 스킬명을 인벤토리와 대조. 리터럴 미해석=ERROR, 타 플러그인 전용 스킬=WARN(단독 설치 누락), 유사중복=INFO. `release.py` validate 직후 호출(try-격리), ERROR는 항상 차단·WARN은 rc/ga에서만 차단. design-approaches 워크플로가 설계·발견한 드리프트(blueprint 교차참조, database-migration(s) 중복)를 자동 포착. 포착된 `blueprint` 교차참조는 design-approaches.js 프롬프트에서 제거(나머지 4개 설계 스킬은 모두 dev-toolkit에 존재) → refcheck WARN 0. 워크플로 내용이 바뀌었으므로 `dev-toolkit` 0.10.0 → 0.10.1 범프(브랜치 추적 채널에서 `claude plugin update`가 버전 문자열 변화로 수정을 받도록).

동적 워크플로 7종을 `plugins/dev-toolkit/workflows/`에 추가했다. 위 리뷰어·DB 에이전트를 `agentType`으로 불러 일을 나눠 맡기고(팬아웃), 검증한 뒤 합성하는 파이프라인이다.
- `/dev-toolkit:review-changes` — 변경 코드 유형별 다차원 리뷰·검증·단일 리포트
- `/dev-toolkit:sql-db-audit` — SQL/매퍼/DDL 다차원(정확성·5방언·PG 이관함정·최적화/스키마) 감사·검증·리포트
- `/dev-toolkit:migration-verify` — 이관 단위 검증(접근/위험·동등성·이관함정·롤백/무중단·테스트공백) + 완전성 보강 1회. 도메인 고유 검증은 도메인 플러그인 몫, 여기엔 제네릭 골격.
- `/dev-toolkit:impact-analysis` — 변경 영향 4각도 멀티모달 스위프 → 검증 → 회귀 테스트 계획
- `/dev-toolkit:codebase-map` — 영역 구획 → 병렬 리더 → 아키텍처 맵 통합(읽기 전용, 온보딩)
- `/dev-toolkit:test-coverage-boost` — 테스트 공백 탐색 → 유닛별 새 테스트 파일 생성 → 빌드 검증 → 보고(**레포 변경**)
- `/dev-toolkit:design-approaches` — 설계 브리프 → N개 접근안 생성 → 심사 패널 채점 → 설계안(ADR) 합성. SDLC 설계 단계
- 규모·전제·실행 승인은 `workflows/README.md` 참조. 설치 규모 가이드는 `medium` 이상 권장.

리프 워크플로를 `workflow()`로 엮는 연계(오케스트레이터) 워크플로 3종도 추가했다. 중첩은 1단(오케스트레이터→리프)이다.
- `/dev-toolkit:pre-merge-gate` — review-changes+sql-db-audit+impact-analysis → 병합 전 GO/NO-GO 게이트
- `/dev-toolkit:migration-readiness` — migration-verify+impact-analysis → 이관 준비도(읽기 전용)
- `/dev-toolkit:onboard-pack` — codebase-map+sql-db-audit → 모듈 온보딩 팩
- 오케스트레이터는 리프 팬아웃이 합산되므로 규모 `large` 권장.
- 비용 최적화: 각 워크플로의 기계적 진입 단계(수집·분류·구획)는 `effort: 'low'`로 실행(발견·검증·합성은 기본 effort 유지).

review-changes 워크플로를 act 워크플로 10개(.js)에 돌려 검증했고(리뷰어 10 팬아웃 → 반박 검증 51건 → 확정 3건, 오탐 48건 제거), 찾은 제어 흐름 결함 3건을 고쳤다. `dev-toolkit` 0.10.1 → 0.10.2.
- design-approaches: 심사 결측을 0점이 아니라 합산에서 **제외**하고 유효 점수 **평균으로 정규화**(결측 수가 다른 접근안끼리 공정 비교) — 죽어 있던 `filter`도 실효화.
- review-changes: 리뷰 프롬프트에 `scope`(검토 대상 범위) 전달 — PR·브랜치 대상이면 변경 hunk에 집중, 범위 밖 노이즈 억제.
- test-coverage-boost: 생성된 새 테스트가 0건이면 빌드·테스트 단계를 **건너뜀**.
- 문서 최신화: `README.md`·`plugins/allinone/README.md` 플러그인 표를 실제 상태로 — 버전(dev-toolkit 0.10.2·allinone 0.4.0·obsidian 0.1.2), `agentic` 플러그인 행 추가, dev-toolkit 구성(스킬 48·동적 워크플로 10·에이전트 16) 반영.

정식 승격 전 남은 워크플로(pre-merge-gate·migration-readiness·test-coverage-boost)를 모두 실행해 검증(오케스트레이터 2종 리프 중첩 체이닝 확인, 총 79 에이전트·오류 0). 이 과정에서 test-coverage-boost가 `scripts/check_refs.py`의 잠복 버그를 포착·수정:
- check_refs: 유사중복(INFO) 검사가 `if not wf_dir.is_dir(): continue` 안쪽에 있어 **workflows 디렉터리가 없는 플러그인(agentic·core·design-eng)에 미도달**했다. 별도 루프로 분리해 모든 로컬 플러그인에 적용(ERROR/WARN 게이트엔 영향 없음, INFO 완전성 수정).
- `allinone` 0.4.0 → 0.4.1: 이번 트레인에서 README(구성 표)가 바뀌었으므로 버전 증가(ga 단계의 "내용 변경 시 플러그인 버전 미증가 차단" 통과용).

## [1.10.0] - 2026-11-24

`dev-toolkit` 0.8.0 → 0.9.0: 문서 관련 항목 3개를 추가했다.
- living-docs-governance — 장수명 프로젝트 문서 노후 방지(헌장·맵·상태)
- documentation-lookup — 최신 라이브러리·프레임워크 문서 조회(Context7)
- doc-updater (에이전트) — 문서·코드맵(docs/CODEMAPS) 자동 갱신
- 라이선스 고지는 `plugins/dev-toolkit/ATTRIBUTION.md`에 있다.

## [1.9.0] - 2026-11-24

분석·관측·에이전트 하네스 스킬 6개를 추가했다.
- `agentic` 0.2.0 → 0.3.0: agent-harness-construction, agent-introspection-debugging
- `dev-toolkit` 0.7.0 → 0.8.0: codebase-onboarding, dashboard-builder, benchmark, config-health
- 라이선스 고지는 각 플러그인 ATTRIBUTION.md에 있다.

## [1.8.0] - 2026-11-24

`dev-toolkit` 0.6.0 → 0.7.0: 아키텍처·데이터·빌드 항목 4개를 추가했다.
- contract-first — 프론트/백·서비스 간 계약 기반 조율
- data-throughput-accelerator — 대용량 데이터 이동·ETL·백필 가속
- backend-patterns — 백엔드 아키텍처·API·DB 패턴
- build-error-resolver (에이전트) — Node/TS 빌드·타입 오류 해결(java-build-resolver 보완)
- 라이선스 고지는 `plugins/dev-toolkit/ATTRIBUTION.md`에 있다.

## [1.7.0] - 2026-11-24

`dev-toolkit` 0.5.0 → 0.6.0: 배포·아키텍처 스킬 4개와 에이전트 1개를 추가했다.
- docker-patterns — Docker/Compose 로컬개발 패턴
- deployment-patterns — CI/CD·컨테이너·헬스체크·롤백
- canary-watch — 배포 후 URL·엔드포인트 검증
- hexagonal-architecture — Ports & Adapters, 도메인 경계·의존성 역전
- architect (에이전트) — 시스템 설계·확장성·기술결정
- 라이선스 고지는 `plugins/dev-toolkit/ATTRIBUTION.md`에 있다.

## [1.6.0] - 2026-11-24

`agentic` 0.1.0 → 0.2.0: 멀티에이전트·병렬·자율 루프 스킬 7개를 추가했다.
- parallel-execution-optimizer — 작업을 의존성 그래프·병렬 레인으로 분해, 쓰기 격리 + 최종 검증
- agentic-os — Claude Code 위 영속 멀티에이전트 OS(커널·전문에이전트·파일메모리·스케줄)
- loop-design-check — 자율 루프 실패모드 설계·점검(스피닝·Goodhart·오답완주)
- continuous-agent-loop — 품질게이트·eval·복구 있는 연속 자율 루프
- blueprint — 대형 작업을 1-PR 단위 + 의존성 그래프(병렬)로 분해
- iterative-retrieval — 서브에이전트 컨텍스트 문제 점진 해결
- cost-aware-llm-pipeline — 복잡도별 모델 라우팅·예산·캐싱
- 라이선스 고지는 `plugins/agentic/ATTRIBUTION.md`에 있다.

## [1.5.0] - 2026-11-24

`dev-toolkit` 0.4.1 → 0.5.0: 프론트엔드 리뷰어 에이전트 4개와 QA 스킬 4개를 추가했다.
- 리뷰어 에이전트: security-reviewer, typescript-reviewer, react-reviewer, vue-reviewer
- QA 스킬: browser-qa, ai-regression-testing, test-collaboration, windows-desktop-e2e
- 라이선스 고지는 `plugins/dev-toolkit/ATTRIBUTION.md`에 있다. install 스크립트와 hooks는 넣지 않았다.

## [1.4.0] - 2026-11-24

새 플러그인 `agentic` 0.1.0을 추가했다. 에이전트 엔지니어링 스킬 3개가 들어 있다.
- `agent-security-hardening` — untrusted content 처리 에이전트 런타임 보안 하드닝
- `agent-architecture-audit` — 12층 에이전트 스택 진단
- `benchmark-optimization-loop` — 측정 기반 개선 루프(정확도·속도·비용)
- 라이선스 고지는 `plugins/agentic/ATTRIBUTION.md`에 있다.
- `allinone` 0.3.2 → 0.4.0: 의존성에 `agentic` 추가.

## [1.3.0] - 2026-11-23

파괴적 변경. 마켓플레이스 이름을 `myoun-pro` 에서 `claude-pro` 로 바꿨다 (레포명과 일치).
- 설치 명령이 `@myoun-pro` 에서 `@claude-pro` 로 바뀐다. 소스 경로(`myjun0731/claude-pro`)는 그대로.
- 기존에 `@myoun-pro` 로 설치·등록한 사람은 마켓을 재등록한다.
  ```
  claude plugin marketplace remove myoun-pro
  claude plugin marketplace add myjun0731/claude-pro
  ```
  그 뒤 `claude plugin install <플러그인>@claude-pro` 로 다시 설치.
- 이름 변경으로 README가 바뀐 `allinone`, `obsidian` 플러그인 버전을 각각 0.3.2, 0.1.2 로 올림.

## [1.2.0] - 2026-11-22

core 0.4.0
- `/core:setup`이 다른 마켓플레이스의 settings·rules 조각도 받을 수 있게 했다. 단 `settings/base.json`의 `payloadMarketplaces`에 적힌 곳만. 여러 마켓플레이스를 함께 쓰는 PC에서 다른 마켓의 autoMode 정책이 적용되지 않던 문제를 고쳤다.
- 조각은 사용자 범위로 설치된 플러그인에서만 가져온다. 다른 프로젝트에 local 범위로 깐 플러그인은 무시한다.

## [1.1.0] - 2026-11-22

core 0.3.0
- `/core:setup`: 같은 마켓플레이스 플러그인의 `settings-payload/*.json`을 settings.json에 합친다. dict는 재귀로, list는 합집합으로 합치고 `_`로 시작하는 키는 무시한다. 조직 마켓플레이스의 autoMode 정책 같은 설정을 플러그인으로 나눠 줄 때 쓴다.
- 세션 시작 점검: 같은 이름의 플러그인이 여러 마켓플레이스에서 동시에 켜져 있으면 알린다 (예: `core@act`와 `core@<다른 마켓>`).

## [1.0.1] - 2026-11-22

내용 변경 없음. 표기만 정리했다.
- 작성자 표기에서 소속 약칭을 뺐다 (marketplace.json, 플러그인 5개).
- dev-toolkit `THIRD_PARTY_NOTICES.md`에서 특정 플러그인 이름이 나오는 설명 한 줄을 지웠다.
- 플러그인 버전: allinone 0.3.1, core 0.2.1, design-eng 0.1.1, dev-toolkit 0.4.1, obsidian 0.1.1

## [1.0.0] - 2026-11-22

첫 릴리스.

| 플러그인 | 버전 | 내용 |
|---|---|---|
| allinone | 0.3.0 | 메타 플러그인. 아래 내 플러그인 5개와 공식 플러그인 8개를 함께 설치 |
| core | 0.2.0 | 비밀파일 가드·prettier 훅, 상태줄, `/core:setup`, 메모리 커맨드, 설정 정리·스킬 점검 스킬 4개 |
| dev-toolkit | 0.4.0 | Java·Spring·DB·레거시·설계·디버깅·TDD·PICT·MCP 스킬 28개, 테스트 커버리지 커맨드, 리뷰 에이전트 3개, Java 규칙 원본 |
| design-eng | 0.1.0 | 디자인·애니메이션 스킬 7개 (+ design-for-ai) |
| obsidian | 0.1.0 | Obsidian MCP 서버 (allinone 미포함) |

