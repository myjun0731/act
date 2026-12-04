#!/usr/bin/env python
"""Bundle stage of the taxonomy rollout and the expected values of bundle-dependent cases (D-T-P3, TASK-B0-12).

docs/taxonomy/stage.json = {"bundle": "B<n>"} names the bundle that last passed its gate or is running its gate now.
Only gate tasks (-90, step 0) change it. A case whose truth depends on the bundle is a pyfunc case that reads the stage
and compares against EXPECT_BY_STAGE: early bundles assert "not changed yet" (e.g. before B5 dev-toolkit still has a
skills directory). No case is skipped and none passes unconditionally.

EXPECT_BY_STAGE: case id -> list of (first bundle, last bundle or None = open end, expected value). The spans of one
case must cover BUNDLES without gap or overlap (table_problems checks it).

Pure helpers: bundle_index, in_span, expect_for. I/O: read_stage (stage.json), last_trailer (git log), moved_now
(inventory scan via taxcheck_map). Case entry points (pyfunc): check_consistent, check_moved, check_table.
Standard library only; every open() uses encoding="utf-8".
"""
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGE_FILE = "docs/taxonomy/stage.json"
TRAILER = "Taxonomy-Bundle"
TRAILER_RE = re.compile(r"^" + TRAILER + r":[ \t]*(\S+)[ \t]*$", re.M)
LOG_DEPTH = 500

BUNDLES = ("B0", "B1", "B2", "B3", "B4", "B5", "B6a", "B6b", "B6c", "B6d", "B6e")

# case id -> [(first, last|None, expected)]. Values follow design 2.9 (moves), 2.10 (sdlc dependencies) and 5 (B5 shell).
EXPECT_BY_STAGE = {
    # element rows of mapping.json found at their proposed plugin (moved so far): B2 38, B3 27, B4 34 (AC-021-5)
    "tax.stage.moved": [("B0", "B1", 0), ("B2", "B2", 38), ("B3", "B3", 65), ("B4", None, 99)],
    # dev-toolkit keeps its element directories until the B5 shell step (AC-008-3)
    "tax.meta.shell": [("B0", "B4", {"elementDirs": True}), ("B5", None, {"elementDirs": False})],
    # sdlc optionalDependencies count and the hard dependency on dev-toolkit (2.10, AC-011-4, AC-102-1)
    "tax.meta.sdlcdeps": [("B0", "B1", {"optional": 0, "hardDevToolkit": True}),
                          ("B2", "B2", {"optional": 5, "hardDevToolkit": True}),
                          ("B3", "B3", {"optional": 8, "hardDevToolkit": True}),
                          ("B4", "B4", {"optional": 11, "hardDevToolkit": True}),
                          ("B5", None, {"optional": 11, "hardDevToolkit": False})],
    # CHANGELOG 3.0.0 breaking-change section exists from the B5 gate (AC-008-2)
    "tax.docs.changelog.breaking": [("B0", "B4", False), ("B5", None, True)],
    # allinone cost: only the baseline exists before B5-08 measures (AC-007-4)
    "tax.cost.allinone": [("B0", "B4", "baseline-only"), ("B5", None, "measured")],
    # coupled leaves declared as dependencies: the leaves move in B2..B4, so the declared set grows with them (AC-005-3)
    "tax.refs.coupled": [("B0", "B1", "same-plugin"), ("B2", "B3", "partial"), ("B4", None, "declared")],
    # residue of old `<plugin>:<moved element>` tokens: zero for every bundle whose rewrite ran (AC-009-1)
    "tax.docs.residue.repo": [("B0", "B1", []), ("B2", "B2", ["B2"]), ("B3", "B3", ["B2", "B3"]),
                              ("B4", None, ["B2", "B3", "B4"])],
}


class StageError(ValueError):
    pass


# ---- pure ----------------------------------------------------------------------------------------------------------

def bundle_index(bundle):
    if bundle not in BUNDLES:
        raise StageError(f"unknown bundle {bundle!r}")
    return BUNDLES.index(bundle)


def in_span(stage, first, last):
    i = bundle_index(stage)
    return bundle_index(first) <= i and (last is None or i <= bundle_index(last))


