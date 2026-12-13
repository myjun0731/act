# mobile

Android/KMP·Compose·Flutter/Dart로 모바일 앱을 만들 때 쓰는 스킬과 에이전트를 담는다.

```
claude plugin install mobile@act
```

- allinone에 포함된다. allinone을 설치했다면 따로 설치하지 않아도 되고, 이 플러그인만 쓰려면 `claude plugin install mobile@act`로 설치한다.
- 스킬은 별도 하네스(커맨드·에이전트·훅·메모리) 없이 단독으로 동작해야 하며, `python scripts/check_skills.py --plugin mobile` 결과가 ERROR 0이어야 한다.
- Swift/iOS 스킬 7개와 Swift 에이전트 2개는 Apple 플랫폼(iOS·macOS) 개발용이라 넣지 않았다(목록은 [ATTRIBUTION.md](ATTRIBUTION.md)). iOS 빌드도 이 저장소 범위 밖이다.
- 포함된 제3자 자료의 라이선스 고지는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), 항목별 변경 기록은 [ATTRIBUTION.md](ATTRIBUTION.md)에 있다.

## 구성

<!-- inventory:begin -->
### 스킬 (5)

| 스킬 | 설명 |
|---|---|
| `android-clean-architecture` | Clean Architecture patterns for Android and Kotlin Multiplatform projects — module structure, dependency rules, UseCases, Repositories, and data laye… |
| `compose-multiplatform-patterns` | Compose Multiplatform and Jetpack Compose patterns for KMP projects — state management, navigation, theming, performance, and platform-specific UI. |
| `dart-flutter-patterns` | Production-ready Dart and Flutter patterns covering null safety, Freezed immutable state, async composition, widget architecture, state management (B… |
| `flutter-dart-code-review` | Library-agnostic Flutter/Dart code review checklist covering widget best practices, state management (BLoC, Riverpod, Provider, GetX, MobX, Signals),… |
| `kotlin-coroutines-flows` | Kotlin Coroutines and Flow patterns for Android and KMP — structured concurrency, Flow operators, StateFlow, error handling, and testing. |

### 에이전트 (2)

| 에이전트 | 설명 |
|---|---|
| `mobile:dart-build-resolver` | Dart/Flutter build, analysis, and dependency error resolution specialist. |
| `mobile:flutter-reviewer` | Flutter and Dart code reviewer. |
<!-- inventory:end -->
