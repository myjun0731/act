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

roster_blocks and roster_stack_keywords (design 2.3) are added by B6b-02.
"""
import re
from pathlib import Path

from gen_taxonomy import TextRegion

MAPPING = "docs/taxonomy/mapping.json"
LEAF_MARKER = "leaf-table"
WORKFLOW_KIND = "W"

_OPEN = re.compile(r"^\s*//\s*<gen:%s>\s*$" % re.escape(LEAF_MARKER))
_CLOSE = re.compile(r"^\s*//\s*</gen:%s>\s*$" % re.escape(LEAF_MARKER))
_LEAF_DECL = re.compile(r"\bconst\s+LEAF\s*=\s*\{(.*?)\}", re.S)
_LEAF_PAIR = re.compile(r"""(['"])([^'"]+)\1\s*:\s*(['"])([^'"]*)\3""")


def leaf_files(root):
    """POSIX paths (relative to root) of workflow scripts that carry a leaf-table region, sorted."""
    out = []
    for p in sorted(Path(root).glob("plugins/*/workflows/*.js")):
        with open(p, encoding="utf-8", newline="") as f:
            lines = f.read().splitlines()
        if any(_OPEN.match(ln) for ln in lines):
            out.append(p.relative_to(root).as_posix())
    return out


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
    """[(leaf, plugin)] from `const LEAF = {...}` in the region body, in source order; None when absent."""
    m = _LEAF_DECL.search(body or "")
    if not m:
        return None
    return [(pm.group(2), pm.group(4)) for pm in _LEAF_PAIR.finditer(m.group(1))]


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
        pairs = parse_leaf(region_body(ctx.read_text(rel)))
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


TARGETS = {"leaf_tables": leaf_tables}
