export const meta = {
  name: 'design-approaches',
  description: 'Generates N approaches to a design problem from different angles, has a judging panel score them per criterion, then synthesizes a design (+ decision record) centered on the best approach while grafting in the strengths of the others',
  whenToUse: 'When comparing and settling the design for a new feature, refactor or architecture decision (SDLC design stage). Pass a design brief as input (args): what to design, goals, constraints. The input is a description of the design problem, not code.',
  phases: [
    { title: 'Approaches', detail: 'Generate N approaches from different angles' },
    { title: 'Judging', detail: 'Judging panel scores per criterion' },
    { title: 'Synthesis', detail: 'Best approach + grafted strengths design' },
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

const APPROACH_SCHEMA = {
  type: 'object',
  required: ['name', 'summary'],
  properties: {
    name: { type: 'string' },
    summary: { type: 'string' },
    design: { type: 'string' },
    tradeoffs: { type: 'string' },
    risks: { type: 'string' },
  },
}

// Score one approach on every lens at once (batched from one call per lens to one call per approach)
const SCORES_SCHEMA = {
  type: 'object',
  required: ['scores'],
  properties: {
    scores: {
      type: 'array',
      items: {
        type: 'object',
        required: ['lens', 'score'],
        properties: {
          lens: { type: 'string' },
          score: { type: 'integer' },
          rationale: { type: 'string' },
        },
      },
    },
  },
}

const brief = (typeof args === 'string' && args.trim())
  ? args.trim()
  : (args && typeof args === 'object' && args.brief) ? String(args.brief).trim() : ''
if (!brief) return wfResult('error', 'Pass a design brief as args (what to design, goals, constraints).', {}, 'missing design brief')

// Generation angles (independent approaches from different perspectives)
const ANGLES = [
  { key: 'mvp', ask: 'MVP/simplicity first — the smallest design that delivers value fastest' },
  { key: 'scale', ask: 'scalability/maintainability first — a design robust to growth and change (consider hexagonal and contract-first)' },
  { key: 'risk', ask: 'minimal risk first — a design that is easy to roll back and isolates failures' },
]

// 1) Generate approaches ----------------------------------------------------
phase('Approaches')
const approaches = (await parallel(
  ANGLES.map((a) => async () => {
    const out = await agent(
      `Design brief:\n${brief}\n\nDesign a solution to the problem above from the perspective "${a.ask}". ` +
        'Apply the api-design, hexagonal-architecture, contract-first and architecture-decision-records skill guidance if available. ' +
        'Return name, summary, design (the core design), tradeoffs and risks.',
      { agentType: 'arch:architect', schema: APPROACH_SCHEMA, phase: 'Approaches', label: `Approach:${a.key}` },
    )
    return out ? Object.assign({ angle: a.key }, out) : null
  }),
)).filter(Boolean)
log(`Generated ${approaches.length} approaches`)
if (!approaches.length) return wfResult('error', 'Could not generate any approaches.', { approaches: 0 }, 'no approaches generated')

// 2) Judging panel (score each approach through several lenses) -------------
const LENSES = [
  { key: 'fit', ask: 'fit to requirements, completeness' },
  { key: 'simplicity', ask: 'simplicity, implementation difficulty' },
  { key: 'scale_maint', ask: 'scalability, maintainability' },
  { key: 'risk', ask: 'risk, ease of rollback' },
]

phase('Judging')
// Scoring is a judgment task mapping the 4 given lenses to 1-5 points, so it is routed to sonnet.
// (In smoke runs haiku hallucinated lenses (e.g. 'smoke_probe') or returned empty results in 2 of 3 runs, distorting the ranking → unsuitable)
// The 4 lenses are batched into one call per approach (one call per lens → 12→3); hallucinated lenses are excluded from aggregation.
const lensKeys = {}
LENSES.forEach((l) => { lensKeys[l.key] = true })
const lensList = LENSES.map((l) => `- ${l.key}: ${l.ask}`).join('\n')
const judged = await parallel(
  approaches.map((ap) => async () => {
    const out = await agent(
      `Design brief:\n${brief}\n\nApproach "${ap.name}":\n${ap.design || ap.summary}\n\n` +
        `Score this approach 1-5 on each of the ${LENSES.length} criteria below and give your rationale. These are the only criteria; ` +
        `the lens value must be exactly one of the keys below — do not invent new criteria:\n${lensList}\n\n` +
        `For each criterion return { lens (one of the keys above), score (integer 1-5), rationale } in a scores array (${LENSES.length} entries).`,
      { schema: SCORES_SCHEMA, model: 'sonnet', effort: 'low', phase: 'Judging', label: `Judge:${ap.angle}` },
    )
    // Aggregate only valid scores for known lens keys (exclude hallucinated lenses and missing ones); normalize to the mean (1-5) for a fair comparison across approaches.
    const arr = (out && Array.isArray(out.scores)) ? out.scores : []
    const valid = arr
      .filter((s) => s && lensKeys[s.lens] && typeof s.score === 'number')
      .map((s) => s.score)
    const total = valid.length ? valid.reduce((x, y) => x + y, 0) / valid.length : 0
    return { approach: ap, total: total, scored: valid.length }
  }),
)
judged.sort((a, b) => b.total - a.total)
const ranked = judged.map((j) => ({ name: j.approach.name, angle: j.approach.angle, total: j.total, scored: j.scored }))
log(`Judging done — best approach: ${ranked.length ? ranked[0].name : '-'}`)

// 3) Synthesis ----------------------------------------------------------------
phase('Synthesis')
const doc = await agent(
  'Below are the design brief, the generated approaches and the judging scores (JSON). From an architecture-decision-records perspective, write a Markdown "design proposal" in the user\'s language (Korean if unknown). ' +
    'Structure: (1) recommended design (centered on the top-scoring approach) and rationale, (2) good ideas to graft in from the other approaches, (3) tradeoffs, risks and mitigations, (4) decision record (context, alternatives, decision, consequences).\n\n' +
    'Brief: ' + brief + '\nApproaches: ' + JSON.stringify(approaches) + '\nRanking: ' + JSON.stringify(ranked),
  { agentType: 'arch:architect', label: 'Design synthesis' },
)
// The report agent occasionally leaks its tool call into the body (`SubagentHandback({message: `…`})` + a trailer — observed in a real run). Keep only the body.
function cleanReport(s) {
  if (typeof s !== 'string') return s
  const m = s.match(/^\s*SubagentHandback\(\{\s*message:\s*`([\s\S]*)`\s*\}\)/)
  return m ? m[1].replace(/\\`/g, '`').trim() : s
}
const report = cleanReport(doc)
if (typeof report !== 'string' || !report.trim()) {
  return wfResult('error', 'The report agent returned no body.', { approaches: approaches.length, ranking: ranked }, 'report agent returned no body')
}
return wfResult('ok', report, { approaches: approaches.length, ranking: ranked })
