#!/usr/bin/env python
"""Taxonomy design check (TC-32): compare the content of the design document and state.json, not row counts.

Checks (names are stable; --only / --skip take them)
  design.mapping   section 1.3 mapping table: D-2c-P #1, #3 and D-2d-P #8, #9 are one row each and map to the four
                   distinct field values kind:"gate", kind:"spike", kind:"manual", executor:"session" (AC-017-3).
  design.cross     section 3.4 cross table has the six taxonomy/Phase 3 pairs (AC-028-1).
  design.musthave  section 3.3: M1..M6 each have a row, and every REQ id of the row exists in the 3.1 table (AC-035-1).
  design.hitl      section 1.3 holds the AC-028-4 verdict sentence verbatim.
  design.quality   state.json quality.design == "high" (Q15). A missing key means "strict" (AC-035-2).
  design.clean     HEAD is state.json baseRef and `git status --short -- plugins scripts docs .claude-plugin
                   README.md CHANGELOG.md` is empty, this script itself excepted (AC-021-6, D-T-P9). It is a
                   point-in-time check for B0-00 (before any B0 edit); skip it on later runs.
  design.patches   section 9 holds D-T-P1..P8, and 02-tasks.json dependsOn includes the D-T-P1 "fixed" prerequisites
                   and the D-T-P8 prerequisite of B0-07 (B0-00).

Usage
  python scripts/tax_design_check.py --doc .sdlc/act-plugin-taxonomy/02-design.md \
      --state .sdlc/act-plugin-taxonomy/state.json [--tasks FILE] [--only NAME ...] [--skip NAME ...]
  --tasks defaults to 02-tasks.json next to --doc.
Output: `PASS <check>` or `ERROR <check> <detail>` per check; last line always
`[design] checks=<n> failed=<k>`.
Exit: 0 all pass, 1 any check failed, 2 configuration error (missing file, bad JSON, unknown check name).
"""
import argparse, json, re, subprocess, sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]
SELF_REL = "scripts/tax_design_check.py"
CLEAN_PATHS = ["plugins", "scripts", "docs", ".claude-plugin", "README.md", "CHANGELOG.md"]

# AC-017-3: patch item -> expected field value (design 1.3, ADR-T8)
MAPPING_EXPECT = (
    (r"D-2c-P\s*#1\b", 'kind:"gate"'),
    (r"D-2c-P\s*#3\b", 'kind:"spike"'),
    (r"D-2d-P\s*#8\b", 'kind:"manual"'),
    (r"D-2d-P\s*#9\b", 'executor:"session"'),
)
FIELD_RE = re.compile(r'(kind|executor)\s*:\s*"([a-z]+)"')
KIND_ENUM = {"gate", "spike", "manual", "edit"}
EXECUTOR_ENUM = {"session", "workflow"}

# AC-028-4 verdict sentence (design 1.3)
HITL_SENTENCE = ("Different documents: hitl-gate.md defines the question format; "
                 "The two gates defines when to stop.")

# AC-028-1: (left cell token, required REQ ids in the Phase 3 cell). Hangul tokens are escaped so this file stays ASCII.
CROSS_PAIRS = (
    ("REQ-012", {"REQ-038"}),
    ("REQ-014", {"REQ-039", "REQ-040"}),
    ("orch \uac8c\uc774\ud2b8", {"REQ-041"}),          # orch gate
    ("\ud68c\uace0", {"REQ-042"}),                      # retro
    ("3.2", {"REQ-052"}),
    ("3.6", {"REQ-061"}),
)

# AC-035-1: M1..M6 and the REQ ids the analysis names explicitly for some of them
MUSTHAVE_IDS = ("M1", "M2", "M3", "M4", "M5", "M6")
MUSTHAVE_REQUIRED = {"M3": {"REQ-008", "REQ-032", "REQ-036"}, "M5": {"REQ-016", "REQ-017", "REQ-018"},
                     "M6": {"REQ-021"}}

PATCH_IDS = tuple("D-T-P%d" % i for i in range(1, 9))

CHECKS = ("design.mapping", "design.cross", "design.musthave", "design.hitl", "design.quality", "design.clean",
          "design.patches")


class ConfigError(Exception):
    """Configuration error: exit 2."""


# ---------------------------------------------------------------- parsing helpers

def section(text, number):
    """Body of the markdown section whose heading starts with `number` (e.g. "1.3", "9."), up to the next heading of
    the same or higher level. Empty string when absent."""
    lines = text.splitlines()
    start, level = None, 0
    pat = re.compile(r"^(#{1,6})\s+" + re.escape(number) + r"(\s|$)")
    for i, ln in enumerate(lines):
        m = pat.match(ln)
        if m:
            start, level = i + 1, len(m.group(1))
            break
    if start is None:
        return ""
    end = len(lines)
    for j in range(start, len(lines)):
        m = re.match(r"^(#{1,6})\s", lines[j])
        if m and len(m.group(1)) <= level:
            end = j
            break
    return "\n".join(lines[start:end])


