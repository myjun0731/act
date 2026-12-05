#!/usr/bin/env python
"""Taxonomy generator targets for marketplace metadata JSON (D-T-21, TASK-B0-17).

Loaded by scripts/gen_taxonomy.py; contents only, the engine owns the owned-key / whole-file mechanics and
--write/--check. Inputs: docs/taxonomy/taxonomy.json, docs/taxonomy/mapping.json, the element inventory
(plugins/core/scripts/act_elements.scan_plugin_dir, the one enumeration, AC-028-2) and the files being generated.

Targets
  marketplace     .claude-plugin/marketplace.json key /plugins (AC-101-1, AC-101-4).
                  Entries = the directories plugins/<p>/ that hold .claude-plugin/plugin.json, ordered by
                  taxonomy.json marketplaceOrder (plugins missing from it follow, by name). An existing entry keeps
                  its keys, key order and text; a new entry is {name, source "./plugins/<p>", description of its
                  plugin.json}. Element counts written in a description (`스킬 N개`, `워크플로 N개`, `에이전트 N개`,
                  `커맨드 N개`, also `N종`) are rewritten to the inventory count of that kind; other text is kept.
  tier_map        docs/skill-intake/tier-map.json, the `plugin` key of each entry (AC-101-3). An entry whose
                  plugin is "-" is never touched, nor is one without a mapping skill row (kind S). Otherwise the
                  value is the row's `proposed` plugin when that plugin holds the skill on disk, else the row's
                  `current` plugin when it does; else the old value stays. Before a bundle moves a skill the entry
                  keeps the old plugin, after the move it names the new one. The file keeps its own format
                  (indent width, final newline), so it is generated as a whole file.
  allinone_deps   plugins/allinone/.claude-plugin/plugin.json key /dependencies (AC-007-1, AC-007-2).
                  Official part: taxonomy.json `official` entries, in their order in the current file (new ones
                  after, in taxonomy order); the file's object for an entry is kept as is.
                  Local part: `marketplaceOrder` plugins with `allinone: true` that are in the marketplace (have a
                  plugin.json), minus `allinone` itself and the `deprecated` plugins. This is generated once every
                  deprecated plugin present is a shell (0 elements, B5-06). Until then the local part already in
                  the file is kept in its order (the 2.x allinone, design 5 "allinone" row is a B5 change).
  shell_deps      plugins/<d>/.claude-plugin/plugin.json key /dependencies for each `deprecated` plugin d that is a
                  shell (directory present, 0 elements): sorted set of `proposed` of the mapping rows with
                  current == d and proposed != d (13 plugins for dev-toolkit, AC-008-3). Nothing before the shell.

  deprecated      plugins/core/data/deprecated-plugins.json, whole file (design 2.3, D-T-22, REQ-036, TASK-B5-07).
                  Written once every deprecated plugin present is a shell (0 elements); nothing before.
                  plugins: one entry per taxonomy.json `deprecated` plugin d: marketplace "act", replacedBy = sorted
                  `proposed` of the element rows leaving d, removeIn from taxonomy.json, cascade = spikes.json S-4
                  `cascade` (read by core session_check.py for the trim wording, AC-105-2), trimHint = TRIM_HINT
                  plugins with approxTokens from docs/taxonomy/cost-measured.json (B5-08) when it measures them,
                  else the analysis 3.2 estimate (taxcheck_cost.ESTIMATES).
                  partial: every other source plugin of moved element rows (sdlc first): {from, notice, to:
                  {element name: destination}}; sdlc's notice is "required" when S-2 failed, else "advisory".
                  moved: the moved element rows {from "<cur>:<name>", to "<prop>:<name>", kind}, sorted by
                  (current, proposed, kind, name) (99 rows, read by session_check.py and migrate.py).
                  Serialised with dump_new_json (sorted keys, indent 2, LF).

element_tags (design 2.3) is added by the task that owns element-tags.json (B6b-02).
Standard library only; every open() uses encoding="utf-8".
"""
import json
import os
import re
import sys
from pathlib import Path

from gen_taxonomy import OwnedKey, WholeFile, dump_new_json

REPO = Path(__file__).resolve().parents[1]
_ELEMENTS_DIR = str(REPO / "plugins" / "core" / "scripts")
if _ELEMENTS_DIR not in sys.path:
    sys.path.insert(0, _ELEMENTS_DIR)

