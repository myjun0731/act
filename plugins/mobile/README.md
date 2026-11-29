# mobile

모바일 스킬: Android/KMP·Compose·Flutter/Dart. ECC(MIT) 내재화.


```
claude plugin install mobile@act
```

- **opt-in**: allinone에 포함되지 않는다. 필요할 때만 `claude plugin install mobile@act`로 설치한다.
- **독립 동작**: ECC 하네스(커맨드·에이전트·훅·메모리) 없이 동작하도록 고쳐서 넣는다. `python scripts/check_skills.py --plugin mobile`이 ERROR 0이어야 한다.
- Swift/iOS 스킬 7개와 Swift 에이전트 2개는 Apple 플랫폼(iOS·macOS) 개발용 항목 — 사용자 결정으로 제거했다(목록은 [ATTRIBUTION.md](ATTRIBUTION.md)). iOS 빌드도 이 저장소 범위 밖이다.
- 출처와 변경 내용은 [ATTRIBUTION.md](ATTRIBUTION.md), 원본 라이선스는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)에 있다.

## 구성

<!-- inventory:begin -->
### 스킬 (5)

| 스킬 | 설명 |
|---|---|
| `android-clean-architecture` | Clean Architecture patterns for Android and Kotlin Multiplatform projects — module structure, dependency rules, UseCases, Repositories, and data laye… |
| `compose-multiplatform-patterns` | Compose Multiplatform and Jetpack Compose patterns for KMP projects — state management, navigation, theming, performance, and platform-specific UI. |
| `dart-flutter-patterns` | Production-ready Dart and Flutter patterns covering null safety, immutable state with Freezed, async composition, widget architecture, state manageme… |
| `flutter-dart-code-review` | Library-agnostic Flutter/Dart code review checklist covering widget best practices, state management patterns (BLoC, Riverpod, Provider, GetX, MobX, … |
| `kotlin-coroutines-flows` | Kotlin Coroutines and Flow patterns for Android and KMP — structured concurrency, Flow operators, StateFlow, error handling, and testing. |

### 에이전트 (2)

| 에이전트 | 설명 |
|---|---|
| `mobile:dart-build-resolver` | Dart/Flutter build, analysis, and dependency error resolution specialist. |
| `mobile:flutter-reviewer` | Flutter and Dart code reviewer. |
<!-- inventory:end -->
