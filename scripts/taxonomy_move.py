#!/usr/bin/env python
"""Move a bundle's elements to their new plugins and rewrite the old `<plugin>:<element>` tokens (TASK-B0-20).

The mapping ledger (docs/taxonomy/mapping.json) is the only input that decides what moves: a row moves when
`current != proposed` and its destination belongs to the bundle (design 2.9). This tool only runs `git mv` and
exact token replacement; it never decides an assignment (design 1.1, D-T-15).

Element paths (relative to plugins/<plugin>/, act_elements kinds)
  S skills/<name>   A agents/<name>.md   W workflows/<name>.js   C commands/<name>.md
  docs, hooks, notice, rules-payload, settings-payload: name is the path itself.
A row whose path lies inside another moving row's directory with the same source and destination (a skill's own
documents) moves with that directory and is listed as `with <dir>`.

Modes
  (default)  dry-run: the sorted move list and the sorted token candidates (file:line), nothing is changed
  --apply    `git mv` one move at a time, in order; moves already done are skipped (idempotent)
  --undo     reverse `git mv` of the moves that are done (the given --dest only, when given); empty directories left
             in the destination plugin are removed
  --rewrite  replace `<current>:<name>` with `<proposed>:<name>` for element rows (S/A/W/C) whose move is done.
             Rows still pending are skipped with a WARN. May be combined with --apply (moves run first).
  --plan-out FILE  also write the plan (moves, token candidates) as JSON (design 2.4 serialization)
Token match is exact: the character before the token and the one after it may not be a word character or `-`.
Never rewritten (design 2.3): any CHANGELOG.md, docs/taxonomy/**, .sdlc/**, scripts/hook_tests/p3_*.jsonl, the
wfmock golden traces and renames tables (scripts/hook_tests/data/wfmock/{golden,renames}/**), which record the
pre-move names on purpose (`wfmock.cjs --compare GOLDEN --renames FILE`), the rename data
(plugins/core/data/deprecated-plugins.json) with the harness inputs of its readers (tax_deprecation.jsonl,
tax_migrate.jsonl), and the README of each deprecated shell plugin (taxonomy.json `deprecated`): the same files the
residue check allows. Inside other files, the generated
`<!-- gen:moved-in -->` / `<!-- gen:moved-out -->` regions (old -> new tables written by gen_taxonomy) are skipped.
Files scanned: `git ls-files --cached --others --exclude-standard` (walk of the tree when the root is not a git repo).
A file that is not UTF-8 is still scanned (bytes kept as they are, tokens are ASCII) and rewritten byte for byte
except the tokens; it is listed as `WARN encoding <path>`.

Bundles: the destinations of each bundle come from taxonomy.json `bundles` when that key exists (fixtures), else
from BUNDLES below (design 2.9).

Usage
  python scripts/taxonomy_move.py --bundle B<n> [--dest P] [--apply | --undo] [--rewrite] [--plan-out FILE]
                                  [--root DIR]
Output: `MOVE <status> <kind> <name> <from> -> <to>` lines, `TOKEN <path>:<line> <old> -> <new>` lines,
`git mv ...` / `REWRITE <path> <n>` lines when applying, `WARN|ERROR <code> <detail>` lines, then the last line
`[taxmove] <bundle> dest=<P|*>: <m> moves, <r> remaining, <t> token hits`.
Statuses: pending (source only), done (destination only), conflict (both), missing (neither), with <dir>. Existence
is checked with the exact letter case of every path part (a case-insensitive file system does not turn `Foo` into
`foo`). Two rows that move to the same destination path are a usage error before anything moves.
--apply / --undo: a failing `git mv` is an `ERROR git ...` line; the other moves still run, the failed one's empty
destination directories are removed, and the final MOVE list shows what is left.
Exit: 0 ok, 1 a move or rewrite failed (conflict, missing source, git error), 2 usage or input error.
Standard library only; every open() uses encoding="utf-8". Output paths are POSIX and relative to the root.
"""
import argparse, fnmatch, json, os, re, subprocess, sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]
MAPPING_REL = "docs/taxonomy/mapping.json"
TAXONOMY_REL = "docs/taxonomy/taxonomy.json"

