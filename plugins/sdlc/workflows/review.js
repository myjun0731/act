export const meta = {
  name: 'review',
  description: 'SDLC review phase: review the changes along 4 generic dimensions (design conformance, correctness, performance, maintainability) plus an always-on security lane and type-specific specialist reviewers → refutation check for each finding → fix confirmed critical/high/medium → re-run tests → 05-review.md',
  whenToUse: 'Step 5 of /sdlc:pipeline (invoked automatically by Claude). args: { dir, baseRef, fix:true, testCmd }. Without baseRef it reviews working-tree changes against HEAD. ⚠️ With fix=true it modifies code.',
  phases: [
    { title: 'Scope', detail: 'Collect changed files' },
    { title: 'Review', detail: 'Parallel review: 4 generic dimensions + security lane + specialists' },
    { title: 'Verify', detail: 'Refutation check per finding' },
    { title: 'Fix', detail: 'Fix confirmed findings and re-run tests' },
    { title: 'Record', detail: '05-review.md' },
  ],
}

const A = (args && typeof args === 'object') ? args : {}
const dir = String(A.dir || '.sdlc/current').replace(/\/+$/, '')
const design = `${dir}/02-design.md`
const analysis = `${dir}/01-analysis.md`
const OUT = `${dir}/05-review.md`
const base = A.baseRef ? String(A.baseRef) : 'HEAD'
const doFix = A.fix !== false

// 1) Scope ----------------------------------------------------------------
phase('Scope')
const SCOPE_SCHEMA = { type: 'object', required: ['files'], properties: { files: { type: 'array', items: { type: 'string' } } } }
const scope = await agent(
  `Collect and return the changed and new files using git diff --name-only ${base} and git ls-files --others --exclude-standard. Exclude the artifacts under ${dir}/. Do not modify anything.`,
  { schema: SCOPE_SCHEMA, model: 'haiku', phase: 'Scope', label: 'changed files', effort: 'low' },
)
// Distinguish a scope-collection agent failure (null) from "genuinely zero changes" — never disguise a failure as 'clean (PASS)'.
if (!scope) {
  return wfResult({ phase: 'review', confirmed: 0, unresolvedHigh: 1, blocked: true, note: 'Scope-collection agent failed — review not run (distinct from no changes; the gate treats it as unresolved)' },
    { status: 'error', error: 'scope-collection agent returned no result', signals: { unresolvedHigh: 1 } })
}
const files = Array.isArray(scope.files) ? scope.files : []
log(`${files.length} changed file(s)`)
if (!files.length) return wfResult({ phase: 'review', confirmed: 0, unresolvedHigh: 0, note: 'No changes to review' }, { signals: { unresolvedHigh: 0 } })

