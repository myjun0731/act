export const meta = {
  name: 'review-changes',
  description: 'Classifies changed code by type, fans the review out to specialist reviewer agents, adversarially verifies each finding, then merges everything into a single report ordered by severity',
  whenToUse: 'When reviewing the changes of a PR, branch or working tree in one pass across the Java, SQL/mapper, frontend and migration/schema dimensions (+ Python, Go, Rust, Kotlin, C++, C#, F#, PHP, Ruby, GDScript, Dart when lang-toolkit/mobile are installed). Pass a PR number, branch or path as input (args) to limit the scope; with none, the current working tree.',
  phases: [
    { title: 'Classify', detail: 'List changed files with git and classify them by type' },
    { title: 'Review', detail: 'Fan out to specialist reviewer agents per type' },
    { title: 'Verify', detail: 'Verify each finding by independent refutation (remove false positives)' },
    { title: 'Summary', detail: 'Confirmed findings into a single report ordered by severity' },
  ],
}

// This workflow dispatches, via agentType, the reviewer agents installed alongside dev-toolkit.
// (java-reviewer, sql-pro, react/vue/typescript-reviewer, database-architect)
// Checks that a dedicated agent cannot fully cover, such as SQL/migration, are reinforced by naming skills in the prompt.
// Other languages (Python, Go, Rust, Kotlin, C++, C#, F#, PHP, Ruby, GDScript, Dart/Flutter) go to the reviewers of the opt-in plugins
// lang-toolkit and mobile (optional). If they are not installed or fail, a generic agent reviews with the same instructions instead.

