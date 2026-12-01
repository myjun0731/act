# 릴리스 채널 (4단계)

act 는 릴리스 단계를 **브랜치 채널**로 운영한다. Claude Code 에는 채널 개념이 없어,
채널 격리는 전적으로 **git 브랜치**가 담당한다. 단계 접미사와 `v<버전>` 태그는 사람이 읽고
특정 시드/정식에 **고정(pin)** 하기 위한 라벨이다.

| 채널 | 브랜치 | 마켓 버전 | GitHub Release |
|---|---|---|---|
| 개발자 베타 | `dev` | `x.y.z-dev.N` | prerelease |
| 공개 베타 | `beta` | `x.y.z-beta.N` | prerelease |
| 릴리스 후보(RC) | `rc` | `x.y.z-rc.N` | prerelease |
| 정식(GA) | `main` | `x.y.z` | latest |
| 긴급 보안 핫픽스(RSR) | `main` | `x.y.z+rsr.a` | latest |

- 단계 접미사는 **마켓플레이스 버전**(`marketplace.json` 의 `metadata.version`)에만 붙는다.
  **플러그인 버전**(`plugin.json`)은 평범한 semver 로 둔다 — Claude Code 는 설치/업데이트에
  플러그인 `version` 문자열 변화를 보고, 의존성 범위 해석에 semver 를 쓴다.
- `main` 이 기본 브랜치이므로 **무지정 설치 = 정식**이다.

## 설치 (채널별)

```
claude plugin marketplace add myjun0731/act            # 정식(GA)
claude plugin marketplace add myjun0731/act#rc         # RC
claude plugin marketplace add myjun0731/act#beta       # 공개 베타
claude plugin marketplace add myjun0731/act#dev        # 개발자 베타
claude plugin marketplace add myjun0731/act#v2.0.0-rc.1    # 특정 시드 고정
```

- 브랜치 ref(`#dev` 등)는 그 브랜치의 **최신 커밋**을 따라간다(= 그 채널의 새 시드를 계속 받음).
- 태그 ref(`#v2.0.0-rc.1`)는 **그 시드에 고정**된다(움직이지 않음).
- 채널 전환: `claude plugin marketplace remove act`(이 마켓에서 설치한 act 플러그인이 모두 제거된다) 후 다른 ref 로 다시 추가하고,
  `claude plugin install allinone@act`(및 따로 설치했던 opt-in 플러그인 `claude plugin install <플러그인>@act`)로 다시 설치한다.
  (마켓 `name` 이 `act` 하나라 **동시 1개 채널**. dev+정식 동시 사용은 지원 범위 밖 — 전환식.)

## 태그

| 태그 | 예 | 쓰임 |
|---|---|---|
| `v<마켓플레이스 버전>` | `v2.0.0`, `v2.0.0-rc.1` | 저장소 전체 스냅샷. 설치를 특정 시드·정식에 고정할 때 |
| `<플러그인>--v<플러그인 버전>` | `core--v0.5.0` | 플러그인별 버전(ga 에서만 생성). Claude Code 가 의존성 버전 범위를 풀 때 이 형식을 본다 |

## 릴리스 절차

### 시드 올리기 (각 채널에서)
해당 브랜치에서 작업을 커밋한 뒤:

```
python scripts/release.py --stage dev-beta --push      # dev 에서
python scripts/release.py --stage public-beta --push   # beta 에서
python scripts/release.py --stage rc --push            # rc 에서
python scripts/release.py --stage ga --push            # main 에서 (정식)
```

