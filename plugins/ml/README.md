# ml

머신러닝 작업용 스킬 모음이다. PyTorch 패턴, ML 도입 플레이북, 추천 파이프라인 설계, 벵골어 NLP, MLE 워크플로를 다룬다.

```
claude plugin install ml@act
```

- allinone에 포함된다. allinone을 설치했다면 따로 설치하지 않아도 되고, 이 플러그인만 쓰려면 `claude plugin install ml@act`로 설치한다.
- 스킬은 별도 하네스(커맨드·에이전트·훅·메모리) 없이 단독으로 동작해야 하며, `python scripts/check_skills.py --plugin ml` 결과가 ERROR 0이어야 한다.
- 포함된 제3자 자료의 라이선스 고지는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), 항목별 변경 기록은 [ATTRIBUTION.md](ATTRIBUTION.md)에 있다.

## 구성

<!-- inventory:begin -->
### 스킬 (5)

| 스킬 | 설명 |
|---|---|
| `bengali-nlp` | Bengali (Bangla) text processing patterns including Unicode normalization, script detection, tokenization, conjunct handling, and Bangla-specific NLP… |
| `ml-adoption-playbook` | End-to-end methodology for AI agents and software engineers to add machine learning algorithms to existing non-ML codebases. |
| `mle-workflow` | Production machine-learning engineering workflow for data contracts, reproducible training, model evaluation, deployment, monitoring, and rollback. |
| `pytorch-patterns` | PyTorch deep learning patterns and best practices for building robust, efficient, and reproducible training pipelines, model architectures, and data … |
| `recsys-pipeline-architect` | Design composable recommendation, ranking, and feed pipelines using the six-stage Source→Hydrator→Filter→Scorer→Selector→SideEffect framework popular… |

### 에이전트 (1)

| 에이전트 | 설명 |
|---|---|
| `ml:pytorch-build-resolver` | PyTorch runtime, CUDA, and training error resolution specialist. |
<!-- inventory:end -->
