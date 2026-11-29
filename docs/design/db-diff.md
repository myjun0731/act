# db-diff design (new dev-toolkit dynamic workflow)

> Source: output of the `dev-toolkit:design-approaches` workflow (16 agents; 3 approaches × 4 judging lenses → synthesis).
> Status: **implemented (phases 1 and 2, since dev-toolkit 0.10.3)**. This document is the design rationale (ADR) for `db-diff.js`.
> A workflow that analyzes **structural differences** between two or more DB targets, read-only. For migration preparation, comparison against the production original, and dialect-switch verification.

---

## ① Recommended design — ports and adapters on a snapshot contract

Core redefinition: compare **"the canonical snapshots (contracts) of two DBs"**, not **"connect to two DBs and compare"**. This one line solves security, the delegation boundary and testability at once.

### 1. Location and form
- `plugins/dev-toolkit/workflows/db-diff.js` — generic skeleton only. Actual connection, querying and authoritative trap judgment are delegated outside (an external DB query tool or a domain plugin).
- **Leaf only** (never calls `workflow()` internally) → satisfies the one-level nesting limit → migration-readiness can attach db-diff as a leaf.
- Add one row to the `workflows/README.md` table.

### 2. Boundary artifact — canonical schema snapshot contract (contract-first, the only input)
One machine-checkable JSON per target. The **only** input shape db-diff consumes:
```
{ label, dialect, scope:{schema, tableGlob},
  tables:[{ name,
    columns:[{name, rawType, normType, nullable, default, identity, ordinal}],
    primaryKey:[...], foreignKeys:[{columns,refTable,refColumns}],
    indexes:[{name,columns,unique}], constraints:[{name,kind,expr}] }] }
```
- The contract **has no host, port, user, password, connectionString or real row-value fields at all** → there is no structure through which secrets, IPs or customer data could leak into the report (security guaranteed by design).
- `label` is not a DSN but an **opaque logical name** from db-targets.json (for example `mariadb-legacy-6`).
- To avoid dialect loss, **both** `rawType` (the original type string) and `normType` (the dialect-neutral canonical type) are kept.
- `identity` says whether the column auto-increments (AUTO_INCREMENT, SERIAL, `GENERATED … AS IDENTITY`, a nextval default); `autoIncrement` in the input is also accepted. If the baseline has it and the target does not, that is `identity_dropped` = high: after cutover, an INSERT that omits the id fails (a difference that a type-only comparison missed in a real run).

### 3. Outbound port = DatabaseIntrospectionPort, three adapters
db-diff depends only on a port that says "a canonical snapshot is supplied for the label":
- **(a) provided** — receives an already dumped snapshot/DDL JSON through args or a file and normalizes it (default).
- **(b) instructed** — if there is no snapshot, prints per-dialect **read-only query instructions** (a set of `SELECT ... FROM information_schema.{columns,table_constraints,key_column_usage,statistics}`, zero writes) and stops early with `needs snapshot`. The user runs them with an external DB query tool (from a domain plugin) and feeds the result back → analysis on the second run. **db-diff never calls the external DB query tool directly.**
- **(c) domain-specific adapter** — the domain plugin's job. act has only the generic (a)(b) skeleton.

→ The delegation boundary falls cleanly on "one port contract".

### 4. Flow (reuses the existing sql-db-audit skeleton: collect → fan-out → rebut → synthesize)
1. **Collect** (phase `Collect`, effort:'low', mechanical): parse args (a free-text string such as `"A vs B, schema public"` or the object `{targets, scope, options}`). Convert the supplied snapshots into the canonical contract and secure two or more. If there are none, print the instructed adapter output and stop. **Snapshots that violate the contract (containing secret or row-value fields) are rejected.**
2. **Multi-dimensional fan-out** (`parallel`): for N>2, pairwise against `targets[0]` as the baseline. The dimensions are data in a registry at the top:
   - `schema` → agentType **database-architect**: table presence/absence, column set, type, NULL, default, PK/FK, index and constraint differences. postgresql-table-design skill.
   - `dialect` → agentType **sql-pro**: type mapping (varchar/number↔text/numeric), functions, syntax, casts, identifier case. Uses a `(source→target)` **dialect rule pack**; the mariadb→postgresql pack includes the integer setString, varchar(n) temporal cast, date_format and substring_index traps. **Shows candidates only**; authoritative judgment is delegated to the domain plugin's migration trap checks.
   - `data_profile` → agentType **database-optimizer**, only when `options.dataProfile===true`: row counts, NULL ratios, value domains. **Aggregates and buckets only, masked samples, count caps.** Off by default.
