export const meta = {
  name: 'analyze',
  description: 'SDLC analysis phase: parallel investigation → write the analysis document → judge-panel scoring → keep revising until the user-specified quality (target score, per-criterion floor, must-have items) is reached',
  whenToUse: 'Step 1 of /sdlc:pipeline (user gate). args: { request, dir, quality:{level|target,floor,judges,maxRounds,patience,criteria,mustHave}, feedback, previous }. A string args is treated as the request.',
  phases: [
    { title: 'Investigate', detail: 'Parallel investigation of code, requirements, and risks' },
    { title: 'Write', detail: 'Write the analysis draft / revised version' },
    { title: 'Evaluate', detail: 'Judge panel scores each criterion 0–100' },
    { title: 'Finalize', detail: 'Promote the best round to the final document' },
  ],
}

// ---------------------------------------------------------------------------
// Input
// ---------------------------------------------------------------------------
const A = (typeof args === 'string') ? { request: args } : (args && typeof args === 'object' ? args : {})
const request = String(A.request || '').trim()
if (!request && !A.previous) {
  return { phase: 'analysis', passed: false, stopReason: 'no-input', note: 'Please pass args.request (what to build or change).' }
}
const dir = String(A.dir || '.sdlc/current').replace(/\/+$/, '')
const FINAL = `${dir}/01-analysis.md`
const feedback = A.feedback ? String(A.feedback) : ''
const scope = A.scope ? String(A.scope) : ''

const DEFAULT_CRITERIA = [
  { key: 'completeness', weight: 3, desc: 'Requirement completeness — every functional and non-functional requirement implied by the request is derived as REQ-xxx with nothing missing' },
  { key: 'evidence', weight: 2, desc: 'Accuracy of the current state — the relevant code, structure, and data flow are described correctly with real file:line evidence' },
  { key: 'clarity', weight: 2, desc: 'Verifiability — every REQ has decidable acceptance criteria (AC), and ambiguities are handled as questions or explicit assumptions' },
  { key: 'scope', weight: 1, desc: 'Scope and constraints — in/out of scope, assumptions, technical and operational constraints, and how to build and test are stated' },
  { key: 'risk', weight: 1, desc: 'Impact and risk — change impact (compatibility, data, security, performance) and risks are identified with evidence' },
]

const Q = resolveQuality(A.quality, DEFAULT_CRITERIA)
log(`Goal: weighted mean ≥ ${Q.target}, per-criterion floor ≥ ${Q.floor}, ${Q.mustHave.length} must-have item(s), ${Q.judges} judge(s), at most ${Q.maxRounds} round(s)`)

// ---------------------------------------------------------------------------
// 1) Investigate (material for the first round) — skipped when previous is given; start from that document
// ---------------------------------------------------------------------------
const NOTE_SCHEMA = {
  type: 'object',
  required: ['findings'],
  properties: {
    findings: { type: 'string', description: 'Markdown investigation notes (with file:line evidence)' },
    openQuestions: { type: 'array', items: { type: 'string' } },
  },
}

let notes = []
if (!A.previous) {
  phase('Investigate')
  const PROBES = [
    { key: 'code', ask: 'Current-code investigation — find the modules, entry points, data models, and call flows related to the request and summarize them with file:line evidence. Also note existing conventions (package structure, naming, error handling, test location and framework).' },
    { key: 'req', ask: 'Requirement breakdown — break the request into functional and non-functional requirements and propose candidate acceptance criteria for each. Find what the request implicitly requires (validation, permissions, error handling, migration, etc.) and what is ambiguous.' },
    { key: 'risk', ask: 'Constraints, impact, and risk investigation — find compatibility, data, security, and performance impact and risks, and determine the repository\'s build and test commands (ones you actually verified).' },
  ]
  notes = (await parallel(PROBES.map((p) => () =>
    agent(
      `Request:\n${request}\n${scope ? `\nInvestigation scope: ${scope}\n` : ''}${feedback ? `\nUser feedback (must be addressed):\n${feedback}\n` : ''}\n` +
        `${p.ask}\nOnly read the code; do not modify it. Mark guesses as guesses.`,
      { schema: NOTE_SCHEMA, model: 'sonnet', phase: 'Investigate', label: `investigate:${p.key}` },
    ).then((r) => (r ? { probe: p.key, ...r } : null)),
  ))).filter(Boolean)
  log(`${notes.length} investigation note(s)`)
}

