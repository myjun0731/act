export const meta = {
  name: 'migration-verify',
  description: 'Collects migration units (version upgrade, DB dialect switch, legacy modernization), verifies them along the approach/risk, equivalence, migration trap, rollback/zero-downtime and test gap dimensions, then after one completeness top-up round merges them into a report',
  whenToUse: 'When verifying that migration/DDL/entity/mapper changes preserve behavior and are safe (rollback, zero downtime, test coverage). Pass a path, PR or branch as input (args) to limit the scope; with none, the migration-related changes in the working tree. Domain-specific verification (mapper dialect comparison, migration trap scans, DB queries) belongs in the domain plugins.',
  phases: [
    { title: 'Collect', detail: 'Collect migration units (migrations, DDL, entities, mappers)' },
    { title: 'Verify', detail: 'Multi-dimension verification per unit + refutation of findings' },
    { title: 'Completeness', detail: 'A critic finds unchecked risks for one top-up round' },
    { title: 'Report', detail: 'Risks, test gaps and rollback readiness in a report ordered by severity' },
  ],
}

// Dispatches the agents installed alongside dev-toolkit (legacy-modernizer, sql-pro, test-automator) as dimension workers;
// dimensions without a dedicated agent (migration traps, rollback/zero-downtime) are reinforced by naming skills
// (postgres-patterns, mysql-patterns, database-migration) in the prompt. This is a generic skeleton.