// 2) Review → 3) Verify (pipeline: verification starts as each dimension finishes) -----------
const FIND_SCHEMA = {
  type: 'object',
  required: ['findings'],
  properties: {
    findings: {
      type: 'array',
      items: {
        type: 'object',
        required: ['file', 'severity', 'title'],
        properties: {
          file: { type: 'string' }, line: { type: 'integer' },
          severity: { type: 'string', enum: ['critical', 'high', 'medium', 'low'] },
          title: { type: 'string' }, detail: { type: 'string' }, fix: { type: 'string' },
        },
      },
    },
  },
}
const VERDICT_SCHEMA = {
  type: 'object',
  required: ['refuted'],
  properties: { refuted: { type: 'boolean' }, unreadable: { type: 'boolean' }, reason: { type: 'string' }, severity: { type: 'string', enum: ['critical', 'high', 'medium', 'low'] } },
}
// Refutation check for one finding (shared by the generic 4 dimensions and the specialist/security lanes — a single helper so the criteria cannot drift by editing only one side).
// A verifier agent failure (null) is not discarded but kept as unverified. If dimKey is given, assign dim (otherwise keep f's existing dim).
function verifyFinding(f, dimKey) {
  const tag = dimKey ? dimKey + ':' : ''
  const dimObj = dimKey ? { dim: dimKey } : {}
  return agent(
    'Try to refute the following review finding. Open the code yourself and check. If it is not a real defect or you cannot be sure, refuted=true. ' +
      'However, if you could not judge at all because you could not find or open the file, answer unreadable=true instead of refuted (distinct from a refutation).\n' +
      'If it is real, return refuted=false and an appropriate severity.\nFinding: ' + JSON.stringify(f),
    { schema: VERDICT_SCHEMA, model: 'sonnet', effort: 'low', phase: 'Verify', label: `verify:${tag}${(f.file || '').split('/').pop()}` },
  ).then((v) => (v
    ? (v.unreadable ? Object.assign({}, dimObj, f, { verifyNote: '⚠ Verifier could not open the file — kept as unverified' })
      : v.refuted ? null : Object.assign({}, dimObj, f, { severity: v.severity || f.severity, verifyNote: v.reason || '' }))
    : Object.assign({}, dimObj, f, { verifyNote: '⚠ Verifier agent failed — kept as unverified (not silently discarded)' })))
}
const DIMS = [
  { key: 'conformance', ask: 'Design conformance and requirement tracing — anything implemented differently from the design document\'s structure or interfaces, or any REQ/AC from the analysis document that was not implemented' },
  { key: 'correctness', ask: 'Correctness — logic errors, boundary values, null/empty values, concurrency, missing error handling, regressions of existing behavior' },
  // Security is owned by the 'always-on security lane' (security-reviewer) below — the generic security dimension was removed to avoid duplication and double refutation checks.
  { key: 'performance', ask: 'Performance — unnecessary repeated I/O, N+1 queries, inefficient data structures, resource leaks' },
  { key: 'maintainability', ask: 'Maintainability — violations of existing conventions, duplication, excessive complexity, dead code, missing tests' },
]