import act_elements  # noqa: E402

TAXONOMY = "docs/taxonomy/taxonomy.json"
MAPPING = "docs/taxonomy/mapping.json"
MARKETPLACE = ".claude-plugin/marketplace.json"
TIER_MAP = "docs/skill-intake/tier-map.json"
SPIKES = "docs/taxonomy/spikes.json"
COST_MEASURED = "docs/taxonomy/cost-measured.json"
DEPRECATED_DATA = "plugins/core/data/deprecated-plugins.json"
DEPRECATED_MARKET = "act"
TRIM_HINT = ("lang-toolkit", "agentic")                 # design 2.3 / 2.10: the two largest replacements
ELEMENT_ROW_KINDS = ("S", "A", "W", "C")
ALLINONE = "allinone"
PLUGIN_JSON = "plugins/%s/.claude-plugin/plugin.json"
NO_PLUGIN = "-"

# description count words -> inventory kind
COUNT_WORDS = {"스킬": "skill", "워크플로": "workflow", "에이전트": "agent", "커맨드": "command"}
_COUNT_RE = re.compile(r"(%s)(\s*)(\d+)(개|종)" % "|".join(COUNT_WORDS))


class MetaError(ValueError):
    """Input the targets cannot work from; the engine reports it as ERROR gen-target."""


# ---------------------------------------------------------------- inputs

def _load(ctx, rel):
    try:
        return ctx.load_json(rel)
    except FileNotFoundError:
        raise MetaError("missing %s" % rel)
    except ValueError as e:
        raise MetaError("%s not JSON (%s)" % (rel, e))


def _taxonomy(ctx):
    tax = _load(ctx, TAXONOMY)
    if not isinstance(tax, dict):
        raise MetaError("%s is not an object" % TAXONOMY)
    return tax


def _rows(ctx):
    m = _load(ctx, MAPPING)
    rows = m.get("rows", []) if isinstance(m, dict) else m
    return [r for r in rows or [] if isinstance(r, dict)]


def plugin_dirs(root):
    """Names of the directories under root/plugins (sorted)."""
    pdir = os.path.join(str(root), "plugins")
    if not os.path.isdir(pdir):
        return []
    return sorted(n for n in os.listdir(pdir) if not n.startswith(".") and os.path.isdir(os.path.join(pdir, n)))


def market_plugins(root):
    """Plugins that hold .claude-plugin/plugin.json: the marketplace source set (AC-101-1)."""
    return [n for n in plugin_dirs(root) if os.path.isfile(os.path.join(str(root), PLUGIN_JSON % n))]


def element_counts(root, plugin):
    """{kind: count} of one plugin directory."""
    out = {}
    for e in act_elements.scan_plugin_dir(os.path.join(str(root), "plugins", plugin), plugin):
        out[e["kind"]] = out.get(e["kind"], 0) + 1
    return out


def is_shell(root, plugin):
    """True when the plugin directory exists and holds no element (skill, agent, workflow, command)."""
    if not os.path.isdir(os.path.join(str(root), "plugins", plugin)):
        return False
    counts = element_counts(root, plugin)
    return sum(counts.get(k, 0) for k in act_elements.ELEMENT_KINDS) == 0


def deprecated_names(tax):
    dep = tax.get("deprecated") or {}
    return sorted(dep) if isinstance(dep, dict) else sorted(str(d) for d in dep)


# ---------------------------------------------------------------- pure helpers

def order_plugins(present, market_order):
    """present plugins in marketplaceOrder order, the rest by name (design 2.4)."""
    order = [n for n in market_order if n in present]
    seen = set(order)
    return order + sorted(n for n in present if n not in seen)


def update_counts(description, counts):
    """Rewrite `<kind word> N개|종` in description to the inventory count of that kind; other text is kept."""
    if not isinstance(description, str):
        return description

    def sub(m):
        return "%s%s%d%s" % (m.group(1), m.group(2), counts.get(COUNT_WORDS[m.group(1)], 0), m.group(4))

    return _COUNT_RE.sub(sub, description)


def official_key(dep):
    if isinstance(dep, dict) and dep.get("marketplace"):
        return (dep.get("name"), dep.get("marketplace"))
    return None


