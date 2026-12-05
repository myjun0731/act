#!/usr/bin/env python
"""Build docs/taxonomy/mapping.json from the analysis tables (D-T-P8, TASK-B0-07).

Sources
  analysis r3 section 3.2   the 310-row assignment table: current, kind, name, proposed (bold = moved), rule,
                            reason, tags. Parsed here, independently of the awk oracle (B0-02), so a transcription
                            error has to slip through both paths to pass `check_taxonomy verify`.
  analysis r3 section 3.3   boundary verdicts "name -> dest(Rwin > Rlose)": the winning rule and the losing rules of
                            each judge row named there. Losing destinations come from the row's tags.
  ADDENDUM (below)          rows the design adds on top of 3.2 (Phase 3 retro, ADR-T5).
  act_elements              the non-element assets (docs, hooks, notice, rules-payload, settings-payload) of the
                            repository, placed by R9 (analysis 3.4). The scanner is the one enumeration (AC-028-2).
  docs/taxonomy/taxonomy.json  ruleOrder, r2Order, stagePlugins, r2Plugins, stackKeywords, per-plugin stacks.

Candidates (D-T-12)
  Judge rows (R2, R3, R6, R7) and R4 rows that no stack keyword decides get `candidates[]`. The winning candidate is
  the row's own rule and destination; losing candidates come from 3.3 (explicit losing rules) or, for rows 3.3 does
  not name, from the session fill policy: each tag of the row becomes a losing candidate (role tag -> R3, or R7 for
  an agent; object tag -> R2), and SESSION_EXTRA adds the losers that tags cannot express (orchestrator leaves,
  issue-review's second stage). A losing candidate that would change the decision is dropped and reported. Every
  row filled this way is listed on stdout (`SESSION <key> ...`) so the session can record it in the ledger.

Usage
  python scripts/tax_mapping_build.py [--analysis FILE] [--taxonomy FILE] [--root DIR] [--out FILE]
                                      [--check] [--quiet]
  --check  build in memory and compare with --out; exit 1 when it differs (nothing is written).
Output: `SESSION ...`, `DROP ...`, `ERROR <code> <detail>` lines, then
`[mapbuild] rows=<n> elements=<e> addendum=<a> nonelem=<k> session=<s> errors=<x>`.
Exit: 0 written (or up to date), 1 build errors or --check difference, 2 usage or input error.
Standard library only; every open() uses encoding="utf-8".
"""
import argparse, fnmatch, json, os, re, sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ANALYSIS = ".sdlc/act-plugin-taxonomy/01-analysis.r3.md"
DEFAULT_TAXONOMY = "docs/taxonomy/taxonomy.json"
DEFAULT_OUT = "docs/taxonomy/mapping.json"

ELEMENT_COUNT = 310                       # analysis 3.2 row count (literal, AC-002-5)
JUDGE_RULES = ("R2", "R3", "R6", "R7")
MIN_JUDGE_REASON = 10                     # AC-004-3: judge-rule reasons have at least 10 characters
ALL_RULES = tuple(f"R{i}" for i in range(10))
KIND_LETTER = {"skill": "S", "agent": "A", "workflow": "W", "command": "C"}
KIND_ORDER = ("S", "A", "W", "C", "docs", "hooks", "notice", "rules-payload", "settings-payload")
ROLE_TAGS = ("research", "arch", "build", "qa", "review", "docs")
OBJECT_TAGS = {"security": ("security", "security"), "data": ("data-db", "data"),
               "infra": ("infra-devops", "infra"), "agentic": ("agentic", "agentic-host")}
ARROW = "→"

# Rows the design adds on top of the 3.2 table (design 2.2 oracle-addendum, 2.9, D-T-04). Key: current|kind|name.
ADDENDUM = (
    {"current": "sdlc", "kind": "S", "name": "retro", "proposed": "sdlc", "ruleId": "R6",
     "reason": "phase-spanning retrospective process triggered by the pipeline report stage; stays with sdlc",
     "tags": ["docs"], "adr": "ADR-T5",
     "candidates": [{"rule": "R6", "dest": "sdlc"}, {"rule": "R3", "dest": "docs", "stage": "docs"}]},
)

