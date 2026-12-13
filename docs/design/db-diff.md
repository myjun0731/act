# db-diff design (new dev-toolkit dynamic workflow)

> Source: output of the `arch:design-approaches` workflow (16 agents; 3 approaches × 4 judging lenses → synthesis).
> Status: implemented (phases 1 and 2, since dev-toolkit 0.10.3). This document is the design rationale (ADR) for `db-diff.js`.
> db-diff analyzes structural differences between two or more DB targets, read-only. It is meant for migration preparation, comparison against the production original, and dialect-switch verification.

---

## ① Recommended design — ports and adapters on a snapshot contract

The core change: db-diff compares the canonical snapshots (contracts) of two DBs instead of connecting to two DBs and comparing them. That one decision settles security, the delegation boundary and testability together.

### 1. Location and form
- `plugins/dev-toolkit/workflows/db-diff.js` holds the generic skeleton only. Connecting, querying and the authoritative trap judgment are left to something outside (an external DB query tool or a domain plugin).
- It is a leaf and never calls `workflow()` internally. That keeps it within the one-level nesting limit, so migration-readiness can attach db-diff as a leaf.
- Add one row to the `workflows/README.md` table.

### 2. Boundary artifact — canonical schema snapshot contract (contract-first, the only input)
One machine-checkable JSON per target. This is the only input shape db-diff consumes:
```
{ label, dialect, scope:{schema, tableGlob},
  tables:[{ name,
    columns:[{name, rawType, normType, nullable, default, identity, ordinal}],
    primaryKey:[...], foreignKeys:[{columns,refTable,refColumns}],
    indexes:[{name,columns,unique}], constraints:[{name,kind,expr}] }] }
```
- The contract has no host, port, user, password, connectionString or real row-value fields. There is nothing in the structure through which secrets, IPs or customer data could reach the report, so the security comes from the design itself.
- `label` is not a DSN. It is an opaque logical name from db-targets.json (for example `mariadb-legacy-6`).
- To avoid dialect loss, both `rawType` (the original type string) and `normType` (the dialect-neutral canonical type) are kept.
- `identity` says whether the column auto-increments (AUTO_INCREMENT, SERIAL, `GENERATED … AS IDENTITY`, a nextval default); `autoIncrement` in the input is accepted too. If the baseline has it and the target does not, the finding is `identity_dropped` = high: after cutover, an INSERT that omits the id fails. A type-only comparison missed this difference in a real run.

### 3. Outbound port = DatabaseIntrospectionPort, three adapters
db-diff depends only on a port that promises "a canonical snapshot is supplied for this label":
- (a) provided: receives an already dumped snapshot/DDL JSON through args or a file and normalizes it (default).
- (b) instructed: if there is no snapshot, prints per-dialect read-only query instructions (a set of `SELECT ... FROM information_schema.{columns,table_constraints,key_column_usage,statistics}`, zero writes) and stops early with `needs snapshot`. The user runs them with an external DB query tool (from a domain plugin) and feeds the result back; the analysis happens on the second run. db-diff never calls the external DB query tool itself.
- (c) domain-specific adapter: the domain plugin's job. act has only the generic (a)(b) skeleton.

So the delegation boundary is exactly one port contract.