def allinone_locals(tax, present):
    """Local allinone dependencies (AC-007-1): marketplaceOrder plugins with allinone true, present, not deprecated."""
    plugins = tax.get("plugins") or {}
    deprecated = set(deprecated_names(tax))
    out = []
    for n in order_plugins(present, tax.get("marketplaceOrder") or []):
        spec = plugins.get(n) or {}
        if n == ALLINONE or n in deprecated or spec.get("allinone") is not True:
            continue
        out.append(n)
    return out


def official_deps(tax, existing):
    """Official dependencies (AC-007-2): taxonomy `official`, in the order they have in the current file."""
    want = []
    for o in tax.get("official") or []:
        k = official_key(o)
        if k is None:
            raise MetaError("official entry %r needs name and marketplace" % (o,))
        want.append((k, o))
    wanted = {k for k, _ in want}
    kept, seen = [], set()
    for d in existing:
        k = official_key(d)
        if k in wanted and k not in seen:
            kept.append(d)
            seen.add(k)
    return kept + [o for k, o in want if k not in seen]


def shell_dependencies(rows, shell):
    """Sorted proposed plugins of the rows leaving the shell plugin (AC-008-3)."""
    return sorted({r["proposed"] for r in rows
                   if r.get("current") == shell and r.get("proposed") and r.get("proposed") != shell})


def json_indent(text):
    """Indent width of a JSON text (leading spaces of its first indented line); 2 when it has none."""
    for line in text.splitlines()[1:]:
        stripped = line.lstrip(" ")
        if stripped and len(stripped) != len(line):
            return len(line) - len(stripped)
    return 2


# ---------------------------------------------------------------- targets

def t_marketplace(ctx):
    tax = _taxonomy(ctx)
    market = _load(ctx, MARKETPLACE)
    existing = {}
    for e in market.get("plugins") or []:
        if isinstance(e, dict) and e.get("name"):
            existing.setdefault(e["name"], e)
    present = market_plugins(ctx.root)
    entries = []
    for n in order_plugins(present, tax.get("marketplaceOrder") or []):
        if n in existing:
            entry = dict(existing[n])
        else:
            pj = _load(ctx, PLUGIN_JSON % n)
            entry = {"name": n, "source": "./plugins/%s" % n, "description": pj.get("description") or ""}
        if "description" in entry:
            entry["description"] = update_counts(entry["description"], element_counts(ctx.root, n))
        entries.append(entry)
    return [OwnedKey(MARKETPLACE, "/plugins", entries)]


def t_tier_map(ctx):
    try:
        text = ctx.read_text(TIER_MAP)
    except FileNotFoundError:
        return []
    try:
        tm = json.loads(text)
    except ValueError as e:
        raise MetaError("%s not JSON (%s)" % (TIER_MAP, e))
    skill_rows = {}
    for r in _rows(ctx):
        if r.get("kind") == "S" and r.get("name"):
            skill_rows.setdefault(r["name"], []).append(r)
    holders = {}
    for p in plugin_dirs(ctx.root):
        for e in act_elements.scan_plugin_dir(os.path.join(str(ctx.root), "plugins", p), p):
            if e["kind"] == "skill":
                holders.setdefault(e["name"], set()).add(p)
    for name, entry in tm.items():
        if not isinstance(entry, dict) or "plugin" not in entry or entry["plugin"] == NO_PLUGIN:
            continue
        on_disk = holders.get(name, set())
        for r in sorted(skill_rows.get(name, []), key=lambda r: (str(r.get("current")), str(r.get("proposed")))):
            if r.get("proposed") in on_disk:
                entry["plugin"] = r["proposed"]
                break
            if r.get("current") in on_disk:
                entry["plugin"] = r["current"]
                break
    out = json.dumps(tm, ensure_ascii=False, indent=json_indent(text))
    if text.endswith("\n"):
        out += "\n"
    return [WholeFile(TIER_MAP, out)]


def t_allinone_deps(ctx):
    tax = _taxonomy(ctx)
    rel = PLUGIN_JSON % ALLINONE
    pj = _load(ctx, rel)
    existing = pj.get("dependencies") or []
    officials = official_deps(tax, existing)
    present = market_plugins(ctx.root)
    pending = [d for d in deprecated_names(tax) if d in present and not is_shell(ctx.root, d)]
    if pending:
        locals_ = [d for d in existing if official_key(d) is None]
    else:
        locals_ = allinone_locals(tax, present)
    return [OwnedKey(rel, "/dependencies", locals_ + officials)]