`release.py` 가 하는 일: 브랜치·동기화·CHANGELOG 검증 → `metadata.version` 을 다음 시드로 올려
`release: <버전>` 커밋 → `v<버전>` 태그 → push → GitHub Release(ga 만 `--latest`, 나머지 `--prerelease`).
플러그인 버전 미증가 검사: 프리릴리스(dev-beta·public-beta·rc)는 같은 베이스·같은 단계의 직전 시드 태그 이후 내용이 바뀐
플러그인의 version 이 그대로면 막고(그 베이스의 첫 시드 — 새 베이스의 `dev.1`, 승격 직후의 `beta.1`·`rc.1` — 는 같은 채널의
이전 베이스 최신 시드와 비교한다. 그 채널 사용자가 가진 캐시가 그 시드이기 때문이다), `ga` 는 `<플러그인>--v<버전>` 태그 이후 내용이 바뀌었는데 version 이 그대로면 막는다.
바뀐 플러그인에 `<플러그인>--v<버전>` 태그를 만드는 것은 `ga` 뿐이다(rsr 는 이 검사·태그 없음).
옵션 없이 실행하면 **미리보기**(아무것도 바꾸지 않음), `--tag` 는 로컬 커밋·태그까지만, `--push` 는 push 와 GitHub Release 까지.
`--tag` 로 만든 뒤 같은 명령을 `--push` 로 다시 실행하면 버전을 다시 올리지 않고 그 로컬 커밋·태그를 push 하고 Release 를 만든다
(push 가 중간에 실패한 경우도 같다). GitHub Release 생성이 실패하면(또는 `gh` 가 없으면) 종료 코드 1 과 함께 그대로 다시 실행할
`gh release create …` 명령을 출력한다 — 이때 `release.py` 를 다시 돌리면 다음 시드로 넘어가므로 출력된 명령을 쓴다.
`--tag` 와 `--push` 사이에는 커밋하지 않는다 — 커밋했다면 `release.py` 가 멈추고 지금 상태에서 쓸 수 있는 정리 방법을 출력한다:
`git tag -d v<버전>` 후 브랜치를 push 하고 다시 실행하거나(`ga` 는 함께 만든 플러그인 태그도 지운다 — `git tag -d v<버전> <플러그인>--v<버전> …`),
`git reset --hard v<버전>` 으로 태그한 커밋으로 되돌려 다시 실행한다(추가한 커밋을 아직 push 하지 않았을 때만 — 이미 push 했다면 앞의 방법만 출력한다).
`--tag` 를 취소하려면 커밋을 되돌리기 전에 로컬 태그부터 지운다(`git tag -d v<버전>`, `ga` 는 플러그인 태그도) — 태그를 남긴 채 `git reset` 하면 다음 실행이 그 번호를 건너뛴다.
origin 태그 목록을 못 읽으면(`git ls-remote` 실패) 버전을 계산하지 않고 그 오류 하나만 출력하고 멈춘다.

검증 게이트(모든 단계): `claude plugin validate`(`claude` CLI 가 없으면 rc/ga 는 차단, dev/beta 는 경고만), `scripts/check_refs.py`(워크플로 참조 — WARN 은 rc/ga 에서 차단),
`scripts/check_skills.py`(스킬 프론트매터·SKILL.md 본문의 ECC 전용 참조 — `skillcheck_baseline.json` 밖 ERROR 차단).
릴리스 전에 직접 돌려 볼 수 있다:

```
python scripts/check_refs.py
python scripts/check_skills.py
```

사전 점검 4.7(모든 단계, `release.py` 가 4.6 다음에 실행):

```
python scripts/check_neutral.py --changed-since <ref> --require-terms   # 공개 위생: 사설 IP·홈 경로·사내 금칙어
python scripts/test_hooks.py -k static.                                  # 정적 하네스 케이스
```

- `<ref>` 는 프리릴리스면 같은 채널의 직전 시드(첫 시드는 이전 베이스의 같은 채널 최신 시드), `ga`·`rsr` 는 접미사 없는
  가장 높은 `v<x.y.z>` 태그다. 둘 다 없으면 `--changed-since` 대신 저장소 전체(`.`)를 검사한다.
- `check_neutral` 이 0 이 아니면(발견 1, 금칙어 파일 없음·빈 파일·읽기 실패·저장소 안 경로 2, 실행 실패) `rc`·`ga` 는 차단,
  `dev-beta`·`public-beta`·`rsr` 는 stderr 경고만 낸다. 금칙어 파일은 저장소 밖에 둔다
  (`ACT_PRIVATE_TERMS_FILE`, 없으면 `~/.config/act/private-terms.txt`).
