export const meta = {
  name: 'implement',
  description: 'SDLC implementation phase: split the design document\'s task list into batches (waves) by dependency order with no file conflicts and implement them in parallel → build verification and fixes → implementation record (03-implementation.md)',
  whenToUse: 'Step 3 of /sdlc:pipeline (invoked automatically by Claude). After the design is approved. args: { dir, only:[TASK id], maxBuildFixes }. ⚠️ Modifies repository code (does not commit).',
  phases: [
    { title: 'Prepare', detail: 'Load task list and build commands, compute waves' },
    { title: 'Implement', detail: 'Parallel implementation per wave (no overlapping files)' },
    { title: 'Build', detail: 'Run the build and fix errors' },
    { title: 'Record', detail: '03-implementation.md' },
  ],
}

const A = (args && typeof args === 'object') ? args : {}
const dir = String(A.dir || '.sdlc/current').replace(/\/+$/, '')
const design = `${dir}/02-design.md`
const analysis = `${dir}/01-analysis.md`
const TASKS = String(A.tasksPath || `${dir}/02-tasks.json`)
const OUT = `${dir}/03-implementation.md`
const only = Array.isArray(A.only) ? A.only.map(String) : null
const maxBuildFixes = (typeof A.maxBuildFixes === 'number') ? A.maxBuildFixes : 3

// 1) Prepare ----------------------------------------------------------------
phase('Prepare')
const LOAD_SCHEMA = {
  type: 'object',
  required: ['tasks'],
  properties: {
    buildCmd: { type: 'string' }, testCmd: { type: 'string' },
    tasks: {
      type: 'array',
      items: {
        type: 'object',
        required: ['id', 'title', 'files'],
        properties: {
          id: { type: 'string' }, title: { type: 'string' },
          files: { type: 'array', items: { type: 'string' } },
          dependsOn: { type: 'array', items: { type: 'string' } },
          acceptance: { type: 'array', items: { type: 'string' } },
          details: { type: 'string' },
        },
      },
    },
  },
}
const plan = await agent(
  `Read ${TASKS} and return it as-is. If the file does not exist, extract the task list from the "## 5. Task breakdown" section of ${design} and buildCmd·testCmd from the "## 6. How to build and test" section of ${analysis} (find each section by its number if its heading is not in English). Do not modify anything.`,
  { schema: LOAD_SCHEMA, model: 'haiku', phase: 'Prepare', label: 'load tasks', effort: 'low' },
)
if (!plan || !plan.tasks || !plan.tasks.length) {
  return wfResult({ phase: 'implementation', buildOk: false, stopReason: 'no-tasks', note: `Task list not found: ${TASKS}` },
    { status: 'error', error: `Task list not found: ${TASKS}`, signals: { buildOk: false } })
}
let tasks = plan.tasks
if (only) {
  const known = tasks.filter((t) => only.indexOf(t.id) >= 0)
  const unknown = only.filter((id) => !tasks.some((t) => t.id === id))
  // Do not let an 'empty task set' after the only filter flow into an empty build/record (the emptiness check above only sees the pre-filter list).
  if (!known.length) {
    return wfResult({ phase: 'implementation', buildOk: false, stopReason: 'no-tasks', note: `Task ids given in only were not found: ${only.join(', ')}` },
      { status: 'error', error: `Task ids given in only were not found: ${only.join(', ')}`, signals: { buildOk: false } })
  }
  if (unknown.length) log(`⚠ Ignoring ids in only that do not exist: ${unknown.join(', ')}`)
  tasks = known
}
const ids = new Set(tasks.map((t) => t.id))