def table_rows(body):
    """Data rows of every markdown table in `body`, as lists of stripped cells (header and separator rows dropped)."""
    rows, prev_table = [], False
    for ln in body.splitlines():
        s = ln.strip()
        if not s.startswith("|"):
            prev_table = False
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if all(re.fullmatch(r":?-{3,}:?", c) for c in cells if c):
            continue
        if not prev_table:          # first row of a table is the header
            prev_table = True
            continue
        rows.append(cells)
    return rows


def expand_reqs(cell):
    """REQ ids in a cell, expanding `REQ-001·002·004`, `REQ-015~018` and `REQ-015~REQ-018`."""
    out = set()
    for m in re.finditer(r"REQ-(\d{3})((?:\s*[\u00b7,~]\s*(?:REQ-)?\d{3})*)", cell):
        cur = int(m.group(1))
        out.add(cur)
        for sep, num in re.findall(r"([\u00b7,~])\s*(?:REQ-)?(\d{3})", m.group(2)):
            n = int(num)
            if sep == "~":
                out.update(range(cur, n + 1))
            else:
                out.add(n)
            cur = n
    return {"REQ-%03d" % n for n in out}


def task_ids(cell):
    """Task ids in a cell, expanding shorthand `B0-14, 17, 18` to B0-14, B0-17, B0-18."""
    ids, prefix = [], None
    for tok in re.findall(r"B\d+[a-e]?-\d+|\b\d{2}\b", cell):
        if tok.startswith("B"):
            prefix = tok.split("-")[0]
            ids.append(tok)
        elif prefix:
            ids.append("%s-%s" % (prefix, tok))
    return ids


def _git(args, cwd):
    try:
        p = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if p.returncode != 0:
        return None
    return p.stdout.decode("utf-8", "replace")


# ---------------------------------------------------------------- checks (each returns a list of problems)

def check_mapping(ctx):
    body = section(ctx["doc"], "1.3")
    rows = table_rows(body)
    probs, values = [], []
    for pat, want in MAPPING_EXPECT:
        hits = [r for r in rows if r and re.search(pat, r[0])]
        label = re.sub(r"\\s\*|\\b", " ", pat).replace("  ", " ").strip()
        if len(hits) != 1:
            probs.append("%s rows=%d (want 1)" % (label, len(hits)))
            continue
        fields = FIELD_RE.findall(" ".join(hits[0][1:2])) if len(hits[0]) > 1 else []
        if len(fields) != 1:
            probs.append("%s field values=%d (want 1)" % (label, len(fields)))
            continue
        got = '%s:"%s"' % fields[0]
        values.append(got)
        if got != want:
            probs.append("%s -> %s (want %s)" % (label, got, want))
        key, val = fields[0]
        if (key == "kind" and val not in KIND_ENUM) or (key == "executor" and val not in EXECUTOR_ENUM):
            probs.append("%s value %s outside tasks.v1 enum" % (label, got))
    if len(values) == 4 and len(set(values)) != 4:
        probs.append("field values not distinct: %s" % values)
    return probs


def check_cross(ctx):
    rows = table_rows(section(ctx["doc"], "3.4"))
    probs = []
    for left, need in CROSS_PAIRS:
        ok = any(len(r) >= 2 and left in r[0] and need <= expand_reqs(r[1]) for r in rows)
        if not ok:
            probs.append("pair missing: (%s, %s)" % (left.encode("unicode_escape").decode("ascii")
                                                    if not left.isascii() else left, "+".join(sorted(need))))
    return probs


def check_musthave(ctx):
    trace = {r[0] for r in table_rows(section(ctx["doc"], "3.1")) if r}
    trace_ids = set()
    for c in trace:
        trace_ids |= expand_reqs(c)
    rows = table_rows(section(ctx["doc"], "3.3"))
    probs = []
    for mid in MUSTHAVE_IDS:
        hits = [r for r in rows if len(r) >= 2 and re.match(re.escape(mid) + r"\b", r[0])]
        if not hits:
            probs.append("%s row missing" % mid)
            continue
        reqs = set()
        for r in hits:
            reqs |= expand_reqs(r[1])
        if not reqs:
            probs.append("%s has no REQ id" % mid)
        missing = sorted(reqs - trace_ids)
        if missing:
            probs.append("%s REQ not in 3.1: %s" % (mid, ",".join(missing)))
        lacking = sorted(MUSTHAVE_REQUIRED.get(mid, set()) - reqs)
        if lacking:
            probs.append("%s lacks required %s" % (mid, ",".join(lacking)))
    return probs


def check_hitl(ctx):
    return [] if HITL_SENTENCE in section(ctx["doc"], "1.3") else ["AC-028-4 sentence not found in 1.3"]


def check_quality(ctx):
    q = ctx["state"].get("quality")
    got = q.get("design") if isinstance(q, dict) else None
    level = got if got else "strict"
    return [] if level == "high" else ["quality.design=%s (want high%s)" % (level, ", key missing" if not got else "")]