3. **Rebuttal verification** (`parallel`): each finding is rebutted independently. Noise such as collation, identifier case or vendor default indexes gets `real=false`. The VERDICT schema `{real, reason}` is unchanged.
4. **Synthesize** (phase `Report` in the implementation, agentType database-architect): a Korean Markdown diff report in severity order (data loss > type incompatibility > function/cast > minor) + a **migration ADR** (context, alternatives, decision, consequences). architecture-decision-records skill. Structural differences only, data values masked. If there are no differences, PASS is stated explicitly. The ADR file is actually created only after user approval.

### 5. Rationale for the recommendation (per judging lens)
- **Migration fit / completeness**: dialect rule packs + the registry let new combinations such as oracle→tibero be added by configuration alone (open-closed). Directly relevant to major-version upgrades and MariaDB→PG migration work.
- **Security (top priority)**: secret, IP and row-value fields are **structurally absent** from the contract → the leak path is closed. The strongest guarantee of the three approaches.
- **Delegation boundary with the external DB query tool**: clear as one port contract. The means of execution is not in the core.
- **migration-readiness integration**: the findings shape is aligned with sql-db-audit and migration-verify → joins by adding one line, `'db-diff'`, to `LEAVES`.
- **Simplicity**: leaf only, so the one-level nesting limit is met naturally, and the existing skeleton is reused.

---

## ② Ideas grafted from the other approaches

- **(risk approach) Failure isolation**: if one target's snapshot is missing, mark only that target as "not collected" and continue the remaining pair comparisons. **Per-pair isolation** so that an A-vs-B failure does not contaminate A-vs-C.
- **(risk approach) Provenance label**: to prevent "ghost diffs" when the two snapshots were taken at different times, accept a non-secret source/time label through args and state it in the report (warn when missing). Compatible with the ban on Date.now().
- **(risk approach) Second judgment on rawType**: so that over-normalization does not hide dialect-specific differences, the dialect diff looks at **rawType as well as** normType.
- **(risk approach) One completeness pass**: as in the migration-verify pattern, after rebuttal a critic adds "unchecked traps" once → prevents false negatives (missed migration traps).
- **(mvp approach) Second-run round-trip guidance**: on the instructed path, a `note` clearly states "next step (run the external DB query tool, then call again)" so the user does not forget to feed the result back.
- **(mvp approach) Record snapshot source and scope in the report**: so a person can judge freshness mismatches.

---

## ③ Trade-offs, risks and mitigations

### Trade-offs (deliberately given up)
- **Immediacy given up**: compared with a live connector, one hand-off step ("take the snapshot first") is added. → In return: reproducibility, auditability and security. Mitigated by the instructed adapter providing ready-to-run queries.
- **Cost of maintaining the contract schema**: a mapping table that normalizes information_schema dialect differences has to be maintained. → The mapping knowledge already exists in the postgres/mysql-patterns skills, and keeping normType+rawType together prevents loss.
- **Initial work in two places**: act has only the skeleton; real use needs a domain plugin adapter.
- **N-way comparison simplified**: pairwise against the baseline only, no three-way cross matrix (enough for migration work).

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
- **Context**: major-version upgrades, MariaDB→PG dialect switches and comparison against the production original are recurring work. There is no tool that analyzes the structural difference between two DBs. However, act dev-toolkit sits on a generic, publicly distributed boundary, and connection info and customer data must never come in as plain text (security first).
- **Alternatives**: (A) built-in live connector — fast, but write risk, connection info brought into act, failure propagation. (B) the external DB query tool also does the diff — loses generic reuse. (C) compare only code/mappers (the existing sql-db-audit) — does not close the gap of comparing DB instances.
- **Decision**: reject (A)(B)(C). Adopt **ports and adapters on a snapshot contract**, absorbing the risk approach's failure isolation, provenance and completeness pass. db-diff has no connection code and obtains snapshots only through the provided/instructed adapters.
- **Consequences**:
  - Positive — with no live handle, **writes are structurally impossible** (read-only is guaranteed by structure, not discipline). With no secret, IP or row-value fields, the leak surface shrinks at the source. Testable with sample JSON, no connection needed. Dimensions and dialect packs are added by configuration alone.
  - Negative — a two-step hand-off with the snapshot first (manual round trip), the cost of maintaining the contract normalization mapping, and a separate domain adapter implementation.
  - Migration view — joins migration-readiness `LEAVES` as a leaf, and the report gains "schema/dialect structural differences (db-diff)". No rollback needed (read-only, non-destructive).

