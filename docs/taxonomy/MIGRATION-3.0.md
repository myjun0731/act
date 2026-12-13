# act 3.0 이행 안내

3.0.0은 dev-toolkit과 sdlc 일부에 몰려 있던 요소 99개를 역할 플러그인(research, arch, build, qa, review, docs)과 기존 도메인 플러그인으로 옮긴 판이다. 옮긴 요소는 새 이름으로만 부를 수 있다. 구 이름 별칭은 없다. 구 이름 → 새 이름 전체 표는 [`RENAMES.md`](RENAMES.md)에 있다.

이 문서는 세 가지를 다룬다. 업데이트한 사용자가 할 일, 설치 크기를 줄이는 최소 세트, 문제가 생겼을 때 2.x로 돌아가는 절차.

## 무엇이 바뀌었나

- dev-toolkit은 요소가 없는 껍데기가 됐다. 업데이트만 해도 쓰던 기능이 끊기지 않도록 껍데기가 아래 13개 플러그인을 의존으로 설치한다.
  `agentic`, `arch`, `build`, `core`, `data-db`, `docs`, `infra-devops`, `lang-toolkit`, `qa`, `research`, `review`, `security`, `web-frontend`
- dev-toolkit 껍데기는 **3.2.0**에서 제거한다. 그 전까지 SessionStart에서 폐기 공지가 나온다.
- sdlc에서 스킬 8개가 docs·research·review로, agentic에서 `agent-security-hardening`이 security로 옮겨 갔다.
- sdlc는 dev-toolkit에 대한 하드 의존이 없어졌다. 역할 플러그인은 선택 의존으로 둔다.

## 업데이트한 사용자가 할 일

1. 마켓과 플러그인을 업데이트한다.

   ```
   claude plugin marketplace update act
   claude plugin update dev-toolkit@act
   ```

   비필수 트래픽을 끈 환경(`CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`)에서는 업데이트가 껍데기 버전만 올리고 13개 의존은 설치하지 않는다. CLI가 "13 dependencies still unresolved"라고 알려 준다(`tax_e2e.py shell-update` 확인 결과). 그때는 위 13개 중 쓰는 플러그인을 `claude plugin install <플러그인>@act`로 직접 설치한다.

2. sdlc를 쓰고 있다면 옮겨 간 스킬의 목적지를 직접 설치한다. 업데이트 경로에서는 새로 생긴 선택 의존이 자동으로 설치되지 않을 수 있다(S-2 확인 결과).

   ```
   claude plugin install docs@act
   claude plugin install research@act
   claude plugin install review@act
   ```

3. 설정 파일의 권한 규칙과 `enabledPlugins`를 점검한다. 이행 점검기 `migrate.py`(core `setup` 스킬 폴더)는 기본이 읽기 전용이다. `Skill(dev-toolkit:architecture-decision-records)` 같은 구 이름 규칙을 찾아 `Skill(arch:architecture-decision-records)`처럼 새 이름을 제안하고, 남은 껍데기 키와 고아 캐시를 보고만 한다. `--apply`를 주면 `settings.json.bak-*` 백업을 만든 뒤에 바꾼다.
4. CLAUDE.md, 메모리, 프롬프트, 워크플로 스크립트에 적어 둔 구 이름(`/dev-toolkit:<이름>`, `workflow('dev-toolkit:<이름>')`, `agentType: "dev-toolkit:<이름>"`)은 `RENAMES.md`를 보고 직접 바꾼다.
5. `/core:setup`을 다시 실행한다. 규칙 페이로드가 `rules/security/`, `rules/lang-toolkit/` 아래로 복사된다. 예전 `rules/dev-toolkit/`이 남아 있으면 보고된다.

## 최소 세트

껍데기를 업데이트하면 13개 의존이 함께 깔려 상시 로드 비용이 늘어난다. 필요한 역할만 남기려면 껍데기를 먼저 지운 뒤 쓰지 않는 역할을 지운다. 껍데기를 지워도 의존 플러그인은 남는다(S-4 확인 결과).