# Session fill: losing candidates that tags cannot express (analysis 3.2 "cross-role coupling", 3.3).
SESSION_EXTRA = {
    "dev-toolkit|W|pre-merge-gate": [{"rule": "R2", "dest": "data-db", "r2": "data"},
                                     {"rule": "R3", "dest": "research", "stage": "analyze"}],
    "dev-toolkit|W|migration-readiness": [{"rule": "R3", "dest": "research", "stage": "analyze"}],
    "dev-toolkit|W|onboard-pack": [{"rule": "R2", "dest": "data-db", "r2": "data"}],
    "sdlc|S|issue-review": [{"rule": "R3", "dest": "review", "stage": "review"}],
}
# Rows whose own (winning) R3 candidate carries primary:true because another R3 stage competes (D-T-12).
SESSION_PRIMARY = {"sdlc|S|issue-review"}

# R9 placement of non-element assets (analysis 3.4). Anything not listed stays with its plugin.
RULES_PAYLOAD_DEST = (
    ("rules-payload/common/security.md", "security",
     "R9: rule payload placed per file by R2 (security object)"),
    ("rules-payload/java/*", "lang-toolkit",
     "R9: rule payload placed per file by R4 (java stack)"),
    ("rules-payload/README.md", "security",
     "R9: payload README is split into a README per receiving plugin; the security copy keeps this key"),
)


# Non-element assets a bundle deletes (design 2.9); the row's `removed` tells `verify` they are expected nowhere after.
NONELEM_REMOVED = {
    "dev-toolkit|docs|workflows/README.md": "B5",
}

# Non-element assets a bundle creates (design 2.9); the row's `added` declares them to `check_taxonomy preserve`.
NONELEM_ADDED = {
    "agentic|notice|THIRD_PARTY_NOTICES.md": "B2",
    "data-db|docs|workflows/README.md": "B2",
    "lang-toolkit|rules-payload|rules-payload/README.md": "B2",
    "arch|docs|workflows/README.md": "B3",
    "arch|notice|ATTRIBUTION.md": "B3",
    "docs|notice|ATTRIBUTION.md": "B3",
    "research|docs|workflows/README.md": "B3",
    "research|notice|ATTRIBUTION.md": "B3",
    "build|notice|ATTRIBUTION.md": "B4",
    "qa|docs|workflows/README.md": "B4",
    "review|docs|workflows/README.md": "B4",
    "review|notice|ATTRIBUTION.md": "B4",
}


class InputError(Exception):
    pass


def key_of(row):
    return f"{row['current']}|{row['kind']}|{row['name']}"


def sort_key(row):
    k = row["kind"]
    return (row["current"], KIND_ORDER.index(k) if k in KIND_ORDER else len(KIND_ORDER), row["name"])


# ---- analysis parsing ----------------------------------------------------------------------------------------------

def section(text, number):
    """Body of the `### <number> ` section up to the next `###`/`##` heading."""
    m = re.search(r"^### " + re.escape(number) + r" .*$", text, re.M)
    if not m:
        raise InputError(f"analysis section {number} not found")
    rest = text[m.end():]
    end = re.search(r"^#{2,3} ", rest, re.M)
    return rest[:end.start()] if end else rest


