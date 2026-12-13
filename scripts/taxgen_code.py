#!/usr/bin/env python
"""Taxonomy generator targets for code blocks inside workflow scripts (D-T-21, AC-009-4).

Loaded by scripts/gen_taxonomy.py; contents only, the engine owns markers and --write/--check.

Targets
  leaf_tables   every `plugins/<p>/workflows/*.js` that has a `// <gen:leaf-table>` region gets
                `const LEAF = { '<leaf>': '<plugin>', ... }` rebuilt from docs/taxonomy/mapping.json workflow rows
                (kind W). The leaf names and their order are the ones already in the region (people choose which
                leaves a template calls); only the plugin values are generated.
                Value of a leaf: the row's `proposed` plugin when plugins/<proposed>/workflows/<leaf>.js exists,
                otherwise the row's `current` plugin when that file exists there. Before a bundle moves the
                workflow the table keeps naming the old plugin; after the move it names the new one, so a
                generated table never points at a workflow that is not on disk.
                A leaf with no W row, an ambiguous row, or no file in either plugin is unresolved: the target
                raises and the engine reports `ERROR gen-target leaf_tables ... leaf-unresolved <file> <leaf>`.

roster_blocks every `plugins/<p>/workflows/*.js` that has a `// <gen:roster-default>` region gets the built-in
                roster (AC-015-1): `const ROSTER_DEFAULT = ...` mapping slot id -> default binding, built from
                plugins/core/data/roster.json. Every region gets the same bytes, so the copies in review.js and
                review-changes.js (and the other workflows that carry the region) cannot drift; roster.json stays the
                only definition. A workflow uses it when `args.roster` is absent or invalid (rosterSource "builtin").
                Rows (design 2.6, "only rows with a current basis"): every slot whose `default` is a string, except
                  - a child (has `parent`) of a slot with `stackable: "replace"` (build-fix children are router-only),
                  - a slot with `"builtin": false` (explicit opt-out for later router-only slots).
                A child slot takes its stage from the parent. Order: roster `stages` order, then slot id (code
                points); slots whose stage is not in `stages` come last, by slot id.
                Without a region the target writes nothing and does not read roster.json. A region with roster.json
                missing or malformed, a child whose parent is not a slot, or an id/default that is not a plain token
                raises `roster-block ...` (the engine reports ERROR gen-target roster_blocks).
roster_stack_keywords
                the generator-owned key `/stackKeywords` of plugins/core/data/roster.json (design 2.2) is a copy of
                docs/taxonomy/taxonomy.json `stackKeywords`. Nothing is emitted while roster.json does not exist
                (before B6b-01); a taxonomy without an object `stackKeywords` raises `roster-keywords ...`.
"""
import re
from pathlib import Path

from gen_taxonomy import OwnedKey, TextRegion

MAPPING = "docs/taxonomy/mapping.json"
TAXONOMY = "docs/taxonomy/taxonomy.json"
ROSTER = "plugins/core/data/roster.json"
LEAF_MARKER = "leaf-table"
ROSTER_MARKER = "roster-default"
ROSTER_CONST = "ROSTER_DEFAULT"
WORKFLOW_KIND = "W"
_TOKEN = re.compile(r"^[A-Za-z0-9_.:/-]+$")              # slot ids and bindings rendered inside '...' in JS

_OPEN = re.compile(r"^\s*//\s*<gen:%s>\s*$" % re.escape(LEAF_MARKER))
_CLOSE = re.compile(r"^\s*//\s*</gen:%s>\s*$" % re.escape(LEAF_MARKER))
_LEAF_DECL = re.compile(r"\bconst\s+LEAF\s*=\s*\{(.*?)\}", re.S)
# key: quoted ('leaf': / "leaf":) or a bare JS key (leaf:), the same grammar check_refs reads (_LEAF_ENTRY)
_LEAF_PAIR = re.compile(r"""(?:(['"])([^'"]+)\1|(?<![\w$'"-])([A-Za-z0-9_$][\w$-]*))\s*:\s*(['"])([^'"]*)\4""")
_QUOTED = re.compile(r"'[^']*'|\"[^\"]*\"")


def marker_files(root, marker):
    """POSIX paths (relative to root) of workflow scripts that carry an opening `// <gen:marker>` line, sorted."""
    rx = re.compile(r"^\s*//\s*<gen:%s>\s*$" % re.escape(marker))
    out = []
    for p in sorted(Path(root).glob("plugins/*/workflows/*.js")):
        with open(p, encoding="utf-8", newline="") as f:
            lines = f.read().splitlines()
        if any(rx.match(ln) for ln in lines):
            out.append(p.relative_to(root).as_posix())
    return out


def leaf_files(root):
    """POSIX paths (relative to root) of workflow scripts that carry a leaf-table region, sorted."""
    return marker_files(root, LEAF_MARKER)


def region_body(text):
    """Text between the leaf-table markers (the engine reports marker errors; here only the first pair)."""
    lines = text.splitlines()
    start = next((i for i, ln in enumerate(lines) if _OPEN.match(ln)), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if _CLOSE.match(lines[i])), None)
    if end is None:
        return None
    return "\n".join(lines[start + 1:end])


def parse_leaf(body):
    """[(leaf, plugin)] from `const LEAF = {...}` in the region body, in source order; None when absent.
    Raises ValueError when an entry of the table cannot be read (so --write never drops it silently)."""
    m = _LEAF_DECL.search(body or "")
    if not m:
        return None
    inner = m.group(1)
    pairs = [(pm.group(2) or pm.group(3), pm.group(5)) for pm in _LEAF_PAIR.finditer(inner)]
    entries = [e for e in _QUOTED.sub("''", inner).split(",") if e.strip()]
    if len(entries) != len(pairs):
        raise ValueError("LEAF table has %d entries but %d read as {leaf: 'plugin'}" % (len(entries), len(pairs)))
    return pairs