const CLASSIFY_SCHEMA = {
  type: 'object',
  required: ['files'],
  properties: {
    files: {
      type: 'array',
      items: {
        type: 'object',
        required: ['path', 'type'],
        properties: {
          path: { type: 'string' },
          type: {
            type: 'string',
            enum: ['java', 'sql_mapper', 'frontend_react', 'frontend_vue', 'frontend_ts', 'migration', 'schema',
              'python', 'python_django', 'python_fastapi', 'go', 'rust', 'kotlin', 'cpp', 'csharp', 'fsharp', 'php', 'ruby',
              'gdscript', 'dart', 'config', 'other'],
          },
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

// Workflow result (wf-result.v1): the top-level return is always an object; the Markdown body goes in `report` (AC-018-2).
// `degraded` lists reviewer slots that fell back to a generic agent at run time ({slot, wanted, used, via}).
const degraded = []
function wfResult(o) {
  const d = o.degraded || degraded
  return {
    status: o.error ? 'error' : (d.length ? 'degraded' : 'ok'),
    artifacts: [],
    signals: o.signals || {},
    degraded: d,
    error: o.error || null,
    report: (typeof o.report === 'string') ? o.report : null,
    written: false,
    path: null,
    reason: o.reason || null,
    rosterSource: 'builtin',
  }
}

const target = (typeof args === 'string' && args.trim())
  ? args.trim()
  : (args && typeof args === 'object' && args.target) ? String(args.target).trim() : ''

// 1) Classify ---------------------------------------------------------------
phase('Classify')
const scope = target
  ? `Review target: ${target} — for a PR number, look at that PR's changes via gh/git; for a branch name, the diff from its merge-base with the default branch; for a path, the changes under that path.`
  : 'Review target: the current working tree changes (git diff HEAD, including staged).'
const classified = await agent(
  `${scope}\n` +
    'List the changed files with git and classify each file by type. ' +
    'Types: java (.java), sql_mapper (MyBatis mapper XML, .sql), frontend_react (.tsx/.jsx), ' +
    'frontend_vue (.vue), frontend_ts (.ts/.js), migration (migration/DDL change scripts), ' +
    'schema (schema/entity definitions), python_django (.py in a Django project), python_fastapi (.py in a FastAPI app), python (other .py), ' +
    'go (.go), rust (.rs), kotlin (.kt/.kts), cpp (.c/.cc/.cpp/.h/.hpp), csharp (.cs), fsharp (.fs/.fsx), php (.php), ' +
    'ruby (.rb), gdscript (.gd), dart (.dart), config (configuration), other. ' +
    'Classify deleted files, binaries, generated artifacts and lock files as other, or exclude them.',
  { schema: CLASSIFY_SCHEMA, model: 'haiku', effort: 'low', label: 'Classify changes' },
)
const files = (classified && Array.isArray(classified.files)) ? classified.files : []
log(`Classified ${files.length} changed files`)
if (!files.length) {
  return wfResult({ report: 'There are no changed files to review.', signals: { files: 0, findings: 0, unverified: 0, high: 0, notReviewed: 0 } })
}

// Files typed `other` (unlisted languages such as .swift, binaries, lock files) get no review at all — list them in the report so the skip is visible
const NOT_REVIEWED_CAP = 20
const notReviewed = files.filter((f) => f && f.type === 'other').map((f) => String(f.path || '?').replace(/`/g, "'"))
let notReviewedNote = ''
if (notReviewed.length) {
  const shown = notReviewed.slice(0, NOT_REVIEWED_CAP)
  const more = notReviewed.length - shown.length
  notReviewedNote =
    `\n\n---\n**Not reviewed (type \`other\`, no reviewer): ${notReviewed.length} file(s)** — ` +
    shown.map((p) => '`' + p + '`').join(', ') + (more ? `, … and ${more} more` : '')
  log(`Not reviewed (type other): ${notReviewed.length} file(s) — ${shown.join(', ')}${more ? `, … and ${more} more` : ''}`)
}

// Type → reviewer routing
function reviewerFor(type) {
  switch (type) {
    case 'java':
      return { agentType: 'lang-toolkit:java-reviewer', ask: 'review it for Spring/JPA layering, transactions, concurrency and security' }
    case 'sql_mapper':
      return {
        agentType: 'data-db:sql-pro',
        ask:
          'check, besides SQL correctness and index/execution-plan optimization, mapper consistency across the 5 dialects (postgresql, tibero, oracle, mysql, mariadb) and ' +
          'MariaDB→PostgreSQL migration traps (setString type errors on integer columns, casts on varchar(n) datetime columns, function/syntax differences). ' +
          'Apply the mybatis-patterns, postgres-patterns and sql-optimization-patterns skill guidance if available',
      }
    case 'frontend_react':
      return { agentType: 'web-frontend:react-reviewer', ask: 'review hook correctness, render performance, server/client boundaries, accessibility and security' }
    case 'frontend_vue':
      return { agentType: 'web-frontend:vue-reviewer', ask: 'review Composition API correctness, reactivity pitfalls, component structure and template security' }
    case 'frontend_ts':
      return { agentType: 'lang-toolkit:typescript-reviewer', ask: 'review type safety, async correctness and Node/web security' }
    case 'migration':
    case 'schema':
      return {
        agentType: 'data-db:database-architect',
        ask:
          'review schema design and migration safety. Apply the postgresql-table-design and database-migration skill guidance if available, and ' +
          'check zero-downtime rollout, rollback feasibility and data integrity',
      }
    default: {
      const lang = LANG_REVIEWERS[type]
      return lang ? { agentType: lang.agentType, ask: lang.ask, optional: true } : null // config/other are not reviewed
    }
  }
}

// Language reviewers from the opt-in plugins (lang-toolkit, mobile). null-proto: an inherited value is never picked even if type is toString etc.
const LANG_REVIEWERS = Object.assign(Object.create(null), {
  python: { agentType: 'lang-toolkit:python-reviewer', ask: 'review PEP 8, Pythonic idioms, type hints, security and performance' },
  python_django: { agentType: 'lang-toolkit:django-reviewer', ask: 'review ORM correctness, DRF patterns, migration safety and security settings' },
  python_fastapi: { agentType: 'lang-toolkit:fastapi-reviewer', ask: 'review async correctness, dependency injection, Pydantic schemas, security and OpenAPI quality' },
  go: { agentType: 'lang-toolkit:go-reviewer', ask: 'review idiomatic Go, concurrency, error handling and performance' },
  rust: { agentType: 'lang-toolkit:rust-reviewer', ask: 'review ownership, lifetimes, error handling, unsafe usage and idiomatic patterns' },
  kotlin: { agentType: 'lang-toolkit:kotlin-reviewer', ask: 'review idiomatic patterns, coroutine safety, Compose and Android/KMP pitfalls' },
  cpp: { agentType: 'lang-toolkit:cpp-reviewer', ask: 'review memory safety, modern C++ idioms, concurrency and performance' },
  csharp: { agentType: 'lang-toolkit:csharp-reviewer', ask: 'review .NET conventions, async patterns, nullable reference types, security and performance' },
  fsharp: { agentType: 'lang-toolkit:fsharp-reviewer', ask: 'review functional idioms, type safety, pattern matching, computation expressions and performance' },
  php: { agentType: 'lang-toolkit:php-reviewer', ask: 'review PSR-12, the PHP type system, Eloquent patterns, security and performance' },
  ruby: { agentType: 'lang-toolkit:ruby-reviewer', ask: 'review idiomatic Ruby, Active Record query safety, Rails security defaults and test quality' },
  gdscript: { agentType: 'lang-toolkit:gdscript-reviewer', ask: 'review static typing, scene/node design, signals, lifecycle safety and performance' },
  dart: { agentType: 'mobile:flutter-reviewer', ask: 'review widget best practices, state management, Dart idioms, performance, accessibility and security' },
})

// 2) Review → 3) Verify (pipeline: no barrier between stages) ----------------
const perFile = await pipeline(
  files,
  // Review
  async (file) => {
    const r = reviewerFor(file.type)
    if (!r) return { file: file, findings: [] }
    const prompt =
      `${scope}\nFor file ${file.path}: ${r.ask}. If the review target above is a PR or branch, focus on its changes (hunks) and avoid noisy findings about pre-existing code outside the scope. ` +
      'Return only the problems you found as findings (each with file, line, severity, category, summary, detail); if there are none, return an empty array.'
    let out
    try {
      out = await agent(prompt, { agentType: r.agentType, schema: FINDINGS_SCHEMA, phase: 'Review', label: `Review:${file.path}` })
    } catch (e) {
      if (!r.optional) throw e
      // opt-in reviewer not installed or erroring → generic review with the same instructions (less depth beats a missing review)
      log(`${r.agentType} unavailable — ${file.path} falls back to a generic review`)
      if (!degraded.some((x) => x.wanted === r.agentType)) {
        degraded.push({ slot: `review.lang.${file.type}/agent`, wanted: r.agentType, used: 'general-purpose', via: 'regex' })
      }
      out = await agent(prompt, { schema: FINDINGS_SCHEMA, phase: 'Review', label: `Review (generic):${file.path}` })
    }
    return { file: file, findings: (out && Array.isArray(out.findings)) ? out.findings : [] }
  },
  // Verify
  async (reviewed) => {
    const fs = reviewed.findings
    if (!fs.length) return []
    const verified = await parallel(
      fs.map((f) => async () => {
        // Pass the path from the classify stage too, so the verifier opens the same file even if the reviewer wrote only a relative path or bare file name
        const path = reviewed.file.path || f.file
        const v = await agent(
          `${scope}\nFile under review (path from the classify step): ${path}\n` +
            'Try to refute the following review finding. Open the file at the path above and check it yourself. If it does not reproduce or the evidence is weak, answer real=false. When unsure, lean toward real=false. ' +
            'However, if you could not find or open the file and so could not reach a verdict at all, answer unreadable=true instead of real (distinct from a false-positive verdict).\n' +
            `File: ${f.file}${f.line ? ':' + f.line : ''}\nSeverity: ${f.severity}\nFinding: ${f.summary}\nDetail: ${f.detail || ''}`,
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

const confirmed = perFile.flat().filter(Boolean)
const unverified = confirmed.filter((f) => f.verifyNote)
log(`${confirmed.length - unverified.length} confirmed findings, ${unverified.length} kept as unverified`)

// 4) Summary ----------------------------------------------------------------
phase('Summary')
const report = await agent(
  'Below is the list of review findings that passed verification (JSON). Group them by severity (high→medium→low) and file, and write a Markdown review report in the user\'s language (Korean if unknown). ' +
    'Each item includes `file:line`, severity, summary and recommendation; if there are no findings, state explicitly that it passes (PASS). ' +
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
const body = cleanReport(report)
const signals = {
  files: files.length,
  findings: confirmed.length - unverified.length,
  unverified: unverified.length,
  high: confirmed.filter((f) => f.severity === 'high').length,
  notReviewed: notReviewed.length,
}
const result = (typeof body === 'string')
  ? wfResult({ report: body + notReviewedNote, signals: signals })
  : wfResult({ error: 'report agent returned no report', reason: 'report-missing', signals: signals })
return result