const laneFailures = []  // lanes whose dimension/security review agent returned null (not run) — counted in the gate as 'unverified high' (prevents a false PASS)
const verified = await pipeline(
  DIMS,
  (d) => agent(
    `Changed files: ${files.join(', ')}\nSee the changes with git diff ${base} (new files in full). Use the design document ${design} and the analysis document ${analysis} as the reference.\n` +
      `Perspective: ${d.ask}\nReport only real defects from this perspective (no style preferences). Pre-existing problems in unchanged code only when the change makes them worse. Do not modify anything.`,
    { schema: FIND_SCHEMA, model: 'sonnet', phase: 'Review', label: `review:${d.key}` },
  ),
  (r, d) => {
    if (!r) { laneFailures.push(d.key); log(`⚠ Review dimension '${d.key}' agent returned no result — 'not run' → counted in unresolvedHigh (prevents a false PASS)`) }
    return parallel(((r && r.findings) || []).map((f) => () => verifyFinding(f, d.key))).then((xs) => xs.filter(Boolean))
  },
)
// Layer 2 (additive, optional): dev-toolkit specialist reviewers per changed-file type + the always-on security lane.
// Failures (not installed, agent errors) are absorbed by try/catch·parallel → the run completes with the layer-1 generic 4 dimensions.
function reviewerFor(type) {
  switch (type) {
    case 'java': return { agentType: 'lang-toolkit:java-reviewer', ask: 'Do an in-depth review of Spring/JPA layering, transactions, concurrency correctness, security, and maintainability at the code-idiom level' }
    case 'sql_mapper': return { agentType: 'data-db:sql-pro', ask: 'Do an in-depth check of SQL correctness, indexes and execution plans, consistency across the 5 dialects (postgresql·tibero·oracle·mysql·mariadb), and MariaDB→PostgreSQL migration pitfalls (setString on integers, casts of varchar date/time columns, function/syntax differences)' }
    case 'frontend_react': return { agentType: 'web-frontend:react-reviewer', ask: 'Do an in-depth review of hook correctness, render performance, server/client boundaries, accessibility, and security' }
    case 'frontend_vue': return { agentType: 'web-frontend:vue-reviewer', ask: 'Do an in-depth review of Composition API correctness, reactivity, component structure, and template security' }
    case 'frontend_ts': return { agentType: 'lang-toolkit:typescript-reviewer', ask: 'Do an in-depth review of type safety, async correctness, and Node/web security' }
    case 'migration': case 'schema': return { agentType: 'data-db:database-architect', ask: 'Do an in-depth review of schema design, constraints, indexes, and migration safety (zero downtime, rollback, data integrity)' }
    default: return LANG_REVIEWERS[type] || null
  }
}
// Language reviewers from opt-in plugins (lang-toolkit·mobile). If not installed, the try/catch below absorbs it and the layer-1 generic 4 dimensions cover it.
// null-proto: even if the agent returns a type such as toString, no inherited value is picked.
const LANG_REVIEWERS = Object.assign(Object.create(null), {
  python: { agentType: 'lang-toolkit:python-reviewer', ask: 'Do an in-depth review of PEP 8, Pythonic idioms, type hints, security, and performance' },
  python_django: { agentType: 'lang-toolkit:django-reviewer', ask: 'Do an in-depth review of ORM correctness, DRF patterns, migration safety, and security settings' },
  python_fastapi: { agentType: 'lang-toolkit:fastapi-reviewer', ask: 'Do an in-depth review of async correctness, dependency injection, Pydantic schemas, security, and OpenAPI quality' },
  go: { agentType: 'lang-toolkit:go-reviewer', ask: 'Do an in-depth review of idiomatic Go, concurrency, error handling, and performance' },
  rust: { agentType: 'lang-toolkit:rust-reviewer', ask: 'Do an in-depth review of ownership, lifetimes, error handling, unsafe usage, and idiomatic patterns' },
  kotlin: { agentType: 'lang-toolkit:kotlin-reviewer', ask: 'Do an in-depth review of idiomatic patterns, coroutine safety, Compose, and Android/KMP pitfalls' },
  cpp: { agentType: 'lang-toolkit:cpp-reviewer', ask: 'Do an in-depth review of memory safety, modern C++ idioms, concurrency, and performance' },
  csharp: { agentType: 'lang-toolkit:csharp-reviewer', ask: 'Do an in-depth review of .NET conventions, async patterns, nullable reference types, security, and performance' },
  fsharp: { agentType: 'lang-toolkit:fsharp-reviewer', ask: 'Do an in-depth review of functional idioms, type safety, pattern matching, computation expressions, and performance' },
  php: { agentType: 'lang-toolkit:php-reviewer', ask: 'Do an in-depth review of PSR-12, the PHP type system, Eloquent patterns, security, and performance' },
  ruby: { agentType: 'lang-toolkit:ruby-reviewer', ask: 'Do an in-depth review of idiomatic Ruby, Active Record query safety, Rails security defaults, and test quality' },
  gdscript: { agentType: 'lang-toolkit:gdscript-reviewer', ask: 'Do an in-depth review of static typing, scene/node design, signals, lifecycle safety, and performance' },
  dart: { agentType: 'mobile:flutter-reviewer', ask: 'Do an in-depth review of widget best practices, state management, Dart idioms, performance, accessibility, and security' },
})
const CLS_SCHEMA = { type: 'object', required: ['files'], properties: { files: { type: 'array', items: { type: 'object', required: ['path', 'type'], properties: { path: { type: 'string' }, type: { type: 'string', enum: ['java', 'sql_mapper', 'frontend_react', 'frontend_vue', 'frontend_ts', 'migration', 'schema', 'python', 'python_django', 'python_fastapi', 'go', 'rust', 'kotlin', 'cpp', 'csharp', 'fsharp', 'php', 'ruby', 'gdscript', 'dart', 'config', 'other'] } } } } } }
let typed = []
try {
  const cls = await agent(
    `Classify the following changed files by type and return them (paths unchanged): ${files.join(', ')}\n` +
      'Types: java(.java)·sql_mapper(MyBatis mapper XML·.sql)·frontend_react(.tsx/.jsx)·frontend_vue(.vue)·frontend_ts(.ts/.js)·migration(migrations·DDL)·schema(schema/entities)·' +
      'python_django(.py in a Django project)·python_fastapi(.py in a FastAPI app)·python(other .py)·go(.go)·rust(.rs)·kotlin(.kt/.kts)·cpp(.c/.cc/.cpp/.h/.hpp)·' +
      'csharp(.cs)·fsharp(.fs/.fsx)·php(.php)·ruby(.rb)·gdscript(.gd)·dart(.dart)·config·other.',
    { schema: CLS_SCHEMA, model: 'haiku', effort: 'low', phase: 'Review', label: 'type classification' },
  )
  if (!cls || !Array.isArray(cls.files)) log('No type-classification result (null) — skipping specialist (layer-2) review, continuing with the generic 4 dimensions')
  typed = (cls && Array.isArray(cls.files)) ? cls.files : []
} catch (e) { log('Type classification failed — skipping specialist review, continuing with the generic 4 dimensions') }
// Group by type and dispatch each specialist reviewer once (keeps cost down). Keys come from agent return values, so Object.create(null) (prevents prototype pollution).
const byType = Object.create(null)
for (const f of typed) { const r = reviewerFor(f.type); if (r && f.path) { (byType[f.type] = byType[f.type] || { r: r, files: [] }).files.push(f.path) } }
const expertRaw = (await parallel(Object.keys(byType).map((t) => async () => {
  const g = byType[t]
  try {
    const out = await agent(
      `Changed files: ${g.files.join(', ')}\nSee the changes with git diff ${base} (new files in full). Use the intent of the design document ${design} and the analysis document ${analysis} as the reference.\n` +
        `${g.r.ask}\nReport only real defects as findings (file·severity·title·detail·fix, no style preferences). Do not modify anything.`,
      { agentType: g.r.agentType, schema: FIND_SCHEMA, phase: 'Review', label: `specialist:${t}` },
    )
    if (!out) log(`⚠ Specialist review '${t}' returned no result (null) — no in-depth coverage for this type (generic layer provides baseline coverage)`)
    return ((out && out.findings) || []).map((f) => Object.assign({ dim: 'specialist' }, f))
  } catch (e) { log(`Specialist review ${t} skipped (covered by the generic layer)`); return [] }
}))).filter(Boolean).flat()
// Always-on security lane: one pass over all changed files regardless of type (always, independent of the layer-2 toggle)
// Only when agent() throws "agent type '...' not found" (dev-toolkit is not installed) do the same instructions run once on the generic
// agent. A null result (the user stopped it, or it failed) or any other throw is not re-run. Whenever the lane ends without a result
// it is counted as a coverage gap in the gate.
let securityRaw = []
const SEC_PROMPT =
  `Review all changed files (${files.join(', ')}) from a security perspective. The changes are in git diff ${base}.\n` +
    'Report as findings only real vulnerabilities in terms of input validation, injection, authentication/authorization checks, secret exposure, insecure defaults, and the OWASP Top 10. Do not modify anything.'
