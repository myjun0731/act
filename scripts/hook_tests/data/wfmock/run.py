#!/usr/bin/env python
"""Launcher for scripts/wfmock.cjs used by scripts/hook_tests/tax_wfmock.jsonl (cmd cases).

A case spec (cases/<name>.json) names the workflow, its args, the replies directory, the golden trace and the rename
table. This launcher turns it into a wfmock.cjs command line so the jsonl cases stay short, and reports
"SKIP node-missing" with exit 0 when node is not on PATH (AC-020-1: no node -> SKIP, not FAIL).

Usage (cwd = repository root)
  python scripts/hook_tests/data/wfmock/run.py run <case> [wfmock options...]     # run with recorded replies
  python scripts/hook_tests/data/wfmock/run.py golden <case> [--renames FILE]     # compare with golden/<case>.trace.json
  python scripts/hook_tests/data/wfmock/run.py record <case>... | --all           # (re)write goldens, source.commit = HEAD

golden: the rename table is the case's "renames" (docs/taxonomy/RENAMES.md); while that file does not exist the
comparison runs without renames (before the first move nothing is renamed). RENAMES.md lists all 99 planned moves
from B0 on, so only the rows whose new element is already on disk are applied (a filtered {"old": "new"} JSON in a
temporary file); a row whose element has not moved yet is still called by its old name. --renames overrides it.
record refuses to run without node (exit 2): a golden must never be silently skipped.
Exit code: wfmock.cjs's (0 ok, 1 compare differs, 2 usage, 3 workflow error); 0 for SKIP.
"""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
RUNNER = REPO / "scripts" / "wfmock.cjs"

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def case_spec(name):
    p = HERE / "cases" / f"{name}.json"
    if not p.is_file():
        raise SystemExit(f"[wfmock] unknown case {name!r} (no cases/{name}.json)")
    return json.loads(p.read_text(encoding="utf-8"))


def rel(p):
    return Path(os.path.relpath(p, REPO)).as_posix()


def base_argv(node, spec):
    return [node, str(RUNNER), "--workflow", spec["workflow"], "--args", json.dumps(spec.get("args"), ensure_ascii=False),
            "--replies", rel(HERE / spec["replies"])] + [x for m in spec.get("missing") or [] for x in ("--missing", m)]


KIND_PATH = {"skill": "skills/{n}/SKILL.md", "agent": "agents/{n}.md", "workflow": "workflows/{n}.js",
             "command": "commands/{n}.md"}
TICK = re.compile(r"`([a-z0-9][a-z0-9-]*:[a-z0-9][a-z0-9-]*)`")


def moved_renames(md):
    """{old: new} of the RENAMES.md rows whose new element exists under plugins/ (the moves done so far)."""
    pairs = {}
    for line in (REPO / md).read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4 or cells[1] not in KIND_PATH:
            continue
        old, new = TICK.fullmatch(cells[2]), TICK.fullmatch(cells[3])
        if not old or not new or old.group(1) == new.group(1):
            continue
        plugin, name = new.group(1).split(":", 1)
        if (REPO / "plugins" / plugin / KIND_PATH[cells[1]].format(n=name)).is_file():
            pairs[old.group(1)] = new.group(1)
    return pairs


def head_commit():
    try:
        p = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True)
        return p.stdout.strip() if p.returncode == 0 else ""
    except OSError:
        return ""


def call(argv):
    p = subprocess.run(argv, cwd=str(REPO), capture_output=True)
    sys.stdout.write(p.stdout.decode("utf-8", "replace").replace("\r\n", "\n"))
    err = p.stderr.decode("utf-8", "replace").strip()
    if err:
        sys.stderr.write(err + "\n")
    return p.returncode


def main(argv):
    if len(argv) < 2 or argv[0] not in ("run", "golden", "record"):
        print(__doc__)
        return 2
    mode, rest = argv[0], argv[1:]
    node = shutil.which("node")
    if not node:
        if mode == "record":
            print("[wfmock] node not found: cannot record goldens")
            return 2
        print("SKIP node-missing")
        return 0
    if mode == "run":
        return call(base_argv(node, case_spec(rest[0])) + rest[1:])
    if mode == "golden":
        name, extra = rest[0], rest[1:]
        spec = case_spec(name)
        argv2 = base_argv(node, spec) + ["--compare", rel(HERE / spec["golden"])]
        if "--renames" not in extra and spec.get("renames") and (REPO / spec["renames"]).is_file():
            fd, tmp = tempfile.mkstemp(prefix="wfmock-renames-", suffix=".json")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump(moved_renames(spec["renames"]), f, ensure_ascii=False, sort_keys=True)
                return call(argv2 + ["--renames", tmp] + extra)
            finally:
                os.unlink(tmp)
        return call(argv2 + extra)
    names = sorted(p.stem for p in (HERE / "cases").glob("*.json")) if rest == ["--all"] else rest
    commit = head_commit()
    worst = 0
    for name in names:
        spec = case_spec(name)
        argv2 = base_argv(node, spec) + ["--record", rel(HERE / spec["golden"])] + (["--commit", commit] if commit else [])
        worst = max(worst, call(argv2))
    return worst


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