def parse_32(body):
    rows = []
    for line in body.splitlines():
        if not re.match(r"^\| [0-9]+ \|", line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 8:
            raise InputError(f"3.2 row has {len(cells)} cells: {line[:80]}")
        num, current, kind, name, proposed, rule, reason, tags = cells[:8]
        proposed = proposed.replace("*", "").strip()
        rows.append({
            "num": int(num), "current": current, "kind": kind, "name": name, "proposed": proposed,
            "ruleId": rule, "reason": reason,
            "tags": [t for t in re.split(r"[,\s]+", tags) if t],
        })
    return rows


ENTRY_RE = re.compile(r"([\w*-]+(?:, [\w*-]+)*) " + ARROW + r" ([a-z][\w-]*)")


def parse_33(body):
    """[{names, dest, win, lose[], tag}] from the 3.3 bullets. An entry without its own parentheses takes the rules
    of the next entry of the same bullet that has them ("a -> x, b -> y(R6)")."""
    out = []
    for line in body.splitlines():
        if not line.startswith("- "):
            continue
        ms = list(ENTRY_RE.finditer(line))
        entries = []
        for i, m in enumerate(ms):
            tail = line[m.end(): ms[i + 1].start() if i + 1 < len(ms) else len(line)]
            pm = re.match(r"[^(.,]*\(([^)]*)\)", tail)
            tm = re.search(r"\btag ([a-z][\w-]*)", tail)
            entries.append({"names": m.group(1).split(", "), "dest": m.group(2),
                            "paren": pm.group(1) if pm else None, "tag": tm.group(1) if tm else None})
        for i, e in enumerate(entries):
            paren = e["paren"]
            j = i
            while paren is None and j + 1 < len(entries):
                j += 1
                paren = entries[j]["paren"]
            if paren is None:
                raise InputError(f"3.3 entry without rule: {' '.join(e['names'])}")
            parts = paren.split(">")
            win = re.search(r"R[0-9]", parts[0])
            if not win:
                raise InputError(f"3.3 entry without winning rule: {paren}")
            lose = []
            for p in parts[1:]:
                r = re.search(r"R[0-9]", p)
                lose.append(r.group(0) if r else win.group(0))
            out.append({"names": e["names"], "dest": e["dest"], "win": win.group(0), "lose": lose, "tag": e["tag"]})
    return out


# ---- rule helpers --------------------------------------------------------------------------------------------------

class Consts:
    def __init__(self, tax):
        self.rule_order = tax["ruleOrder"].split(">")
        self.r2_order = list(tax["r2Order"])
        self.stage_of = {p: s for s, p in tax.get("stagePlugins", {}).items()}
        self.r2_of = {}
        for cat, plugins in tax.get("r2Plugins", {}).items():
            for p in plugins:
                self.r2_of[p] = cat
        self.stack_plugin = {}
        for pname, pdef in tax["plugins"].items():
            for st in pdef.get("stacks", []):
                self.stack_plugin[st] = pname
        self.keyword_plugins = {}
        for st, words in tax["stackKeywords"].items():
            for w in words:
                self.keyword_plugins.setdefault(w, set()).add(self.stack_plugin.get(st))


def decide(cands, c):
    """Destination chosen by the rule priority (ruleOrder, then r2Order for R2, then primary for split R3)."""
    ranked = [x for x in cands if x["rule"] in c.rule_order]
    if not ranked:
        raise ValueError("no ranked candidate")
    best = min(c.rule_order.index(x["rule"]) for x in ranked)
    top = [x for x in ranked if c.rule_order.index(x["rule"]) == best]
    if top[0]["rule"] == "R2":
        rank = lambda x: c.r2_order.index(x["r2"]) if x.get("r2") in c.r2_order else len(c.r2_order)
        r = min(rank(x) for x in top)
        top = [x for x in top if rank(x) == r]
    dests = sorted({x["dest"] for x in top})
    if len(dests) == 1:
        return dests[0]
    prim = [x for x in top if x.get("primary")]
    if len(prim) == 1:
        return prim[0]["dest"]
    raise ValueError("ambiguous: " + ",".join(dests))


def own_candidate(row, c):
    cand = {"rule": row["ruleId"], "dest": row["proposed"]}
    if row["ruleId"] == "R2":
        cand["r2"] = c.r2_of.get(row["proposed"])
    elif row["ruleId"] == "R3":
        cand["stage"] = c.stage_of.get(row["proposed"])
    return cand


def loser_from_tag(tag, rule, row, c):
    """Losing candidate for one tag, or None when the tag names no plugin the rule could pick."""
    if tag in OBJECT_TAGS:
        dest, cat = OBJECT_TAGS[tag]
        if rule in (None, "R2"):
            return {"rule": "R2", "dest": dest, "r2": cat}
        return None
    if tag in ROLE_TAGS:
        r = rule or ("R7" if row["kind"] == "A" else "R3")
        if r == "R3":
            return {"rule": "R3", "dest": tag, "stage": c.stage_of.get(tag)}
        if r == "R7":
            return {"rule": "R7", "dest": tag}
    return None


def keyword_decides(row, c):
    """True when a stack keyword in the name points at exactly the row's destination (mechanical R4)."""
    hits = set()
    for tok in row["name"].split("-"):
        hits |= c.keyword_plugins.get(tok, set())
    return hits == {row["proposed"]}


def rule_clause(row, c):
    """Rule sentence appended to a 3.2 judge reason shorter than MIN_JUDGE_REASON (AC-004-3)."""
    dest, rule = row["proposed"], row["ruleId"]
    if rule == "R3":
        return f"; R3 stage rule: {c.stage_of.get(dest, dest)} work belongs to {dest}"
    if rule == "R2":
        return f"; R2 object rule: the {c.r2_of.get(dest, dest)} object belongs to {dest}"
    if rule == "R6":
        return f"; R6 orchestrator rule: placed by its final output in {dest}"
    return f"; R7 agent rule: the agent follows its own role, {dest}"


def _clean(cand):
    return {k: v for k, v in cand.items() if v is not None}


# ---- build ---------------------------------------------------------------------------------------------------------

def load_scanner(root):
    sys.path.insert(0, str(Path(root) / "plugins" / "core" / "scripts"))
    try:
        import act_elements
    except ImportError as e:
        raise InputError(f"cannot import act_elements: {e}")
    return act_elements


def scan_inventory(root):
    act_elements = load_scanner(root)
    pdir = Path(root) / "plugins"
    inv = []
    for name in sorted(os.listdir(pdir)):
        if (pdir / name).is_dir():
            inv.extend(act_elements.scan_plugin_dir(str(pdir / name), name))
    return inv


def nonelem_row(e, element_dest):
    plugin, kind, name = e["plugin"], e["kind"], e["name"]
    row = {"current": plugin, "kind": kind, "name": name, "proposed": plugin, "ruleId": "R9", "reason": ""}
    if kind == "rules-payload":
        for pat, dest, why in (RULES_PAYLOAD_DEST if plugin == "dev-toolkit" else ()):
            if fnmatch.fnmatchcase(name, pat):
                row["proposed"], row["reason"] = dest, why
                break
        else:
            row["reason"] = ("R9: lang-toolkit part of the split payload README (design 2.9); stays with lang-toolkit"
                             if (plugin, name) == ("lang-toolkit", "rules-payload/README.md") else
                             "R9: rule payload file not listed in analysis 3.4; stays with its plugin")
    elif kind in ("hooks", "settings-payload"):
        row["reason"] = f"R9: {kind} asset follows R0; harness paths are fixed to {plugin}"
    elif kind == "notice":
        row["reason"] = "R9: each plugin keeps its notice file; moved elements carry their entries (REQ-010)"
    elif kind == "docs" and name.startswith("skills/"):
        skill = name.split("/")[1]
        owner = element_dest.get(f"{plugin}|S|{skill}")
        if owner is None:
            row["reason"] = f"R9: document of skill {skill}, which has no mapping row; stays with {plugin}"
        else:
            row["proposed"] = owner["proposed"]
            row["reason"] = f"R9: document of skill {skill}; follows that skill ({owner['ruleId']}) to {owner['proposed']}"
    elif kind == "docs" and name == "workflows/README.md" and plugin == "dev-toolkit":   # the shell (B5)
        row["reason"] = ("R9: split into generated per-plugin workflows/README.md files (REQ-037); "
                         "the original stays until the shell is emptied")
    elif kind == "docs" and name == "workflows/README.md":
        row["reason"] = f"R9: generated workflow table of {plugin} (REQ-037); stays with {plugin}"
    elif kind == "docs" and name.startswith("docs/"):
        row["reason"] = f"R9: role document of {plugin}; moves with the plugin, not with an element"
    else:
        row["reason"] = f"R9: plugin-level document of {plugin}; each plugin keeps its own (REQ-030)"
    row["tags"] = []
    if f"{plugin}|{kind}|{name}" in NONELEM_ADDED:
        row["added"] = NONELEM_ADDED[f"{plugin}|{kind}|{name}"]
    if f"{plugin}|{kind}|{name}" in NONELEM_REMOVED:
        row["removed"] = NONELEM_REMOVED[f"{plugin}|{kind}|{name}"]
    return row


def build(analysis_text, tax, inventory):
    c = Consts(tax)
    errors, session, drops = [], [], []
    rows32 = parse_32(section(analysis_text, "3.2"))
    if len(rows32) != ELEMENT_COUNT:
        errors.append(f"ERROR count-32 3.2 table has {len(rows32)} rows, expected {ELEMENT_COUNT}")
    for r in rows32:
        if r["ruleId"] not in ALL_RULES:
            errors.append(f"ERROR rule-id {key_of(r)} {r['ruleId']}")
        if not r["reason"]:
            errors.append(f"ERROR reason-empty {key_of(r)}")

    by_name = {}
    for r in rows32:
        by_name.setdefault(r["name"], []).append(r)

    # 3.3 boundary verdicts -> {key: entry}
    border = {}
    for e in parse_33(section(analysis_text, "3.3")):
        for n in e["names"]:
            hits = [r for nm, rs in by_name.items() if fnmatch.fnmatchcase(nm, n) for r in rs] if "*" in n \
                else by_name.get(n, [])
            if not hits or ("*" not in n and len(hits) != 1):
                errors.append(f"ERROR border-name {n} matches {len(hits)} rows of 3.2")
                continue
            for r in hits:
                if r["proposed"] != e["dest"]:
                    errors.append(f"ERROR border-dest {key_of(r)} 3.3={e['dest']} 3.2={r['proposed']}")
                if r["ruleId"] != e["win"]:
                    errors.append(f"ERROR border-rule {key_of(r)} 3.3={e['win']} 3.2={r['ruleId']}")
                border[key_of(r)] = e

    rows = []
    for r in rows32:
        k = key_of(r)
        row = {key: r[key] for key in ("current", "kind", "name", "proposed", "ruleId", "reason", "tags")}
        needs = r["ruleId"] in JUDGE_RULES or (r["ruleId"] == "R4" and (k in border or not keyword_decides(r, c)))
        if needs:
            own = own_candidate(r, c)
            if k in SESSION_PRIMARY:
                own["primary"] = True
            cands = [own]
            proposals = []
            e = border.get(k)
            if e and e["lose"]:
                tags = [e["tag"]] if e["tag"] else r["tags"]
                for rule in e["lose"]:
                    got = [x for x in (loser_from_tag(t, rule, r, c) for t in tags) if x]
                    if not got:
                        errors.append(f"ERROR border-loser {k} no tag gives a {rule} destination")
                    proposals.extend(got)
            else:
                proposals.extend(x for x in (loser_from_tag(t, None, r, c) for t in r["tags"]) if x)
            proposals.extend(SESSION_EXTRA.get(k, []))
            for p in proposals:
                p = _clean(p)
                if p["dest"] == r["proposed"] or any(p["rule"] == x["rule"] and p["dest"] == x["dest"] for x in cands):
                    continue
                try:
                    keeps = decide(cands + [p], c) == r["proposed"]
                except ValueError:
                    keeps = False
                if keeps:
                    cands.append(p)
                else:
                    drops.append(f"DROP {k} {p['rule']}:{p['dest']} would change the decision")
            row["candidates"] = [_clean(x) for x in cands]
            try:
                got = decide(row["candidates"], c)
                if got != r["proposed"]:
                    errors.append(f"ERROR decide {k} candidates pick {got}, table says {r['proposed']}")
            except ValueError as ex:
                errors.append(f"ERROR decide {k} {ex}")
            if k not in border:
                session.append(f"SESSION {k} " + " ".join(f"{x['rule']}:{x['dest']}" for x in row["candidates"]))
        if r["ruleId"] in JUDGE_RULES and len(r["reason"]) < MIN_JUDGE_REASON:
            row["reason"] = r["reason"] + rule_clause(r, c)
        if r["ruleId"] in JUDGE_RULES and len(row["reason"]) < MIN_JUDGE_REASON:
            errors.append(f"ERROR reason-short {k} {len(row['reason'])} chars")
        rows.append(row)

    seen = {key_of(r) for r in rows}
    for a in ADDENDUM:
        if key_of(a) in seen:
            errors.append(f"ERROR addendum-dup {key_of(a)}")
            continue
        rows.append({key: a[key] for key in ("current", "kind", "name", "proposed", "ruleId", "reason", "tags",
                                             "candidates", "adr") if key in a})
        seen.add(key_of(a))

    element_dest = {key_of(r): r for r in rows}
    inv_elem = {f"{e['plugin']}|{KIND_LETTER[e['kind']]}|{e['name']}" for e in inventory if e["kind"] in KIND_LETTER}
    for k in sorted(inv_elem - seen):
        errors.append(f"ERROR inv-extra {k} is in the inventory but in neither 3.2 nor the addendum")
    for k in sorted(seen - inv_elem):
        errors.append(f"ERROR inv-missing {k} is mapped but not in the inventory")

    nonelem = [nonelem_row(e, element_dest) for e in inventory if e["kind"] not in KIND_LETTER]
    rows.extend(nonelem)
    rows.sort(key=sort_key)
    stats = {"rows": len(rows), "elements": len(rows32), "addendum": len(ADDENDUM), "nonelem": len(nonelem),
             "session": len(session)}
    return {"version": 1, "rows": rows}, stats, errors, session, drops


def dumps(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build docs/taxonomy/mapping.json (D-T-P8)")
    ap.add_argument("--analysis", default=DEFAULT_ANALYSIS)
    ap.add_argument("--taxonomy", default=DEFAULT_TAXONOMY)
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--check", action="store_true", help="compare with --out instead of writing")
    ap.add_argument("--quiet", action="store_true", help="omit SESSION and DROP lines")
    args = ap.parse_args(argv)
    root = Path(args.root)
    resolve = lambda p: Path(p) if Path(p).is_absolute() else root / p
    try:
        with open(resolve(args.analysis), encoding="utf-8") as f:
            text = f.read()
        with open(resolve(args.taxonomy), encoding="utf-8") as f:
            tax = json.load(f)
        inventory = scan_inventory(root)
        obj, stats, errors, session, drops = build(text, tax, inventory)
    except OSError as e:  # file name only: no absolute paths in the output (design 2.4)
        print(f"ERROR input cannot read {Path(e.filename).name if e.filename else '?'}: {e.strerror}")
        print("[mapbuild] rows=0 elements=0 addendum=0 nonelem=0 session=0 errors=1")
        return 2
    except (ValueError, KeyError, InputError) as e:
        print(f"ERROR input {e}")
        print("[mapbuild] rows=0 elements=0 addendum=0 nonelem=0 session=0 errors=1")
        return 2
    if not args.quiet:
        for line in session + drops:
            print(line)
    for line in errors:
        print(line)
    out = resolve(args.out)
    text_out = dumps(obj)
    status = 1 if errors else 0
    if args.check:
        try:
            with open(out, encoding="utf-8", newline="") as f:
                current = f.read()
        except OSError:
            current = None
        if current != text_out:
            print(f"ERROR stale {args.out} differs from the build")
            status = 1
    elif not errors:
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(text_out)
    print(f"[mapbuild] rows={stats['rows']} elements={stats['elements']} addendum={stats['addendum']} "
          f"nonelem={stats['nonelem']} session={stats['session']} errors={len(errors)}")
    return status


if __name__ == "__main__":
    sys.exit(main())