// Dependency layers (waves) → split each layer into batches with no overlapping files (pure code)
// Path normalization: actually resolve backslashes, duplicate slashes, '.' and '..' so 'a/../b' and 'b', 'a//b' and 'a/b' are seen as the same file (prevents concurrent parallel edits).
const normPath = (p) => {
  const out = []
  for (const s of String(p || '').replace(/\\/g, '/').split('/')) {
    if (s === '' || s === '.') continue
    if (s === '..') { if (out.length && out[out.length - 1] !== '..') out.pop(); else out.push('..') }
    else out.push(s)
  }
  return out.join('/')
}
const waves = []
const placed = new Set()
let remaining = tasks.slice()
while (remaining.length) {
  const ready = remaining.filter((t) => (t.dependsOn || []).every((d) => !ids.has(d) || placed.has(d)))
  if (!ready.length) { log(`Circular dependency detected — processing the remaining ${remaining.length} in order`); ready.push(remaining[0]) }
  const batches = []
  for (const t of ready) {
    const tf = (t.files || []).map(normPath)  // normalize so the same file is not edited concurrently in one batch due to path notation differences
    let b = batches.find((x) => !tf.some((f) => x.files.has(f)))
    if (!b) { b = { files: new Set(), tasks: [] }; batches.push(b) }
    b.tasks.push(t)
    tf.forEach((f) => b.files.add(f))
  }
  batches.forEach((b) => waves.push(b.tasks))
  ready.forEach((t) => placed.add(t.id))
  remaining = remaining.filter((t) => !placed.has(t.id))
}
log(`${tasks.length} task(s) → ${waves.length} batch(es)`)

// 2) Implement ----------------------------------------------------------------
phase('Implement')
const RESULT_SCHEMA = {
  type: 'object',
  required: ['status'],
  properties: {
    status: { type: 'string', enum: ['done', 'partial', 'failed'] },
    changedFiles: { type: 'array', items: { type: 'string' } },
    notes: { type: 'string' },
    deviations: { type: 'string', description: 'Parts implemented differently from the design, and why' },
  },
}
const results = {}
for (let w = 0; w < waves.length; w++) {
  const batch = waves[w]
  const out = await parallel(batch.map((t) => () => {
    const blocked = (t.dependsOn || []).filter((d) => results[d] && results[d].status === 'failed')
    if (blocked.length) return Promise.resolve({ id: t.id, status: 'failed', notes: `Prerequisite task failed: ${blocked.join(', ')}` })
    return agent(
      `Implement the following task, referring to the design document ${design} and the analysis document ${analysis}.\nTask (JSON): ${JSON.stringify(t)}\n\n` +
        'Rules:\n- Modify only within this task\'s target files (other tasks are modifying other files at the same time). If a change outside that scope is truly needed, do not make it; note it in notes.\n' +
        '- Follow existing code conventions (structure, naming, error handling).\n- Do not run the full build or full test suite (parallel work in progress). A single-file syntax check is fine.\n' +
        '- Writing test code belongs to the next step. Do not git commit.\n- If you implemented something differently from the design, explain why in deviations.\n- Apply test-driven-development·systematic-debugging skill guidance if available.',
      { schema: RESULT_SCHEMA, phase: 'Implement', label: `implement:${t.id}` },
    ).then((r) => Object.assign({ id: t.id, title: t.title }, r || { status: 'failed', notes: 'agent failed' }))
  }))
  out.forEach((r, i) => { const id = batch[i].id; results[id] = r || { id: id, status: 'failed', notes: 'agent failed' } })
  log(`Batch ${w + 1}/${waves.length}: ${out.filter((r) => r && r.status === 'done').length}/${batch.length} done`)
}

// 3) Build ----------------------------------------------------------------
phase('Build')
const BUILD_SCHEMA = {
  type: 'object',
  required: ['buildOk'],
  properties: {
    buildOk: { type: 'boolean' }, attempts: { type: 'integer' },
    command: { type: 'string' }, errors: { type: 'string' },
    fixedFiles: { type: 'array', items: { type: 'string' } },
  },
}
const BUILD_PROMPT =
  `Implementation is finished. Run the build (whatever the repository has: compile, type check, lint, etc.). Candidate command: ${plan.buildCmd || '(see the analysis document)'}.\n` +
    `If it fails, fix the cause of the errors and rebuild (at most ${maxBuildFixes} time(s)). Preserve the intent of the design document ${design} when fixing. ` +
    'If the repository has no build command, do whatever static checks are possible and set buildOk from their result. Do not run tests. Apply systematic-debugging skill guidance if available. Do not git commit.'
