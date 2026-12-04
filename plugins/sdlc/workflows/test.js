export const meta = {
  name: 'test',
  description: 'SDLC test phase: write tests from the design document\'s test strategy (AC→TC) → run → fix failure causes → re-run, repeating until passing or the limit is reached → 04-test.md',
  whenToUse: 'Step 4 of /sdlc:pipeline (invoked automatically by Claude). args: { dir, mode:"full"|"verify", maxFixRounds }. verify runs only the run/fix loop without writing tests (for re-cycles). ⚠️ Creates test files and modifies code.',
  phases: [
    { title: 'Plan', detail: 'AC → test units' },
    { title: 'Write', detail: 'Write test files (parallel per unit)' },
    { title: 'Run', detail: 'Run tests and collect results' },
    { title: 'Fix', detail: 'Fix failure causes (parallel, no overlapping files)' },
    { title: 'Record', detail: '04-test.md' },
  ],
}

const A = (args && typeof args === 'object') ? args : {}
const dir = String(A.dir || '.sdlc/current').replace(/\/+$/, '')
const design = `${dir}/02-design.md`
const analysis = `${dir}/01-analysis.md`
const OUT = `${dir}/04-test.md`
const mode = A.mode === 'verify' ? 'verify' : 'full'
const maxFixRounds = (typeof A.maxFixRounds === 'number') ? A.maxFixRounds : 3

// 1) Plan + 2) Write (full mode) -------------------------------------------
let testCmd = A.testCmd ? String(A.testCmd) : ''
let written = []
let planFailed = false
let writeFailed = false  // full mode: the plan had units but no test writer produced a file
let partialWrite = false  // full mode: some units were written and some were not (their ACs are untested; see writeErrors)
const writeErrors = []
// agent() throws "agent type '<name>' not found" when the requested agentType is not installed (older wording: "unknown agent type")
const isMissingAgent = (e) => /agent type '[^']*' not found|unknown agent type/i.test(String((e && e.message) || e))
if (mode === 'full') {
  phase('Plan')
  const PLAN_SCHEMA = {
    type: 'object',
    required: ['units'],
    properties: {
      testCmd: { type: 'string' },
      units: {
        type: 'array',
        items: {
          type: 'object',
          required: ['testFile', 'cases'],
          properties: {
            testFile: { type: 'string', description: 'Test file path relative to the repository root (must differ for each unit)' },
            target: { type: 'string' },
            cases: { type: 'array', items: { type: 'string', description: 'TC-xx: covers AC-xxx — expected behavior' } },
          },
        },
      },
    },
  }
  const plan = await agent(
    `Read the "## 6. Test strategy" and "## 3. Requirement traceability table" sections of the design document ${design} (find each section by its number if its heading is not in English) and the acceptance criteria and build/test instructions in the analysis document ${analysis}, then ` +
      'plan test units (one test file = one unit) following the repository\'s existing test framework and location conventions. Every AC must be covered by at least one case. ' +
      'If the convention is to add to an existing test file you may use that path, but units must not share files. Do not modify anything.',
    { schema: PLAN_SCHEMA, model: 'sonnet', phase: 'Plan', label: 'test plan' },
  )
  if (!plan) { planFailed = true; log('⚠ Test planning failed — running only existing tests without new ones (AC coverage not guaranteed)') }
  if (plan) {
    testCmd = testCmd || plan.testCmd || ''
    // Merge units that point at the same file (prevents parallel write conflicts). Actually normalize path notation ('./a' vs 'a', 'a/../b' vs 'b') to the same key.
    const normPath = (p) => { const out = []; for (const s of String(p || '').replace(/\\/g, '/').split('/')) { if (s === '' || s === '.') continue; if (s === '..') { if (out.length && out[out.length - 1] !== '..') out.pop(); else out.push('..') } else out.push(s) } return out.join('/') }
    const byFile = Object.create(null)
    for (const u of plan.units || []) {
      const key = normPath(u.testFile)
      if (!key) { log(`⚠ Unit without testFile in the test plan — skipped: ${u.target || '(target unknown)'}`); continue }  // so undefined/empty paths do not clump under an 'undefined' key
      if (!byFile[key]) byFile[key] = { testFile: u.testFile, target: u.target || '', cases: [] }
      byFile[key].cases.push(...(u.cases || []))
    }
    const units = Object.keys(byFile).map((k) => byFile[k])
    log(`${units.length} test unit(s)`)
    phase('Write')
    // Each unit tries the dev-toolkit test-automator first. Only when agent() throws "agent type '...' not found" (the agent is not
    // installed) is the same prompt retried on the generic agent. A null result means the user stopped the agent or it failed (it may
    // already have edited the file), and any other throw is a runtime failure: both are recorded as a write error and never re-run.
    // The try/catch sits inside the thunk, so a throw never reaches parallel() (which would turn it into an indistinguishable null).
    const writeUnit = async (u) => {
      const name = u.testFile.split('/').pop()
      const prompt =
        `Write the following cases in the test file ${u.testFile} (target: ${u.target || 'see the design document'}).\n${u.cases.map((c) => `- ${c}`).join('\n')}\n` +
          `Refer to the design document ${design}. Follow the repository\'s test conventions and write/modify only this file. ` +
          'Do not modify implementation code (failures are fixed in the next step). After writing, you may run the tests once for this file only. Apply test-driven-development·springboot-tdd skill guidance if available. Return a one-line summary of the result.'
      let r = null
      let missing = false
      const errs = []
      try {
        r = await agent(prompt, { agentType: 'dev-toolkit:test-automator', phase: 'Write', label: `write:${name}` })
        if (!r) { errs.push('test-automator returned no result (stopped or failed; not re-run)'); log(`⚠ write:${name} returned no result — not re-run on the generic agent`) }
      } catch (e) {
        errs.push(String((e && e.message) || e).slice(0, 200))
        missing = isMissingAgent(e)
        log(missing ? `write:${name} test-automator unavailable (${errs[0].slice(0, 160)}) — falling back to generic` : `⚠ write:${name} failed (${errs[0].slice(0, 160)}) — not re-run on the generic agent`)
      }
      if (!r && missing) {
        try { r = await agent(prompt, { phase: 'Write', label: `write:${name}(generic)` }) } catch (e) { errs.push(String((e && e.message) || e).slice(0, 200)) }
        if (!r && errs.length < 2) errs.push('generic writer returned no result')
      }
      if (!r) writeErrors.push(`${u.testFile}: ${errs.join('; ')}`)
      return { testFile: u.testFile, cases: u.cases.length, summary: r || '(failed)' }
    }
    written = (await parallel(units.map((u) => () => writeUnit(u)))).filter(Boolean)
    const okWrites = written.filter((w) => w && w.summary !== '(failed)').length
    if (units.length && !okWrites) {
      writeFailed = true
      if (!writeErrors.length) writeErrors.push('every test writer failed without an error message')
      log(`⚠ Every test writer failed — no new tests written, so this run is not a pass (AC coverage not guaranteed): ${writeErrors.slice(0, 3).join(' | ')}`)
    } else if (okWrites < units.length) {
      // Partial writer failure: `passed` still reflects the tests that exist and ran, but partialWrite + writeErrors say which planned
      // units (and so which ACs) are untested. deliver surfaces both and never reports such a run as fully clean.
      partialWrite = true
      log(`⚠ ${units.length - okWrites} of ${units.length} test unit(s) not written (their ACs are untested): ${writeErrors.slice(0, 3).join(' | ')}`)
    }
  }
}

