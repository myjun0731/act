# data-db

ClickHouse 분석 쿼리와 Redis 캐시·락 같은 비관계형 데이터 저장소를 다룰 때 쓰는 스킬 2개를 담는다. 관계형 DB(PostgreSQL·MySQL·MyBatis·JPA) 스킬은 dev-toolkit에 있다.

```
claude plugin install data-db@act
```

- allinone에 포함되지 않는 opt-in 플러그인이다. 필요할 때만 `claude plugin install data-db@act`로 설치한다.
- 스킬은 별도 하네스(커맨드·에이전트·훅·메모리) 없이 단독으로 동작해야 하며, `python scripts/check_skills.py --plugin data-db` 결과가 ERROR 0이어야 한다.
- 포함된 제3자 자료의 라이선스 고지는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), 항목별 변경 기록은 [ATTRIBUTION.md](ATTRIBUTION.md)에 있다.

## 구성

<!-- inventory:begin -->
### 스킬 (2)

| 스킬 | 설명 |
|---|---|
| `clickhouse-io` | ClickHouse database patterns, query optimization, analytics, and data engineering best practices for high-performance analytical workloads. |
| `redis-patterns` | Redis data structure patterns, caching strategies, distributed locks, rate limiting, pub/sub, and connection management for production applications. |
<!-- inventory:end -->