def expect_for(case_id, stage, table=None):
    """Expected value of case_id at stage. StageError when the case is unknown or no span holds the stage."""
    spans = (table or EXPECT_BY_STAGE).get(case_id)
    if spans is None:
        raise StageError(f"no stage table for {case_id}")
    for first, last, value in spans:
        if in_span(stage, first, last):
            return value
    raise StageError(f"{case_id}: no span holds {stage}")


def table_problems(table=None):
    """Spans of every case must cover BUNDLES once, in order, without gap or overlap."""
    out = []
    for cid, spans in sorted((table or EXPECT_BY_STAGE).items()):
        nxt = 0
        for first, last, _ in spans:
            try:
                a = bundle_index(first)
                b = len(BUNDLES) - 1 if last is None else bundle_index(last)
            except StageError as e:
                out.append(f"{cid}: {e}")
                break
            if a != nxt or b < a:
                out.append(f"{cid}: span {first}..{last or 'end'} does not start at {BUNDLES[nxt] if nxt < len(BUNDLES) else 'end'}")
                break
            nxt = b + 1
        else:
            if nxt != len(BUNDLES):
                out.append(f"{cid}: spans end before {BUNDLES[-1]}")
    return out


def allowed_stages(trailer):
    """stage.json may equal the last gate trailer or be the next bundle (its gate is running). No trailer: B0."""
    if trailer is None:
        return [BUNDLES[0]]
    i = bundle_index(trailer)
    return list(BUNDLES[i:i + 2])


# ---- I/O -----------------------------------------------------------------------------------------------------------

def _root(root):
    return Path(root) if root else ROOT


def read_stage(root=None):
    path = _root(root) / STAGE_FILE
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise StageError(f"cannot read {STAGE_FILE}: {e}")
    if not isinstance(data, dict) or set(data) != {"bundle"}:
        raise StageError(f"{STAGE_FILE} must be exactly {{\"bundle\": \"B<n>\"}}")
    bundle_index(data["bundle"])
    return data["bundle"]


def last_trailer(root=None):
    """Value of the newest `Taxonomy-Bundle:` trailer in the last LOG_DEPTH commits (None when there is none)."""
    p = subprocess.run(["git", "-C", str(_root(root)), "log", f"-n{LOG_DEPTH}", "--format=%B%x00"],
                       capture_output=True)
    if p.returncode != 0:
        raise StageError("git log failed: " + p.stderr.decode("utf-8", "replace").strip()[:200])
    for body in p.stdout.decode("utf-8", "replace").split("\x00"):
        found = TRAILER_RE.findall(body)
        if found:
            return found[-1]
    return None


def moved_now(root=None):
    """Element rows of mapping.json (current != proposed) whose element sits at its proposed plugin now."""
    import taxcheck_map
    rt = _root(root)
    rows = taxcheck_map.load_mapping(rt / "docs" / "taxonomy" / "mapping.json")
    inv = taxcheck_map.inventory_keys(taxcheck_map.scan_inventory(rt))
    return sum(1 for r in rows
               if r.get("kind") in taxcheck_map.ELEMENT_LETTERS and r["current"] != r["proposed"]
               and (r["proposed"], r["kind"], r["name"]) in inv)


# ---- case entry points (pyfunc) ------------------------------------------------------------------------------------

def check_consistent(root=None, stage=None, trailer="<git>"):
    """tax.stage.consistent: stage.json equals the newest gate trailer or the bundle right after it."""
    st = stage or read_stage(root)
    tr = last_trailer(root) if trailer == "<git>" else trailer
    allowed = allowed_stages(tr)
    return {"ok": st in allowed, "stage": st, "trailer": tr, "allowed": allowed}


def check_moved(root=None, stage=None):
    """tax.stage.moved (stage dependent): moved element count equals EXPECT_BY_STAGE at the stage."""
    st = stage or read_stage(root)
    want = expect_for("tax.stage.moved", st)
    got = moved_now(root)
    return {"ok": got == want, "stage": st, "expected": want, "actual": got}


def check_table():
    """The stage table itself: every case covers B0..B6e exactly once."""
    probs = table_problems()
    return {"ok": not probs, "problems": probs, "cases": len(EXPECT_BY_STAGE)}


if __name__ == "__main__":
    import sys
    try:
        print(json.dumps({"stage": read_stage(), "consistent": check_consistent(), "moved": check_moved(),
                          "table": check_table()}, ensure_ascii=False, sort_keys=True, indent=2))
    except StageError as e:
        print(f"ERROR stage {e}")
        sys.exit(1)
