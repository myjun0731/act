export const meta = {
  name: 'sql-db-audit',
  description: 'Collects SQL, MyBatis mappers and migration/DDL, audits them along the correctness, 5-dialect consistency, PG migration trap, optimization and schema design dimensions, verifies each finding, then merges them into a report ordered by severity',
  whenToUse: 'When running a focused audit of SQL/mapper/schema changes (or a specific path) for DB quality and migration concerns. Pass a path, glob, PR or branch as input (args) to limit the scope; with none, the SQL/mapper/DDL in the current working tree.',
  phases: [
    { title: 'Collect', detail: 'Collect and classify SQL/mapper/DDL files' },
    { title: 'Audit', detail: 'Parallel multi-dimension audit per file (correctness, dialect, migration traps, optimization/schema)' },
    { title: 'Verify', detail: 'Verify each finding by independent refutation' },
    { title: 'Report', detail: 'Confirmed findings into a single report ordered by severity' },
  ],
}

// Dispatches the DB agents installed alongside dev-toolkit (sql-pro, database-optimizer, database-architect)
// as workers for their dedicated dimensions; for dimensions without a dedicated agent (5-dialect consistency, PG migration traps)
// the default worker is told the skills (mybatis-patterns, postgres-patterns, mysql-patterns) and the key checks in the prompt.

const COLLECT_SCHEMA = {
  type: 'object',
  required: ['files'],
  properties: {
    files: {
      type: 'array',
      items: {
        type: 'object',
        required: ['path', 'kind'],
        properties: {
          path: { type: 'string' },
          kind: { type: 'string', enum: ['mapper', 'sql', 'ddl'] },
        },
      },
    },
  },
}

const FINDINGS_SCHEMA = {
  type: 'object',
  required: ['findings'],
  properties: {
    findings: {
      type: 'array',
      items: {
        type: 'object',
        required: ['file', 'severity', 'summary'],
        properties: {
          file: { type: 'string' },
          line: { type: 'integer' },
          severity: { type: 'string', enum: ['high', 'medium', 'low'] },
          category: { type: 'string' },
          summary: { type: 'string' },
          detail: { type: 'string' },
        },
      },
    },
  },
}

const VERDICT_SCHEMA = {
  type: 'object',
  required: ['real'],
  properties: {
    real: { type: 'boolean' },
    // true when the file could not be opened so no verdict was possible — distinct from real=false (false positive); the finding is kept as 'unverified'
    unreadable: { type: 'boolean' },
    reason: { type: 'string' },
  },
}

const target = (typeof args === 'string' && args.trim())
  ? args.trim()
  : (args && typeof args === 'object' && args.target) ? String(args.target).trim() : ''

// 1) Collect ----------------------------------------------------------------
phase('Collect')
const scope = target
  ? `Target: ${target} — for a path/glob, look inside it; for a PR or branch, look at the changes in that range.`
  : 'Target: the SQL/mapper/DDL files among the current working tree changes (git diff HEAD).'
const collected = await agent(
  `${scope}\n` +
    'Find and list MyBatis mapper XML, .sql and migration/DDL scripts and classify them by kind (mapper/sql/ddl). ' +
    'Exclude generated artifacts, backups and vendor folders.',
  { schema: COLLECT_SCHEMA, model: 'haiku', effort: 'low', label: 'Collect files' },
)
const files = (collected && Array.isArray(collected.files)) ? collected.files : []
log(`Collected ${files.length} SQL/mapper/DDL files`)
const NO_FILES = 'There is no SQL/mapper/DDL to audit.'
if (!files.length) return { status: 'ok', artifacts: [], signals: { files: 0, findings: 0 }, degraded: [], error: null, report: NO_FILES, findings: [], note: NO_FILES }

