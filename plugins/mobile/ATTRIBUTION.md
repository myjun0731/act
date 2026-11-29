# 출처 (Attribution)

이 플러그인의 스킬은 ECC(https://github.com/affaan-m/ECC, MIT License, © 2026 Affaan Mustafa)
커밋 `4adeee6732a12d1540f49a4d50a38ce8c97f9a53`에서 선별 내재화한다.

- 각 스킬의 SKILL.md frontmatter `metadata.origin`을 보존한다. `origin`이 `ECC`가 아닌 스킬(community 등)은
  ECC 저장소에 기여된 원 저작자를 아래 목록에 함께 적는다.
- ECC 하네스 전용 참조(커맨드·에이전트·훅·메모리·런타임)를 걷어내거나 "있으면 적용"으로 바꾼 내용은 스킬별로 적는다.
- 재배포 시 본 표기를 유지할 것.

## 가져온 스킬 (W3, 0.1.0)

- android-clean-architecture, compose-multiplatform-patterns, kotlin-coroutines-flows, dart-flutter-patterns, flutter-dart-code-review,
  swiftui-patterns, swift-actor-persistence, swift-concurrency-6-2, swift-protocol-di-testing, liquid-glass-design, foundation-models-on-device, ios-icon-gen(+ scripts)
- 원 기여자: ios-icon-gen — origin `community`.
- **ios-icon-gen 스크립트는 네트워크를 쓴다**: `scripts/iconify_gen.sh`가 https://api.iconify.design 에서 SVG를 내려받는다(macOS `sips` 변환). `generate_icons.swift`는 로컬 SF Symbols만 쓴다.

### 변경한 내용
- dart-flutter-patterns: ECC 규칙 파일(`rules/dart/`) 안내 삭제.
- ios-icon-gen (보안 수정):
  - `iconify_gen.sh preview`가 예측 가능한 `/tmp/iconify_preview_*` 경로에 쓰던 것을 `mktemp -d` 개인 폴더로 바꿨다(공용 머신에서 심볼릭 링크 공격 방지).
  - 기본 출력 폴더 `/tmp/icons` → `./icons`(iconify_gen.sh·generate_icons.swift 모두).
  - 아이콘 ID·에셋 이름·`--color`·`--size`·`--limit`·`--prefix`를 허용 문자로 검증한다. 경로(`../`)와 URL에 그대로 들어가던 값이다.
  - SKILL.md의 `$SKILL_DIR/` 경로를 `${CLAUDE_PLUGIN_ROOT}/skills/ios-icon-gen/`로.
- ios-icon-gen (동작 수정):
  - `iconify_gen.sh`: `--limit`가 32보다 작아도 지정한 개수만 보이게(API가 최소 32개를 돌려준다), `collections`도 python 확인(`require_python`)을 먼저 한다. sips가 없으면 내려받기 전에 멈추고(`require_sips`), sips 변환이 실패하면 경고만 하고 0으로 끝나던 것을 오류로 멈추게(SVG는 남기고 Contents.json은 쓰지 않음) 했다. python3가 없으면 `python`을 쓴다.
  - `generate_icons.swift`: 에셋 이름을 bash 스크립트와 같은 규칙으로 검증(경로 이탈 방지), PNG를 화면 배율과 무관하게 지정한 픽셀 크기로 그리도록 `NSBitmapImageRep`에 직접 렌더링.
  - SKILL.md: Iconify 경로가 macOS(`sips`)와 python3가 필요하다는 점을 적었다.
- swift-actor-persistence: 파일을 읽거나 디코딩하지 못하면 빈 저장소로 시작해 다음 저장 때 원본을 덮어쓰던 예시를, 손상된 파일을 `*.corrupt-<시각>`으로 옮긴 뒤 시작하고 옮기지 못하면 저장·삭제가 그 오류를 던지도록 바꿨다(Key Design Decisions 표에 한 줄 추가).
- 2.1.0 개발 중 예시·설명을 현재 버전에 맞게 고친 스킬: android-clean-architecture, compose-multiplatform-patterns, dart-flutter-patterns, flutter-dart-code-review, foundation-models-on-device, kotlin-coroutines-flows, liquid-glass-design, swift-concurrency-6-2, swift-protocol-di-testing.
- swiftui-patterns 본문은 원본 그대로.

## 에이전트 (ECC 내재화, 0.2.0)
flutter-reviewer, dart-build-resolver, swift-reviewer, swift-build-resolver — 출처 ECC@`4adeee6`(`agents/`), MIT
- swift-reviewer의 description "Use for all … code changes. MUST BE USED for … projects." → "Use when reviewing … code changes."로 바꿨다(모든 변경에 자동 위임되지 않게 — dev-toolkit java-reviewer와 같은 규칙). 나머지 셋의 description은 원본 그대로.
- 각 파일의 "Prompt Defense Baseline"(간접 프롬프트 주입 방어) 섹션은 그대로 둔다.
- 본문을 고친 에이전트: dart-build-resolver(build_runner 2.7.0부터 `--delete-conflicting-outputs`가 기본 동작이라, 강제 재생성은 `build_runner clean` 후 `build`), swift-reviewer(Swift 6 툴체인의 `swift format`을 먼저 쓰고, 없으면 단독 `swift-format`; ECC 규칙 파일 참조 삭제), flutter-reviewer(Flutter 3.50+의 `material_ui`·`cupertino_ui` 패키지 안내, Kotlin 함수인 `requireNotNull`을 Dart의 `ArgumentError.checkNotNull`로, `security-reviewer` 인계는 "dev-toolkit 플러그인이 설치돼 있으면"으로 하고 없으면 CRITICAL로 보고하고 멈춘다), swift-build-resolver(ECC 규칙 파일 `swift/*` 참조를 "프로젝트 규칙이 있으면 따른다"로).
- dev-toolkit `review-changes` 워크플로가 Dart·Swift 변경을 flutter-reviewer·swift-reviewer로 보낸다(미설치 시 제네릭 리뷰).
