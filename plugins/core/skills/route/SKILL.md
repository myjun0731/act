---
name: route
description: Deterministic router that maps a development request (review, impact analysis, design, tests, build failure) to the installed skills, agents and workflows for each sdlc stage slot, and reports which role plugins are installed, partial or missing. Use when the sdlc pipeline asks for a roster, or when the user asks "which reviewer will run", "route this request", "/core:route", "core:route --list", or which act role plugins are missing.
---

# core:route

`route.py` in this skill folder does all routing. It is deterministic: the same registry and the same request always give the same bytes. The session only decides a stage when no keyword matches (step 3 below). Run every command from the project root. If `python` is not available, use `py`.

Outputs go to `<project>/.act/route/` (`registry.json`, `route.json`), which is outside version control. Never copy them into tracked files.

## Is the router on?

```
python "<this skill's base directory>/route.py" enabled
```

Prints `on` or `off`. `ACT_ROUTE=on|off` in the environment wins; otherwise `plugins/core/data/roster.json` `defaultEnabled` decides. When it prints `off`, do not route: the sdlc workflows run with their built-in defaults. Stop here.

## Route a request

1. Build the registry once per session (later calls reuse it while the installed plugins are unchanged):
   ```
   python "<this skill's base directory>/route.py" registry
   ```
   Add `--refresh` after installing, enabling or disabling a plugin in the same session.
2. Plan:
   ```
   python "<this skill's base directory>/route.py" plan --text "<the user's request>" [--to <stage>] [--stack java]... [--files-from <file listing changed paths>] [--role <role>]
   ```
   - `--to <stage>`: plan every stage from the entry stage (the classified one, or `--stage`) through `<stage>`, in the order of `stages` in `roster.json` (`analyze, design, implement, test, review, report`). The plan then also carries `stages` (the covered stages, in order) and one `roster` for all of them; `stage` stays the entry stage. Without `--to` only the entry stage is planned. A `--to` stage that comes before the entry stage is an input error (exit 2). The sdlc pipeline plans once per request with `--to report`.
   - `--stack` / `--files-from`: the stacks of the change (for example the output of `git diff --name-only` saved to a file). They pick the stack lanes such as `review.lang.java/agent`.
   - `--role research|arch|build|qa|review|docs`: keep only elements of that role plugin or tagged with that role.
3. Exit code 3 with `{"needsSessionClassification": true}` means no keyword matched. Decide the stage yourself with the size and stage reasoning of the sdlc `orch-pipeline` skill ("Step 0 — Classify size (right-sizing)"), pick one of `analyze, design, implement, test, review, report`, and call again:
   ```
   python "<this skill's base directory>/route.py" plan --text "<the request>" --stage <stage> --classified-by session [--to <stage>]
   ```
4. Exit code 0 prints the route.v1 plan (also saved to `.act/route/route.json`). Pass only its `roster` object to the sdlc workflow as `args.roster`, and its `untrusted` list (present only when a plugin from another marketplace reuses the name of a trusted plugin) as `args.untrusted`. Do not pass the registry or the whole plan.
5. Tell the user in one or two lines which slots are `degraded` (no installed candidate, a generic agent runs instead). A slot with `coverageGap: true` is a blocking security slot with no reviewer: say that the security gate is not covered and must not be treated as passed.

Exit code 2 is a usage or input error (a broken registry file, an unknown stage, a `--to` before the entry stage); show the message and stop.

## Which role plugins are installed

```
python "<this skill's base directory>/route.py" list
```

One line per role plugin (research, arch, build, qa, review, docs) and runguard: `installed`, `partial` (the role plugin is not enabled but other plugins carry elements tagged with that role) or `missing`, with the install command for anything not installed. Show the lines as they are. Add `--show-external` to also list the elements of other marketplaces that the current trust settings would admit, per slot nature (read-advisory, read-blocks, write).

## Trust

Only elements of the act marketplace and the official marketplace are candidates by default. Another marketplace (or host-synced plugins, marketplace `synced`) is admitted only through the user's own trust file `<config folder>/act/route-trust.json` (`CLAUDE_CONFIG_DIR`, otherwise `~/.claude`):

```json
{"mode": "allowlist", "allow": ["<marketplace>"], "allowWrite": []}
```

- `mode`: `act-only` (act only), `allowlist` (default: act, official and `allow`), `installed` (also every enabled external element, but only for non-blocking read slots; blocking slots still need `allow`, write slots need `allowWrite`).
- `--trust <mode>` and `--allow <marketplace>` change this for one run only. Never add them unless the user asked for it in this conversation.
- Trust keys in project files (`.act/`, `.claude/`) are never read. A trust file that is not valid JSON, has an unknown key or an unknown mode is ignored as a whole: the defaults apply and the plan carries `trustWarnings: ["trust-file-invalid"]`.
- Limit: anyone who can write the user's config folder can also change `settings.json`, so the trust file protects against untrusted projects and marketplaces, not against a compromised user account.

External element names stay in `.act/route/`. Do not copy them into reports or commits.
