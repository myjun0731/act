#!/usr/bin/env python
"""Taxonomy generator engine (gen): writes or checks every generated region of the act marketplace (D-T-21).

People edit only docs/taxonomy/taxonomy.json, docs/taxonomy/mapping.json and plugins/core/data/roster.json. Target
modules compute what the generated parts must contain; this engine owns the file mechanics (markers, owned JSON keys,
whole generated files) and the --write/--check modes. Contents are never computed here.

Usage
  python scripts/gen_taxonomy.py --check                 # exit 0 when every generated part is up to date, else 1
  python scripts/gen_taxonomy.py --write                 # rewrite out-of-date parts (outside text is kept byte-exact)
  python scripts/gen_taxonomy.py --check --target marketplace --target tier_map   # only these targets
  python scripts/gen_taxonomy.py --list                  # registered target names, one per line
  --root DIR       base of every target path (default: this repository)
  --module FILE    load an extra target module from FILE (repeatable; used by test fixtures)
  --no-default-modules   do not import the taxgen_* modules (fixtures: only the --module targets are registered)

Target modules
  scripts/taxgen_meta.py, scripts/taxgen_docs.py, scripts/taxgen_code.py are imported when present. Each defines
  TARGETS = {name: fn}; fn(ctx) returns a list of outputs:
    TextRegion(path, marker, body)   text between `<!-- gen:M -->` and `<!-- /gen:M -->` (Markdown) or
                                     `// <gen:M>` and `// </gen:M>` (JS). Marker lines and outside text are kept.
    OwnedKey(path, pointer, value)   the JSON value at RFC 6901 `pointer` is replaced as a whole; the other keys keep
                                     order and content; the file is written as json.dumps(obj, ensure_ascii=False,
                                     indent=2) + "\\n" (design 2.4, files people also edit).
    WholeFile(path, content)         the whole file is generated (MAPPING.md, deprecated-plugins.json, ...);
                                     use dump_new_json(obj) for new JSON files (sorted keys, design 2.4).
  ctx has .root (Path), .read_text(rel) and .load_json(rel). Paths are POSIX, relative to --root.
  With no module present there are 0 targets and --check exits 0.

Output (design 2.3): `ERROR <code> <detail>` per finding, `DIFF <target> <path>` per out-of-date file in --check,
`WROTE <path>` per written file in --write (nothing is written when there is any ERROR); last line `[taxgen] <check|write> targets=<n> files=<m> changed=<k>
ERROR <e>`. Paths are printed relative to --root; no time stamps or absolute paths.
Error codes: gen-marker (missing, duplicate or unpaired marker), gen-json (unreadable JSON or bad pointer),
gen-missing (file to edit does not exist), gen-conflict (two outputs write the same part), gen-path (path outside
--root), gen-output (a target returned something that is not an output), gen-target (a target raised).
Exit: 0 up to date / written, 1 out of date in --check or any ERROR, 2 usage or configuration error (unknown target,
module that cannot be imported, duplicate target name).
"""
import argparse
import importlib
import importlib.util
import json
import re
import sys
from collections import namedtuple
from pathlib import Path, PurePosixPath

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
TARGET_MODULES = ("taxgen_meta", "taxgen_docs", "taxgen_code")

TextRegion = namedtuple("TextRegion", "path marker body")
OwnedKey = namedtuple("OwnedKey", "path pointer value")
WholeFile = namedtuple("WholeFile", "path content")
Change = namedtuple("Change", "path targets old new")
Finding = namedtuple("Finding", "code detail")

MARKER_NAME = r"[A-Za-z0-9][A-Za-z0-9_.-]*"
OPEN_RES = (re.compile(r"^\s*<!--\s*gen:(%s)\s*-->\s*$" % MARKER_NAME),
            re.compile(r"^\s*//\s*<gen:(%s)>\s*$" % MARKER_NAME))
CLOSE_RES = (re.compile(r"^\s*<!--\s*/gen:(%s)\s*-->\s*$" % MARKER_NAME),
             re.compile(r"^\s*//\s*</gen:(%s)>\s*$" % MARKER_NAME))


class ConfigError(Exception):
    """Usage or configuration error: exit 2."""


class GenError(Exception):
    """One finding while applying outputs to a file."""

    def __init__(self, code, detail):
        Exception.__init__(self, "%s %s" % (code, detail))
        self.code, self.detail = code, detail


