# data-db

DB 엔진, SQL, 스키마·데이터 이관을 다룰 때 쓰는 플러그인이다. 관계형 DB(PostgreSQL·MySQL)의 스키마 설계와 쿼리 튜닝, 마이그레이션 작성과 검증, 대량 데이터 적재, ClickHouse 분석 쿼리, Redis 캐시·락을 다룬다. 언어별 영속 라이브러리(MyBatis·JPA 등)는 lang-toolkit이 맡는다.

```
claude plugin install data-db@act
```

- 스킬은 별도 하네스(커맨드·에이전트·훅·메모리) 없이 단독으로 동작해야 하며, `python scripts/check_skills.py --plugin data-db` 결과가 ERROR 0이어야 한다.
- 워크플로 4개는 모두 읽기 전용이다. DB에 직접 붙지 않고 저장소의 SQL·매퍼·DDL과 스키마 스냅샷만 읽는다. 쓰는 법은 [workflows/README.md](workflows/README.md)에 있다.
- `migration-readiness`는 research 플러그인의 `impact-analysis`를 함께 돌린다. research가 없으면 그 단계는 실패로 기록되고, 나머지 결과로 보고서를 만든다.
- 포함된 제3자 자료의 라이선스 고지는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), 항목별 출처와 변경 기록은 [ATTRIBUTION.md](ATTRIBUTION.md)에 있다.

## 구성

<!-- inventory:begin -->
### 스킬 (9)

| 스킬 | 설명 |
|---|---|
| `clickhouse-io` | ClickHouse database patterns, query optimization, analytics, and data engineering best practices for high-performance analytical workloads. |
| `data-throughput-accelerator` | Diagnose and accelerate large data movement — ingestion, backfill, export, ETL, warehouse loading, manifest catch-up, and table synchronization — by i… |
| `database-migration` | Execute database migrations across ORMs and platforms with zero-downtime strategies, data transformation, and rollback procedures. |
| `database-migrations` | Safe, reversible database migration patterns: forward-only production changes, expand-contract zero-downtime renames, concurrent indexes, batched bac… |
| `mysql-patterns` | MySQL and MariaDB schema, query, indexing, transaction, replication, and connection-pool patterns for production backends. |
| `postgres-patterns` | PostgreSQL database patterns for query optimization, schema design, indexing, and security. |
| `postgresql-table-design` | Use this skill when designing or reviewing a PostgreSQL-specific schema. |
| `redis-patterns` | Redis data structure patterns, caching strategies, distributed locks, rate limiting, pub/sub, and connection management for production applications. |
| `sql-optimization-patterns` | Master SQL query optimization, indexing strategies, and EXPLAIN analysis to dramatically improve database performance and eliminate slow queries. |

### 에이전트 (4)

| 에이전트 | 설명 |
|---|---|
| `data-db:database-architect` | Expert database architect specializing in data layer design from scratch, technology selection, schema modeling, and scalable database architectures. |
| `data-db:database-optimizer` | Expert database optimizer specializing in modern performance tuning, query optimization, and scalable architectures. |
| `data-db:database-reviewer` | PostgreSQL database specialist for query optimization, schema design, security, and performance. |
| `data-db:sql-pro` | Master modern SQL with cloud-native databases, OLTP/OLAP optimization, and advanced query techniques. |

### 워크플로 (4)

| 워크플로 | 설명 |
|---|---|
| `/data-db:db-diff` | 두 개 이상 DB의 스키마 스냅샷 차이를 계산하고 이관 심각도·방언 함정을 분류해 이관 보고서와 ADR로 묶는다. |
| `/data-db:migration-readiness` | migration-verify, impact-analysis, db-diff를 차례로 돌려 이관 준비 판정 보고서 하나로 합친다. |
| `/data-db:migration-verify` | 버전 업그레이드·DB 방언 전환·레거시 현대화 단위를 모아 동등성·이관 함정·롤백·테스트 공백 기준으로 검증한다. |
| `/data-db:sql-db-audit` | SQL·MyBatis 매퍼·마이그레이션 DDL을 정합성·방언 일관성·최적화·스키마 설계 기준으로 감사하고 심각도 순 보고서를 낸다. |
<!-- inventory:end -->

## 옮겨 온 요소

아래 표는 `scripts/gen_taxonomy.py`가 만든다. 손으로 고치지 않는다.

<!-- gen:moved-in -->
| 종류 | 이전 호출명 | 새 호출명 |
|---|---|---|
| skill | `dev-toolkit:data-throughput-accelerator` | `data-db:data-throughput-accelerator` |
| skill | `dev-toolkit:database-migration` | `data-db:database-migration` |
| skill | `dev-toolkit:database-migrations` | `data-db:database-migrations` |
| skill | `dev-toolkit:mysql-patterns` | `data-db:mysql-patterns` |
| skill | `dev-toolkit:postgres-patterns` | `data-db:postgres-patterns` |
| skill | `dev-toolkit:postgresql-table-design` | `data-db:postgresql-table-design` |
| skill | `dev-toolkit:sql-optimization-patterns` | `data-db:sql-optimization-patterns` |
| agent | `dev-toolkit:database-architect` | `data-db:database-architect` |
| agent | `dev-toolkit:database-optimizer` | `data-db:database-optimizer` |
| agent | `dev-toolkit:database-reviewer` | `data-db:database-reviewer` |
| agent | `dev-toolkit:sql-pro` | `data-db:sql-pro` |
| workflow | `dev-toolkit:db-diff` | `data-db:db-diff` |
| workflow | `dev-toolkit:migration-readiness` | `data-db:migration-readiness` |
| workflow | `dev-toolkit:migration-verify` | `data-db:migration-verify` |
| workflow | `dev-toolkit:sql-db-audit` | `data-db:sql-db-audit` |
<!-- /gen:moved-in -->
