# review

SDLC 리뷰 단계를 맡는 역할 플러그인이다. 변경 묶음, 커밋, 릴리스 준비 상태를 리뷰하고 머지 전에 게이트를 건다.

다음은 이 플러그인에 두지 않는다.

- 언어별 리뷰어 에이전트(java-reviewer 등): 스택 플러그인 `lang-toolkit`, `web-frontend`, `mobile`에 있다.
- 보안 리뷰어와 DB 리뷰어: 대상 플러그인 `security`, `data-db`에 있다.

리뷰 워크플로는 이 에이전트들을 슬롯으로 불러 쓴다. 해당 플러그인이 설치되어 있지 않으면 그 슬롯은 `general-purpose`로 대체된다.

## 설치

```
claude plugin install review@act
```

allinone을 설치했다면 따로 설치하지 않아도 된다.

## 옮겨 온 요소

아래 표는 `scripts/gen_taxonomy.py`가 만든다. 손으로 고치지 않는다.

<!-- gen:moved-in -->
<!-- /gen:moved-in -->
