# ECC → act internalization: decisions and progress

The IT/SW skills from ECC (`affaan-m/ECC`, MIT) that act does not have are adapted to work on their own, without the ECC harness, and added to act.

- Baseline: ECC `4adeee6732a12d1540f49a4d50a38ce8c97f9a53` · act `dev` @ `2df40c5`
- Per-skill classification: [tier-map.json](tier-map.json): `tier`, `plugin` (target), `ecc_deps` (ECC references to resolve), `origin`/`license`

## Decisions (2026-11-27)

| # | Item | Decision |
|---|---|---|
| 1 | Scope | **Tier A and B only.** Tier C (41 at the time, 43 after the W4 reclassification) is excluded; tier-map keeps only the list |
| 2 | Plugin structure | **New plugins per domain**: lang-toolkit · web-frontend · mobile · infra-devops · data-db · web3 · ml · security · media-docs. Agent and process skills extend the existing agentic · sdlc · dev-toolkit |
| 3 | Distribution | **Opt-in.** Not added to allinone `dependencies`. A new plugin is registered in the marketplace in the wave that brings in its skills |
| 4 | Upstream | **Fork pinned at `4adeee6` + manual re-comparison every quarter.** `scripts/gen_ecc_refs.py` builds the name list of a new commit and `check_skills.py` re-checks it. The NOTICE records the full 40-character SHA |
| 5 | The 4 healthcare skills + hipaa-compliance | **Excluded** (tier `D`) |
| 6 | The 6 orch-* skills | **Ported** (sdlc). ECC agent and command references are rewritten as act sdlc workflows |
| 7 | deep-research | **Ported after a rename** (W5, settled as `web-research-mcp`). The firecrawl and exa MCPs are isolated as optional features |
| 8 | Frontmatter normalization standard | **act's own lint**, `scripts/check_skills.py`. skill-host-compat is treated as an ordinary B skill |
| 9 | remotion-video-creation | **Exclusion final** (tier `D`). The original repository remotion-dev/skills has no license, so there is no basis for redistribution |
| 10 | roundhouse-x402 | **Exclusion final** (tier `D`). A vendor-written skill that guides real USDC payments on Base mainnet through an external service |
| 11 | Apple-platform (iOS/macOS) items (2026-11-29) | **Removed after porting** (tier `D`). The 7 mobile skills `swiftui-patterns`, `swift-actor-persistence`, `swift-concurrency-6-2`, `swift-protocol-di-testing`, `liquid-glass-design`, `foundation-models-on-device`, `ios-icon-gen` and the agents `swift-reviewer`, `swift-build-resolver` are Apple-platform (iOS/macOS) development items — removed by the owner's decision (most assume Xcode or Apple frameworks; not every one strictly needs macOS). The macOS-only Fusion installer scripts of media-docs `video-editing` (hard-coded `~/Library` path) are removed too (the .setting assets stay), and the iOS build steps of the `dart-build-resolver` agent are dropped: iOS builds are out of scope for act |

## Counts

| Tier | Meaning | Count |
|---|---|---|
| A | Ported almost as is | 108 |
| B | Ported after fixing ECC agent, command and MCP references | 64 |
| C | Depends on the ECC runtime: excluded | 43 |
| D | Excluded by decision | 14 |
| X / EQ | Not IT / act already has an equivalent skill | 43 / 3 |

EQ: `tdd-workflow`→test-driven-development, `verification-loop`→verification-before-completion, `mcp-server-patterns`→mcp-builder. References to these names inside ported skills are changed to the act names.

## Waves

| Wave | Content | Count | Status |
|---|---|---|---|
| W2-0 | `check_skills.py` gate + scaffolds for the 9 new plugins | — | Done |
| W2 | A: lang-toolkit 40 · security 5 · dev-toolkit 6 · data-db 2 | 53 | Done |
| W3 | A: web-frontend 15 · mobile 12 · infra-devops 11 · web3 5 · ml 4 · media-docs 3 · sdlc 2 · agentic 10 + B network 3 (moved up) | 65 | Done (remotion-video-creation excluded) |
| W4 | B: agentic 19 · sdlc 15 (including orch-*) · web-frontend 7 · lang-toolkit 3 · infra-devops 1 · ml 1 | 46 | Done (roundhouse-x402 excluded) |
| W5 | B: MCP/API dependent — dev-toolkit 8 (deep-research → web-research-mcp) · media-docs 6 · security 1 | 15 | Done |