def t_shell_deps(ctx):
    tax = _taxonomy(ctx)
    present = set(market_plugins(ctx.root))
    shells = [d for d in deprecated_names(tax) if d in present and is_shell(ctx.root, d)]
    if not shells:
        return []
    rows = _rows(ctx)
    return [OwnedKey(PLUGIN_JSON % d, "/dependencies", shell_dependencies(rows, d)) for d in shells]


def _optional_json(ctx, rel):
    try:
        return ctx.load_json(rel)
    except FileNotFoundError:
        return None
    except ValueError as e:
        raise MetaError("%s not JSON (%s)" % (rel, e))


def measured_tokens(measured):
    """{plugin: alwaysOn} of cost-measured.json (entries are {"alwaysOn": n, ...} or a bare integer)."""
    out = {}
    for p, v in ((measured or {}).get("plugins") or {}).items():
        if isinstance(v, dict):
            v = v.get("alwaysOn")
        if isinstance(v, int) and not isinstance(v, bool):
            out[p] = v
    return out


def deprecated_data(tax, rows, spikes, measured, estimates):
    """The deprecated-plugins.json object (design 2.3). Pure."""
    moved = [r for r in rows if r.get("kind") in ELEMENT_ROW_KINDS and r.get("current") and r.get("proposed")
             and r["current"] != r["proposed"]]
    dep = tax.get("deprecated") or {}
    if not isinstance(dep, dict):
        raise MetaError("taxonomy.json deprecated must map plugin -> {removeIn}")
    s4 = (spikes or {}).get("S-4") or {}
    tokens = dict(estimates)
    tokens.update(measured_tokens(measured))
    plugins = []
    for name in sorted(dep):
        remove_in = (dep[name] or {}).get("removeIn")
        if not isinstance(remove_in, str) or not remove_in:
            raise MetaError("taxonomy.json deprecated.%s has no removeIn" % name)
        hints = []
        for p in TRIM_HINT:
            if p not in tokens:
                raise MetaError("no measured or estimated tokens for trim hint %s" % p)
            hints.append({"plugin": p, "approxTokens": tokens[p]})
        plugins.append({"name": name, "marketplace": DEPRECATED_MARKET,
                        "replacedBy": sorted({r["proposed"] for r in moved if r["current"] == name}),
                        "removeIn": remove_in, "cascade": s4.get("cascade") is True, "trimHint": hints})
    s2_failed = ((spikes or {}).get("S-2") or {}).get("verdict") == "fail"
    partial = []
    for src in sorted({r["current"] for r in moved} - set(dep), key=lambda x: (x != "sdlc", x)):
        notice = ("required" if s2_failed else "advisory") if src == "sdlc" else "advisory"
        partial.append({"from": src, "notice": notice,
                        "to": {r["name"]: r["proposed"] for r in moved if r["current"] == src}})
    mv = [{"from": "%s:%s" % (r["current"], r["name"]), "to": "%s:%s" % (r["proposed"], r["name"]), "kind": r["kind"]}
          for r in sorted(moved, key=lambda r: (r["current"], r["proposed"], r["kind"], r["name"]))]
    return {"version": 1, "plugins": plugins, "partial": partial, "moved": mv}


def t_deprecated(ctx):
    tax = _taxonomy(ctx)
    present = set(market_plugins(ctx.root))
    shells = [d for d in deprecated_names(tax) if d in present]
    if not shells or not all(is_shell(ctx.root, d) for d in shells):
        return []
    from taxcheck_cost import ESTIMATES
    obj = deprecated_data(tax, _rows(ctx), _optional_json(ctx, SPIKES), _optional_json(ctx, COST_MEASURED),
                          ESTIMATES)
    return [WholeFile(DEPRECATED_DATA, dump_new_json(obj))]


TARGETS = {
    "marketplace": t_marketplace,
    "tier_map": t_tier_map,
    "allinone_deps": t_allinone_deps,
    "shell_deps": t_shell_deps,
    "deprecated": t_deprecated,
}