def render_leaf(pairs):
    """The generated region body: one line, the format B0-11 wrote by hand."""
    inner = ", ".join("'%s': '%s'" % (k, v) for k, v in pairs)
    return "const LEAF = { %s }" % inner if inner else "const LEAF = {}"


def workflow_rows(mapping):
    rows = mapping.get("rows", []) if isinstance(mapping, dict) else mapping
    by_name = {}
    for r in rows or []:
        if isinstance(r, dict) and r.get("kind") == WORKFLOW_KIND and r.get("name"):
            by_name.setdefault(r["name"], []).append(r)
    return by_name


def resolve_leaf(root, by_name, leaf, old_value):
    """(plugin, None) or (None, reason)."""
    rows = by_name.get(leaf, [])
    if len(rows) > 1:
        rows = [r for r in rows if r.get("current") == old_value or r.get("proposed") == old_value]
    if not rows:
        return None, "no workflow row"
    if len(rows) > 1:
        return None, "ambiguous rows"
    row = rows[0]
    for plugin in (row.get("proposed"), row.get("current")):
        if plugin and (Path(root) / "plugins" / plugin / "workflows" / ("%s.js" % leaf)).is_file():
            return plugin, None
    return None, "no workflow file in %s or %s" % (row.get("proposed"), row.get("current"))


def leaf_tables(ctx):
    by_name = workflow_rows(ctx.load_json(MAPPING))
    outs, problems = [], []
    for rel in leaf_files(ctx.root):
        try:
            pairs = parse_leaf(region_body(ctx.read_text(rel)))
        except ValueError as e:
            problems.append("leaf-table %s %s" % (rel, e))
            continue
        if pairs is None:
            problems.append("leaf-unresolved %s no LEAF table" % rel)
            continue
        new_pairs = []
        for leaf, old in pairs:
            plugin, why = resolve_leaf(ctx.root, by_name, leaf, old)
            if plugin is None:
                problems.append("leaf-unresolved %s %s (%s)" % (rel, leaf, why))
                continue
            new_pairs.append((leaf, plugin))
        outs.append(TextRegion(rel, LEAF_MARKER, render_leaf(new_pairs)))
    if problems:
        raise ValueError("; ".join(problems))
    return outs


# ---------------------------------------------------------------- roster (B6b-02, AC-015-1)

class RosterError(ValueError):
    """roster.json or taxonomy.json input the roster targets cannot work from (engine: ERROR gen-target)."""


def _load_object(ctx, rel, code):
    try:
        obj = ctx.load_json(rel)
    except FileNotFoundError:
        raise RosterError("%s missing %s" % (code, rel))
    except ValueError as e:
        raise RosterError("%s %s not JSON (%s)" % (code, rel, e))
    if not isinstance(obj, dict):
        raise RosterError("%s %s is not an object" % (code, rel))
    return obj


def roster_default_rows(roster):
    """[(slot id, default)] of the built-in roster block (design 2.6), in output order; RosterError when malformed."""
    slots = roster.get("slots")
    if not isinstance(slots, dict):
        raise RosterError("roster-block %s slots is not an object" % ROSTER)
    stages = [st for st in roster.get("stages") or [] if isinstance(st, str)]
    rank = {st: i for i, st in enumerate(stages)}
    rows, problems = [], []
    for sid in sorted(slots):
        s = slots[sid]
        if not isinstance(s, dict):
            problems.append("%s is not an object" % sid)
            continue
        default = s.get("default")
        if default is None or s.get("builtin") is False:
            continue
        stage = s.get("stage")
        par = s.get("parent")
        if par is not None:
            ps = slots.get(par)
            if not isinstance(ps, dict):
                problems.append("%s parent %s is not a slot" % (sid, par))
                continue
            if ps.get("stackable") == "replace":
                continue
            stage = ps.get("stage")
        if not isinstance(default, str) or not _TOKEN.match(default):
            problems.append("%s default %r is not a plain token" % (sid, default))
            continue
        if not _TOKEN.match(sid):
            problems.append("slot id %r is not a plain token" % sid)
            continue
        rows.append(((rank.get(stage, len(stages)), sid), sid, default))
    if problems:
        raise RosterError("roster-block " + "; ".join(problems))
    return [(sid, default) for _, sid, default in sorted(rows)]


def render_roster(rows):
    """The generated region body: a null-prototype frozen map, one slot per line (same bytes in every workflow)."""
    head = "const %s = Object.freeze(Object.assign(Object.create(null), {" % ROSTER_CONST
    if not rows:
        return head + "}))"
    return "\n".join([head] + ["  '%s': '%s'," % (sid, d) for sid, d in rows] + ["}))"])


def roster_blocks(ctx):
    files = marker_files(ctx.root, ROSTER_MARKER)
    if not files:
        return []
    body = render_roster(roster_default_rows(_load_object(ctx, ROSTER, "roster-block")))
    return [TextRegion(rel, ROSTER_MARKER, body) for rel in files]


def roster_stack_keywords(ctx):
    if not ctx.path(ROSTER).is_file():
        return []
    kw = _load_object(ctx, TAXONOMY, "roster-keywords").get("stackKeywords")
    if not isinstance(kw, dict):
        raise RosterError("roster-keywords %s stackKeywords is not an object" % TAXONOMY)
    return [OwnedKey(ROSTER, "/stackKeywords", kw)]


TARGETS = {"leaf_tables": leaf_tables, "roster_blocks": roster_blocks, "roster_stack_keywords": roster_stack_keywords}