Hub skills go in early in their wave: `security-review` (W2, referenced by 13 A/B skills) and `frontend-patterns` (W3, 14).

## Steps to port one skill

1. Copy the whole ECC `skills/<name>/` directory into the target plugin's `skills/` (do not run scripts from the ECC checkout).
2. `python scripts/check_skills.py --plugin <plugin>`: the remaining ERRORs are the list of references to resolve.
3. Resolve the references: leave a skill that comes in the same wave as is, change an EQ to the act name, and for C, X or D either delete the sentence or turn it into "apply if available". Replace ECC agents and commands with act equivalents or spell them out as general instructions. Move the top-level `origin:` key to `metadata.origin`.
4. If the skill bundles scripts, add them after a code review (tier-map `scripts`).
5. Record the skill and its changes in the plugin's `ATTRIBUTION.md`, and the original contributor when `origin` is not ECC.
6. Bump `plugin.json` version and keywords once at the end of the wave. A plugin that receives its first skill in that wave is registered in marketplace.json.
7. Gates: `check_skills.py` ERROR 0 · `check_refs.py` ERROR 0 · `claude plugin validate plugins/<plugin>`.

## ECC reference debt in existing skills

The first `check_skills.py` run found 55 ERRORs in 73 existing act skills (42 after W2) (`scripts/skillcheck_baseline.json`). Most are references to ECC skills that came in with earlier internalizations. Some resolve on their own as the waves progress (`security-review`, `frontend-patterns`, `coding-standards`, `eval-harness`, `autonomous-loops`, and so on). The rest, which point to C or X (`configure-ecc`, `nanoclaw`, `workspace-surface-audit`, `continuous-learning`, and so on), and the name/directory mismatch of `pypict` have to be fixed separately.

## Changes made along the way

- **W3 — network cluster moved up**: `cisco-ios-patterns`, `network-config-validation` and `network-interface-health` (B) came in with W3, because homelab-*, netmiko and bgp reference these three. Only the ECC agent references that made them B were removed. W4 infra-devops is left with `platform-factory` alone.
- **W3 — remotion-video-creation exclusion final** (decision 9): ECC "ported" this skill from remotion-dev/skills, but the original repository has no LICENSE (checked with the GitHub API, 2026-11-27). There is no basis for ECC's MIT applying to this file, so it is not redistributed.
- **Effect on allinone**: under decision 2, extending agentic, sdlc and dev-toolkit also puts the skills into an allinone install (18 cumulative over W2 and W3). Decision 3 (opt-in) applies only to the new plugins.
- **W4 — plan-canvas and ui-canvas reclassified as C**: both skills only work by running `scripts/plan-canvas.js` / `ui-canvas.js` (a local browser canvas server) from the ECC repository root. That is ECC runtime outside the skill directory, so they cannot work on their own.
- **W4 — opensource-pipeline bundles its protocols**: act has no ECC opensource-* agents, so each stage runs as a general-purpose subagent. To keep the pre-release cleanup quality, the bodies of the three agents were brought in as `references/*-protocol.md` (ECC MIT).
- **W4 — roundhouse-x402 exclusion final** (decision 10): a vendor-written skill that guides real USDC payments on Base mainnet through an external service, so it is not added.
- **2.1.0 — Apple-platform (iOS/macOS) items removed** (decision 11): the 7 Swift/iOS mobile skills that came in with W3 (mobile 12 → 5) and the 2 Swift agents (mobile agents 4 → 2) were deleted and reclassified as `D` in tier-map. dev-toolkit `review-changes` and sdlc `review` no longer route `.swift` files to a Swift reviewer.
