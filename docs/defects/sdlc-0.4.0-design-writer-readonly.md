# Defect report: in sdlc 0.4.0 the design-phase writer agent cannot write the design document

| Item | Details |
|---|---|
| Target | `plugins/sdlc/workflows/design.js` (sdlc 0.4.0, repo release 1.12.0-dev.15 / ffba93e) |
| Severity | High. The design phase always fails, and the failure is disguised as a low score. |
| Frequency | Always. Reproduces every time in an environment with dev-toolkit installed. |
| Found | 2026-11-26, while running the `/sdlc:pipeline` design phase |
| Status | Fixed: sdlc 0.4.1 (marketplace 1.12.1). All of proposals 1–4 were applied. Details in CHANGELOG `[1.12.1]`. |

## 1. Symptoms
- No `02-design.rN.md` file is created in any design round.
- The three judges give 0–5 points on every criterion. Their only finding is "the file under evaluation, 02-design.rN.md, does not exist".
- The workflow does not notice the defect. It treats the result as a low score, keeps running further rounds, and only spends money until it hits `maxRounds` or `patience`.
  - In the real case, 2 writes and 6 judgings over 2 rounds all ran for nothing. A person stopped it by hand during the round 3 write.
- The writer agent reported its own failure. Below is a summary of what it returned.
  - Round 1: "Could not write 02-design.r1.md. This run only has the Read, Grep, Glob and SubagentHandback tools."
  - Round 2: it returned the design document body in its return value and said "the file could not be created because there is no Write tool".

## 2. Reproduction
1. Install dev-toolkit 0.10.x and sdlc 0.4.0.
2. Start `/sdlc:pipeline` with any request and get through the analysis phase. The analysis phase works normally.
3. Call `Workflow({ name: "sdlc:design", args: { dir, quality: { level: "standard" } } })`.
4. Result:
   - `<dir>/02-design.r1.md` does not exist.
   - The journal records a failure string as the result of `작성 r1` (the 0.4.0 label for "write r1").
   - The `평가 r1:*` ("evaluate r1") scores are 0–5.
   - Later rounds are the same.

## 3. Cause

### 3.1 Wrong agent type for the writer (main cause)
`plugins/sdlc/workflows/design.js:85-93` (0.4.0 code, quoted verbatim)
```js
const out = await agent(
  `...완성본을 ${path} 에 쓰고, 쓴 경로 한 줄만 반환하라. 코드 파일은 수정하지 마라.`,
  { agentType: 'dev-toolkit:architect', phase: '작성', label: `작성 r${round}` },   // :91
)
return out ? path : null                                                            // :93
```
- The prompt says: write the finished document to `${path}`, return only the written path as one line, and do not modify code files.
- `dev-toolkit:architect`, the agent named as the writer, has only `tools: Read, Grep, Glob`.
  - Evidence: `plugins/dev-toolkit/agents/architect.md:4`. The same in 0.10.0, 0.10.1 and 0.10.2.
- Yet the prompt requires writing a file. So this combination cannot succeed, by construction.
- The writer agent of the analysis phase, `analyze.js:86-93`, does not set `agentType`. The default general-purpose agent is used, which has write tools, so it works.

### 3.2 The write result is not verified (why the failure is disguised)
- `return out ? path : null` at `design.js:93` treats any non-empty return value as success.
- Even when a sentence reporting failure comes back, it returns `path`. As a result, the judges score a file that does not exist.
- "Write failed" is recorded as "quality too low", so the user cannot tell the cause.

## 4. Check of the other phases
The output of `grep -n "agentType" plugins/sdlc/workflows/*.js` was compared with the `tools` of each agent definition.

| Location | agentType | Required action | Tools | Verdict |
|---|---|---|---|---|
| design.js:91 | dev-toolkit:architect | write the design file | Read, Grep, Glob | **Defect** |
| design.js:133 (task list extraction) | not set (general-purpose) | copy files, save JSON | all | OK |
| implement.js:139 | dev-toolkit:build-error-resolver | fix the build | Read, Write, Edit, Bash, Grep, Glob | OK |
| test.js:73 | dev-toolkit:test-automator | write test files | all | OK |
| review.js:97-102, 126 | java-reviewer and other reviewers | return findings (schema) | read and Bash | OK. No write required |
| review.js:138 | dev-toolkit:security-reviewer | return findings (schema) | Read, Grep, Glob, Bash | OK |

design.js:91 is the only place where a read-only agent is assigned to work that requires writing.

## 5. Proposed fixes
1. **Change the agent type.** Remove `agentType` at design.js:91 so that general-purpose is used.
   - If architect's design perspective is needed, give architect only a read-only review in the approaches step (design.js:53).
   - Leave writing the document to an agent that has write tools.
2. **Verify the write result.** After writing, check that the file actually exists.
   - For example, receive `{ written: boolean, path }` through a schema, and when `written=false`, stop immediately with `stopReason: "error"` and return the cause.
   - Apply the same to the identical pattern at `analyze.js:93-94`.
3. **Block before judging.** When the judges return "target file missing", do not keep looping with a score of 0. End with an error.
4. **Prevent regressions.** Add a static check that compares the action a workflow requires with the agent's `tools`.
   - For example, check that the agentType of an agent() call whose prompt says "write to … / save" has Write.
   - Put this check into the release checks.

## 6. Workaround (before the fix is released)
- Open the session script that each run generates, `~/.claude/projects/<proj>/<session>/workflows/scripts/design-<runId>.js`.
- Change `agentType` on line 91 to `'general-purpose'`.
- Re-run with `Workflow({ scriptPath, resumeFromRunId, args })`.
- The approaches step results are reused from the cache.

## 7. Impact
- Every pipeline that uses the 0.4.0 design phase cannot produce a design document. It cannot go on to the implementation, test, review and report phases.
- `sdlc:deliver` runs after design approval, so it is not directly affected. But it cannot run either, because the earlier phase is blocked.
- If the three distribution packages (PRO, INTERNAL, skills-pack) include sdlc, they all have the same defect. Check whether each package includes it before distribution.
