# 릴리스 채널 (4단계)

act 는 릴리스 단계를 브랜치 채널로 나눈다. Claude Code 에는 채널 개념이 없어서
채널을 가르는 일은 전부 git 브랜치가 맡는다. 단계 접미사와 `v<버전>` 태그는 사람이 읽는 라벨이고,
설치를 특정 시드나 정식 버전에 고정(pin)할 때 쓴다.

| 채널 | 브랜치 | 마켓 버전 | GitHub Release |
|---|---|---|---|
| 개발자 베타 | `dev` | `x.y.z-dev.N` | prerelease |
| 공개 베타 | `beta` | `x.y.z-beta.N` | prerelease |
| 릴리스 후보(RC) | `rc` | `x.y.z-rc.N` | prerelease |
| 정식(GA) | `main` | `x.y.z` | latest |
| 긴급 보안 핫픽스(RSR) | `main` | `x.y.z+rsr.a` | latest |

- 단계 접미사는 마켓플레이스 버전(`marketplace.json` 의 `metadata.version`)에만 붙는다.
  플러그인 버전(`plugin.json`)은 평범한 semver 로 둔다. Claude Code 는 플러그인 `version` 문자열이
  바뀌었는지를 보고 설치·업데이트하고, 의존성 범위를 풀 때 semver 를 쓴다.
- `main` 이 기본 브랜치라서 ref 없이 설치하면 정식 버전이 깔린다.

## 설치 (채널별)

```
claude plugin marketplace add myjun0731/act            # 정식(GA)
claude plugin marketplace add myjun0731/act#rc         # RC
claude plugin marketplace add myjun0731/act#beta       # 공개 베타
claude plugin marketplace add myjun0731/act#dev        # 개발자 베타
claude plugin marketplace add myjun0731/act#v2.0.0-rc.1    # 특정 시드 고정
```

- 브랜치 ref(`#dev` 등)는 그 브랜치의 최신 커밋을 따라간다. 그 채널에 새 시드가 나오면 계속 받는다.
- 태그 ref(`#v2.0.0-rc.1`)는 그 시드에 고정되고 움직이지 않는다.
- 채널을 바꾸려면 `claude plugin marketplace remove act` 로 마켓을 지우고(이 마켓에서 설치한 act 플러그인이 모두 제거된다) 다른 ref 로 다시 추가한 뒤,
  `claude plugin install allinone@act`(따로 설치했던 opt-in 플러그인은 `claude plugin install <플러그인>@act`)로 다시 설치한다.
  마켓 `name` 이 `act` 하나뿐이라 한 번에 한 채널만 쓸 수 있다. dev 와 정식을 동시에 쓰는 구성은 지원하지 않고, 바꿔 가며 쓴다.

## 태그

| 태그 | 예 | 쓰임 |
|---|---|---|
| `v<마켓플레이스 버전>` | `v2.0.0`, `v2.0.0-rc.1` | 저장소 전체 스냅샷. 설치를 특정 시드·정식에 고정할 때 |
| `<플러그인>--v<플러그인 버전>` | `core--v0.5.0` | 플러그인별 버전(ga 에서만 생성). Claude Code 가 의존성 버전 범위를 풀 때 이 형식을 본다 |

## 릴리스 절차

### 시드 올리기 (각 채널에서)
해당 브랜치에서 작업을 커밋한 뒤 실행한다.

```
python scripts/release.py --stage dev-beta --push      # dev 에서
python scripts/release.py --stage public-beta --push   # beta 에서
python scripts/release.py --stage rc --push            # rc 에서
python scripts/release.py --stage ga --push            # main 에서 (정식)
```

`release.py` 는 브랜치·동기화·CHANGELOG 를 검증하고, `metadata.version` 을 다음 시드로 올려
`release: <버전>` 으로 커밋한 다음 `v<버전>` 태그를 달고 push 한 뒤 GitHub Release 를 만든다(ga 만 `--latest`, 나머지는 `--prerelease`).