// ---------------------------------------------------------------------------
// 2~3) Write ↔ evaluate loop
// ---------------------------------------------------------------------------
const TEMPLATE =
  'Analysis document format (Markdown; write the body text in the language of the request — the user\'s language; keep this order and write each # / ## heading as its number and title exactly as below, in English and never translated (the title is the text before any " — " or parenthesis; the rest is guidance for the section body) — later steps find sections by these exact headings):\n' +
  '# Analysis\n## 1. Request summary and goals\n## 2. Current state (related code and structure, file:line evidence)\n' +
  '## 3. Requirements — REQ-001 format, type (functional/non-functional), description, acceptance criteria AC-001-1 … (decidable)\n' +
  '## 4. Scope (in/out), assumptions, constraints\n## 5. Impact and risks (evidence, severity)\n' +
  '## 6. How to build and test (verified commands)\n## 7. Open questions (state a provisional assumption for each)'

const roundPath = (r) => `${dir}/01-analysis.r${r}.md`

async function draft(round, prev, gaps) {
  const path = roundPath(round)
  const base = prev
    ? `Previous version: ${prev}\nRead this document, do whatever additional investigation (code reading) is needed to resolve the evaluation findings below, then write an improved version.\n` +
      'Do not try to earn points by adding length, and do not write unsupported claims. If a finding is factually wrong, you may rebut it in the body with evidence.\n\n' +
      `Evaluation findings (weakest criterion first):\n${gaps}\n`
    : `Investigation notes (JSON):\n${JSON.stringify(notes)}\nBased on these notes, reading more code if needed, write the analysis document.\n`
  const out = await agent(
    `Request:\n${request}\n${feedback ? `\nUser feedback (must be addressed):\n${feedback}\n` : ''}\n${base}\n${TEMPLATE}\n\n` +
      `Evaluation criteria (weights):\n${Q.criteria.map((c) => `- ${c.key}(${c.weight}): ${c.desc}`).join('\n')}\n` +
      (Q.mustHave.length ? `Must-have items:\n${Q.mustHave.map((m) => `- ${m}`).join('\n')}\n` : '') +
      `\nIf codebase-onboarding skill guidance is available, apply it to understand the code structure.` +
      `\nWrite the finished document to the file ${path} (create the directory if it does not exist). Do not modify code files.\n` +
      writeAck(),
    { schema: writeSchema(), phase: 'Write', label: `write r${round}` },
  )
  return writeResult(out, path, round)
}

const ctx = `Request:\n${request}\n${feedback ? `\nUser feedback:\n${feedback}\n` : ''}`
const result = await qualityLoop({
  draft: draft,
  // With previous only, evaluate it as-is first; with feedback, start from previous and write the revised version first
  initial: (A.previous && !feedback) ? String(A.previous) : null,
  seed: (A.previous && feedback) ? String(A.previous) : null,
  docKind: 'analysis document',
  context: ctx,
})

// ---------------------------------------------------------------------------
// 4) Finalize
// ---------------------------------------------------------------------------
phase('Finalize')
let finalPath = null
if (result.bestPath) {
  const copied = await agent(`Copy the content of ${result.bestPath} verbatim to ${FINAL} (overwrite). When done, return only "ok".`,
    { model: 'haiku', phase: 'Finalize', label: 'copy final document', effort: 'low' })
  // If the copy agent fails FINAL may not exist, so return the round version (bestPath) as the path instead (never return a missing file as success).
  finalPath = copied ? FINAL : result.bestPath
}
return Object.assign({ phase: 'analysis', path: finalPath }, result)

