# 출처 (Attribution)

이 플러그인의 스킬은 ECC(https://github.com/affaan-m/ECC, MIT License, © 2026 Affaan Mustafa)
커밋 `4adeee6732a12d1540f49a4d50a38ce8c97f9a53`에서 선별 내재화한다.

- 각 스킬의 SKILL.md frontmatter `metadata.origin`을 보존한다. `origin`이 `ECC`가 아닌 스킬(community 등)은
  ECC 저장소에 기여된 원 저작자를 아래 목록에 함께 적는다.
- ECC 하네스 전용 참조(커맨드·에이전트·훅·메모리·런타임)를 걷어내거나 "있으면 적용"으로 바꾼 내용은 스킬별로 적는다.
- 재배포 시 본 표기를 유지할 것.

## 가져온 스킬 (W2, 0.1.0)

- clickhouse-io, redis-patterns

### 변경한 내용
- clickhouse-io: 예시의 오류를 고쳤다. ReplacingMergeTree `ORDER BY`에서 timestamp 제외(중복 제거 키는 ORDER BY 전체), `AggregateFunction(count)`·`sumState(toUInt64(...))`처럼 상태 타입을 테이블 정의와 맞춤, 리텐션 쿼리의 가입일을 사용자별로 따로 계산, JS 클라이언트에 `date_time_input_format: 'best_effort'`, pg `connect()` 후 `LISTEN`(NOTIFY는 유실될 수 있다는 주석), 정렬 키는 카디널리티가 낮은 열부터, `FINAL` 회피 설명을 정확하게.
- redis-patterns: Bloom filter와 HyperLogLog 행을 나눔, 관리가 멈춘 `redlock-py` 대신 유지되는 Redlock 구현 안내, Streams 소비자 예시에 `BUSYGROUP`만 무시하는 그룹 생성, 재시작 뒤 자기 pending 재처리·`XAUTOCLAIM`·MAXLEN으로 잘린 항목 처리 추가, 클러스터 예시를 redis-py의 `ClusterNode`·`require_full_coverage`로.
- 위에 적은 곳 말고는 원본 그대로.