플러그인 버전을 올렸는지도 검사한다. 프리릴리스(dev-beta·public-beta·rc)에서는 같은 베이스·같은 단계의 직전 시드 태그 이후 내용이 바뀐
플러그인의 version 이 그대로면 막는다. 그 베이스의 첫 시드(새 베이스의 `dev.1`, 승격 직후의 `beta.1`·`rc.1`)는 같은 채널의
이전 베이스 최신 시드와 비교한다. 그 채널 사용자의 캐시에 들어 있는 것이 그 시드이기 때문이다. `ga` 는 `<플러그인>--v<버전>` 태그 이후 내용이 바뀌었는데 version 이 그대로면 막는다.
바뀐 플러그인에 `<플러그인>--v<버전>` 태그를 만드는 것은 `ga` 뿐이다. rsr 은 태그를 만들지 않지만 버전 검사는 한다(아래 "포인트 릴리스 / RSR").

옵션 없이 실행하면 미리보기만 하고 아무것도 바꾸지 않는다. `--tag` 는 로컬 커밋과 태그까지, `--push` 는 push 와 GitHub Release 까지 한다.
`--tag` 로 만든 뒤 같은 명령을 `--push` 로 다시 실행하면 버전을 또 올리지 않고 그 로컬 커밋·태그를 push 한 다음 Release 를 만든다.
push 가 중간에 실패했을 때도 같은 방법을 쓴다. GitHub Release 생성이 실패하거나 `gh` 가 없으면 종료 코드 1 로 끝나면서, 그대로 다시 실행하면 되는
`gh release create …` 명령을 출력한다. 이때 `release.py` 를 다시 돌리면 다음 시드로 넘어가 버리므로 출력된 명령을 쓴다.

`--tag` 와 `--push` 사이에는 커밋하지 않는다. 커밋했다면 `release.py` 가 멈추고 지금 상태에서 쓸 수 있는 정리 방법을 출력한다.
하나는 `git tag -d v<버전>` 으로 태그를 지우고 브랜치를 push 한 뒤 다시 실행하는 것이다(`ga` 는 함께 만든 플러그인 태그도 지운다: `git tag -d v<버전> <플러그인>--v<버전> …`).
다른 하나는 `git reset --hard v<버전>` 으로 태그한 커밋으로 되돌려 다시 실행하는 것인데, 추가한 커밋을 아직 push 하지 않았을 때만 쓸 수 있다. 이미 push 했다면 첫 번째 방법만 출력한다.
`--tag` 를 취소하려면 커밋을 되돌리기 전에 로컬 태그부터 지운다(`git tag -d v<버전>`, `ga` 는 플러그인 태그도). 태그를 남긴 채 `git reset` 하면 다음 실행이 그 번호를 건너뛴다.
origin 태그 목록을 읽지 못하면(`git ls-remote` 실패) 버전을 계산하지 않고 그 오류 하나만 출력한 채 멈춘다.

검증 게이트는 모든 단계에서 돈다. `claude plugin validate`(`claude` CLI 가 없으면 rc/ga 는 차단, dev/beta 는 경고만), `scripts/check_refs.py`(워크플로 참조, WARN 은 rc/ga 에서 차단),
`scripts/check_skills.py`(스킬 프론트매터와 SKILL.md 본문에 남은 원본 프로젝트 전용 참조, `skillcheck_baseline.json` 밖의 ERROR 는 차단)다.
릴리스 전에 직접 돌려 볼 수 있다.

```
python scripts/check_refs.py
python scripts/check_skills.py
```

사전 점검 4.7 도 모든 단계에서 돈다. `release.py` 가 4.6 다음에 실행한다.

```
python scripts/check_neutral.py --changed-since <ref> --require-terms   # 공개 위생: 사설 IP·홈 경로·사내 금칙어
python scripts/test_hooks.py -k static.                                  # 정적 하네스 케이스
```

- `<ref>` 는 프리릴리스면 같은 채널의 직전 시드(첫 시드는 이전 베이스의 같은 채널 최신 시드)이고, `ga`·`rsr` 는 접미사 없는
  가장 높은 `v<x.y.z>` 태그다. 둘 다 없으면 `--changed-since` 대신 저장소 전체(`.`)를 검사한다.
