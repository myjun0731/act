# design-eng

웹 UI의 모션과 디자인 완성도를 다루는 디자인 엔지니어링 플러그인이다. 애니메이션을 넣을 곳을 고르고, 모션을 정확한 용어로 설명하고, 기존 애니메이션 코드를 감사·리뷰하는 스킬 7개가 들어 있다.

```
/plugin install design-eng --marketplace myjun0731/act
```

## 들어 있는 것
| 스킬 | 하는 일 | 호출 |
|---|---|---|
| apple-design | Apple식 유체·물리 모션과 재질·타이포 원칙을 웹으로 옮김 | 자동 |
| emil-design-eng | Emil Kowalski의 UI 완성도·컴포넌트·애니메이션 판단 원칙 | 자동 |
| animation-vocabulary | 애매한 모션 묘사를 정확한 용어로 바꿔 줌 | 자동 |
| find-animation-opportunities | 애니메이션이 필요한 곳과 필요 없는 곳을 구분해 제안 (읽기 전용) | 자동 |
| improve-animations | 코드베이스의 모션을 감사하고 실행 계획을 만듦 (읽기 전용, `execute <plan>`만 격리 워크트리에서 실행) | 자동 |
| review-animations | 애니메이션 코드를 높은 기준으로 리뷰 | `/design-eng:review-animations` |
| pick-ui-library | 작업에 맞는 프런트엔드 라이브러리 선택 | `/design-eng:pick-ui-library` |

## 의존성
없음. 0.2.0부터 design-for-ai(`ryanthedev/design-for-ai`)에 의존하지 않는다. 디자인 조사·목업 도구가 필요하면 그 저장소에서 따로 설치한다(`NOTICE.md` 참고).

## 라이선스
포함된 자료의 라이선스 고지는 [NOTICE.md](NOTICE.md)에 있다.

스킬 7종은 저장소 소유자가 직접 작성했다(`plugin.json`의 `license`는 `UNLICENSED`). 설치해 쓰는 것과 별개로, 본문을 다른 곳에 옮겨 싣거나 재배포하려면 작성자 허락이 필요하다.
