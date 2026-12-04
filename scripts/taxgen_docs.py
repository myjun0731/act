#!/usr/bin/env python
"""Markdown targets of the taxonomy generator (D-T-21, TASK-B0-18): mapping_md, renames_md, readme_roles,
readme_moved, wf_readme.

The engine scripts/gen_taxonomy.py owns markers and files; this module only computes contents. Inputs are
docs/taxonomy/{mapping.json, taxonomy.json}, the cost files docs/taxonomy/{cost-measured.json, cost-baseline.json}
when present, and the element inventory of <root>/plugins (plugins/core/scripts/act_elements.scan_plugin_dir, the one
enumeration, AC-028-2).

Targets
  mapping_md    WholeFile docs/taxonomy/MAPPING.md: every mapping row, in mapping order (AC-002-4).
  renames_md    WholeFile docs/taxonomy/RENAMES.md: every moved element (current != proposed, kind S/A/W/C; 99 rows),
                one column per call form: slash (S, W, C), `workflow()` (W), `agentType` (A). A cell is
                "`old` → `new`", the form wfmock.cjs --renames reads (AC-008-1).
  readme_roles  TextRegion README.md `roles`: role, plugin, element count, install command, allinone, always-on
                tokens (AC-030-1, TC-12 tax.docs.roles). Rows are the taxonomy.json plugins that exist under plugins/.
  readme_moved  TextRegion plugins/<p>/README.md `moved-in` (elements that arrived in p) and `moved-out` (elements
                that left p; the deprecated shell plugin keeps a hand-written README and is skipped unless it has
                the marker). A row appears once the element is found at its proposed plugin, so the union over the
                destinations is the 99 moved elements once the moves are done (AC-030-2, AC-102-5). A README gets
                the region when it has rows or already carries the marker; rows without a README or marker are an
                engine ERROR, which is the signal that the README is missing its table.
  wf_readme     plugins/<p>/workflows/README.md `wf-table` for every plugin with workflows/*.js: one command row
                per workflow (AC-037-1). A missing README is created whole (header + region); a README without the
                marker in a deprecated plugin is the legacy hand-written one and is left alone.

Table order (design 2.4): README and RENAMES tables by (destination plugin, kind S<A<W<C, name); MAPPING by
(current, kind, name). Strings compare by code point. Output has no time, absolute path, user name or PID.

Check CLI (test cases, TC-35): python scripts/taxgen_docs.py check <name> [--root DIR]
  mapping    MAPPING.md table rows = mapping rows
  renames    RENAMES.md rows = moved elements = 99; each row has values only in its kind's call-form columns
  movedin    planned moved-in rows over all destinations: 99, each once; present rows are a subset, no duplicate
  movedout   planned sdlc moved-out rows = 8
  wfreadme   for every plugin with workflows (current and planned state): table commands = workflows/*.js
  moved11    the 11 dev-toolkit workflows appear exactly once in the planned wf tables, under their new plugin
Prints `OK <name> <detail>` and exits 0, or `FAIL <name> <detail>` per problem and exits 1; 2 on usage error.
Standard library only; every open() uses encoding="utf-8".
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
_AE_DIR = str(ROOT / "plugins" / "core" / "scripts")
if _AE_DIR not in sys.path:
    sys.path.insert(0, _AE_DIR)

if "gen_taxonomy" in sys.modules:          # loaded by the engine (also as a --module fixture)
    _gen = sys.modules["gen_taxonomy"]
else:
    import gen_taxonomy as _gen            # noqa: E402
import act_elements                        # noqa: E402

TextRegion, WholeFile, OPEN_RES = _gen.TextRegion, _gen.WholeFile, _gen.OPEN_RES

DATA_DIR = "docs/taxonomy"
MAPPING_JSON = DATA_DIR + "/mapping.json"
TAXONOMY_JSON = DATA_DIR + "/taxonomy.json"
COST_MEASURED = DATA_DIR + "/cost-measured.json"
COST_BASELINE = DATA_DIR + "/cost-baseline.json"
MAPPING_MD = DATA_DIR + "/MAPPING.md"
RENAMES_MD = DATA_DIR + "/RENAMES.md"
ROOT_README = "README.md"
MARK_ROLES, MARK_IN, MARK_OUT, MARK_WF = "roles", "moved-in", "moved-out", "wf-table"
MARKETPLACE = "act"

ELEMENT_LETTERS = ("S", "A", "W", "C")
NONELEM_KINDS = ("docs", "hooks", "notice", "rules-payload", "settings-payload")
KIND_ORDER = ELEMENT_LETTERS + NONELEM_KINDS
KIND_LETTER = {"skill": "S", "agent": "A", "workflow": "W", "command": "C"}
KIND_WORD = {"S": "skill", "A": "agent", "W": "workflow", "C": "command"}
# call forms per kind (AC-008-1): slash for skills, workflows and commands; workflow() for workflows; agentType for agents
FORMS = ("slash", "workflow", "agentType")
KIND_FORMS = {"S": ("slash",), "A": ("agentType",), "W": ("slash", "workflow"), "C": ("slash",)}
LAYER_ORDER = ("foundation", "role", "object", "stack", "domain", "vendored", "shell", "bundle")
COST_KEYS = ("measured", "alwaysOn", "tokens", "value")
MOVED_COUNT = 99          # bold rows of analysis 3.2 (AC-008-1, AC-030-2)
SDLC_OUT_COUNT = 8        # AC-102-5
NO_VALUE = "-"

GEN_NOTE = ("생성물이다. 손으로 고치지 않는다. 원천은 `docs/taxonomy/mapping.json`, "
            "다시 만들기는 `python scripts/gen_taxonomy.py --write --target {target}`.")


class DocsError(ValueError):
    """Bad input data (raised inside a target: the engine reports gen-target)."""


# ---- pure helpers --------------------------------------------------------------------------------------------------

def md_cell(v):
    """One Markdown table cell: no line break, `|` escaped, empty -> '-'."""
    s = "" if v is None else str(v)
    s = re.sub(r"\s*[\r\n]+\s*", " ", s).strip().replace("|", "\\|")
    return s if s else NO_VALUE


def md_table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out.extend("| " + " | ".join(md_cell(c) for c in r) + " |" for r in rows)
    return "\n".join(out)


def code(s):
    return "`%s`" % s


def ref(plugin, name):
    return "%s:%s" % (plugin, name)


def kind_rank(k):
    return KIND_ORDER.index(k) if k in KIND_ORDER else len(KIND_ORDER)


def mapping_sort_key(row):
    return (str(row.get("current")), kind_rank(row.get("kind")), str(row.get("name")))


def dest_sort_key(row):
    return (str(row.get("proposed")), kind_rank(row.get("kind")), str(row.get("name")))


def is_moved(row):
    return row.get("kind") in ELEMENT_LETTERS and row.get("proposed") != row.get("current")


def moved_rows(rows):
    """Moved element rows in (destination, kind, name) order."""
    return sorted((r for r in rows if is_moved(r)), key=dest_sort_key)


def form_text(form, plugin, name):
    if form == "slash":
        return "/" + ref(plugin, name)
    if form == "workflow":
        return "workflow('%s')" % ref(plugin, name)
    return ref(plugin, name)


def rename_cells(row):
    """{form: "`old` → `new`" or None} for one moved row."""
    k, n = row["kind"], row["name"]
    forms = KIND_FORMS.get(k, ())
    return {f: ("%s → %s" % (code(form_text(f, row["current"], n)), code(form_text(f, row["proposed"], n)))
                if f in forms else None) for f in FORMS}


def fmt_tokens(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return NO_VALUE
    return "{:,}".format(int(round(v)))


def cost_value(entry):
    if isinstance(entry, bool):
        return None
    if isinstance(entry, (int, float)):
        return entry
    if isinstance(entry, dict):
        for k in COST_KEYS:
            v = entry.get(k)
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                return v
    return None


# ---- renderers (pure) ----------------------------------------------------------------------------------------------

def render_mapping(rows):
    body = []
    for r in sorted(rows, key=mapping_sort_key):
        body.append([r.get("current"), r.get("kind"), code(r.get("name")), r.get("proposed"), r.get("ruleId"),
                     r.get("reason"), ", ".join(r.get("tags") or []), r.get("adr")])
    moved = sum(1 for r in rows if is_moved(r))
    parts = ["# 요소 배치 표 (MAPPING)", "",
             GEN_NOTE.format(target="mapping_md"), "",
             "행 %d개, 이동하는 요소 %d개. 키는 (현재, 종류, 이름)이다. 종류: S skill, A agent, W workflow, "
             "C command, 나머지는 비요소다." % (len(rows), moved), "",
             md_table(["현재", "종류", "이름", "제안", "규칙", "이유", "tags", "adr"], body), ""]
    return "\n".join(parts)


def render_renames(rows):
    mv = moved_rows(rows)
    body = []
    for r in mv:
        c = rename_cells(r)
        body.append([r["proposed"], KIND_WORD[r["kind"]], code(ref(r["current"], r["name"])),
                     code(ref(r["proposed"], r["name"])), c["slash"], c["workflow"], c["agentType"]])
    parts = ["# 호출명 변환표 (RENAMES)", "",
             GEN_NOTE.format(target="renames_md"), "",
             "이동 요소 %d개의 구 호출명 → 신 호출명. 호출 형태(slash, `workflow()`, `agentType`)마다 그 종류에 "
             "해당하는 열에만 값이 있다. skill과 command는 slash, workflow는 slash와 `workflow()`, agent는 "
             "`agentType`이다. 별칭은 없다(AC-008-6). 구 이름은 이동한 버전부터 동작하지 않는다." % len(mv), "",
             md_table(["목적지", "종류", "구 이름", "신 이름", "slash", "`workflow()`", "`agentType`"], body), ""]
    return "\n".join(parts)


def moved_table(rows):
    """Region body of moved-in / moved-out: '' when there is no row (the empty marker stays empty)."""
    if not rows:
        return ""
    body = [[KIND_WORD[r["kind"]], code(ref(r["current"], r["name"])), code(ref(r["proposed"], r["name"]))]
            for r in sorted(rows, key=dest_sort_key)]
    return md_table(["종류", "이전 호출명", "새 호출명"], body)


def roles_order(tax):
    """Plugin names of taxonomy.json in table order: layer order, role plugins by stage order, then by name."""
    plugins = tax.get("plugins") or {}
    stage_plugins = tax.get("stagePlugins") or {}
    role_seq = [stage_plugins[s] for s in tax.get("stageOrder") or [] if s in stage_plugins]

    def k(p):
        info = plugins.get(p) or {}
        layer = info.get("layer")
        lr = LAYER_ORDER.index(layer) if layer in LAYER_ORDER else len(LAYER_ORDER)
        rr = role_seq.index(p) if p in role_seq else len(role_seq)
        return (lr, rr, p)

    return sorted(plugins, key=k)


def render_roles(tax, present, counts, costs, cost_source):
    plugins = tax.get("plugins") or {}
    body = []
    for p in roles_order(tax):
        if p not in present:
            continue
        info = plugins.get(p) or {}
        layer = info.get("layer")
        role = info.get("role") or layer
        if layer == "bundle":
            allin = NO_VALUE
        else:
            allin = "포함" if info.get("allinone") else "미포함"
        body.append([role, p, str(counts.get(p, 0)), code("claude plugin install %s@%s" % (p, MARKETPLACE)), allin,
                     fmt_tokens(costs.get(p))])
    table = md_table(["역할", "플러그인", "요소 수", "설치 명령", "allinone 포함", "상시 토큰"], body)
    if cost_source:
        note = "> 요소 수는 skill·agent·workflow·command 합이다. 상시 토큰은 `%s` 값이다." % cost_source
    else:
        note = "> 요소 수는 skill·agent·workflow·command 합이다. 상시 토큰은 아직 측정 전이다."
    return table + "\n\n" + note


def wf_rows(entries):
    """[(command, description)] for the workflow entries of one plugin, by name."""
    out = []
    for e in sorted(entries, key=lambda e: e["name"]):
        meta = e.get("meta") or {}
        out.append((code("/" + ref(e["plugin"], e["name"])), meta.get("description")))
    return out


def wf_body(entries):
    return md_table(["커맨드", "하는 일"], wf_rows(entries))


def wf_whole(plugin, body):
    """Whole new workflows/README.md: identical to the file a later TextRegion run keeps."""
    return "\n".join(["# %s 워크플로" % plugin, "",
                      "이 플러그인의 동적 워크플로. 설치하면 `/%s:<이름>` 커맨드가 되고 다른 워크플로에서 "
                      "`workflow('%s:<이름>', args)`로 부를 수 있다." % (plugin, plugin), "",
                      "아래 표는 생성물이다(`python scripts/gen_taxonomy.py --write --target wf_readme`). "
                      "표 밖의 글은 손으로 고친다.", "",
                      "<!-- gen:%s -->" % MARK_WF, body, "<!-- /gen:%s -->" % MARK_WF, ""])


def has_marker(text, marker):
    if text is None:
        return False
    for line in text.splitlines():
        for rx in OPEN_RES:
            m = rx.match(line)
            if m and m.group(1) == marker:
                return True
    return False


# ---- inputs (ctx) --------------------------------------------------------------------------------------------------

def _cache(ctx):
    c = getattr(ctx, "_taxgen_docs", None)
    if c is None:
        c = {}
        setattr(ctx, "_taxgen_docs", c)
    return c


def _read_or_none(ctx, rel):
    p = Path(ctx.root) / rel
    if not p.is_file():
        return None
    return ctx.read_text(rel)


def mapping_rows(ctx):
    c = _cache(ctx)
    if "rows" not in c:
        data = ctx.load_json(MAPPING_JSON)
        rows = data.get("rows") if isinstance(data, dict) else None
        if not isinstance(rows, list):
            raise DocsError("%s has no rows list" % MAPPING_JSON)
        for r in rows:
            if not isinstance(r, dict) or not all(isinstance(r.get(k), str) for k in ("current", "kind", "name",
                                                                                      "proposed")):
                raise DocsError("%s row without current/kind/name/proposed: %r" % (MAPPING_JSON, r))
        c["rows"] = rows
    return c["rows"]


def taxonomy(ctx):
    c = _cache(ctx)
    if "tax" not in c:
        c["tax"] = ctx.load_json(TAXONOMY_JSON)
    return c["tax"]


def plugin_names(root):
    pdir = Path(root) / "plugins"
    if not pdir.is_dir():
        return []
    return sorted(n for n in os.listdir(pdir) if (pdir / n).is_dir() and not n.startswith("."))


def inventory(ctx):
    """Element entries of root/plugins: {kind letter, plugin, name, file, meta (workflows)}."""
    c = _cache(ctx)
    if "inv" not in c:
        out = []
        for p in plugin_names(ctx.root):
            pdir = Path(ctx.root) / "plugins" / p
            for e in act_elements.scan_plugin_dir(str(pdir), p):
                letter = KIND_LETTER.get(e["kind"])
                if not letter:
                    continue
                item = {"kind": letter, "plugin": p, "name": e["name"], "file": str(pdir / e["path"])}
                if letter == "W":
                    item["meta"] = act_elements.workflow_meta(item["file"])
                out.append(item)
        c["inv"] = out
    return c["inv"]


def present_keys(inv):
    return {(e["plugin"], e["kind"], e["name"]) for e in inv}


def arrived(rows, inv):
    """Moved rows whose element is now at its proposed plugin."""
    keys = present_keys(inv)
    return [r for r in moved_rows(rows) if (r["proposed"], r["kind"], r["name"]) in keys]


def planned_inventory(inv, rows):
    """The inventory with every moved element at its proposed plugin (the state after all moves)."""
    dest = {(r["current"], r["kind"], r["name"]): r["proposed"] for r in moved_rows(rows)}
    out = []
    for e in inv:
        p = dest.get((e["plugin"], e["kind"], e["name"]))
        out.append(dict(e, plugin=p) if p else e)
    return out


def deprecated_plugins(tax):
    return set((tax.get("deprecated") or {}).keys())


def load_costs(ctx):
    """({plugin: tokens}, source path or None): cost-measured.json, else cost-baseline.json."""
    for rel, key in ((COST_MEASURED, "plugins"), (COST_BASELINE, "perPlugin")):
        text = _read_or_none(ctx, rel)
        if text is None:
            continue
        data = json.loads(text)
        table = data.get(key) if isinstance(data, dict) else None
        if not isinstance(table, dict):
            raise DocsError("%s has no %s object" % (rel, key))
        out = {}
        for p, v in table.items():
            val = cost_value(v)
            if val is not None:
                out[p] = val
        return out, rel
    return {}, None


# ---- targets -------------------------------------------------------------------------------------------------------

def t_mapping_md(ctx):
    return [WholeFile(MAPPING_MD, render_mapping(mapping_rows(ctx)))]


def t_renames_md(ctx):
    return [WholeFile(RENAMES_MD, render_renames(mapping_rows(ctx)))]


def t_readme_roles(ctx):
    tax = taxonomy(ctx)
    present = set(plugin_names(ctx.root))
    counts = {}
    for e in inventory(ctx):
        counts[e["plugin"]] = counts.get(e["plugin"], 0) + 1
    costs, source = load_costs(ctx)
    return [TextRegion(ROOT_README, MARK_ROLES, render_roles(tax, present, counts, costs, source))]


def moved_regions(ctx):
    """[(readme rel, marker, rows)] the moved-in / moved-out regions to write."""
    rows, tax = mapping_rows(ctx), taxonomy(ctx)
    got = arrived(rows, inventory(ctx))
    dep = deprecated_plugins(tax)
    out = []
    for marker, side in ((MARK_IN, "proposed"), (MARK_OUT, "current")):
        plugins = sorted({r[side] for r in moved_rows(rows)} | set(plugin_names(ctx.root)))
        for p in plugins:
            rel = "plugins/%s/README.md" % p
            mine = [r for r in got if r[side] == p]
            text = _read_or_none(ctx, rel)
            marked = has_marker(text, marker)
            if marker == MARK_OUT and p in dep and not marked:
                continue                     # shell README is hand-written (links RENAMES.md)
            if mine or marked:
                out.append((rel, marker, mine))
    return out


def t_readme_moved(ctx):
    return [TextRegion(rel, marker, moved_table(mine)) for rel, marker, mine in moved_regions(ctx)]


def wf_outputs(ctx, inv, tax):
    """[(plugin, rel, body, whole or None)] for every plugin with workflows in inv."""
    dep = deprecated_plugins(tax)
    by_plugin = {}
    for e in inv:
        if e["kind"] == "W":
            by_plugin.setdefault(e["plugin"], []).append(e)
    out = []
    for p in sorted(by_plugin):
        rel = "plugins/%s/workflows/README.md" % p
        body = wf_body(by_plugin[p])
        text = _read_or_none(ctx, rel)
        if text is None:
            if p in dep:
                continue
            out.append((p, rel, body, wf_whole(p, body)))
        elif has_marker(text, MARK_WF) or p not in dep:
            out.append((p, rel, body, None))
        # else: the deprecated plugin's legacy hand-written README, left alone until it is deleted (B5-06)
    return out


def t_wf_readme(ctx):
    outs = []
    for _p, rel, body, whole in wf_outputs(ctx, inventory(ctx), taxonomy(ctx)):
        outs.append(WholeFile(rel, whole) if whole is not None else TextRegion(rel, MARK_WF, body))
    return outs


TARGETS = {
    "mapping_md": t_mapping_md,
    "renames_md": t_renames_md,
    "readme_roles": t_readme_roles,
    "readme_moved": t_readme_moved,
    "wf_readme": t_wf_readme,
}


# ---- check CLI (TC-35) ---------------------------------------------------------------------------------------------

TABLE_ROW = re.compile(r"^\|(?![\s:|-]+\|\s*$).*\|\s*$")


def table_rows(text):
    """Data rows of the Markdown tables in text (header and separator lines excluded)."""
    lines = text.splitlines()
    out = []
    for i, ln in enumerate(lines):
        if not TABLE_ROW.match(ln):
            continue
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if re.match(r"^\|[\s:|-]+\|\s*$", nxt):
            continue                      # header line
        out.append([c.strip() for c in re.split(r"(?<!\\)\|", ln.strip())[1:-1]])
    return out


def check_mapping(ctx):
    rows = mapping_rows(ctx)
    n = len(table_rows(render_mapping(rows)))
    return [] if n == len(rows) else ["table rows %d != mapping rows %d" % (n, len(rows))], "rows=%d" % n


def check_renames(ctx):
    rows = mapping_rows(ctx)
    trs = table_rows(render_renames(rows))
    probs = []
    if len(trs) != MOVED_COUNT:
        probs.append("rows %d != %d" % (len(trs), MOVED_COUNT))
    letter = {v: k for k, v in KIND_WORD.items()}
    for c in trs:
        k = letter.get(c[1])
        want = KIND_FORMS.get(k, ())
        for form, cell in zip(FORMS, c[4:7]):
            filled = cell != NO_VALUE
            if filled != (form in want) or (filled and "→" not in cell):
                probs.append("%s %s column %s = %r" % (c[1], c[2], form, cell))
    return probs, "rows=%d" % len(trs)


def check_movedin(ctx):
    rows, inv = mapping_rows(ctx), inventory(ctx)
    probs = []
    seen = {}
    for p in sorted({r["proposed"] for r in moved_rows(rows)}):
        for r in moved_rows(rows):
            if r["proposed"] == p:
                k = (r["current"], r["kind"], r["name"])
                seen[k] = seen.get(k, 0) + 1
    if len(seen) != MOVED_COUNT:
        probs.append("planned moved-in elements %d != %d" % (len(seen), MOVED_COUNT))
    probs.extend("planned %s listed %d times" % ("|".join(k), n) for k, n in sorted(seen.items()) if n != 1)
    present = []
    for _rel, marker, mine in moved_regions(ctx):
        if marker == MARK_IN:
            present.extend((r["current"], r["kind"], r["name"]) for r in mine)
    if len(present) != len(set(present)):
        probs.append("present moved-in rows have duplicates")
    if not set(present) <= set(seen):
        probs.append("present moved-in rows outside the moved set")
    return probs, "planned=%d present=%d" % (len(seen), len(present))


def check_movedout(ctx):
    rows = mapping_rows(ctx)
    n = len([r for r in moved_rows(rows) if r["current"] == "sdlc"])
    trs = table_rows(moved_table([r for r in moved_rows(rows) if r["current"] == "sdlc"]))
    probs = [] if n == SDLC_OUT_COUNT == len(trs) else ["sdlc moved-out rows %d (table %d) != %d"
                                                        % (n, len(trs), SDLC_OUT_COUNT)]
    return probs, "sdlc=%d" % len(trs)


def _wf_sets(ctx, inv):
    probs, n = [], 0
    for p, rel, body, _whole in wf_outputs(ctx, inv, taxonomy(ctx)):
        cmds = {c[0] for c in table_rows(body)}
        js = {code("/" + ref(p, e["name"])) for e in inv if e["kind"] == "W" and e["plugin"] == p}
        n += 1
        if cmds != js:
            probs.append("%s table %s != workflows %s" % (rel, sorted(cmds), sorted(js)))
    return probs, n


def check_wfreadme(ctx):
    inv = inventory(ctx)
    p1, n1 = _wf_sets(ctx, inv)
    p2, n2 = _wf_sets(ctx, planned_inventory(inv, mapping_rows(ctx)))
    return p1 + p2, "current=%d planned=%d" % (n1, n2)


def check_moved11(ctx):
    rows, inv = mapping_rows(ctx), inventory(ctx)
    old = [r for r in moved_rows(rows) if r["current"] == "dev-toolkit" and r["kind"] == "W"]
    text = "\n".join(body for _p, _r, body, _w in wf_outputs(ctx, planned_inventory(inv, rows), taxonomy(ctx)))
    probs = []
    if len(old) != 11:
        probs.append("dev-toolkit moved workflows %d != 11" % len(old))
    for r in old:
        cell = code("/" + ref(r["proposed"], r["name"]))
        n = sum(1 for c in table_rows(text) if c and c[0] == cell)
        if n != 1:
            probs.append("%s appears %d times" % (cell, n))
    return probs, "commands=%d" % len(old)


CHECKS = {"mapping": check_mapping, "renames": check_renames, "movedin": check_movedin, "movedout": check_movedout,
          "wfreadme": check_wfreadme, "moved11": check_moved11}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Markdown generator targets: content checks")
    sub = ap.add_subparsers(dest="cmd")
    c = sub.add_parser("check")
    c.add_argument("name", choices=sorted(CHECKS))
    c.add_argument("--root", default=str(ROOT))
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0
    if args.cmd != "check":
        ap.print_usage(sys.stderr)
        return 2
    if not Path(args.root).is_dir():
        print("[taxgen_docs] usage error: root is not a directory", file=sys.stderr)
        return 2
    ctx = _gen.Ctx(args.root)
    try:
        probs, detail = CHECKS[args.name](ctx)
    except (OSError, ValueError) as e:
        print("[taxgen_docs] input error: %s: %s" % (type(e).__name__, e), file=sys.stderr)
        return 2
    for p in probs:
        print("FAIL %s %s" % (args.name, p))
    if probs:
        return 1
    print("OK %s %s" % (args.name, detail))
    return 0


if __name__ == "__main__":
    sys.exit(main())