- `check_neutral` 종료 코드가 0 이 아니면(발견 1, 금칙어 파일 없음·빈 파일·읽기 실패·저장소 안 경로 2, 실행 실패) `rc`·`ga` 는 차단하고,
  `dev-beta`·`public-beta`·`rsr` 는 stderr 에 경고만 낸다. 금칙어 파일은 저장소 밖에 둔다
  (`ACT_PRIVATE_TERMS_FILE`, 없으면 `~/.config/act/private-terms.txt`).
- 사설 IP 대역이나 홈 경로가 주제 자체인 파일(홈랩 네트워크 문서, 홈 경로 마스킹 시험 등)은 `scripts/neutral-allow.txt`에
  `<규칙> <경로> max=<n>  # <사유>`로 올린다. `private-ip`·`home-path`만 허용되고 사내 금칙어는 허용할 수 없다.
  상한을 넘으면 다시 차단되므로, 상한은 새 줄을 읽어 본 뒤에만 올린다. 목록을 무시한 전수 점검은 `--no-allow`.
- `test_hooks -k static.` 이 실패하면 모든 단계에서 막힌다.
- 공개 원격에 한 번 올라간 커밋은 작업 트리에서 지워도 히스토리와 태그에 남는다. 사전 점검 4.7은 지금 파일 내용만 보므로,
  커밋 사이에 들어갔다 빠진 금칙어는 잡지 못한다. 그래서 채널과 상관없이 push 전에 직접 한 번 돌린다:
  `python scripts/check_neutral.py --changed-since origin/<브랜치> --require-terms`. 발견이 있으면 push하지 말고
  해당 커밋을 로컬에서 고친 뒤 다시 돌린다(아직 push 전이므로 히스토리 재작성이 공개 원격에 영향을 주지 않는다).
  이 명령도 작업 트리 기준이라, 아직 push하지 않은 로컬 커밋 사이에서 들어갔다 빠진 금칙어는 놓친다. 커밋마다 추가된 줄은
  `python scripts/check_neutral.py --require-terms --history origin/<브랜치>..HEAD` 로 본다(용어 원문은 출력하지 않는다).
- `release.py`(와 승격 때 `promote.py` 가 부르는 `--preflight`)는 사전 점검 4.7b 로 위 `--history origin/<브랜치>..HEAD` 를 돌린다.
  금칙어(`term#`)가 나오면 채널과 상관없이 막고, 사설 IP·홈 경로는 4.7 과 같은 규칙(rc·ga 차단, 나머지 경고)을 따른다.
  이미 공개 원격에 있는 과거 커밋은 범위에 들어가지 않는다(히스토리 재작성은 하지 않는다, ADR-047).
- 전체 하네스는 `rc`·`ga` 에서 빼먹으면 안 되는 단계다. 릴리스 전에 직접 돌려 `[hooktest] PASS` 가 나오는지 본다:
  `python scripts/test_hooks.py --fail-on-skip`
  - 마지막 줄의 `(skip N)` 은 이 환경에서 돌릴 수 없어 건너뛴 케이스 수다(node·심볼릭 링크·claude CLI 없음 등). 통과가 아니므로
    `--fail-on-skip` 은 하나라도 있으면 실패로 끝낸다.
  - `XPASS` (알려진 한계로 적은 케이스가 통과함)도 실패다. 한계가 사라졌다는 뜻이므로 그 케이스의 `xfail` 을 지운다.

`check_refs.py` 의 프롬프트 문구 검사(스킬 참조 `… 스킬`/`… skill`, 읽기 전용 에이전트에 파일 쓰기를 시키는 문장)는
한국어와 영어 표현을 다 잡는다. 프롬프트를 번역하거나 고쳐 쓴 뒤에는 이 검사가 소리 없이 꺼지지 않았는지 카나리로 확인한다.

```
python scripts/check_refs.py --self-test
```