let sec = null
let secMissing = false
try {
  sec = await agent(SEC_PROMPT, { agentType: 'security:security-reviewer', schema: FIND_SCHEMA, phase: 'Review', label: 'security (always-on)' })
  if (!sec) log('⚠ security-reviewer returned no result (stopped or failed) — not re-run on the generic agent')
} catch (e) {
  const msg = String((e && e.message) || e).slice(0, 160)
  secMissing = /agent type '[^']*' not found|unknown agent type/i.test(msg)
  log(secMissing ? `security-reviewer unavailable (${msg}) — running the security lane on the generic agent` : `⚠ security-reviewer failed (${msg}) — not re-run on the generic agent`)
}
if (!sec && secMissing) {
  try { sec = await agent(SEC_PROMPT, { schema: FIND_SCHEMA, phase: 'Review', label: 'security (always-on, generic)' }) } catch (e) { sec = null }
}
if (!sec) { laneFailures.push('security'); log('⚠ The security lane ended without a result → counted in unresolvedHigh (a security coverage gap is not left as PASS)') }
securityRaw = ((sec && sec.findings) || []).map((f) => Object.assign({ dim: 'security' }, f))
// Specialist/security findings get the same refutation check as generic ones (keeps the evaluator independent — specialists are not used for scoring/verification)
const extra = (await parallel(expertRaw.concat(securityRaw).map((f) => () => verifyFinding(f, null)))).filter(Boolean)