# design 2.9: destinations of each moving bundle, in the task order of section 5
BUNDLES = {
    "B2": ["data-db", "lang-toolkit", "infra-devops", "web-frontend", "security", "core", "agentic"],
    "B3": ["research", "docs", "arch"],
    "B4": ["build", "qa", "review"],
}

KIND_LETTER = {"skill": "S", "agent": "A", "workflow": "W", "command": "C"}
ELEMENT_PATH = {"S": "skills/{}", "A": "agents/{}.md", "W": "workflows/{}.js", "C": "commands/{}.md"}
KIND_ORDER = ("S", "A", "W", "C", "docs", "hooks", "notice", "rules-payload", "settings-payload")
_KIND_RANK = {k: i for i, k in enumerate(KIND_ORDER)}

# Files that keep the old names on purpose (the rename data and the harness inputs of its two readers). The residue
# check allows the same files (taxcheck_docs.residue_allow imports these names), so the two lists cannot drift.
DEPRECATED_DATA = "plugins/core/data/deprecated-plugins.json"
RESIDUE_DATA_ALLOW = ("scripts/hook_tests/tax_deprecation.jsonl", "scripts/hook_tests/tax_migrate.jsonl")

# design 2.3: never rewritten
EXCLUDE_GLOBS = ("docs/taxonomy/*", ".sdlc/*", "scripts/hook_tests/p3_*.jsonl",
                 # pre-move recordings: wfmock compares a golden with the old names through a renames table
                 "scripts/hook_tests/data/wfmock/golden/*", "scripts/hook_tests/data/wfmock/renames/*",
                 DEPRECATED_DATA) + RESIDUE_DATA_ALLOW
EXCLUDE_NAMES = ("CHANGELOG.md",)
SKIP_DIRS = (".git", "node_modules", "__pycache__")


class UsageError(Exception):
    """Usage or input error: exit 2."""


class MoveError(Exception):
    """A git operation failed: exit 1."""


# ---------------------------------------------------------------- input

def _load_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except OSError as e:
        raise UsageError(f"cannot read {path}: {e}")
    except ValueError as e:
        raise UsageError(f"invalid JSON {path}: {e}")


def bundle_dests(root, bundle):
    tax_path = root / TAXONOMY_REL
    table = BUNDLES
    if tax_path.is_file():
        tax = _load_json(tax_path)
        if isinstance(tax, dict) and isinstance(tax.get("bundles"), dict):
            table = tax["bundles"]
    dests = table.get(bundle)
    if not isinstance(dests, list) or not dests:
        raise UsageError(f"unknown or non-moving bundle {bundle!r} (known: {', '.join(sorted(table))})")
    return [str(d) for d in dests]


def norm_kind(kind):
    return KIND_LETTER.get(kind, kind)


def rel_path(kind, name):
    tpl = ELEMENT_PATH.get(kind)
    return tpl.format(name) if tpl else name


