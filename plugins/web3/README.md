# web3

스마트 컨트랙트와 예측시장을 검토할 때 쓰는 웹3 스킬 모음이다. DeFi AMM 보안, EVM 토큰 소수점, keccak256 해시 함정, 예측시장 오라클·리스크 검토를 다룬다.

```
claude plugin install web3@act
```

- allinone에 포함된다. allinone을 설치했다면 따로 설치하지 않아도 되고, 이 플러그인만 쓰려면 `claude plugin install web3@act`로 설치한다.
- 스킬은 별도 하네스(커맨드·에이전트·훅·메모리) 없이 단독으로 동작해야 하며, `python scripts/check_skills.py --plugin web3` 결과가 ERROR 0이어야 한다.
- 포함된 제3자 자료의 라이선스 고지는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), 항목별 변경 기록은 [ATTRIBUTION.md](ATTRIBUTION.md)에 있다.

## 구성

<!-- inventory:begin -->
### 스킬 (5)

| 스킬 | 설명 |
|---|---|
| `defi-amm-security` | Security checklist for Solidity AMM contracts, liquidity pools, and swap flows. |
| `evm-token-decimals` | Prevent silent decimal mismatch bugs across EVM chains. |
| `nodejs-keccak256` | Prevent Ethereum hashing bugs in JavaScript and TypeScript. |
| `prediction-market-oracle-research` | Research prediction markets as data sources or oracle signals for products, agents, dashboards, and corporate decision intelligence. |
| `prediction-market-risk-review` | Review prediction-market, basket, oracle, and trading-agent workflows for compliance, safety, data-quality, privacy, and execution risk. |
<!-- inventory:end -->