// File kind → audit dimensions
function dimensionsFor(kind) {
  const dims = [
    {
      key: 'correctness',
      agentType: 'data-db:sql-pro',
      ask: 'check SQL correctness and index/execution-plan (EXPLAIN) optimization. Apply the sql-optimization-patterns skill guidance if available',
    },
    {
      key: 'dialect',
      ask:
        'check mapper consistency across the 5 dialects (postgresql, tibero, oracle, mysql, mariadb): that the same query ID exists for each dialect with matching behavior and results, ' +
        'and that nothing is missing, inconsistent or misusing dialect-specific syntax. Apply the mybatis-patterns skill guidance if available',
    },
    {
      key: 'pg_trap',
      ask:
        'check MariaDB→PostgreSQL migration traps: setString type errors on integer columns, casts on varchar(n) datetime columns, ' +
        'function/syntax differences such as LIMIT/OFFSET, string functions and date_format, and case/identifier handling. Apply the postgres-patterns and mysql-patterns skill guidance if available',
    },
  ]
  if (kind === 'ddl') {
    dims.push({
      key: 'schema',
      agentType: 'data-db:database-architect',
      ask: 'check schema design, constraints, indexes and migration safety. Apply the postgresql-table-design skill guidance if available',
    })
  } else {
    dims.push({
      key: 'optimize',
      agentType: 'data-db:database-optimizer',
      ask: 'check optimization for slow queries, N+1, index gaps and unnecessary full scans',
    })
  }
  return dims
}

// 2) Audit → 3) Verify (pipeline) -------------------------------------------
const perFile = await pipeline(
  files,
  // Audit: all dimensions of a file concurrently
  async (file) => {
    const dims = dimensionsFor(file.kind)
    const results = await parallel(
      dims.map((d) => async () => {
        const opts = { schema: FINDINGS_SCHEMA, phase: 'Audit', label: `Audit:${d.key}:${file.path}` }
        if (d.agentType) opts.agentType = d.agentType
        const out = await agent(
          `Audit file ${file.path} from this perspective: ${d.ask}. ` +
            `Return only the problems you found as findings (with '${d.key}' as category); if there are none, return an empty array.`,
          opts,
        )
        return (out && Array.isArray(out.findings)) ? out.findings : []
      }),
    )
    return { file: file, findings: results.filter(Boolean).flat() }
  },
  // Verify
  async (audited) => {
    const fs = audited.findings
    if (!fs.length) return []
    const verified = await parallel(
      fs.map((f) => async () => {
        // Pass the path from the collect stage too, so the verifier opens the same file even if the audit agent wrote only a relative path or bare file name
        const path = audited.file.path || f.file
        const v = await agent(
          `${scope}\nFile under audit (collect-stage path): ${path}\n` +
            'Try to refute the following DB audit finding. Open the file at the path above and check it yourself. If it does not reproduce or the evidence is weak, answer real=false. When unsure, lean toward real=false. ' +
            'However, if you could not find or open the file and so could not reach a verdict at all, answer unreadable=true instead of real (distinct from a false-positive verdict).\n' +
            `File: ${f.file}${f.line ? ':' + f.line : ''}\nCategory: ${f.category || ''}\nSeverity: ${f.severity}\nFinding: ${f.summary}\nDetail: ${f.detail || ''}`,
          { schema: VERDICT_SCHEMA, model: 'sonnet', effort: 'low', phase: 'Verify', label: `Verify:${path}` },
        )
        // A failed verification agent (null) or a file-read failure is not discarded but kept as 'unverified' (prevents silent drops).
        if (!v) return Object.assign({}, f, { file: path, verifyNote: '⚠ verifier agent failed — unverified' })
        if (v.unreadable) return Object.assign({}, f, { file: path, verifyNote: '⚠ verifier could not open the file — unverified' })
        return v.real ? Object.assign({}, f, { file: path }) : null
      }),
    )
    return verified.filter(Boolean)
  },
)