// ===========================================================================
// Shared: quality loop (identical implementation in analyze.js / design.js — workflows cannot import)
// ===========================================================================
// Write-result contract: the writer agent writes the file, re-reads it to confirm, and returns { written, path, bytes, reason }.
// Prevents the 0.4.0 defect (an agent with no write tool returned a failure sentence → 'out is truthy' so it was treated as success → a missing file was scored).
function writeSchema() {
  return {
    type: 'object',
    required: ['written', 'path'],
    properties: { written: { type: 'boolean' }, path: { type: 'string' }, bytes: { type: 'integer' }, reason: { type: 'string' } },
  }
}
function writeAck() {
  return 'After writing the file, re-read the same path to confirm the content was actually saved, and return { written, path, bytes, reason }. ' +
    'If you have no write tool or writing/confirming failed, do not put the body in the return value; return written=false and reason (the cause). Returning written=true without confirming is forbidden.'
}
// If written is not true, return { error } instead of a path so qualityLoop stops immediately with 'error' instead of looping on score 0.
function writeResult(out, path, round) {
  if (!out) return { error: `r${round} writer agent returned no result (null) — ${path}` }
  if (out.written !== true) return { error: `r${round} write failed — ${String(out.reason || 'cause not reported').slice(0, 300)} (${path})` }
  if (typeof out.bytes === 'number' && out.bytes <= 0) return { error: `r${round} written file is empty (${path})` }
  return path
}

function resolveQuality(q, defaults) {
  q = q || {}
  const LEVELS = Object.assign(Object.create(null), { standard: [75, 60], high: [85, 70], strict: [92, 80] })  // null-proto: even if q.level is constructor/toString etc. it yields undefined rather than an inherited value → the || LEVELS.high fallback applies
  const lv = LEVELS[q.level] || LEVELS.high
  const num = (v, d) => (typeof v === 'number' && isFinite(v)) ? v : d
  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v))
  const criteria0 = (Array.isArray(q.criteria) && q.criteria.length ? q.criteria : defaults)
    .map((c, i) => (typeof c === 'string'
      ? { key: `c${i + 1}`, weight: 1, desc: c }
      : (c && typeof c === 'object'
        ? { key: String(c.key || `c${i + 1}`), weight: Math.max(0.0001, num(c.weight, 1)), desc: String(c.desc || c.key || `c${i + 1}`) }
        : { key: `c${i + 1}`, weight: 1, desc: String(c) })))  // accept malformed elements such as null/numbers without a TypeError
  const _sk = Object.create(null)  // de-duplicate keys (the same key would mix the per/gaps aggregation)
  const criteria = criteria0.map((c, i) => { let k = c.key; if (_sk[k]) k = `${k}_${i + 1}`; _sk[k] = true; return Object.assign({}, c, { key: k }) })
  return {
    target: clamp(num(q.target, lv[0]), 0, 100),
    floor: clamp(num(q.floor, lv[1]), 0, 100),
    judges: Math.max(1, Math.min(5, num(q.judges, 3))),
    maxRounds: Math.max(1, Math.min(10, num(q.maxRounds, 5))),
    patience: Math.max(1, num(q.patience, 2)),
    criteria: criteria,
    mustHave: Array.isArray(q.mustHave) ? q.mustHave.map(String) : [],
  }
}