def check_clean(ctx):
    repo = ctx["repo"]
    base = ctx["state"].get("baseRef")
    if not base:
        return ["state.json baseRef missing"]
    head = _git(["rev-parse", "HEAD"], repo)
    want = _git(["rev-parse", "--verify", base + "^{commit}"], repo)
    if head is None or want is None:
        return ["git rev-parse failed (HEAD or %s)" % base]
    probs = []
    if head.strip() != want.strip():
        probs.append("HEAD %s != baseRef %s" % (head.strip()[:7], base))
    out = _git(["status", "--short", "--"] + CLEAN_PATHS, repo)
    if out is None:
        return probs + ["git status failed"]
    lines = [ln for ln in out.splitlines() if ln.strip() and ln[3:].strip().strip('"') != SELF_REL]
    if lines:
        probs.append("git status lines=%d: %s" % (len(lines), "; ".join(lines[:5])))
    return probs


def check_patches(ctx):
    body = section(ctx["doc"], "9.")
    probs = ["%s missing in section 9" % p for p in PATCH_IDS if not re.search(r"\*\*" + re.escape(p) + r"\b", body)]
    tasks = ctx["tasks"]
    if tasks is None:
        return probs + ["tasks file not loaded"]
    deps = {t.get("id"): set(t.get("dependsOn") or []) for t in tasks}
    # D-T-P1 table: | TASK ... | original | + added | wave | reason |
    p1 = re.search(r"\*\*D-T-P1\b(.*?)(?=\*\*D-T-P2\b|\Z)", body, re.S)
    rows = table_rows(p1.group(1)) if p1 else []
    if not rows:
        probs.append("D-T-P1 table not found")
    for r in rows:
        if len(r) < 3:
            continue
        tid = task_ids(r[0])
        if not tid:
            continue
        key = "TASK-" + tid[0]
        need = {"TASK-" + x for x in task_ids(r[1]) + task_ids(r[2])}
        if key not in deps:
            probs.append("%s not in tasks file" % key)
            continue
        lack = sorted(need - deps[key])
        if lack:
            probs.append("%s dependsOn lacks %s" % (key, ",".join(lack)))
    if "TASK-B0-00" not in deps.get("TASK-B0-07", set()):
        probs.append("TASK-B0-07 dependsOn lacks TASK-B0-00 (D-T-P8)")
    return probs


RUNNERS = {
    "design.mapping": check_mapping,
    "design.cross": check_cross,
    "design.musthave": check_musthave,
    "design.hitl": check_hitl,
    "design.quality": check_quality,
    "design.clean": check_clean,
    "design.patches": check_patches,
}


# ---------------------------------------------------------------- entry

def _load_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except OSError as e:
        raise ConfigError("cannot read %s: %s" % (path, e))
    except ValueError as e:
        raise ConfigError("bad JSON in %s: %s" % (path, e))


def build_ctx(args):
    doc = Path(args.doc)
    try:
        with open(doc, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        raise ConfigError("cannot read %s: %s" % (doc, e))
    state = _load_json(args.state)
    if not isinstance(state, dict):
        raise ConfigError("state.json is not an object")
    tasks_path = Path(args.tasks) if args.tasks else doc.with_name("02-tasks.json")
    tasks = None
    if tasks_path.exists():
        data = _load_json(tasks_path)
        tasks = data.get("tasks") if isinstance(data, dict) else data
        if not isinstance(tasks, list):
            raise ConfigError("tasks file has no task list: %s" % tasks_path)
    return {"doc": text, "state": state, "tasks": tasks, "repo": str(Path(args.repo).resolve())}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Taxonomy design check (TC-32)")
    ap.add_argument("--doc", required=True, help="design document (02-design.md)")
    ap.add_argument("--state", required=True, help="state.json of the slug")
    ap.add_argument("--tasks", help="02-tasks.json (default: next to --doc)")
    ap.add_argument("--repo", default=str(ROOT), help="repository root for design.clean (default: this repo)")
    ap.add_argument("--only", nargs="+", default=[], metavar="NAME")
    ap.add_argument("--skip", nargs="+", default=[], metavar="NAME")
    args = ap.parse_args(argv)
    try:
        for n in args.only + args.skip:
            if n not in RUNNERS:
                raise ConfigError("unknown check %s (known: %s)" % (n, ", ".join(CHECKS)))
        ctx = build_ctx(args)
    except ConfigError as e:
        print("CONFIG %s" % e)
        print("[design] checks=0 failed=0")
        return 2
    names = [n for n in CHECKS if (not args.only or n in args.only) and n not in args.skip]
    if not names:                                     # --only/--skip removed every check: never an empty pass
        print("CONFIG no check selected (--only %s --skip %s)" % (" ".join(args.only) or "-", " ".join(args.skip) or "-"))
        print("[design] checks=0 failed=0")
        return 2
    failed = 0
    for n in names:
        probs = RUNNERS[n](ctx)
        if probs:
            failed += 1
            for p in probs:
                print("ERROR %s %s" % (n, p))
        else:
            print("PASS %s" % n)
    print("[design] checks=%d failed=%d" % (len(names), failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
