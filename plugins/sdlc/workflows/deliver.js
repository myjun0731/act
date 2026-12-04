export const meta = {
  name: 'deliver',
  description: 'SDLC automatic segment chaining: runs implement → test → review (re-cycling test(verify)·review while unresolved) → report in one go, following the gate rules',
  whenToUse: 'When the user has approved the analysis and design and you want to run the remaining steps in one go. args: { dir, baseRef, maxCycles, maxFixRounds, maxBuildFixes, history, augment?:bool, coverage?:bool }. With augment=true, after convergence it calls dev-toolkit leaves (impact-analysis, etc.) for augmentation and includes them only in the report (not reflected in the gate). With coverage=true, also test-coverage-boost (modifies the repo). Calls sdlc leaves and dev-toolkit leaves one level deep, so one run schedules many agents (the Large workflow warning is advisory and does not block it). ⚠️ Modifies code (no commit).',
  phases: [
    { title: 'Implement', detail: 'sdlc:implement (+ one retry of failed tasks)' },
    { title: 'Verify', detail: 'sdlc:test ↔ sdlc:review cycle' },
    { title: 'Augment', detail: '(opt-in) augment the report with dev-toolkit leaves' },
    { title: 'Complete', detail: 'sdlc:report' },
  ],
}

// Orchestrator: calls only leaves (one nesting level — leaves do not use workflow()).
const A = (args && typeof args === 'object') ? args : {}
const maxCycles = Math.max(1, Math.floor(Number.isFinite(A.maxCycles) ? A.maxCycles : 2))  // 0/negative/NaN would skip the verification cycle entirely and yield a false 'completed', so guarantee at least 1 (NaN is also typeof==='number', hence the isFinite guard)
const steps = []
// Leaf -> owning plugin. Every leaf call (sdlc segments and opt-in augmentation) goes through this table;
// scripts/check_refs.py resolves each entry strictly (an unresolved entry is an ERROR).
// Generated region — edit docs/taxonomy/mapping.json, not this block.
// <gen:leaf-table>
const LEAF = { 'implement': 'sdlc', 'test': 'sdlc', 'review': 'sdlc', 'report': 'sdlc', 'impact-analysis': 'dev-toolkit', 'sql-db-audit': 'dev-toolkit', 'migration-verify': 'dev-toolkit', 'test-coverage-boost': 'dev-toolkit' }
// </gen:leaf-table>
// sdlc segment leaves (whitelist for leaf())
const LEAVES = ['implement', 'test', 'review', 'report']

async function leaf(name, a) {
  if (LEAVES.indexOf(name) < 0) throw new Error(`unknown leaf ${name}`)
  log(`▶ ${LEAF[name]}:${name}`)
  try {
    const r = await workflow(`${LEAF[name]}:${name}`, Object.assign({}, A, a || {}))
    steps.push({ step: name, ok: true, result: r })
    return r
  } catch (e) {
    const msg = String((e && e.message) ? e.message : e)
    log(`✖ ${LEAF[name]}:${name} failed: ${msg}`)  // surface runtime failures immediately (otherwise buried in steps and indistinguishable from 'no result')
    steps.push({ step: name, ok: false, error: msg })
    return null
  }
}

let status = 'completed'
let blocker = ''