async function qualityLoop(opt) {
  const JUDGE_SCHEMA = {
    type: 'object',
    required: ['scores'],
    properties: {
      scores: {
        type: 'array',
        items: {
          type: 'object',
          required: ['key', 'score'],
          properties: {
            key: { type: 'string' },
            score: { type: 'integer', minimum: 0, maximum: 100 },
            gaps: { type: 'array', items: { type: 'string' } },
          },
        },
      },
      mustHave: {
        type: 'array',
        items: {
          type: 'object',
          required: ['item', 'met'],
          properties: { item: { type: 'string' }, met: { type: 'boolean' }, evidence: { type: 'string' } },
        },
      },
      targetMissing: { type: 'boolean' },
    },
  }
  const LENSES = [
    { key: 'skeptic', ask: 'Strict reviewer — look for unsupported claims, omissions, and contradictions. When unsure, score low.' },
    { key: 'next-step', ask: 'Owner of the next step — check whether the next step can be carried out immediately from this document alone.' },
    { key: 'stakeholder', ask: 'Requester — check whether the intent and expectations of the original request are fully reflected.' },
    { key: 'verifier', ask: 'Fact checker — actually open a sample of the file:line references and commands the document cites and confirm they are correct.' },
    { key: 'risk', ask: 'Risk perspective — check for missed failure, security, or data risks.' },
  ]

  async function evaluate(round, path) {
    const critList = Q.criteria.map((c) => `- ${c.key}: ${c.desc}`).join('\n')
    const mustList = Q.mustHave.length ? `\nMust-have items (judge each one by its 'number' below — return it in mustHave as {item: "number", met}):\n${Q.mustHave.map((m, mi) => `${mi + 1}. ${m}`).join('\n')}` : ''
    const verdicts = (await parallel(LENSES.slice(0, Q.judges).map((l) => () =>
      agent(
        `${opt.context}\n${opt.docKind} to evaluate: ${path} (read the file. Check the code too if needed. Do not modify anything.)\n\n` +
          `Your perspective: ${l.ask}\n\nFor each criterion below, return a 0–100 score and the concrete findings (gaps) that would need to be addressed to raise it. ` +
          `90+ means "can go to the next step as-is", 70 means "usable but needs improvement", 50 or below means "needs a rewrite". ` +
          `Do not be lenient.\nIf the file to evaluate is missing or empty and cannot be read, do not score; return targetMissing=true, scores=[].\n` +
          `Criteria:\n${critList}${mustList}`,
        { schema: JUDGE_SCHEMA, model: 'sonnet', phase: 'Evaluate', label: `evaluate r${round}:${l.key}` },
      ))))
      .filter(Boolean)
    if (!verdicts.length) return null
    // Pre-judging block: if a majority report 'target file missing', do not score (a missing file used to get 0 points and masquerade as a quality failure)
    const missingVotes = verdicts.filter((v) => v.targetMissing === true).length
    if (missingVotes * 2 > verdicts.length) return { missing: missingVotes, judges: verdicts.length }

    const per = Object.create(null)   // indexed by judge-returned keys, so guard against prototype pollution (constructor etc.)
    const gaps = Object.create(null)
    for (const c of Q.criteria) { per[c.key] = []; gaps[c.key] = [] }
    for (const v of verdicts) {
      for (const s of (v.scores || [])) {
        if (per[s.key] && typeof s.score === 'number') {
          per[s.key].push(s.score)
          for (const g of (s.gaps || [])) gaps[s.key].push(g)
        }
      }
    }
    const crit = {}
    let wsum = 0, wtot = 0, min = 100
    for (const c of Q.criteria) {
      const arr = per[c.key]
      const avg = arr.length ? arr.reduce((x, y) => x + y, 0) / arr.length : 0
      crit[c.key] = Math.round(avg * 10) / 10
      wsum += avg * c.weight
      wtot += c.weight
      if (avg < min) min = avg
    }
    const score = wtot ? Math.round((wsum / wtot) * 10) / 10 : 0
    const _nrm = (s) => String(s || '').toLowerCase().replace(/\s+/g, '')
    // Judges assess must-have items by the 'number' assigned in the prompt (see mustList). Number matching comes first;
    // only when there is no number do we fall back to normalized 'exact match' (substring matching was removed because it mis-matched 'API' ↔ 'API auth' and the like).
    const must = Q.mustHave.map((item, mi) => {
      const ni = _nrm(item)
      const votes = verdicts.map((v) => (v.mustHave || []).find((m) => {
        const t = String(m.item).trim()
        return /^\d+$/.test(t) ? (parseInt(t, 10) === mi + 1) : (_nrm(m.item) === ni)  // only 'pure digits' count as a number — so things like '2FA support' are not mis-matched to item 2 via parseInt
      })).filter(Boolean)
      const assessed = votes.length > 0
      const yes = votes.filter((m) => m.met).length
      return { item: item, assessed: assessed, met: assessed && yes * 2 > votes.length, votes: assessed ? `${yes}/${votes.length}` : '0/0 (not assessed)' }
    })
    // Gate: block if any assessed must-have item is not met by a majority. If there are must-have items but 'more than half are unassessed',
    // treat it as a judging gap and block (closes the old 'unassessed = auto-pass' hole). When only a few are unassessed they do not block
    // individually, avoiding the regression where an 'exact mismatch never passes'.
    const assessedCnt = must.filter((m) => m.assessed).length
    const mustFailed = must.some((m) => m.assessed && !m.met)
    const mustUnknownMajority = Q.mustHave.length > 0 && assessedCnt * 2 < Q.mustHave.length
    const passed = score >= Q.target && min >= Q.floor && !mustFailed && !mustUnknownMajority
    // Arrange findings weakest criterion first
    const ordered = Q.criteria.slice().sort((a, b) => crit[a.key] - crit[b.key])
    const gapText = ordered
      .filter((c) => crit[c.key] < 100)
      .map((c) => `[${c.key} ${crit[c.key]} pts] ${c.desc}\n` + Array.from(new Set(gaps[c.key])).slice(0, 8).map((g) => `  - ${g}`).join('\n'))
      .join('\n') +
      (must.some((m) => m.assessed && !m.met) ? `\n[Must-have items not met]\n${must.filter((m) => m.assessed && !m.met).map((m) => `  - ${m.item}`).join('\n')}` : '') +
      (must.some((m) => !m.assessed) ? `\n[Must-have items could not be assessed${mustUnknownMajority ? ' — majority unassessed → pass blocked' : ' — minority (not counted toward pass)'}]\n${must.filter((m) => !m.assessed).map((m) => `  - ${m.item}`).join('\n')}` : '')
    return { score: score, min: Math.round(min * 10) / 10, criteria: crit, mustHave: must, passed: passed, gapText: gapText, judges: verdicts.length }
  }

  const history = []
  let best = null
  let path = opt.initial
  let evalr = null
  let stale = 0
  let stopReason = 'maxRounds'
  let error = null

  for (let round = 1; round <= Q.maxRounds; round++) {
    // Write (if there is an initial document, round 1 evaluates it first)
    if (!(round === 1 && path)) {
      const d = await opt.draft(round, best ? best.path : (opt.seed || null),
        evalr ? evalr.gapText : '(not yet evaluated — address the user feedback)')
      if (typeof d !== 'string' || !d) { stopReason = 'error'; error = (d && d.error) || `r${round} write failed`; log(`⚠ ${error}`); break }
      path = d
    }
    evalr = await evaluate(round, path)
    if (!evalr) { stopReason = 'error'; error = `r${round} evaluation failed (no judge results)`; log(`⚠ ${error}`); break }
    if (evalr.missing) {
      stopReason = 'error'
      error = `r${round} evaluation target ${path} missing or empty — reported by ${evalr.missing}/${evalr.judges} judge(s) (stopped without scoring)`
      log(`⚠ ${error}`); break
    }
    history.push({ round: round, path: path, score: evalr.score, min: evalr.min, passed: evalr.passed, criteria: evalr.criteria })
    log(`r${round}: score ${evalr.score} (lowest criterion ${evalr.min}) → ${evalr.passed ? 'passed' : 'below target'}`)

    const better = !best || (evalr.passed && !best.passed) ||
      (evalr.passed === best.passed && evalr.score > best.score + 0.5)
    if (better) {
      best = Object.assign({ path: path, round: round }, evalr)
      stale = 0
    } else {
      stale++
      // With no improvement, the next revision starts from the best version but also carries this round's findings
      evalr = Object.assign({}, evalr, { gapText: best.gapText + '\n\n(Additional findings from the previous attempt)\n' + evalr.gapText })
    }
    if (best.passed) { stopReason = 'passed'; break }
    if (stale >= Q.patience) { stopReason = 'stagnated'; log(`No improvement for ${Q.patience} consecutive round(s) — stopping as stagnated`); break }
  }

  return {
    passed: !!(best && best.passed),
    stopReason: stopReason,
    error: error,
    target: Q.target,
    floor: Q.floor,
    score: best ? best.score : 0,
    minCriterion: best ? best.min : 0,
    criteria: best ? best.criteria : {},
    mustHave: best ? best.mustHave : [],
    gaps: best ? best.gapText : '',
    bestRound: best ? best.round : 0,
    bestPath: best ? best.path : null,
    rounds: history.length,
    history: history,
  }
}