임시 픽스처에 없는 스킬 참조와 읽기 전용 에이전트의 쓰기 요구를 영어·한국어로 넣어 모두 ERROR 로 잡히는지,
정상 문구를 잘못 잡지 않는지 본다. `FAIL` 이 나오면 `check_refs.py` 의 `WRITE_INTENT`·`SKILL_REF` 패턴을 새 문구에 맞게 고친다.

### 채널 승격
```
python scripts/promote.py dev-to-beta --run     # dev → beta (시드 beta.1 로 리셋)
python scripts/promote.py beta-to-rc --run      # beta → rc
python scripts/promote.py rc-to-ga --run        # rc → main (접미사 제거 = 정식 준비)
```
승격은 상위 브랜치를 대상 브랜치에 일반 머지(`-X theirs` 없음)하고 버전 접미사를 다시 설정한다.
자동으로 정리하는 충돌은 `marketplace.json` 의 `metadata.version` 줄 하나뿐이다. 그 밖의 충돌(예: `main` 에만 있는 RSR 핫픽스)이 나면
충돌 파일을 출력하고 머지를 취소(`git merge --abort`)한 뒤 원래 브랜치로 돌아와 종료 코드 1 로 끝난다. 커밋도 push 도 하지 않는다.
대상 브랜치에만 있는 변경을 상위 브랜치로 먼저 가져오거나(back-merge) 직접 머지한 뒤 다시 실행한다.
버전 커밋 뒤에는 push 전에 `release.py --stage <단계> --preflight` 로 그 단계의 사전 점검을 돌린다. 점검·커밋·push 중 하나라도
실패하면 로컬 대상 브랜치를 실행 전 커밋으로 되돌리고 원래 브랜치로 돌아온다.
승격한 뒤에는 대상 브랜치에서 위의 `release.py --stage ...` 로 태그와 릴리스를 만든다.

### 포인트 릴리스 / RSR
- 포인트 릴리스(x.y.(z+1)): `main` 에서 CHANGELOG 에 새 베이스 섹션을 추가하고 `dev` 로
  back-merge 한 뒤 dev 부터 다시 시드를 쌓는다.
- RSR(긴급 보안): `main` 에서 보안 수정만 올리고 `python scripts/release.py --stage rsr --push`
  (`x.y.z+rsr.a`). 다음 포인트 릴리스에 흡수한다. `dev` 로 반드시 back-merge 한다.
  - rsr 도 플러그인 내용이 바뀌었으면 그 플러그인의 `plugin.json` 버전을 올려야 한다. 직전 rsr 태그(없으면 그 베이스의 GA 태그)와 비교해,
    내용이 바뀌었는데 버전이 그대로면 막는다. 버전이 그대로면 이미 GA 를 받은 PC 에는 수정이 전달되지 않는다.
  - rsr 접미사는 `a` … `z` 다음에 `aa`, `ab` … 로 넘어간다.

## 주의

- 채널 구분은 강제 장치가 없는 약속이다. 공개 레포라 누구나 모든 브랜치를 볼 수 있고, README 의 설치
  안내로 채널을 고르게 할 뿐이다. 정말 가려야 하는 작업은 별도 비공개 레포에서 한다.

- 브랜치 추적 채널은 최신 커밋을 따라가므로, 커밋이 바뀌어도 버전 문자열이 그대로면 사용자는
  업데이트를 받지 못한다. 그래서 `release.py` 가 시드마다 `metadata.version` 을 올리고, 플러그인은 실제로
  바뀔 때 `plugin.json` 버전을 올린다.
- `-beta.N` 같은 접미사는 Claude Code 에서 우선순위를 뜻하지 않고 그냥 다른 문자열로 취급된다(무엇을 설치할지는
  브랜치가 정한다). GitHub Release 의 prerelease/latest 플래그는 정리용이고 설치에는 영향이 없다.
- 의존성 범위에서 프리릴리스를 받으려면 제약에 `-0` 접미사가 필요하다(예: `^1.12.0-0`). 일반
  사용자는 기본적으로 beta 태그를 받지 않는다.
