# Third-party skills in act: acceptance rules and decisions

act takes in third-party IT/SW skills only when they work on their own inside an act plugin, with no outside harness behind them. This page records what qualifies, where an accepted skill goes, and which checks it has to pass.

The per-skill classification lives in [tier-map.json](tier-map.json): `tier`, `plugin` (target), the references still to resolve, and `license`.

## Decisions

| # | Item | Decision |
|---|---|---|
| 1 | Scope | Tier A and B only. Tier C is excluded; tier-map keeps only the list |
| 2 | Plugin structure | Domain skills go into the domain and stack plugins lang-toolkit · web-frontend · mobile · infra-devops · data-db · web3 · ml · security · media-docs. Agent skills go into agentic, pipeline skills into sdlc, and process skills into the role plugin of their stage: research · arch · build · qa · review · docs. dev-toolkit is a deprecated shell since 3.0.0 (removed in 3.2.0) and takes no new skills |
| 3 | Distribution | Since 3.0.0 every domain, stack and role plugin is in allinone `dependencies`, so a skill added to any of them arrives with an allinone install. Only runguard and obsidian stay opt-in. A new plugin is registered in the marketplace together with its first skill; whether it joins allinone is set by its `allinone` flag in `docs/taxonomy/taxonomy.json` |
| 4 | Source tracking | Skills are pinned to one source commit and compared by hand once a quarter. `scripts/gen_ecc_refs.py <checkout>` regenerates the source name list (`scripts/ecc_refs.json`) from the new commit, and `check_skills.py` re-checks against it. The NOTICE records the full 40-character SHA |
| 5 | Healthcare and HIPAA skills | Excluded (tier `D`) |
| 6 | Skills that call outside agents or commands | Rewritten to act sdlc workflows or act agents. When act has no matching agent, the stage runs as a general-purpose subagent and the agent's instructions ship inside the skill as `references/*-protocol.md` |
| 7 | Optional MCP dependencies | A skill that leans on a search or crawl MCP is renamed if needed and keeps the MCP as an optional feature, so it still works without it |
| 8 | Frontmatter standard | act's own lint, `scripts/check_skills.py` |
| 9 | No license | Not accepted (tier `D`). A file whose original repository has no license has no basis for redistribution, whatever license the intermediate copy claims |
| 10 | Real-money payments | A vendor-written skill that walks the user through real payments on a mainnet through an outside service is not accepted (tier `D`) |
| 11 | Apple-platform (iOS/macOS) items | Out of scope (tier `D`). Skills and agents that assume Xcode or Apple frameworks are not carried, macOS-only installer scripts are dropped, and iOS build steps are removed from build-resolver agents. review `review-changes` and sdlc `review` do not route `.swift` files to a Swift reviewer |
| 12 | Skills that need code outside their directory | Tier C. A skill that only works by running a script from the source repository root, such as a local browser canvas server, cannot work on its own |

## Tiers

| Tier | Meaning | Count |
|---|---|---|
| A | Accepted almost as is | 108 |
| B | Accepted after rewriting agent, command and MCP references | 64 |
| C | Needs the source project's runtime: excluded | 43 |
| D | Excluded by decision | 14 |
| X / EQ | Not IT / act already has an equivalent skill | 43 / 3 |

EQ: `tdd-workflow`→test-driven-development, `verification-loop`→verification-before-completion, `mcp-server-patterns`→mcp-builder. Accepted skills that mention these names are changed to use the act names.

## Accepting one skill

1. Copy the whole `skills/<name>/` directory into the target plugin's `skills/`. Do not run scripts from the source checkout.
2. Run `python scripts/check_skills.py --plugin <plugin>`. The ERRORs it reports are the references left to resolve.
3. Resolve them. A skill arriving in the same batch stays as is, an EQ name becomes the act name, and a mention of a C, X or D skill is deleted or turned into "apply if available". Outside agents and commands become act equivalents or plain instructions. The top-level `origin:` key moves to `metadata.origin`.
4. Bundled scripts are added only after a code review (tier-map `scripts`).
5. Record the skill and what was changed in the plugin's `ATTRIBUTION.md`, naming the original contributor too. `check_skills.py` warns when `metadata.origin` is external and the plugin has no `ATTRIBUTION.md`, `THIRD_PARTY_NOTICES.md` or `NOTICE.md`.
6. Bump `plugin.json` version and keywords once per batch. A plugin that gets its first skill in that batch is registered in marketplace.json.
7. Gates: `check_skills.py` ERROR 0 · `check_refs.py` ERROR 0 · `claude plugin validate plugins/<plugin>`.

## Older reference debt

ERRORs that existed in act skills before the lint was introduced are recorded in `scripts/skillcheck_baseline.json`. `check_skills.py` reports them as WARN, so only new ERRORs block. An entry that no longer occurs shows up as INFO; clean those out with `--update-baseline`, and never use that flag to hide a new ERROR. `--no-baseline` shows the whole debt.