- `test_hooks -k static.` 실패는 모든 단계에서 차단한다.
- **전체 하네스는 `rc`·`ga` 의 필수 단계**다. 릴리스 전에 직접 돌려 `[hooktest] PASS` 를 확인한다:
  `python scripts/test_hooks.py`

`check_refs.py` 의 프롬프트 문구 검사(스킬 참조 `… 스킬`/`… skill`, 읽기 전용 에이전트에 대한 파일 쓰기 요구)는
한국어·영어 표현을 모두 잡는다. 프롬프트를 번역·재작성한 뒤에는 이 검사가 조용히 꺼지지 않았는지 카나리로 확인한다:

```
python scripts/check_refs.py --self-test
```

임시 픽스처에 없는 스킬 참조와 읽기 전용 에이전트의 쓰기 요구를 영어·한국어로 주입해 모두 ERROR 로 잡히는지,
정상 문구에 오탐이 없는지 본다. `FAIL` 이 나오면 `check_refs.py` 의 `WRITE_INTENT`·`SKILL_REF` 패턴을 새 문구에 맞게 고친다.

### 채널 승격
```
python scripts/promote.py dev-to-beta --run     # dev → beta (시드 beta.1 로 리셋)
python scripts/promote.py beta-to-rc --run      # beta → rc
python scripts/promote.py rc-to-ga --run        # rc → main (접미사 제거 = 정식 준비)
```
승격은 상위 브랜치를 대상에 머지(충돌 시 상위 우선, `-X theirs`)하고 버전 접미사를 재설정·push 한다.
`-X theirs` 로 풀리지 않는 충돌(삭제·이름변경 충돌 등)이 나면 충돌 파일을 출력하고 머지를 스스로 취소(`git merge --abort`)한 뒤
원래 브랜치로 돌아와 종료 코드 1 로 끝난다(커밋·push 없음). 충돌을 직접 해결해 대상 브랜치에 머지·push 한 뒤 다시 실행한다.
승격 뒤 대상 브랜치에서 위 `release.py --stage ...` 로 태그·릴리스를 만든다.

### 포인트 릴리스 / RSR
- **포인트 릴리스(x.y.(z+1))**: `main` 에서 CHANGELOG 에 새 베이스 섹션을 추가하고 `dev` 로
  back-merge 한 뒤 dev 부터 다시 시드를 쌓는다.
- **RSR(긴급 보안)**: `main` 에서 보안 수정만 올리고 `python scripts/release.py --stage rsr --push`
  (`x.y.z+rsr.a`). 다음 포인트 릴리스에 흡수한다. **반드시 `dev` 로 back-merge** 한다.

## 주의

- 채널 구분은 **강제가 아니라 규약**이다. 공개 레포라 누구나 모든 브랜치를 볼 수 있고, README 의 설치
  안내로 채널을 고르게 유도할 뿐이다. 정말 가려야 하는 작업은 별도 비공개 레포에서 한다.

- 브랜치 추적 채널은 최신 커밋을 따라가므로, 같은 커밋에서 **버전 문자열이 안 바뀌면** 사용자는
  업데이트를 못 받는다. `release.py` 가 매 시드 `metadata.version` 을 올리고, 플러그인은 실제로
  바뀔 때 `plugin.json` 버전을 올린다.
- `-beta.N` 같은 접미사는 Claude Code 에서 **우선순위가 아니라 "다른 문자열"**일 뿐이다(설치 선택은
  브랜치가 결정). GitHub Release 의 prerelease/latest 플래그는 정리용이며 설치에 영향 없다.
- 의존성 범위에서 프리릴리스를 받으려면 제약에 `-0` 접미사가 필요하다(예: `^1.12.0-0`). 일반
  사용자는 기본적으로 beta 태그를 받지 않는다.