phase('Implement')
let impl = await leaf('implement')
if (impl && impl.failed && impl.failed.length) {
  log(`Retrying failed tasks ${impl.failed.join(', ')}`)
  const retry = await leaf('implement', { only: impl.failed })
  // Merge tasks by task id so the changedFiles of tasks that succeeded on retry are not missing from the augment step (the changed computation below)
  // (the retry result overwrites the first run). done is a 'count' returned by implement, so recount it from the merged tasks —
  // code that treated it as an array and concatenated it killed the whole deliver with a TypeError on the retry path (happened in a real run).
  if (retry) {
    const byId = Object.create(null)
    ;(impl.tasks || []).concat(retry.tasks || []).forEach((t) => { if (t && t.id) byId[t.id] = t })
    const tasks = Object.keys(byId).map((k) => byId[k])
    impl = Object.assign({}, impl, {
      buildOk: retry.buildOk, failed: retry.failed, buildErrors: retry.buildErrors,
      tasks: tasks,
      done: tasks.filter((t) => t.status === 'done').length,
    })
  }
}
if (!impl || !impl.buildOk) { status = 'blocked'; blocker = `Implementation/build failed: ${impl ? impl.buildErrors || impl.failed : 'implement workflow failed'}` }
else if (impl.failed && impl.failed.length) { status = 'partial'; blocker = `Failed implementation tasks remain (build passed): ${impl.failed.join(', ')}` }

phase('Verify')
let test = null
let review = null
let unwritten = []  // writeErrors of the full run that wrote the tests when it could not write every planned unit (test.partialWrite)
if (status !== 'blocked') {
  let needFull = true  // full mode (plan + write new tests) until one run has actually written them
  for (let c = 1; c <= maxCycles; c++) {
    const tc = impl.testCmd ? { testCmd: impl.testCmd } : {}  // omit the key entirely so leaf's Object.assign does not overwrite the caller's A.testCmd with testCmd:undefined
    test = await leaf('test', Object.assign({ mode: needFull ? 'full' : 'verify' }, tc))
    // A full run that wrote no new tests (planning failed, or every test writer failed) is retried in full mode next cycle,
    // so a later verify-only run of the old suite cannot turn the cycle clean.
    const noNewTests = !test || test.planFailed || test.writeFailed
    if (test && test.mode === 'full' && !noNewTests) {
      needFull = false
      // the full run that wrote the tests: remember any units it could not write (later verify runs do not write, so they cannot clear this)
      unwritten = test.partialWrite ? (test.writeErrors || []).slice() : []
    }
    if (test && test.stopReason === 'env') {
      status = 'blocked'; blocker = 'Test environment problem'
      if (test.writeFailed) blocker += ` / No new tests written — every test writer failed: ${(test.writeErrors || []).slice(0, 3).join(' | ')}`
      break
    }
    review = await leaf('review', tc)
    // If test.planFailed (no new tests written because planning failed) or test.writeFailed (every test writer failed), passing only the existing tests is not clean.
    const clean = test && test.passed && !noNewTests && review && review.unresolvedHigh === 0 && review.testsPass !== false
    log(`Cycle ${c}: tests ${test && test.passed ? 'passed' : 'failed'}, unresolved high+ ${review ? review.unresolvedHigh : '?'}`)
    if (clean) break
    if (c === maxCycles) {
      status = 'partial'
      blocker = (blocker ? blocker + ' / ' : '') + 'Unresolved within the cycle limit (test failures or review findings of high or above)'
      if (test && test.writeFailed) blocker += ` / No new tests written — every test writer failed: ${(test.writeErrors || []).slice(0, 3).join(' | ')}`
      else if (test && test.planFailed) blocker += ' / No new tests written — test planning failed'
    }
  }
  // Partial writer failure: the cycle may be clean for the tests that exist, but the ACs of the unwritten units are untested,
  // so the run is never reported as fully clean. It is not re-cycled in full mode (that would rewrite the units already written).
  if (status !== 'blocked' && unwritten.length) {
    if (status === 'completed') status = 'partial'
    blocker = (blocker ? blocker + ' / ' : '') + `Some planned test units were not written (their ACs are untested): ${unwritten.slice(0, 3).join(' | ')}`
  }
}