### 4. Flow (reuses the existing sql-db-audit skeleton: collect → fan-out → rebut → synthesize)
1. Collect (phase `Collect`, effort:'low', mechanical): parse args, either a free-text string such as `"A vs B, schema public"` or the object `{targets, scope, options}`. Convert the supplied snapshots into the canonical contract and make sure there are two or more. If there are none, print the instructed adapter output and stop. Snapshots that violate the contract (containing secret or row-value fields) are rejected.
2. Multi-dimensional fan-out (`parallel`): for N>2, each target is compared pairwise against `targets[0]` as the baseline. The dimensions are data in a registry at the top of the file. (Design-time plan. The implementation replaced this fan-out with a deterministic diff plus classification, see the implementation notes below. Of the agent steps, only classify (`Classify`), profile classify (`Profile`) and the report (`Diff report`) run on `data-db:database-reviewer`, which has no Write/Edit, under ADR-047; when that agent is not installed, each of the three falls back to a generic agent and records a `degraded` entry. The two collect steps (`Collect snapshots`, `Collect profiles`) are generic `model:'haiku'` agents with no agentType, held read-only only by the prompt's tool rule (Read only; no shell, DB connection or file writes).)
   - `schema` → agentType database-architect (implementation: deterministic `computeDiffs` + `data-db:database-reviewer` classification): table presence/absence, column set, type, NULL, default, PK/FK, index and constraint differences. postgresql-table-design skill.
   - `dialect` → agentType sql-pro (implementation: folded into the same `data-db:database-reviewer` classification prompt): type mapping (varchar/number↔text/numeric), functions, syntax, casts, identifier case. It uses a `(source→target)` dialect rule pack; the mariadb→postgresql pack includes the integer setString, varchar(n) temporal cast, date_format and substring_index traps. It only shows candidates. The authoritative judgment belongs to the domain plugin's migration trap checks.
   - `data_profile` → agentType database-optimizer (implementation: deterministic `computeProfileDiffs` + `data-db:database-reviewer` classification), only when `options.dataProfile===true`: row counts, NULL ratios, value domains. Aggregates and buckets only, masked samples, count caps. Off by default.
3. Rebuttal verification (`parallel`): each finding is rebutted independently. Noise such as collation, identifier case or vendor default indexes gets `real=false`. The VERDICT schema `{real, reason}` is unchanged.
4. Synthesize (phase `Report` in the implementation, agentType `data-db:database-reviewer`; the design named database-architect): a Korean Markdown diff report in severity order (data loss > type incompatibility > function/cast > minor) plus a migration ADR (context, alternatives, decision, consequences) using the architecture-decision-records skill. Structural differences only, data values masked. If there are no differences, the report says PASS. The ADR file is created only after the user approves it.

### 5. Rationale for the recommendation (per judging lens)
- Migration fit and completeness: with dialect rule packs and the registry, a new combination such as oracle→tibero is added by configuration alone (open-closed). This bears directly on major-version upgrades and MariaDB→PG migration work.
- Security (top priority): secret, IP and row-value fields do not exist in the contract, so the leak path is closed. Of the three approaches, this one gives the strongest guarantee.
- Delegation boundary with the external DB query tool: one port contract. The core holds no means of execution.
- migration-readiness integration: the findings shape matches sql-db-audit and migration-verify, so db-diff joins by adding one entry, `'db-diff'`, to `LEAVES`.
- Simplicity: as a leaf it meets the one-level nesting limit without effort, and it reuses the existing skeleton.

---

## ② Ideas grafted from the other approaches

- (risk approach) Failure isolation: if one target's snapshot is missing, only that target is marked "not collected" and the other pair comparisons continue. Isolation is per pair, so an A-vs-B failure does not contaminate A-vs-C.
- (risk approach) Provenance label: two snapshots taken at different times can produce "ghost diffs". A non-secret source/time label is accepted through args and stated in the report, with a warning when it is missing. This works with the ban on Date.now().
- (risk approach) Second look at rawType: so that over-normalization does not hide dialect-specific differences, the dialect diff checks rawType as well as normType.
- (risk approach) One completeness pass: as in the migration-verify pattern, a critic adds "unchecked traps" once after rebuttal, to catch false negatives (missed migration traps).
- (mvp approach) Second-run round-trip guidance: on the instructed path, a `note` spells out the next step ("run the external DB query tool, then call again") so the user does not forget to feed the result back.
- (mvp approach) Snapshot source and scope in the report, so a person can judge freshness mismatches.

---

## ③ Trade-offs, risks and mitigations

### Trade-offs (deliberately given up)
- Immediacy: compared with a live connector, there is one extra hand-off step ("take the snapshot first"). In return the result is reproducible, auditable and safer. The instructed adapter softens this by handing over ready-to-run queries.
- Contract schema upkeep: a mapping table that normalizes information_schema dialect differences has to be maintained. The mapping knowledge is already in the postgres/mysql-patterns skills, and keeping normType and rawType together prevents loss.
- Initial work in two places: act has only the skeleton; real use needs a domain plugin adapter.
- Simplified N-way comparison: pairwise against the baseline only, no three-way cross matrix. That is enough for migration work.

### Risks and mitigations
| Risk | Mitigation |
|---|---|
| Connection info or row values mixed into a snapshot | The collect step **rejects** contract-violating snapshots (schema validation), drops fields outside the allowlist, second scrub at the report layer |
| data_profile accidentally ON leaks customer data | Off by default, aggregates/buckets only, raw rows forbidden, masked samples, a "data profile included" warning badge in the report |
| DSN/host typed into a label | State that a label may only be a db-targets.json logical name; warn when a host/IP pattern is detected |
| False diffs from information_schema dialect differences | The dialect dimension first judges "mapping equivalence" to separate notation differences from semantic ones; the rebuttal step removes weak findings |
| False positives (collation, case, vendor defaults) | Noise rebuttal in the verification step; lean to real=false when unsure |
| Snapshot time mismatch → ghost diff | Record the provenance label and scope in the report |
| Second-run round trip not completed | A note telling the user to run the external DB query tool and call again |
| Dialect rule pack duplicates or drifts from the domain migration trap checks | The db-diff pack stays at the "structure and type mapping" level; mapper-SQL-level traps are delegated to the domain plugin, and the boundary is documented |
| db-targets.json or snapshots taken outside | State the local-only, no-commit rule in the report header and the query instruction block |
| Overly broad scope glob → token explosion | Narrow scope by default (explicit scope recommended), collect at effort:'low', medium/large install-size guidance |

---

## ④ Decision records (ADR)

### ADR-001: db-diff does not connect to a DB and consumes only the canonical snapshot contract
- Context: major-version upgrades, MariaDB→PG dialect switches and comparison against the production original come up again and again, and no tool analyzes the structural difference between two DBs. act dev-toolkit, though, is a generic, publicly distributed package, and connection info and customer data must never come in as plain text (security first).
- Alternatives: (A) a built-in live connector: fast, but it brings write risk, puts connection info inside act and lets failures propagate. (B) the external DB query tool also does the diff: generic reuse is lost. (C) compare only code and mappers (the existing sql-db-audit): the gap of comparing DB instances stays open.
- Decision: reject (A), (B) and (C). Adopt ports and adapters on a snapshot contract, taking in the risk approach's failure isolation, provenance label and completeness pass. db-diff has no connection code and gets snapshots only through the provided/instructed adapters.
- Consequences:
  - Positive: with no live handle, writes are impossible by structure, so read-only does not depend on discipline. With no secret, IP or row-value fields, the leak surface shrinks at the source. It can be tested with sample JSON and no connection. Dimensions and dialect packs are added by configuration alone.
  - Negative: a two-step hand-off with the snapshot first (a manual round trip), upkeep of the contract normalization mapping, and a separate domain adapter to build.
  - Migration: joins migration-readiness `LEAVES` as a leaf, and the report gains "schema/dialect structural differences (db-diff)". No rollback needed (read-only, non-destructive).

### ADR-002: the data profile diff is opt-in, off by default
- Context: row counts, NULL ratios and value distributions help migration verification, but they are costly and touch customer-data confidentiality.
- Decision: an `options.dataProfile` toggle, false by default. Even when it is on, only aggregates, buckets and masked values are used, never raw rows.
- Consequences: the default path is safe and cheap. Distribution analysis happens only through a deliberate, reversible toggle, and the report carries a warning badge.

### DSL compliance check
`export const meta` literal first · plain JS · no `Date.now()`/`Math.random()`/`new Date()` (if a timestamp is needed, a provenance label through args) · only phase/agent/parallel/pipeline/log · no internal `workflow()` call (fixed as a leaf) · agentType: `data-db:database-reviewer` for classify, profile and report (the design named database-architect, database-optimizer, sql-pro; ADR-047 keeps write-capable agents out of read-only steps), with a generic-agent fallback recorded as `degraded` when it is missing; the collect steps are generic `model:'haiku'` agents without an agentType.

### Reference implementations (compare during implementation)
- `plugins/dev-toolkit/workflows/sql-db-audit.js` — fan-out, verification and report skeleton, FINDINGS/VERDICT schema
- `plugins/dev-toolkit/workflows/migration-verify.js` — completeness loop, rebuttal verify helper
- `plugins/dev-toolkit/workflows/migration-readiness.js` — leaf synthesis, where `LEAVES` is extended
- New: `plugins/dev-toolkit/workflows/db-diff.js` (+ one row in the `workflows/README.md` table)

---

## Implementation checklist

- [x] `plugins/dev-toolkit/workflows/db-diff.js` — the flow above (collect → fan-out → rebut → synthesize), snapshot contract validation (forbidden fields rejected), dialect rule pack registry, data_profile opt-in.
- [x] One db-diff row in the `workflows/README.md` leaf table + SDLC mapping.
- [x] `'db-diff'` added to `migration-readiness.js` `LEAVES` (optional).
- [ ] The domain-specific adapter (executing the instructed queries) belongs to the domain plugin / external DB query tool (outside act).
- [x] `check_refs` / `node --check` passed, then a dev seed.

---

## Verification notes (before implementation, checked against the codebase)

Verdict: implementable. The one defect is resolved by leaving it out of the phase 1 scope.

Confirmed by checking the code:
- The agentTypes then planned (database-architect, database-optimizer, sql-pro; the implementation uses data-db:database-reviewer instead, ADR-047), the 7 skills and the skeleton workflows (sql-db-audit, migration-verify, migration-readiness) all exist.
- The DSL constraints are met (meta first, no `Date.now()`, leaf only). Once implemented, every agentType and skill reference resolves, so check_refs stays green.
- migration-readiness passes args unchanged to each leaf (`runLeaf(n, args)`, migration-readiness.js:25), so with a composite args object db-diff can join.

To resolve:
1. [Defect] ADR-001 contradicts ADR-002. The schema contract excludes data fields by structure, yet data_profile needs aggregate data, which the schema contract alone cannot carry. data_profile is therefore left out of the phase 1 scope; in phase 2 a separate "aggregate profile contract" (no secrets, no raw rows) is defined and added.

Supplements (not blockers):
2. Joining migration-readiness is "one line" in code, but the caller has to pass composite args (`{target, targets, scope}`), and db-diff has to stop early and quietly as "not collected" when there is no DB target (reflected in the implementation).
3. normType normalization is an LLM judgment based on prose skills, not a deterministic mapping. The dialect diff is therefore advisory and filtered by rebuttal verification, and the docs should say so.
4. The instructed second run is a manual round trip (the workflow cannot call the external DB query tool directly), so the feed-back `note` is required.

Phase 1 implementation scope (settled): schema diff + dialect diff (provided/instructed adapters). Security is implemented as allowlist projection (every field outside the contract is dropped; unlike a denylist, it cannot be bypassed) plus an indirect prompt injection defense (snapshots go in an untrusted-data delimited block, labels are restricted to a strict charset). data_profile, the domain adapter and the migration-readiness join come later.

> Security review applied (security-guidance): ① denylist replaced by allowlist projection, ② prompt injection defense for external DB identifiers, ③ protection against forged data-block delimiters. All three fit the "security first" design intent.

## Implementation notes (state after phases 1 and 2)

- Phase 1 redesign: the smoke test showed that the "fan-out → adversarial verify" pattern does not suit structural diffs. It deleted real differences, for example judging tinyint→boolean a "standard equivalent" and dropping it. The design became deterministic computation (computeDiffs) + agent classification (which cannot delete) + backfill, and verify was removed. Dialect-equivalence noise is not deleted but marked low as "dialect equivalent". The final smoke test caught all 11 cases with 3 agents, more accurately and at lower cost.
- Phase 2 implementation: the ADR-002 contradiction (schema contract vs. data) is resolved with a separate "aggregate contract" (`args.profiles`: label, tables[rowCount, columns[nullRatio, distinctCount]], value-free aggregates only; allowlist projection drops min/max and samples). It is opt-in through `options.dataProfile=true`, with deterministic `computeProfileDiffs` + classification (by `database-optimizer` at the time; `data-db:database-reviewer` since ADR-047). db-diff joined the migration-readiness LEAVES: it runs a real comparison when composite args supply snapshots and otherwise shows a "snapshot needed" notice.
- Follow-up (outside act's scope): the adapter that actually connects to and queries a DB belongs to a domain plugin. Because of the security and distribution boundary, act stops at generating the instructed queries. An N-way cross matrix and externalized dialect rule packs are optional.