const COLLECT_SCHEMA = {
  type: 'object',
  required: ['units'],
  properties: {
    units: {
      type: 'array',
      items: {
        type: 'object',
        required: ['path', 'kind'],
        properties: {
          path: { type: 'string' },
          kind: { type: 'string', enum: ['migration', 'ddl', 'entity', 'mapper', 'other'] },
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

const GAPS_SCHEMA = {
  type: 'object',
  required: ['gaps'],
  properties: {
    gaps: {
      type: 'array',
      items: {
        type: 'object',
        required: ['file', 'ask'],
        properties: {
          file: { type: 'string' },
          aspect: { type: 'string' },
          ask: { type: 'string' },
        },
      },
    },
  },
}

const target = (typeof args === 'string' && args.trim())
  ? args.trim()
  : (args && typeof args === 'object' && args.target) ? String(args.target).trim() : ''

// Adversarially verifies one finding: returns the finding if it survives, otherwise null.
// A failed verification agent (null) or a file-read failure is not discarded but kept as 'unverified' (prevents silent drops).
async function verify(f) {
  const v = await agent(
    `${scope}\n` +
      'Try to refute the following migration verification finding. Open the file and check it yourself. If it does not reproduce or the evidence is weak, answer real=false. When unsure, lean toward real=false. ' +
      'However, if you could not find or open the file and so could not reach a verdict at all, answer unreadable=true instead of real (distinct from a false-positive verdict).\n' +
      `File: ${f.file}${f.line ? ':' + f.line : ''}\nCategory: ${f.category || ''}\nSeverity: ${f.severity}\nFinding: ${f.summary}\nDetail: ${f.detail || ''}`,
    { schema: VERDICT_SCHEMA, model: 'sonnet', effort: 'low', phase: 'Verify', label: `Verify:${f.file}` },
  )
  if (!v) return Object.assign({}, f, { verifyNote: '⚠ verifier agent failed — unverified' })
  if (v.unreadable) return Object.assign({}, f, { verifyNote: '⚠ verifier could not open the file — unverified' })
  return v.real ? f : null
}

// 1) Collect ----------------------------------------------------------------
phase('Collect')
const scope = target
  ? `Target: ${target} — for a path/glob, look inside it; for a PR or branch, look at the changes in that range.`
  : 'Target: the migration-related files among the current working tree changes (git diff HEAD).'
const collected = await agent(
  `${scope}\n` +
    'Find and list the migration units (migration scripts, DDL changes, entity definitions, mappers) and classify them by kind (migration/ddl/entity/mapper/other). ' +
    'Exclude generated artifacts and backups.',
  { schema: COLLECT_SCHEMA, model: 'haiku', effort: 'low', label: 'Collect migration units' },
)
const units = (collected && Array.isArray(collected.units)) ? collected.units : []
log(`Collected ${units.length} migration units`)
const NO_UNITS = 'There are no migration units to verify.'
if (!units.length) return { status: 'ok', artifacts: [], signals: { units: 0, findings: 0 }, degraded: [], error: null, report: NO_UNITS, findings: [], note: NO_UNITS }

// Verification dimensions per unit
const DIMENSIONS = [
  {
    key: 'approach_risk',
    agentType: 'build:legacy-modernizer',
    ask: 'analyze the migration approach and risks: broken backward compatibility, tight coupling, whether it is applied incrementally (strangler), missed data migration, and the points that need a safety net (feature flag, compatibility adapter)',
  },
  {
    key: 'equivalence',
    agentType: 'data-db:sql-pro',
    ask: 'check before/after equivalence and integrity: results, ordering, NULL handling, numeric precision, possible data loss/truncation',
  },
  {
    key: 'dialect_trap',
    ask:
      'check migration traps (e.g. MariaDB→PostgreSQL): setString on integer columns, casts on varchar(n) datetime columns, ' +
      'differences in LIMIT/OFFSET, string/date functions and identifier case, sequence/auto-increment differences. Apply the postgres-patterns and mysql-patterns skill guidance if available',
  },
  {
    key: 'rollback_safety',
    ask:
      'check rollback and zero-downtime safety: whether a down/reverse path exists, ordering dependencies, locks on large tables and long transactions, ' +
      'whether a multi-step rollout (add→backfill→switch→remove) is needed. Apply the database-migration skill guidance if available',
  },
  {
    key: 'test_gap',
    agentType: 'qa:test-automator',
    ask: 'find the test gaps for proving migration behavior: before/after equivalence, boundary values, regressions. Be specific about what to add',
  },
]

// 2) Verify (pipeline: dimensions in parallel per unit → refute findings) -----
const perUnit = await pipeline(
  units,
  // Multi-dimension check
  async (unit) => {
    const results = await parallel(
      DIMENSIONS.map((d) => async () => {
        const opts = { schema: FINDINGS_SCHEMA, phase: 'Verify', label: `Check:${d.key}:${unit.path}` }
        if (d.agentType) opts.agentType = d.agentType
        const out = await agent(
          `Verify migration unit ${unit.path} (${unit.kind}) from this perspective: ${d.ask}. ` +
            `Return only the problems you found as findings (with '${d.key}' as category); if there are none, return an empty array.`,
          opts,
        )
        return (out && Array.isArray(out.findings)) ? out.findings : []
      }),
    )
    return results.filter(Boolean).flat()
  },
  // Refute findings
  async (findings) => {
    if (!findings.length) return []
    const checked = await parallel(findings.map((f) => async () => verify(f)))
    return checked.filter(Boolean)
  },
)

let confirmed = perUnit.flat().filter(Boolean)
log(`${confirmed.length} findings confirmed in the first pass`)

// 3) One completeness top-up (completeness critic → top-up round) -----------
phase('Completeness')
const critic = await agent(
  'Below are the migration units and the findings confirmed so far (JSON). Find the migration risks that have not been checked yet and return them as gaps. ' +
    'Each gap holds the file to check, an aspect and an ask (what to look at and how). If it has been checked thoroughly enough, return an empty array. At most 6.\n\n' +
    'Units: ' + JSON.stringify(units) + '\nConfirmed findings: ' + JSON.stringify(confirmed),
  { schema: GAPS_SCHEMA, label: 'Completeness critique' },
)
const gaps = (critic && Array.isArray(critic.gaps)) ? critic.gaps.slice(0, 6) : []
if (gaps.length) {
  log(`Topping up ${gaps.length} unchecked risks`)
  const extra = await parallel(
    gaps.map((g) => async () => {
      const out = await agent(
        `Migration risk top-up check — file ${g.file}${g.aspect ? ' / ' + g.aspect : ''}: ${g.ask}. ` +
          "Return only the problems you found as findings (with 'gap' as category); if there are none, an empty array.",
        { schema: FINDINGS_SCHEMA, phase: 'Completeness', label: `Top-up:${g.file}` },
      )
      const fs = (out && Array.isArray(out.findings)) ? out.findings : []
      const checked = await parallel(fs.map((f) => async () => verify(f)))
      return checked.filter(Boolean)
    }),
  )
  confirmed = confirmed.concat(extra.filter(Boolean).flat())
} else {
  log('Completeness top-up: no additional risks')
}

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
confirmed = await consolidate(confirmed)
log(`${confirmed.length} final confirmed findings (after semantic dedup merge), ${confirmed.filter((f) => f.verifyNote).length} kept as unverified`)

// 4) Report -----------------------------------------------------------------
phase('Report')
const report = await agent(
  'Below is the list of findings confirmed by migration verification (JSON). Write a Markdown migration verification report in the user\'s language (Korean if unknown). Structure: ' +
    '(1) risk summary (severity high→low, by dimension), (2) rollback and zero-downtime readiness, (3) test gaps and recommended additions, (4) per-unit details (`file:line`, category, summary, recommendation). ' +
    'If there are no findings, state explicitly that it passes (PASS). ' +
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
  signals: { units: units.length, findings: confirmed.length, unverified: confirmed.filter((f) => f.verifyNote).length, high: confirmed.filter((f) => f && (f.severity === 'critical' || f.severity === 'high')).length },
  degraded: [],
  error: ok ? null : 'report agent returned no result',
  report: ok ? body : '',
}