// Several audit dimensions each report the same root defect (e.g. LIMIT a,b flagged by correctness, dialect and PG trap alike — in a real run one defect appeared up to 13 times).
// An agent groups identical defects by number; if the groups do not contain every number exactly once, or the call fails, nothing is merged (fail-safe: no finding is lost).
const _SEV = Object.assign(Object.create(null), { critical: 0, high: 1, medium: 2, low: 3 })
const _rk = (s) => (typeof _SEV[s] === 'number' ? _SEV[s] : 9)
const GROUP_SCHEMA = { type: 'object', required: ['groups'], properties: { groups: { type: 'array', items: { type: 'array', items: { type: 'integer' } } } } }
async function consolidate(list) {
  if (list.length < 2) return list
  let g = null
  try {
    g = await agent(
      'In the audit finding list below, group by number the items that point to "the same root defect in the same file". ' +
        'If it is the same defect, it is one group even when line numbers differ slightly or the wording, language or category differs. Never group different defects (same line but different cause → separate). ' +
        'Every number must appear in exactly one group, exactly once (a standalone item is a one-element group [n]).\n' +
        JSON.stringify(list.map((f, i) => ({ n: i, file: f.file, line: f.line, category: f.category, severity: f.severity, summary: f.summary }))),
      { schema: GROUP_SCHEMA, model: 'sonnet', effort: 'low', phase: 'Verify', label: 'Merge semantic duplicates' },
    )
  } catch (e) { log('Semantic dedup merge skipped (exception) — using the original list as is'); return list }
  const groups = (g && Array.isArray(g.groups)) ? g.groups : null
  const flat = groups ? groups.flat() : []
  const valid = groups && flat.length === list.length && flat.every((n) => Number.isInteger(n) && n >= 0 && n < list.length) &&
    new Set(flat).size === list.length && groups.every((x) => Array.isArray(x) && x.length > 0)
  if (!valid) { log('Semantic dedup merge result invalid — using the original list as is (prevents losing findings)'); return list }
  const warn = (f) => (f.verifyNote ? 1 : 0)
  return groups.map((ix) => {
    const members = ix.map((n) => list[n]).sort((a, b) => (_rk(a.severity) - _rk(b.severity)) || (warn(a) - warn(b)))
    const rep = members[0]
    if (members.length === 1) return rep
    return Object.assign({}, rep, {
      mergedCount: members.length,
      mergedCategories: Array.from(new Set(members.map((m) => m.category).filter(Boolean))),
      alsoReportedAs: members.slice(1, 4).map((m) => m.summary),
    })
  }).sort((a, b) => _rk(a.severity) - _rk(b.severity))
}
const confirmed = await consolidate(perFile.flat().filter(Boolean))
log(`${confirmed.length} confirmed findings (after semantic dedup merge), ${confirmed.filter((f) => f.verifyNote).length} kept as unverified`)

// 4) Report -----------------------------------------------------------------
phase('Report')
const report = await agent(
  'Below is the list of DB audit findings that passed verification (JSON). Group them by severity (high→medium→low), dimension (category) and file, and write a Markdown report in the user\'s language (Korean if unknown). ' +
    'Each item includes `file:line`, category, severity, summary and recommendation; if there are no findings, state explicitly that it passes (PASS). ' +
    'Items with a mergedCount are the same defect reported by several dimensions: write them as one item and list their mergedCategories. ' +
    'Items with a verifyNote did not pass adversarial verification: collect them in a separate "unverified" section that says so, and do not write PASS if there is any unverified high.\n\n' +
    JSON.stringify(confirmed),
  { model: 'sonnet', label: 'Write report' },
)
// The report agent occasionally leaks its tool call into the body (`SubagentHandback({message: `…`})` + a trailer — observed in a real run). Keep only the body.
function cleanReport(s) {
  if (typeof s !== 'string') return s
  const m = s.match(/^\s*SubagentHandback\(\{\s*message:\s*`([\s\S]*)`\s*\}\)/)
  return m ? m[1].replace(/\\`/g, '`').trim() : s
}
// Top-level return is a wf-result.v1 object (AC-018-2): the Markdown body goes into the report field, never a bare string.
const body = cleanReport(report)
const ok = typeof body === 'string' && body.trim() !== ''
return {
  status: ok ? 'ok' : 'error',
  artifacts: [],
  signals: { files: files.length, findings: confirmed.length, unverified: confirmed.filter((f) => f.verifyNote).length, high: confirmed.filter((f) => f && (f.severity === 'critical' || f.severity === 'high')).length },
  degraded: [],
  error: ok ? null : 'report agent returned no result',
  report: ok ? body : '',
}
