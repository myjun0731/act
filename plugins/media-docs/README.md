# media-docs

영상과 발표 자료를 만들 때 쓰는 스킬 모음이다. Manim·Remotion 영상, UI 데모 녹화, HTML 슬라이드, 영상 편집·생성(MCP/API 키 선택)을 다룬다.

```
claude plugin install media-docs@act
```

- allinone에 포함된다. allinone을 설치했다면 따로 설치하지 않아도 되고, 이 플러그인만 쓰려면 `claude plugin install media-docs@act`로 설치한다.
- 스킬은 별도 하네스(커맨드·에이전트·훅·메모리) 없이 단독으로 동작해야 하며, `python scripts/check_skills.py --plugin media-docs` 결과가 ERROR 0이어야 한다.
- 포함된 제3자 자료의 라이선스 고지는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), 항목별 변경 기록은 [ATTRIBUTION.md](ATTRIBUTION.md)에 있다.

## 구성

<!-- inventory:begin -->
### 스킬 (9)

| 스킬 | 설명 |
|---|---|
| `blender-motion-state-inspection` | Inspects Blender characters, rigs, poses, animation retargeting, ground contact, facing direction, or model-vs-motion alignment where screenshots alo… |
| `fal-ai-media` | Unified media generation via fal.ai MCP — image, video, and audio. |
| `frontend-slides` | Create stunning, animation-rich HTML presentations from scratch or by converting PowerPoint files. |
| `google-workspace-ops` | Operate across Google Drive, Docs, Sheets, and Slides as one workflow surface for plans, trackers, decks, and shared documents. |
| `manim-video` | Build reusable Manim explainers for technical concepts, graphs, system diagrams, and product walkthroughs, then hand off to a video editor or composi… |
| `nutrient-document-processing` | Process, convert, OCR, extract, redact, sign, and fill documents using the Nutrient DWS API. |
| `ui-demo` | Record polished UI demo videos using Playwright. |
| `video-editing` | AI-assisted video editing workflows for cutting, structuring, and augmenting real footage. |
| `videodb` | Ingest, index, search, edit, and monitor video and audio with the VideoDB Python SDK — spoken and scene indexes, timestamped clips, transcoding, time… |
<!-- inventory:end -->