// 3) Run ↔ 4) Fix loop ---------------------------------------------------
const RUN_SCHEMA = {
  type: 'object',
  required: ['passed'],
  properties: {
    passed: { type: 'boolean' },
    command: { type: 'string' },
    total: { type: 'integer' }, failedCount: { type: 'integer' },
    failures: {
      type: 'array',
      items: {
        type: 'object',
        required: ['test', 'kind'],
        properties: {
          test: { type: 'string' }, message: { type: 'string' },
          kind: { type: 'string', enum: ['code', 'test', 'env'], description: 'code=implementation defect, test=the test is wrong relative to the design/AC, env=environment or dependency problem' },
          suspect: { type: 'array', items: { type: 'string' }, description: 'Files suspected as the cause' },
        },
      },
    },
  },
}

async function runTests(round) {
  return agent(
    `Run the tests. Candidate command: ${testCmd || '(see the analysis document)'}. Include both the tests related to this work and the existing regression tests. ` +
      'For each failure, briefly diagnose the cause and fill in kind and the suspect files. Do not modify anything.',
    { schema: RUN_SCHEMA, model: 'sonnet', phase: 'Run', label: `run r${round}` },
  )
}

const rounds = []
let run = await runTests(0)
rounds.push(summ(0, run))
let stopReason = run ? (run.passed ? 'passed' : 'maxFixRounds') : 'run-error'  // do not mask run=null (run agent failed) as maxFixRounds
for (let r = 1; r <= maxFixRounds && run && !run.passed; r++) {
  const fails = run.failures || []
  if (!fails.length) { stopReason = 'unknown-failure'; break }
  if (fails.every((f) => f.kind === 'env')) { stopReason = 'env'; log('Only environment problems remain — stopping the fix loop'); break }
  phase('Fix')
  // group by suspect files so that groups do not overlap on files
  const normPath = (p) => { const out = []; for (const s of String(p || '').replace(/\\/g, '/').split('/')) { if (s === '' || s === '.') continue; if (s === '..') { if (out.length && out[out.length - 1] !== '..') out.pop(); else out.push('..') } else out.push(s) } return out.join('/') }  // actually resolves 'a/../b'·'./a'·'//'·backslashes (prevents concurrent edit conflicts)
  const groups = []
  for (const f of fails.filter((x) => x.kind !== 'env')) {
    const files = ((f.suspect && f.suspect.length) ? f.suspect : ['?']).map(normPath)
    // Find every existing group that shares a file with this failure and merge them into one. Merging only the first group would
    // leave different groups sharing the same file, so parallel fixes could touch the same file at once.
    const hit = groups.filter((x) => files.some((p) => x.files.has(p)))
    let g
    if (!hit.length) { g = { files: new Set(), fails: [] }; groups.push(g) }
    else {
      g = hit[0]
      for (let i = 1; i < hit.length; i++) {
        hit[i].files.forEach((p) => g.files.add(p))
        hit[i].fails.forEach((x) => g.fails.push(x))
        groups.splice(groups.indexOf(hit[i]), 1)
      }
    }
    files.forEach((p) => g.files.add(p))
    g.fails.push(f)
  }
  await parallel(groups.map((g, i) => () =>
    agent(
      `Fix the following test failures:\n${JSON.stringify(g.fails)}\nThe intent of the design document ${design} and the analysis document ${analysis} is the reference.\n` +
        '- If the cause is the implementation, fix the implementation.\n- Fix a test only when it was written incorrectly relative to the design/AC, and state the rationale in your return text.\n' +
        '- Do not make tests pass by deleting them, skipping them, or weakening assertions.\n' +
        `- As far as possible, modify only within these files (other fixes are running in parallel): ${Array.from(g.files).join(', ')}\n` +
        'Re-run only those tests to confirm, then briefly return what you fixed and why. Do not git commit.',
      { phase: 'Fix', label: `fix r${r}:${i + 1}` },
    )))
  run = await runTests(r)
  rounds.push(summ(r, run))
  log(`r${r}: ${run && run.passed ? 'passed' : `${run ? run.failedCount || (run.failures || []).length : '?'} failure(s)`}`)
  if (run && run.passed) stopReason = 'passed'
  else if (!run) { stopReason = 'run-error'; break }
}