def plan_moves(root, rows, dests):
    """Moving rows whose destination is in dests -> sorted list of move dicts (status filled in)."""
    moves = []
    for r in rows:
        if not isinstance(r, dict):
            raise UsageError("mapping rows must be objects")
        cur, prop, name = r.get("current"), r.get("proposed"), r.get("name")
        if not (isinstance(cur, str) and isinstance(prop, str) and isinstance(name, str)) or cur == prop:
            continue
        if prop not in dests:
            continue
        kind = norm_kind(r.get("kind"))
        if not isinstance(kind, str) or not kind:
            raise UsageError(f"mapping row without kind: {cur}:{name}")
        rel = rel_path(kind, name)
        if ".." in rel.split("/") or rel.startswith("/"):
            raise UsageError(f"unsafe path in mapping row {cur}:{name}: {rel}")
        moves.append({"kind": kind, "name": name, "current": cur, "proposed": prop, "rel": rel,
                      "from": f"plugins/{cur}/{rel}", "to": f"plugins/{prop}/{rel}", "with": None})
    # a row inside another moving directory with the same source and destination travels with it
    dirs = [m for m in moves if m["kind"] == "S"]
    for m in moves:
        for d in dirs:
            if d is not m and d["current"] == m["current"] and d["proposed"] == m["proposed"] \
                    and m["rel"].startswith(d["rel"] + "/"):
                m["with"] = d["rel"]
                break
    targets = {}
    for m in moves:
        if not m["with"]:
            targets.setdefault(m["to"].casefold(), []).append(m)
    clash = sorted((k, v) for k, v in targets.items() if len(v) > 1)
    if clash:
        k, v = clash[0]
        raise UsageError(f"{len(clash)} destination collision(s): {v[0]['to']} <- "
                         f"{', '.join(sorted(x['from'] for x in v))} (one row per destination path)")
    for m in moves:
        m["status"] = status_of(root, m)
    for m in moves:
        if m["with"]:
            parent = next(d for d in dirs if d["current"] == m["current"] and d["proposed"] == m["proposed"]
                          and d["rel"] == m["with"])
            m["status"] = parent["status"]
    moves.sort(key=lambda m: (m["proposed"], _KIND_RANK.get(m["kind"], len(KIND_ORDER)), m["name"], m["current"]))
    return moves


def exists_exact(root, rel):
    """True when root/rel exists with the exact letter case of every part (NTFS and APFS ignore case in exists())."""
    cur = Path(root)
    for part in Path(rel).parts:
        try:
            names = os.listdir(cur)
        except OSError:
            return False
        if part not in names:
            return False
        cur = cur / part
    return True


def status_of(root, m):
    src, dst = exists_exact(root, m["from"]), exists_exact(root, m["to"])
    if src and dst:
        return "conflict"
    if src:
        return "pending"
    if dst:
        return "done"
    return "missing"


# ---------------------------------------------------------------- git

def git(root, args):
    try:
        p = subprocess.run(["git", "-C", str(root)] + list(args), capture_output=True, timeout=300)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise MoveError(f"git {' '.join(args)}: {e}")
    if p.returncode != 0:
        raise MoveError(f"git {' '.join(args)} failed: {p.stderr.decode('utf-8', 'replace').strip()}")
    return p.stdout.decode("utf-8", "replace")


