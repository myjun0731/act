export const meta = {
  name: 'test-coverage-boost',
  description: 'Finds units with test gaps, generates a new test file per unit (existing files are not modified), runs the build once at the end to verify, and reports the results and remaining gaps',
  whenToUse: 'When boosting coverage in bulk for a module that lacks tests. Pass a path or module as input (args) to limit the scope; with none, the changed units in the working tree. ⚠️ Creates new test files in the repo (review before committing).',
  phases: [
    { title: 'Gap scan', detail: 'Identify units with no or insufficient tests' },
    { title: 'Generate', detail: 'Create a new test file per unit (existing ones untouched)' },
    { title: 'Verify', detail: 'Run the build and tests once' },
    { title: 'Report', detail: 'Report generated files, build result and remaining gaps' },
  ],
}

const GAPS_SCHEMA = {
  type: 'object',
  required: ['gaps'],
  properties: {
    gaps: {
      type: 'array',
      items: {
        type: 'object',
        required: ['path', 'unit'],
        properties: {
          path: { type: 'string' },
          unit: { type: 'string' },
          why: { type: 'string' },
        },
      },
    },
  },
}

const GEN_SCHEMA = {
  type: 'object',
  required: ['unit', 'wrote'],
  properties: {
    unit: { type: 'string' },
    testFile: { type: 'string' },
    wrote: { type: 'boolean' },
    summary: { type: 'string' },
  },
}

const target = (typeof args === 'string' && args.trim())
  ? args.trim()
  : (args && typeof args === 'object' && args.target) ? String(args.target).trim() : ''

// 1) Gap scan -----------------------------------------------------------------
phase('Gap scan')
const scope = target
  ? `Target: ${target}`
  : 'Target: the units included in the current working tree changes (git diff HEAD).'
const found = await agent(
  `${scope}\nIdentify units (classes, methods, mappers) that have no or insufficient tests and return them as gaps (path, unit, why). ` +
    'Exclude anything already well tested. Refer to the test-coverage approach.',
  { schema: GAPS_SCHEMA, model: 'haiku', effort: 'low', label: 'Gap scan' },
)
const gaps = (found && Array.isArray(found.gaps)) ? found.gaps : []
log(`${gaps.length} test gaps`)
const NO_GAPS = 'No test gaps to fill.'
if (!gaps.length) return { status: 'ok', artifacts: [], signals: { gaps: 0, generated: 0, wrote: 0, testFiles: [] }, degraded: [], error: null, report: NO_GAPS, generated: [], note: NO_GAPS }

// 2) Generate (a new test file per unit; the build is not run) ------------------
phase('Generate')
const generated = (await parallel(
  gaps.map((g) => async () => {
    const out = await agent(
      `Write tests for unit ${g.unit} (${g.path}). Rules: ` +
        '(1) Do not modify existing files; create a "new test file" dedicated to this unit at an appropriate path. ' +
        '(2) Include boundary values and representative combinations, without overdoing it. Apply the springboot-tdd, test-driven-development and pypict skill guidance if available. ' +
        '(3) Do not run the build/tests (they are run once at the end). ' +
        'Return wrote (whether a file was created), testFile (created path) and summary.',
      { agentType: 'qa:test-automator', schema: GEN_SCHEMA, phase: 'Generate', label: `Generate:${g.unit}` },
    )
    return out
  }),
)).filter(Boolean)
const wrote = generated.filter((x) => x && x.wrote)
log(`Created ${wrote.length}/${gaps.length} test files`)

// 3) Verify (build + tests once; skipped when nothing was created) -------------
phase('Verify')
let build = 'No new test files were created, so the build and tests were skipped.'
if (wrote.length) {
  build = await agent(
    'New test files were just created. Detect the project build tool (Maven/Gradle, etc.), run the tests once and summarize the result: ' +
      'pass/fail counts, the new tests that failed and why (including compile errors), and suggested fixes. Take a java-build-resolver perspective.\n' +
      'Created files: ' + JSON.stringify(wrote.map((x) => ({ unit: x.unit, testFile: x.testFile }))),
    { agentType: 'lang-toolkit:java-build-resolver', label: 'Build and test' },
  )
}

// 4) Report -------------------------------------------------------------------
phase('Report')
const report = await agent(
  'Using the material below, write a Markdown "test boost report" in the user\'s language (Korean if unknown). ' +
    'Structure: (1) generation summary (units, files), (2) build and test results, (3) failures and follow-up actions, (4) remaining gaps (found but not generated) and a recommendation to re-run.\n\n' +
    'Gaps found: ' + JSON.stringify(gaps) + '\nGeneration results: ' + JSON.stringify(generated) + '\nBuild result:\n' + String(build),
  { model: 'sonnet', label: 'Report' },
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
  signals: { gaps: gaps.length, generated: generated.length, wrote: wrote.length, testFiles: wrote.map((x) => x.testFile).filter(Boolean) },
  degraded: [],
  error: ok ? null : 'report agent returned no result',
  report: ok ? body : '',
}