// Augment (opt-in: args.augment): only once after the test↔review cycle converges (not a loop), call augmentation "leaf" workflows (plugin from LEAF)
// as one-level siblings. Orchestrators are forbidden (deliver→orchestrator→... = two-level nesting → runtime throw).
// The results (Markdown strings) never go into the gate; they flow only into the report augmentation via outcome.augment (preserves determinism).
const augment = []
if (A.augment && status !== 'blocked') {
  phase('Augment')
  const AUGMENT_LEAVES = ['impact-analysis', 'sql-db-audit', 'migration-verify', 'test-coverage-boost']  // leaves only (no orchestrators)
  const low = (f) => String(f || '').toLowerCase()
  const changed = (impl && Array.isArray(impl.tasks)) ? impl.tasks.reduce((a, t) => a.concat(t.changedFiles || []), []) : []
  const targets = ['impact-analysis']  // change impact and regression plan always
  // SQL/mapper: only for .sql or mapper XML paths (excludes unrelated XML such as pom.xml)
  if (changed.some((f) => /\.sql$/.test(low(f)) || /(mapper\.xml$|\/mappers?\/)/.test(low(f)))) targets.push('sql-db-audit')
  // migration/DDL/entity: only for specific paths/extensions (avoids broad 'entit' matching)
  if (changed.some((f) => /(migration|flyway|liquibase|changelog|\.ddl$)/.test(low(f)) || /(entity\.java$|\/entit(y|ies)\/)/.test(low(f)))) targets.push('migration-verify')
  const picked = targets.filter((t) => AUGMENT_LEAVES.indexOf(t) >= 0)  // whitelist (blocks orchestrators)
  const runLeafAug = async (name) => {
    log(`▶ augment ${LEAF[name]}:${name}`)
    try {
      const r = await workflow(`${LEAF[name]}:${name}`, A.baseRef ? { target: A.baseRef } : {})
      const rep = (typeof r === 'string') ? r : (r == null ? '' : JSON.stringify(r))  // avoid '[object Object]' when an object is returned
      return { step: name, ok: true, report: rep.slice(0, 8000) }
    } catch (e) {
      return { step: name, ok: false, error: String((e && e.message) ? e.message : e) }
    }
  }
  // read-only leaves run in parallel (avoids summing serial await latency). Result order is non-deterministic, so it is only for the report.
  const roResults = await Promise.all(picked.map((name) => runLeafAug(name)))
  augment.push.apply(augment, roResults)
  // Test "generation" (modifies the repo) happens after the gate and is not re-verified — run it last, serially, marked gateUnverified.
  if (A.coverage && AUGMENT_LEAVES.indexOf('test-coverage-boost') >= 0) {
    const cov = await runLeafAug('test-coverage-boost')
    cov.gateUnverified = true
    augment.push(cov)
    log('⚠ test-coverage-boost modifies the repo after the gate — not re-verified (marked gateUnverified in the report)')
  }
}

phase('Complete')
const outcome = { status: status, blocker: blocker, augment: augment, steps: steps.map((s) => ({ step: s.step, ok: s.ok, error: s.error })) }
const report = await leaf('report', { outcome: outcome, history: A.history || null })
return {
  status: status,
  blocker: blocker,
  implementation: impl ? { buildOk: impl.buildOk, done: impl.done, total: impl.total, failed: impl.failed } : null,
  test: test ? { passed: test.passed, failedCount: test.failedCount, fixRounds: test.fixRounds, planFailed: !!test.planFailed, writeFailed: !!test.writeFailed, partialWrite: unwritten.length > 0, writeErrors: (unwritten.length ? unwritten : (test.writeErrors || [])).slice(0, 5) } : null,
  review: review ? { confirmed: review.confirmed, fixed: review.fixed, unresolvedHigh: review.unresolvedHigh } : null,
  augment: augment.map((a) => ({ step: a.step, ok: a.ok })),
  reportPath: report ? report.path : null,
  // if the report file was not saved (write denied, etc.), return the cause and the body instead of a path — never point at a missing file
  reportError: report ? (report.error || null) : 'report step failed',
  report: (report && !report.path) ? (report.report || '') : undefined,
}