def is_git_repo(root):
    try:
        p = subprocess.run(["git", "-C", str(root), "rev-parse", "--show-toplevel"], capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return False
    if p.returncode != 0:
        return False
    top = p.stdout.decode("utf-8", "replace").strip()
    try:
        return Path(top).resolve() == root.resolve()
    except OSError:
        return False


def git_mv(root, src, dst, stop):
    """`git mv src dst`. dst must not exist (else git would nest src inside it). Parent directories created for the
    move are removed again when git fails. Raises MoveError."""
    if (root / dst).exists():
        raise MoveError(f"destination exists: {dst}")
    (root / dst).parent.mkdir(parents=True, exist_ok=True)
    try:
        git(root, ["mv", "--", src, dst])
    except MoveError:
        prune_empty(root, str(Path(dst).parent), stop)
        raise
    print(f"git mv {src} {dst}")


def prune_empty(root, start_rel, stop_rel):
    """Remove empty directories from start_rel up to (not including) stop_rel."""
    cur = (root / start_rel)
    stop = (root / stop_rel).resolve()
    while True:
        try:
            if cur.resolve() == stop or stop not in cur.resolve().parents:
                return
            cur.rmdir()
        except OSError:
            return
        cur = cur.parent


def apply_moves(root, moves):
    failed = 0
    for m in moves:
        if m["with"] or m["status"] == "done":
            continue
        if m["status"] != "pending":
            print(f"ERROR move-{m['status']} {m['from']} -> {m['to']}")
            failed += 1
            continue
        try:
            git_mv(root, m["from"], m["to"], "plugins")
        except MoveError as e:
            print(f"ERROR git {e}")
            failed += 1
    return failed


def undo_moves(root, moves):
    failed = 0
    for m in reversed(moves):
        if m["with"] or m["status"] == "pending":
            continue
        if m["status"] != "done":
            print(f"ERROR undo-{m['status']} {m['to']} -> {m['from']}")
            failed += 1
            continue
        try:
            git_mv(root, m["to"], m["from"], "plugins")
        except MoveError as e:
            print(f"ERROR git {e}")
            failed += 1
            continue
        prune_empty(root, str(Path(m["to"]).parent), f"plugins/{m['proposed']}")
    return failed


# ---------------------------------------------------------------- tokens

def shell_readmes(root):
    """README.md of every deprecated shell plugin (taxonomy.json `deprecated`): the old -> new conversion table."""
    tax_path = Path(root) / TAXONOMY_REL
    if not tax_path.is_file():
        return ()
    tax = _load_json(tax_path)
    dep = tax.get("deprecated") if isinstance(tax, dict) else None
    return tuple(f"plugins/{p}/README.md" for p in sorted(dep)) if isinstance(dep, dict) else ()


def excluded(rel, extra=()):
    if rel.rsplit("/", 1)[-1] in EXCLUDE_NAMES:
        return True
    return rel in extra or any(fnmatch.fnmatchcase(rel, g) for g in EXCLUDE_GLOBS)


def list_files(root):
    if is_git_repo(root):
        out = git(root, ["ls-files", "-z", "--cached", "--others", "--exclude-standard"])
        files = {f for f in out.split("\0") if f}
        return sorted(f for f in files if (root / f).is_file())
    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fn in filenames:
            files.append(Path(dirpath, fn).relative_to(root).as_posix())
    return sorted(files)


def token_rules(moves):
    """(old, new, regex) for element rows, sorted by old token."""
    rules = {}
    for m in moves:
        if m["kind"] not in ELEMENT_PATH:
            continue
        old, new = f"{m['current']}:{m['name']}", f"{m['proposed']}:{m['name']}"
        rules[old] = (old, new, re.compile(r"(?<![\w-])" + re.escape(old) + r"(?![\w-])"), m)
    return [rules[k] for k in sorted(rules)]


# Generated old -> new tables of plugin READMEs (gen_taxonomy readme_moved, design 2.4). Like RENAMES.md they keep
# the old call names on purpose, so tokens inside them are neither candidates nor rewritten (the generator owns them).
MOVED_REGION = re.compile(r"(<!-- gen:(moved-in|moved-out) -->)(.*?)(<!-- /gen:\2 -->)", re.S)


def split_regions(text):
    """[(is_generated_region, chunk)] covering text in order."""
    out, pos = [], 0
    for m in MOVED_REGION.finditer(text):
        out.append((False, text[pos:m.start(3)]))
        out.append((True, m.group(3)))
        pos = m.end(3)
    out.append((False, text[pos:]))
    return out


def mask_regions(text):
    """text with the inside of the generated moved-in / moved-out regions blanked (line count kept)."""
    return "".join(re.sub(r"[^\r\n]", "", c) if gen else c for gen, c in split_regions(text))


NOT_UTF8 = set()      # paths read with surrogateescape (not valid UTF-8); listed as WARN encoding


def _read(path):
    """File text, or None when unreadable. Bytes that are not UTF-8 are kept as surrogates (errors='surrogateescape'),
    so the ASCII tokens are still found and a rewrite writes every other byte back unchanged."""
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        NOT_UTF8.add(Path(path))
        return data.decode("utf-8", "surrogateescape")


def scan_tokens(root, rules, files):
    """Sorted candidates [{path, line, old, new}] over the files that may be rewritten."""
    hits = []
    if not rules:
        return hits
    quick = [r[0] for r in rules]
    shells = shell_readmes(root)
    for rel in files:
        if excluded(rel, shells):
            continue
        text = _read(root / rel)
        if text is None or not any(q in text for q in quick):
            continue
        text = mask_regions(text)
        for no, line in enumerate(text.splitlines(), 1):
            for old, new, rx, _m in rules:
                for _ in rx.finditer(line):
                    hits.append({"path": rel, "line": no, "old": old, "new": new})
    hits.sort(key=lambda h: (h["path"], h["line"], h["old"]))
    return hits


def rewrite(root, rules, hits):
    """Replace the tokens of done rows in the files named by hits. Returns the number of files written."""
    active = [r for r in rules if r[3]["status"] == "done"]
    paths = sorted({h["path"] for h in hits if any(h["old"] == r[0] for r in active)})
    written = 0
    for rel in paths:
        path = root / rel
        text = _read(path)
        if text is None:
            continue
        chunks, n = [], 0
        for gen, chunk in split_regions(text):
            if not gen:
                for old, new, rx, _m in active:
                    chunk, k = rx.subn(new, chunk)
                    n += k
            chunks.append(chunk)
        new_text = "".join(chunks)
        if n and new_text != text:
            with open(path, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
                f.write(new_text)
            written += 1
            print(f"REWRITE {rel} {n}")
    return written


# ---------------------------------------------------------------- report

def report(moves, hits):
    for m in moves:
        status = f"with {m['with']}" if m["with"] else m["status"]
        print(f"MOVE {status} {m['kind']} {m['name']} {m['from']} -> {m['to']}")
    for h in hits:
        print(f"TOKEN {h['path']}:{h['line']} {h['old']} -> {h['new']}")


def write_plan(path, bundle, dest, moves, hits):
    plan = {"bundle": bundle, "dest": dest,
            "moves": [{"kind": m["kind"], "name": m["name"], "from": m["from"], "to": m["to"],
                       "status": m["status"], "with": m["with"]} for m in moves],
            "tokens": hits}
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(plan, sort_keys=True, ensure_ascii=False, indent=2) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Move a taxonomy bundle and rewrite old element tokens.")
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--dest")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--undo", action="store_true")
    ap.add_argument("--rewrite", action="store_true")
    ap.add_argument("--plan-out")
    ap.add_argument("--root", default=str(ROOT))
    args = ap.parse_args(argv)
    if args.undo and args.rewrite:
        print("ERROR usage --undo cannot be combined with --rewrite")
        return 2
    root = Path(args.root).resolve()
    label = args.dest or "*"
    try:
        dests = bundle_dests(root, args.bundle)
        if args.dest is not None:
            if args.dest not in dests:
                raise UsageError(f"--dest {args.dest} is not a destination of {args.bundle} ({', '.join(dests)})")
            dests = [args.dest]
        mapping = _load_json(root / MAPPING_REL)
        rows = mapping.get("rows") if isinstance(mapping, dict) else None
        if not isinstance(rows, list):
            raise UsageError(f"{MAPPING_REL}: rows must be a list")
        moves = plan_moves(root, rows, dests)
        if (args.apply or args.undo) and not is_git_repo(root):
            raise UsageError(f"{root.name}: not the top of a git repository")
        failed = 0
        if args.apply:
            failed += apply_moves(root, moves)
        elif args.undo:
            failed += undo_moves(root, moves)
        if args.apply or args.undo:
            moves = plan_moves(root, rows, dests)
        rules = token_rules(moves)
        hits = scan_tokens(root, rules, list_files(root))
        if args.rewrite:
            for old, _new, _rx, m in rules:
                if m["status"] != "done":
                    print(f"WARN rewrite-pending {old} ({m['status']}; move it first)")
            rewrite(root, rules, hits)
            hits = scan_tokens(root, rules, list_files(root))
        report(moves, hits)
        for p in sorted(NOT_UTF8):
            try:
                print(f"WARN encoding {p.relative_to(root).as_posix()} (not UTF-8; scanned byte for byte)")
            except ValueError:
                pass
        if args.plan_out:
            write_plan(args.plan_out, args.bundle, args.dest, moves, hits)
    except UsageError as e:
        print(f"ERROR usage {e}")
        return 2
    except MoveError as e:                    # git outside a move (ls-files): nothing left to report
        print(f"ERROR git {e}")
        print(f"[taxmove] {args.bundle} dest={label}: failed")
        return 1
    real = [m for m in moves if not m["with"]]
    remaining = sum(1 for m in real if m["status"] != "done")
    print(f"[taxmove] {args.bundle} dest={label}: {len(real)} moves, {remaining} remaining, {len(hits)} token hits")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