// 5) Record ----------------------------------------------------------------
phase('Record')
const rec = await agent(
  `Write ${OUT} as Markdown, in the same language as the analysis document ${analysis} (the user\'s language), from the following test results${mode === 'verify' ? ' (this is a re-verification run, so if the file already exists, append a "Re-verification" section)' : ''}. ` +
    `Structure: summary (pass/fail, total/failed counts, fix rounds), AC coverage table (AC of the design document ${design} → TC → test file → result), ` +
    'failure/fix history per round, remaining failures with cause diagnosis, and the rationale for any test that was modified.\n' +
    'After writing the file, re-read the same path to confirm it was actually saved, and return { written, path, bytes, reason }. If writing/confirming failed, return written=false and reason. Returning written=true without confirming is forbidden.\n' +
    (writeFailed ? 'Every test writer failed, so no new test was written: mark the run as FAILED (not passed) in the summary and list the writer errors.\n' : '') +
    (partialWrite ? 'Some planned test units were not written: list them with the writer errors in the summary and mark their ACs as untested in the AC coverage table.\n' : '') +
    JSON.stringify({ mode: mode, written: written, writeErrors: writeErrors, rounds: rounds, last: run }),
  { schema: { type: 'object', required: ['written', 'path'], properties: { written: { type: 'boolean' }, path: { type: 'string' }, bytes: { type: 'integer' }, reason: { type: 'string' } } }, model: 'sonnet', phase: 'Record', label: 'test record', effort: 'low' },
)

return {
  phase: 'test',
  path: (rec && rec.written === true) ? OUT : null,  // give the path only when the record file was actually saved
  recordError: (rec && rec.written === true) ? null : ('Record file write failed — ' + String((rec && rec.reason) || 'writer agent returned no result').slice(0, 300)),
  mode: mode,
  planFailed: planFailed,
  writeFailed: writeFailed,
  partialWrite: partialWrite,
  writeErrors: writeErrors.slice(0, 20),
  // in full mode, zero executed tests is not an 'empty pass', and neither is a run where every test writer failed (only old tests ran)
  passed: !writeFailed && !!(run && run.passed && !((run.total || 0) === 0 && mode === 'full')),
  // an environment problem or a failed run agent keeps its own reason (callers block on 'env'); writeFailed is still reported above
  stopReason: (stopReason === 'env' || stopReason === 'run-error') ? stopReason : (writeFailed ? 'write-failed' : stopReason),
  total: run ? run.total || 0 : 0,
  failedCount: run ? (run.failedCount || (run.failures || []).length) : 0,
  remaining: run && !run.passed ? (run.failures || []).slice(0, 20) : [],
  fixRounds: rounds.length - 1,
  testFiles: written.filter((w) => w && w.summary !== '(failed)').map((w) => w.testFile),  // exclude files whose writing failed
}

function summ(r, x) {
  return x ? { round: r, passed: x.passed, total: x.total, failed: x.failedCount, failures: (x.failures || []).map((f) => `${f.kind}:${f.test}`) } : { round: r, error: 'run agent failed' }
}