const all = verified.filter(Boolean).flat().concat(extra)
const RANK = { critical: 0, high: 1, medium: 2, low: 3 }
const _nf = (p) => String(p || '').replace(/\\/g, '/').replace(/^\.\//, '')  // './a.java' and 'a.java' map to the same key
// De-duplicate same location and title — on collision keep the 'highest severity' (dedup runs before sorting, so this prevents a high with the same key
// being dropped in favour of a medium copy and undercounting unresolvedHigh). title is lower-cased, whitespace-stripped, first 40 chars (non-Latin text preserved).
const _dk = (f) => `${_nf(f.file)}:${f.line || 0}:${String(f.title || '').toLowerCase().replace(/\s+/g, '').slice(0, 40)}`
const _byKey = new Map()
const _rk = (s) => (RANK[s] == null ? 9 : RANK[s])
for (const f of all) {
  const k = _dk(f); const prev = _byKey.get(k)
  if (!prev || _rk(f.severity) < _rk(prev.severity)) _byKey.set(k, f)
}
// Semantic duplicate merge: the generic 4 dimensions, specialist reviewers, and the security lane each report the same defect with different titles, languages, or lines.
// The key dedup above only merges identical titles, so an agent groups the same root defect in the same file by number.
// If the groups do not contain every number exactly once, or the agent fails, nothing is merged (fail-safe: no findings are lost).
const GROUP_SCHEMA = { type: 'object', required: ['groups'], properties: { groups: { type: 'array', items: { type: 'array', items: { type: 'integer' } } } } }
async function consolidate(list) {
  if (list.length < 2) return list
  let g = null
  try {
    g = await agent(
      'In the following list of review findings, group by number the items that point to "the same root defect in the same file". ' +
        'Even if the line numbers differ slightly or the wording or language (e.g. Korean/English) differs, the same defect belongs in one group. Never group different defects (even on the same line, a different cause means separate groups). ' +
        'Every number must appear exactly once in exactly one group (an item on its own is a single-element group [n]).\n' +
        JSON.stringify(list.map((f, i) => ({ n: i, file: f.file, line: f.line, severity: f.severity, title: f.title }))),
      { schema: GROUP_SCHEMA, model: 'sonnet', effort: 'low', phase: 'Verify', label: 'semantic duplicate merge' },
    )
  } catch (e) { log('Semantic duplicate merge skipped (exception) — using the key-dedup result as-is'); return list }
  const groups = (g && Array.isArray(g.groups)) ? g.groups : null
  const flat = groups ? groups.flat() : []
  const valid = groups && flat.length === list.length && flat.every((n) => Number.isInteger(n) && n >= 0 && n < list.length) &&
    new Set(flat).size === list.length && groups.every((x) => Array.isArray(x) && x.length > 0)
  if (!valid) { log('Semantic duplicate merge result is invalid — using the key-dedup result as-is (prevents losing findings)'); return list }
  const warn = (f) => (f.verifyNote && String(f.verifyNote).includes('⚠') ? 1 : 0)
  return groups.map((ix) => {
    const members = ix.map((n) => list[n]).sort((a, b) => (_rk(a.severity) - _rk(b.severity)) || (warn(a) - warn(b)))
    const rep = members[0]
    if (members.length === 1) return rep
    return Object.assign({}, rep, {
      mergedCount: members.length,
      mergedDims: Array.from(new Set(members.map((m) => m.dim).filter(Boolean))),
      alsoReportedAs: members.slice(1, 4).map((m) => m.title),
    })
  })
}
const confirmed = await consolidate(Array.from(_byKey.values()))
confirmed.sort((a, b) => RANK[a.severity] - RANK[b.severity])
log(`${confirmed.length} confirmed finding(s) (critical ${confirmed.filter((f) => f.severity === 'critical').length}, high ${confirmed.filter((f) => f.severity === 'high').length})`)

// 4) Fix ----------------------------------------------------------------
let fixes = []
let retest = null
// Findings 'kept as unverified' because the verifier failed (⚠ in verifyNote) may be false positives, so they are excluded from automatic code fixes
// (they stay in the unresolved count and are exposed as unresolved — not silently dropped).
const toFix = doFix ? confirmed.filter((f) => f.severity !== 'low' && !(f.verifyNote && String(f.verifyNote).includes('⚠'))) : []
if (toFix.length) {
  phase('Fix')
  const normPath = (p) => { const out = []; for (const s of String(p || '').replace(/\\/g, '/').split('/')) { if (s === '' || s === '.') continue; if (s === '..') { if (out.length && out[out.length - 1] !== '..') out.pop(); else out.push('..') } else out.push(s) } return out.join('/') }  // actually resolves 'a/../b'·'./a'·'//'·backslashes (prevents parallel edit conflicts)
  const byFile = Object.create(null)  // keyed by normalized path (Object.create(null) to prevent prototype pollution)
  toFix.forEach((f) => { const k = normPath(f.file); (byFile[k] = byFile[k] || []).push(f) })
  fixes = (await parallel(Object.keys(byFile).map((file) => () => {
    // Give each finding a number n and match the reply by that number — so fix-completion matching does not break even if the agent rewrites the title.
    const items = byFile[file].map((f, i) => Object.assign({ n: i + 1 }, f))
    return agent(
      `Fix the following confirmed findings in the file ${file} (preserve the intent of the design document ${design}; modify mainly this file — other files are being fixed in parallel):\n${JSON.stringify(items)}\n` +
        'Do not git commit. Return each finding as n (the number above, unchanged)·fixed (true/false)·note (what you did).',
      {
        schema: { type: 'object', required: ['items'], properties: { items: { type: 'array', items: { type: 'object', required: ['n', 'fixed'], properties: { n: { type: 'integer' }, fixed: { type: 'boolean' }, note: { type: 'string' } } } } } },
        phase: 'Fix', label: `fix:${file.split('/').pop()}`,
      },
    ).then((r) => {
      const byN = {}
      if (r && Array.isArray(r.items)) for (const it of r.items) if (it && typeof it.n === 'number') byN[it.n] = it
      return items.map((f) => ({ file: f.file, line: f.line, title: f.title, fixed: !!(byN[f.n] && byN[f.n].fixed), note: byN[f.n] ? (byN[f.n].note || '') : 'no agent response' }))
    })
  }))).filter(Boolean).flat()
  retest = await agent(
    `After the review fixes, run the build and tests. Candidate command: ${A.testCmd || '(the build/test instructions in the analysis document)'}. If they fail, only diagnose the cause and return it (do not modify anything).`,
    { schema: { type: 'object', required: ['passed'], properties: { passed: { type: 'boolean' }, summary: { type: 'string' } } }, model: 'sonnet', phase: 'Fix', label: 'retest' },
  )
}

// 5) Record ----------------------------------------------------------------
phase('Record')
// Match with the 'same rule' as the dedup key (file:line:title, normalized path) — without line, fixing only 1 of 2 findings with the same file and title but different lines
// marked both fixed, undercounting to unresolvedHigh=0, a false PASS that propagated to a false deliver 'completed'.
const _fk = (x) => `${_nf(x.file)}:${x.line || 0}:${String(x.title || '')}`
const fixedKeys = new Set(fixes.filter((x) => x.fixed).map(_fk))
const unresolved = confirmed.filter((f) => f.severity !== 'low' && !fixedKeys.has(_fk(f)))
const rec = await agent(
  `Write ${OUT} as Markdown, in the same language as the analysis document ${analysis} (the user\'s language), from the following review results. If the file already exists, append a section for the new round. ` +
    'Structure: summary (counts per dimension and severity, fixed/unresolved, retest result), confirmed-findings table (severity·dimension·location·content·action), unresolved list with recommendations, list of low findings.\n' +
    'After writing the file, re-read the same path to confirm it was actually saved, and return { written, path, bytes, reason }. If writing/confirming failed, return written=false and reason, and put the body in report verbatim (the caller returns it so the session can save it). Returning written=true without confirming is forbidden.\n' +
    JSON.stringify({ base: base, files: files, confirmed: confirmed, fixes: fixes, retest: retest }),
  { schema: { type: 'object', required: ['written', 'path'], properties: { written: { type: 'boolean' }, path: { type: 'string' }, bytes: { type: 'integer' }, reason: { type: 'string' }, report: { type: 'string' } } }, model: 'sonnet', phase: 'Record', label: 'review record', effort: 'low' },
)

const recWritten = !!(rec && rec.written === true)
const recReason = recWritten ? null : String((rec && rec.reason) || 'writer agent returned no result')  // kept verbatim (AC-016-3); only recordError is capped
const unresolvedHigh = unresolved.filter((f) => f.severity === 'critical' || f.severity === 'high').length + laneFailures.length + ((retest && retest.passed === false) || (toFix.length > 0 && !retest) ? 1 : 0)  // a null retest (agent failed) also counts as 'unverified' if a fix was attempted
return wfResult({
  phase: 'review',
  recordError: recWritten ? null : ('Record file write failed — ' + recReason.slice(0, 300)),
  confirmed: confirmed.length,
  bySeverity: ['critical', 'high', 'medium', 'low'].reduce((o, s) => { o[s] = confirmed.filter((f) => f.severity === s).length; return o }, {}),
  fixed: fixes.filter((x) => x.fixed).length,
  unresolved: unresolved.map((f) => ({ severity: f.severity, file: f.file, line: f.line, title: f.title })),
  unresolvedHigh: unresolvedHigh,
  laneFailures: laneFailures,
  testsPass: retest ? !!retest.passed : null,
}, {
  // findings and lanes without a result are gate inputs (signals.unresolvedHigh counts laneFailures), not a failed workflow
  artifacts: recWritten ? [{ path: OUT, kind: 'report' }] : [],
  signals: retest ? { unresolvedHigh: unresolvedHigh, testsPass: !!retest.passed } : { unresolvedHigh: unresolvedHigh },
  report: rec && rec.report,
  written: recWritten,
  path: recWritten ? OUT : null,  // give the path only when the record file was actually saved
  reason: recReason,
})

// ===========================================================================
// Shared: wf-result.v1 envelope (identical in every sdlc workflow — workflows cannot import)
// ===========================================================================
// Common result fields (docs/prd-ecosystem/schemas/wf-result.v1.schema.json, AC-016-2·018-2): status, artifacts [{path, kind}], signals,
// degraded [], error, report (Markdown body; left out when there is none), written, path, reason. Schema meanings: status error = the step produced
// no result (error says why, and is null otherwise); degraded = a roster slot ran replaced or missing (entries in degraded; filled from B6b on);
// gate verdicts (failed tests, findings, build) are signals, not a status. A refused record write is written=false + reason (the body in report),
// and the session saves it (REQ-016). The step's own fields stay next to these (the pipeline gate rules and runguard's
// rg_signals.workflow_signals read them). Function declarations only: the early returns at the top use this.
function wfResult(legacy, env) {
  const e = env || {}
  const degraded = Array.isArray(e.degraded) ? e.degraded : []
  const status = e.status === 'error' ? 'error' : (degraded.length ? 'degraded' : 'ok')
  const r = Object.assign({}, legacy, {
    status: status,
    artifacts: (e.artifacts || []).filter((a) => a && a.path).map((a) => ({ path: String(a.path), kind: a.kind === 'data' ? 'data' : 'report' })),
    signals: (e.signals && typeof e.signals === 'object') ? e.signals : {},
    degraded: degraded,
    error: status === 'error' ? String(e.error || 'unknown error') : null,
    report: (typeof e.report === 'string' && e.report) ? e.report : undefined,
    written: e.written === true,
    path: (e.written === true && e.path) ? String(e.path) : null,
    reason: e.written === true ? null : String(e.reason || 'no record file was written'),
  })
  if (r.report === undefined) delete r.report
  return fitResult(r)
}
// AC-018-4: runguard reads only the first 65,536 bytes of a <task-notification> (rg_notify.py MAX_BYTES), so a bigger result loses every signal.
// Over budget: a body already saved in a file is dropped (artifacts[].path is enough), then the largest non-envelope fields are cut (strings)
// or nulled, and listed in `omitted`. 2 KiB of the 64 KiB stays for the notification's header tags.
function fitResult(r) {
  const MAX = 65536 - 2048
  const KEEP = ['status', 'artifacts', 'signals', 'degraded', 'error', 'written', 'path', 'reason', 'phase', 'omitted', 'truncated']
  if (utf8Bytes(JSON.stringify(r)) <= MAX) return r
  const o = Object.assign({}, r, { omitted: [], truncated: true })
  if (o.report && o.written === true && o.path) { delete o.report; o.omitted.push('report') }
  for (let guard = 0; guard < 64; guard++) {
    const over = utf8Bytes(JSON.stringify(o)) - MAX
    if (over <= 0) break
    let big = null
    let bigN = -1
    Object.keys(o).forEach((k) => {
      if (KEEP.indexOf(k) >= 0 || o[k] == null) return
      const n = utf8Bytes(JSON.stringify(o[k]) || '')
      if (n > bigN) { big = k; bigN = n }
    })
    if (big === null) break
    if (typeof o[big] === 'string' && bigN - over > 1024) o[big] = headBytes(o[big], bigN - over - 256) + '\n\n…(truncated: result over the 64 KiB notification budget)'
    else if (big === 'report') delete o.report  // the schema types report as a string: leave it out rather than null
    else o[big] = null
    if (o.omitted.indexOf(big) < 0) o.omitted.push(big)
  }
  log(`⚠ Result over the 64 KiB notification budget — reduced fields: ${o.omitted.join(', ') || '(none)'}`)
  return o
}
// Longest head of s whose JSON-serialized size stays within max bytes (escapes counted high, a surrogate pair is never split).
function headBytes(s, max) {
  let n = 0
  let i = 0
  while (i < s.length) {
    const c = s.charCodeAt(i)
    const pair = c >= 0xd800 && c <= 0xdbff && i + 1 < s.length && (s.charCodeAt(i + 1) & 0xfc00) === 0xdc00
    const w = pair ? 4 : (c < 0x20 ? ((c >= 8 && c <= 10) || c === 12 || c === 13 ? 2 : 6) : (c === 0x22 || c === 0x5c) ? 2 : c < 0x80 ? 1 : c < 0x800 ? 2 : (c >= 0xd800 && c <= 0xdfff) ? 6 : 3)
    if (n + w > max) break
    n += w
    i += pair ? 2 : 1
  }
  return s.slice(0, i)
}
function utf8Bytes(s) {
  const t = String(s == null ? '' : s)
  let n = 0
  for (let i = 0; i < t.length; i++) {
    const c = t.charCodeAt(i)
    if (c < 0x80) n += 1
    else if (c < 0x800) n += 2
    else if (c >= 0xd800 && c <= 0xdbff && i + 1 < t.length && (t.charCodeAt(i + 1) & 0xfc00) === 0xdc00) { n += 4; i++ }
    else n += 3
  }
  return n
}
