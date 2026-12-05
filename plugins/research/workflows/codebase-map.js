export const meta = {
  name: 'codebase-map',
  description: 'Partitions the target into sub-areas, has parallel readers summarize the structure of each area, then an architect integrates them into a single architecture map',
  whenToUse: 'When you need to grasp the structure of a module, feature or repo quickly (onboarding). Pass a path or module as input (args) to limit the scope; with none, the whole repo.',
  phases: [
    { title: 'Partition', detail: 'Split the target into sub-areas' },
    { title: 'Analyze', detail: 'Parallel readers summarize each area\'s structure' },
    { title: 'Integrate', detail: 'Synthesize into an architecture map' },
  ],
}

// wf-result.v1 (docs/prd-ecosystem/schemas/wf-result.v1.schema.json): every top-level return is this object, not a bare string.
// The Markdown body goes in `report` and the session renders it. This workflow writes no file, so written/path/reason stay empty.
function wfResult(status, report, signals, error) {
  return {
    status: status, artifacts: [], signals: signals || {}, degraded: [], error: error || null,
    report: report, written: false, path: null, reason: null, rosterSource: 'builtin',
  }
}

const AREAS_SCHEMA = {
  type: 'object',
  required: ['areas'],
  properties: {
    areas: {
      type: 'array',
      items: {
        type: 'object',
        required: ['name'],
        properties: {
          name: { type: 'string' },
          paths: { type: 'array', items: { type: 'string' } },
        },
      },
    },
  },
}

const AREA_SCHEMA = {
  type: 'object',
  required: ['name', 'responsibilities'],
  properties: {
    name: { type: 'string' },
    responsibilities: { type: 'string' },
    keyFiles: { type: 'array', items: { type: 'string' } },
    entryPoints: { type: 'array', items: { type: 'string' } },
    dependencies: { type: 'array', items: { type: 'string' } },
  },
}

const target = (typeof args === 'string' && args.trim())
  ? args.trim()
  : (args && typeof args === 'object' && args.target) ? String(args.target).trim() : ''

// 1) Partition --------------------------------------------------------------
phase('Partition')
const scopeText = target ? `Target: ${target}` : 'Target: the whole repo'
const parted = await agent(
  `${scopeText}\nPartition the codebase into sub-areas (layers/modules, e.g. controllers, services, mappers/DAOs, domain, configuration, frontend). ` +
    'Return them as areas, each with a name and representative paths. Do not split too finely: at most 8.',
  { schema: AREAS_SCHEMA, model: 'haiku', effort: 'low', label: 'Partition areas' },
)
let areas = (parted && Array.isArray(parted.areas)) ? parted.areas : []
if (areas.length > 8) areas = areas.slice(0, 8)
log(`Partitioned into ${areas.length} areas`)
if (!areas.length) return wfResult('ok', 'No areas found to partition.', { areas: 0 })

// 2) Analyze (parallel readers; barrier: integration needs every area summary) --
phase('Analyze')
const summaries = (await parallel(
  areas.map((ar) => async () => {
    const paths = Array.isArray(ar.paths) ? ar.paths.join(', ') : ''
    const out = await agent(
      `Read the structure of area "${ar.name}" (${paths}) and summarize it: responsibilities, key files (keyFiles), ` +
        'entry points (entryPoints), dependencies. Apply the codebase-onboarding skill guidance if it is available.',
      { agentType: 'arch:architect', schema: AREA_SCHEMA, phase: 'Analyze', label: `Analyze:${ar.name}` },
    )
    return out || { name: ar.name, responsibilities: '(read failed)' }
  }),
)).filter(Boolean)
log(`${summaries.length} area summaries`)

// 3) Integrate --------------------------------------------------------------
phase('Integrate')
const map = await agent(
  'Below are per-area structure summaries (JSON). Integrate them into a single Markdown "architecture map", written in the user\'s language (Korean if unknown). ' +
    'Structure: (1) overall overview (layers, data flow), (2) per-area responsibilities, entry points and dependencies, (3) cross-cutting concerns (authentication, logging, transactions, etc.), (4) notable coupling/risks. ' +
    'Write from an architect\'s perspective.\n\n' +
    JSON.stringify(summaries),
  { agentType: 'arch:architect', label: 'Architecture map' },
)
// The report agent occasionally leaks its tool call into the body (`SubagentHandback({message: `…`})` + a trailer — observed in a real run). Keep only the body.
function cleanReport(s) {
  if (typeof s !== 'string') return s
  const m = s.match(/^\s*SubagentHandback\(\{\s*message:\s*`([\s\S]*)`\s*\}\)/)
  return m ? m[1].replace(/\\`/g, '`').trim() : s
}
const report = cleanReport(map)
if (typeof report !== 'string' || !report.trim()) {
  return wfResult('error', 'The report agent returned no body.', { areas: summaries.length }, 'report agent returned no body')
}
return wfResult('ok', report, { areas: summaries.length })