### ADR-002: the data profile diff is opt-in, off by default
- **Context**: row counts, NULL ratios and value distributions are useful for migration verification, but costly and sensitive for customer-data confidentiality.
- **Decision**: an `options.dataProfile` toggle, false by default; even when on, **aggregates, buckets and masking only**, never raw rows.
- **Consequences**: the default path is safe and cheap. Distribution analysis only through a deliberate, reversible toggle. A warning badge in the report.

### DSL compliance check
`export const meta` literal first · plain JS · no `Date.now()`/`Math.random()`/`new Date()` (if a timestamp is needed, a provenance label through args) · only phase/agent/parallel/pipeline/log · no internal `workflow()` call (fixed as a leaf) · agentType: database-architect, database-optimizer, sql-pro.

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

Verdict: **implementable** — the one defect is resolved by leaving it out of the phase 1 scope.

**Measured and confirmed**
- The agentTypes (database-architect, database-optimizer, sql-pro), the 7 skills and the skeleton workflows (sql-db-audit, migration-verify, migration-readiness) all exist.
- DSL constraints met (meta first, no `Date.now()`, leaf only). With the implementation, every agentType and skill reference resolves → check_refs stays green.
- migration-readiness passes args unchanged to each leaf (`runLeaf(n, args)`, migration-readiness.js:25) → with a composite args object, db-diff can join.

**To resolve**
1. **[Defect] ADR-001 ↔ ADR-002 contradiction**: the schema contract structurally excludes data fields, yet data_profile needs aggregate data → impossible with the schema contract alone. **→ data_profile is left out of the phase 1 scope**; in phase 2 a separate "aggregate profile contract" (no secrets, no raw rows) is defined and added.

**Supplements (not blockers)**
2. Joining migration-readiness is "one line" in code, but the caller has to pass composite args (`{target, targets, scope}`), and db-diff has to stop early quietly as "not collected" when there is no DB target (reflected in the implementation).
3. normType normalization is an LLM judgment based on prose skills (not a deterministic mapping) → the dialect diff is advisory, filtered by rebuttal verification. State that expectation.
4. The instructed second run is a manual round trip (the workflow cannot call the external DB query tool directly) → the feed-back `note` is required.

**Phase 1 implementation scope (settled)**: schema diff + dialect diff (provided/instructed adapters). Security is implemented as **allowlist projection** (every field outside the contract is dropped — a denylist cannot be bypassed) + **indirect prompt injection defense** (snapshots in an untrusted-data delimited block, labels restricted to a strict charset). data_profile, the domain adapter and the migration-readiness join follow later.

> Security review applied (security-guidance): ① denylist replaced by allowlist projection, ② prompt injection defense for external DB identifiers, ③ protection against forged data-block delimiters. All three match the "security first" design intent.

## Implementation notes (state after phases 1 and 2)

- **Phase 1 redesign**: the smoke test showed that the "fan-out → adversarial verify" pattern is **unsuitable for structural diffs** (it deleted real differences; it misjudged tinyint→boolean as "standard equivalent" and deleted it), so it was redesigned as **deterministic computation (computeDiffs) + agent classification (cannot delete) + backfill**. verify was removed. Dialect-equivalence noise is not deleted but marked low "dialect equivalent". The final smoke test caught all 11 cases; 3 agents, more accurate and cheaper.
- **Phase 2 implementation**: the ADR-002 contradiction (schema contract ↔ data) is resolved with a **separate "aggregate contract"** (`args.profiles`: label, tables[rowCount, columns[nullRatio, distinctCount]] — value-free aggregates only; allowlist projection drops min/max and samples). `options.dataProfile=true` opt-in, deterministic `computeProfileDiffs` + `database-optimizer` classification. **db-diff joined the migration-readiness LEAVES** (a real comparison when composite args supply snapshots, otherwise a "snapshot needed" notice).
- **Follow-up (outside act's scope)**: the adapter that actually connects to and queries a DB belongs to a **domain plugin** (because of the security and distribution boundary, act goes only as far as generating the instructed queries). An N-way cross matrix and externalized dialect rule packs are optional.