def dump_new_json(obj):
    """Serialization of JSON files the generator creates (design 2.4)."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=2) + "\n"


def dump_owned_json(obj):
    """Serialization of JSON files people also edit: key order kept (design 2.4)."""
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


class Ctx:
    """What a target function gets: the root and read helpers (paths relative to root, POSIX)."""

    def __init__(self, root):
        self.root = Path(root)

    def path(self, rel):
        return self.root / rel

    def read_text(self, rel):
        with open(self.root / rel, encoding="utf-8", newline="") as f:
            return f.read()

    def load_json(self, rel):
        return json.loads(self.read_text(rel))


# ---------------------------------------------------------------- registration

def load_module_file(path):
    p = Path(path)
    if not p.is_file():
        raise ConfigError("module not found: %s" % path)
    name = "taxgen_fixture_%s" % re.sub(r"\W", "_", p.stem)
    spec = importlib.util.spec_from_file_location(name, str(p))
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except Exception as e:
        raise ConfigError("cannot import %s: %s: %s" % (p.name, type(e).__name__, e))
    return mod


def discover(extra_modules=(), default_modules=True):
    """{target name: (module name, fn)} from the target modules present and the --module files."""
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    # Target modules do `from gen_taxonomy import TextRegion`: run as a script, that must be this very module.
    sys.modules.setdefault("gen_taxonomy", sys.modules[__name__])
    mods = []
    for name in (TARGET_MODULES if default_modules else ()):
        if not (SCRIPTS / ("%s.py" % name)).is_file():
            continue
        try:
            mods.append((name, importlib.import_module(name)))
        except Exception as e:
            raise ConfigError("cannot import %s: %s: %s" % (name, type(e).__name__, e))
    for path in extra_modules:
        mods.append((Path(path).stem, load_module_file(path)))
    targets = {}
    for mname, mod in mods:
        table = getattr(mod, "TARGETS", None)
        if not isinstance(table, dict):
            raise ConfigError("%s has no TARGETS dict" % mname)
        for tname, fn in table.items():
            if not isinstance(tname, str) or not callable(fn):
                raise ConfigError("%s TARGETS entry %r is not name -> callable" % (mname, tname))
            if tname in targets:
                raise ConfigError("duplicate target %s (%s, %s)" % (tname, targets[tname][0], mname))
            targets[tname] = (mname, fn)
    return targets


# ---------------------------------------------------------------- file mechanics

def norm_rel(path):
    """POSIX relative path inside the root, or GenError gen-path."""
    if not isinstance(path, str) or not path:
        raise GenError("gen-path", repr(path))
    p = PurePosixPath(path.replace("\\", "/"))
    if p.is_absolute() or re.match(r"^[A-Za-z]:", path) or ".." in p.parts:
        raise GenError("gen-path", path)
    return p.as_posix()


def newline_of(text):
    return "\r\n" if "\r\n" in text else "\n"


def find_region(lines, marker, rel):
    """(open index, close index) of the single marker pair `marker` in lines; GenError gen-marker otherwise."""
    opens, closes = [], []
    for i, line in enumerate(lines):
        s = line.rstrip("\r\n")
        for rx in OPEN_RES:
            m = rx.match(s)
            if m and m.group(1) == marker:
                opens.append(i)
        for rx in CLOSE_RES:
            m = rx.match(s)
            if m and m.group(1) == marker:
                closes.append(i)
    if not opens and not closes:
        raise GenError("gen-marker", "%s %s missing" % (rel, marker))
    if len(opens) != 1 or len(closes) != 1:
        raise GenError("gen-marker", "%s %s unpaired open=%d close=%d" % (rel, marker, len(opens), len(closes)))
    if closes[0] < opens[0]:
        raise GenError("gen-marker", "%s %s close before open" % (rel, marker))
    return opens[0], closes[0]


def apply_region(text, marker, body, rel):
    if not isinstance(body, str):
        raise GenError("gen-output", "%s %s body is not a string" % (rel, marker))
    lines = text.splitlines(True)
    o, c = find_region(lines, marker, rel)
    nl = newline_of(text)
    new_body = [ln + nl for ln in body.replace("\r\n", "\n").split("\n")] if body else []
    if body.endswith("\n") or body.endswith("\r\n"):
        new_body = new_body[:-1]
    return "".join(lines[:o + 1] + new_body + lines[c:])


def split_pointer(pointer, rel):
    if not isinstance(pointer, str) or not pointer.startswith("/"):
        raise GenError("gen-json", "%s bad pointer %r" % (rel, pointer))
    return [t.replace("~1", "/").replace("~0", "~") for t in pointer[1:].split("/")]


def set_pointer(obj, pointer, value, rel):
    tokens = split_pointer(pointer, rel)
    cur = obj
    for t in tokens[:-1]:
        cur = _step(cur, t, pointer, rel)
    last = tokens[-1]
    if isinstance(cur, dict):
        cur[last] = value
    elif isinstance(cur, list):
        if not last.isdigit() or int(last) >= len(cur):
            raise GenError("gen-json", "%s %s no such index" % (rel, pointer))
        cur[int(last)] = value
    else:
        raise GenError("gen-json", "%s %s parent is not a container" % (rel, pointer))


def _step(cur, t, pointer, rel):
    if isinstance(cur, dict) and t in cur:
        return cur[t]
    if isinstance(cur, list) and t.isdigit() and int(t) < len(cur):
        return cur[int(t)]
    raise GenError("gen-json", "%s %s no such path" % (rel, pointer))


def render_file(rel, old, outputs):
    """New text of one file from its current text (None when absent) and its outputs."""
    whole = [o for o in outputs if isinstance(o, WholeFile)]
    if whole:
        if len(outputs) != 1:
            raise GenError("gen-conflict", "%s whole file and %d other outputs" % (rel, len(outputs) - 1))
        if not isinstance(whole[0].content, str):
            raise GenError("gen-output", "%s content is not a string" % rel)
        return whole[0].content
    if old is None:
        raise GenError("gen-missing", rel)
    keys = [o for o in outputs if isinstance(o, OwnedKey)]
    regions = [o for o in outputs if isinstance(o, TextRegion)]
    if keys and regions:
        raise GenError("gen-conflict", "%s owned keys and text regions in one file" % rel)
    if regions:
        seen = set()
        text = old
        for r in regions:
            if r.marker in seen:
                raise GenError("gen-conflict", "%s %s written twice" % (rel, r.marker))
            seen.add(r.marker)
            text = apply_region(text, r.marker, r.body, rel)
        return text
    try:
        obj = json.loads(old)
    except ValueError as e:
        raise GenError("gen-json", "%s not JSON (%s)" % (rel, e))
    seen = set()
    for k in keys:
        if k.pointer in seen:
            raise GenError("gen-conflict", "%s %s written twice" % (rel, k.pointer))
        seen.add(k.pointer)
        set_pointer(obj, k.pointer, k.value, rel)
    return dump_owned_json(obj)


def read_or_none(path):
    try:
        with open(path, encoding="utf-8", newline="") as f:
            return f.read()
    except FileNotFoundError:
        return None


def collect(targets, root):
    """({rel: [(target, output)]}, findings) from running the targets."""
    ctx = Ctx(root)
    per_file, findings = {}, []
    for tname in sorted(targets):
        _, fn = targets[tname]
        try:
            outs = fn(ctx)
        except Exception as e:
            findings.append(Finding("gen-target", "%s %s: %s" % (tname, type(e).__name__, e)))
            continue
        if not isinstance(outs, (list, tuple)):
            findings.append(Finding("gen-output", "%s returned %s" % (tname, type(outs).__name__)))
            continue
        for o in outs:
            if not isinstance(o, (TextRegion, OwnedKey, WholeFile)):
                findings.append(Finding("gen-output", "%s returned %s" % (tname, type(o).__name__)))
                continue
            try:
                rel = norm_rel(o.path)
            except GenError as e:
                findings.append(Finding(e.code, "%s %s" % (tname, e.detail)))
                continue
            per_file.setdefault(rel, []).append((tname, o))
    return per_file, findings


def apply(targets, root=ROOT):
    """(changes, findings): every file whose generated parts differ from what the targets compute. Writes nothing."""
    per_file, findings = collect(targets, root)
    changes = []
    for rel in sorted(per_file):
        pairs = per_file[rel]
        old = read_or_none(Path(root) / rel)
        try:
            new = render_file(rel, old, [o for _, o in pairs])
        except GenError as e:
            findings.append(Finding(e.code, e.detail))
            continue
        if new != old:
            changes.append(Change(rel, sorted({t for t, _ in pairs}), old, new))
    return changes, findings, len(per_file)


def write_changes(changes, root=ROOT):
    for ch in changes:
        p = Path(root) / ch.path
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(ch.new)


# ---------------------------------------------------------------- CLI

def main(argv=None):
    ap = argparse.ArgumentParser(description="Taxonomy generator engine")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--list", action="store_true")
    ap.add_argument("--target", action="append", default=[])
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--module", action="append", default=[])
    ap.add_argument("--no-default-modules", action="store_true")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0
    root = Path(args.root)
    try:
        if not root.is_dir():
            raise ConfigError("root is not a directory")
        targets = discover(args.module, not args.no_default_modules)
        unknown = sorted(set(args.target) - set(targets))
        if unknown:
            raise ConfigError("unknown target %s" % ",".join(unknown))
    except ConfigError as e:
        print("[taxgen] config error: %s" % e, file=sys.stderr)
        return 2
    if args.list:
        for t in sorted(targets):
            print(t)
        return 0
    if args.target:
        targets = {t: targets[t] for t in args.target}
    changes, findings, nfiles = apply(targets, root)
    for f in findings:
        print("ERROR %s %s" % (f.code, f.detail))
    sub = "write" if args.write else "check"
    if args.write and not findings:
        write_changes(changes, root)
        for ch in changes:
            print("WROTE %s" % ch.path)
    elif args.check:
        for ch in changes:
            print("DIFF %s %s" % (",".join(ch.targets), ch.path))
    print("[taxgen] %s targets=%d files=%d changed=%d ERROR %d" % (sub, len(targets), nfiles, len(changes),
                                                                  len(findings)))
    if findings:
        return 1
    return 1 if (args.check and changes) else 0


if __name__ == "__main__":
    sys.exit(main())