// Only when agent() throws "agent type '...' not found" (build is not installed) do the same instructions run on the generic agent.
// A null result means the user stopped the build agent or it failed (it may already have edited code), and any other throw is a runtime
// failure: neither is re-run, and the build is reported as failed (buildOk false) so the caller decides.
let build = null
let buildMissing = false
try {
  build = await agent(BUILD_PROMPT, { agentType: 'build:build-error-resolver', schema: BUILD_SCHEMA, phase: 'Build', label: 'build verification' })
  if (!build) log('⚠ build-error-resolver returned no result (stopped or failed) — not re-run on the generic agent')
} catch (e) {
  const msg = String((e && e.message) || e).slice(0, 160)
  buildMissing = /agent type '[^']*' not found|unknown agent type/i.test(msg)
  log(buildMissing ? `build-error-resolver unavailable (${msg}) — falling back to generic` : `⚠ build-error-resolver failed (${msg}) — not re-run on the generic agent`)
}
if (!build && buildMissing) build = await agent(BUILD_PROMPT, { schema: BUILD_SCHEMA, phase: 'Build', label: 'build verification (generic)' })

// 4) Record ----------------------------------------------------------------
phase('Record')
const list = tasks.map((t) => results[t.id] || { id: t.id, status: 'failed', notes: 'not run' })
const rec = await agent(
  `Write ${OUT} as Markdown, in the same language as the analysis document ${analysis} (the user\'s language), from the following implementation results${only ? ' (this is a retry run, so if the file already exists, append a "Retry" section)' : ''}. ` +
    'Structure: summary (counts of done/partial/failed, build result), per-task table (ID·title·status·changed files·notes), deviations from the design, build log summary.\n' +
    'After writing the file, re-read the same path to confirm it was actually saved, and return { written, path, bytes, reason }. If writing/confirming failed, return written=false and reason, and put the body in report verbatim (the caller returns it so the session can save it). Returning written=true without confirming is forbidden.\n' +
    JSON.stringify({ tasks: list, build: build }),
  { schema: { type: 'object', required: ['written', 'path'], properties: { written: { type: 'boolean' }, path: { type: 'string' }, bytes: { type: 'integer' }, reason: { type: 'string' }, report: { type: 'string' } } }, model: 'sonnet', phase: 'Record', label: 'implementation record', effort: 'low' },
)

const failed = list.filter((r) => r.status !== 'done').map((r) => r.id)
const recWritten = !!(rec && rec.written === true)
const recReason = recWritten ? null : String((rec && rec.reason) || 'writer agent returned no result')  // kept verbatim (AC-016-3); only recordError is capped
return wfResult({
  phase: 'implementation',
  recordError: recWritten ? null : ('Record file write failed — ' + recReason.slice(0, 300)),
  buildOk: !!(build && build.buildOk),
  buildErrors: build ? build.errors || '' : 'build agent failed',
  done: list.filter((r) => r.status === 'done').length,
  total: list.length,
  failed: failed,
  testCmd: plan.testCmd || '',
  tasks: list.map((r) => ({ id: r.id, status: r.status, changedFiles: r.changedFiles || [], deviations: r.deviations || '' })),
}, {
  // a failed build or task is a gate input (signals.buildOk, failed), not a failed workflow; an unsaved record is written=false + reason
  artifacts: recWritten ? [{ path: OUT, kind: 'report' }] : [],
  signals: { buildOk: !!(build && build.buildOk) },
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