```
claude plugin uninstall dev-toolkit@act
claude plugin uninstall <쓰지 않는 플러그인>@act
```

상시 토큰(`claude plugin details`의 Always-on, `docs/taxonomy/cost-measured.json`)으로 보면 2.1.0의 dev-toolkit 하나가 6,190이었고, 지금 껍데기와 13개 의존의 합은 16,660이다(3.1.0에서 ADR-046 축소 뒤 다시 잰 값, 3.0.0 측정 때는 18,626). 비용이 큰 쪽은 lang-toolkit(4,498)과 agentic(3,249)이다. 처음부터 필요한 것만 설치하려면 dev-toolkit 대신 역할 플러그인을 직접 설치한다. 예: 설계·구현·리뷰만 쓰면 `arch`, `build`, `review`.

## 롤백

### 사용자 쪽: 2.x 고정

3.0.0에서 막히는 일이 생기면 마지막 2.x GA 태그 `v2.1.0`으로 돌아갈 수 있다. 아래 두 절차(B를 먼저 쓴다, ADR-043)는 CHANGELOG 3.0.0 Rollback 절, dev-toolkit README와 같은 명령이다.

절차 B(로컬 클론, 주 경로). 사전 확인(S-3b)과 실제 저장소 태그로 한 확인(`tax_e2e.py s3b-rollback-real`)을 모두 마친 절차다. `<dir>`은 클론할 로컬 경로다.

```
git clone --branch v2.1.0 --depth 1 https://github.com/myjun0731/act <dir>
claude plugin uninstall dev-toolkit@act
claude plugin marketplace remove act
claude plugin marketplace add <dir>
claude plugin install dev-toolkit@act
```

절차 A(원격 태그 고정, 대안). 원격 `#ref` 고정은 네트워크가 필요해 사전 확인을 하지 못했다(S-3a). 절차 B를 쓸 수 없을 때만 쓰고, 플러그인 캐시 때문에 구버전이 깔리지 않으면 절차 B로 돌아간다.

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

어느 절차든 그다음 전에 쓰던 플러그인을 `claude plugin install <플러그인>@act`로 다시 설치하고, `/core:setup`으로 `rules/dev-toolkit/` 페이로드를 되살린다. `migrate.py --apply`를 썼다면 `settings.json.bak-*`를 원래 이름으로 복원한다.

다시 최신으로 올라오려면 `claude plugin marketplace remove act`, `claude plugin marketplace add myjun0731/act`, `claude plugin update dev-toolkit@act` 순서로 실행한다.

### 저장소 쪽: 묶음 단위 되돌리기

- 묶음(B0~B5) 하나가 커밋 하나다. 묶음 Bk를 되돌릴 때는 Bk 뒤의 묶음을 최신부터 역순으로 모두 되돌린 뒤 Bk를 되돌린다(`git revert <최신> … <Bk>`, 묶음마다 하나씩). 가운데 묶음만 되돌리지 않는다.
- 묶음 하나를 되돌릴 때마다 `python scripts/tax_gate.py --revert-check`와 `docs/taxonomy/stage.json` 값(되돌린 뒤 남은 마지막 묶음)을 확인한다.
- 발행 전(로컬 커밋만 있음)에는 사용자 확인 뒤 `git reset --hard <Bk 직전 커밋>`도 쓸 수 있다. 발행 뒤에는 reset하지 않고 revert 커밋을 다음 dev 번호로 낸다. 받은 사용자가 갱신되도록 버전을 반드시 올린다.
- 3.0.0 GA 발행 뒤에는 B2~B5를 저장소에서 되돌리지 않는다. 앞으로 고치는 커밋을 내고, 사용자에게는 위 사용자 쪽 절차를 안내한다.

## 제거 일정

| 대상 | 상태 | 제거 버전 |
|---|---|---|
| dev-toolkit | 껍데기(요소 없음, 13개 의존) | 3.2.0 |

제거 버전의 원천은 `docs/taxonomy/taxonomy.json`의 `deprecated`다. CHANGELOG, dev-toolkit README, core `data/deprecated-plugins.json`, marketplace 설명은 이 값에서 생성하거나 대조한다.
