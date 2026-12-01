#!/usr/bin/env python
"""Hook test helper (act-prd-phase2c design 2.3(o), D-2c-18, TASK-03): rg_scope against the rg_gate path copies.

Every function returns a JSON-serialisable dict, so a pyfunc case judges it with expect.returns (partial match).
Zero dependencies (Python stdlib); the runguard modules are loaded at call time through importlib. Module attributes
are swapped only inside the pyfunc child process and always put back in a finally block (ADR-004: no test switch in
production code). A gate copy that does not exist yet is reported as a mismatch ["absent", name] (never a pass).

  fixed(mutate=False)
        {"mismatch", "inputs", "checks"} (AC-016-4). FIXED holds 30 inputs (posix, nt, drive, UNC, "..", case,
        mixed separators); for each one is_nt, norm(nt=True/False), resolve against a posix and an nt root and
        under(p, q) against the next input are compared with rg_gate._is_nt/_norm/_resolve/_under.
        mutate=True replaces rg_scope.norm with a case-preserving variant for the run (sensitivity, selfcheck.drift).
  equiv(seed=0, n=2000)
        {"mismatch", "count", "total"}: the same comparisons on one generated input set per seed in seed..seed+n-1.
  wtgate(seed=0, n=1000)
        rg_gate._worktree_of(base, root) == the directory of rg_scope.worktree_rel(cwd, root) (both normalized),
        base being the normalized cwd; only cwds strictly below the root are fed (what _cwd_base hands on).
  cwdbase(seed=0, n=1000)
        rg_gate._cwd_base(cwd, root) == normalized cwd when rg_scope.rel_of(cwd, root) is a non-empty rel, else None.
  freezerel(seed=0, n=1000)
        rg_gate._freeze_paths(raw, nt) == rg_scope.freeze_paths(raw, nt).
  flavours(func, args)
        {"nt": rg_scope.<func>(*args, nt=True), "posix": rg_scope.<func>(*args, nt=False)}: one case covering both
        flavours of a function that takes nt (pairs counts it once on each side).
  pairs(files=None)
        {"unequal": [[function, ntCases, posixCases]], "counts": {function: [nt, posix]}, "files"} (AC-034-1).
        Counts the pyfunc cases of PAIR_FUNCS in scripts/hook_tests/p2_*.jsonl (or files) by flavour: the nt argument
        when the case passes one (NT_ARG position or "nt" kwarg), otherwise nt when any string argument is an nt
        path ("<ROOT>" counts as posix, its flavour depends on the machine).
mismatch entries: [what, input, scope result, gate result], at most LIST_CAP listed; count is the full number.
"""
import glob
import importlib
import json
import os
import random
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOKS_DIR = os.path.join(REPO, "plugins", "runguard", "hooks")
CASES = os.path.join(REPO, "scripts", "hook_tests")
LIST_CAP = 50
D = "C" + ":"                      # drive prefix built at run time (no drive-letter path literal in the source)

ROOT_POSIX = "/w/proj"
ROOT_NT = D + "\\w\\proj"

# AC-016-4: 30 fixed inputs
FIXED = (
    "/w/proj/src/a.txt", "/w/proj/./src//a.txt", "/w/proj/src/../../etc", "//w/proj", "///w//proj/",
    "relative/a/b", "./x/../y", "../up", "", ".",
    D + "\\w\\proj\\src", D + "/w/proj/src", D, D + "\\", "c:\\W\\Proj\\SRC\\A.txt",
    D + "\\w\\proj\\..\\..\\..", D + "relative\\x", "D:\\other", "\\\\srv\\share\\proj\\x", "//srv/share/proj",
    "\\\\srv\\share", "\\rooted\\nodrive", "a\\b/c\\..\\d", "/c/w/proj/src", "/C/w/Proj",
    "src\\..\\..\\x", "SRC\\X\\a.txt", "src/x/../y/a.txt", "/w/proj/.claude/worktrees/agent-x",
    D + "\\w\\proj\\.claude\\worktrees\\Agent-X\\..\\b",
)

# generator alphabet
_SEGS = ("a", "B", "src", "x", "Ab", "..", ".", "", "~", "a b", ".claude", "worktrees", "agent-x", "Agent-X", "w",
         "proj", "PROJ", "c", "CON", "f.txt", "...")
_SEPS = ("/", "\\", "//", "\\\\")
_PREFIXES = ("", "", "/", "//", "\\\\", D, D + "\\", "c:/", "D:", "/c/", "\\", "\\\\srv\\share\\", "//srv/share/",
             "./", "../")
_ROOTS = ("/w/proj", "/w/proj/", "/", D + "/w/proj", D + "\\w\\proj", "c:\\W\\Proj", D + "\\", "\\\\srv\\share\\proj",
          "/w/Proj")
_WT_NAMES = ("agent-x", "Agent-X", "a.b_c-1", "bad name", "..", ".", "x" * 65, "", "n1")
_FREEZE_ITEMS = ("src", "src/x", "src\\x", "Src\\X", "docs/", "a/./b", "/abs", "//unc/x", "\\\\unc\\x", D + "x",
                 D + "\\x", "d:/x", "..", "../x", "a/../..", "a/..", ".", "./", "", "x/../y", "a\0b", "~", "a b",
                 "x" * 256, "x" * 257, 7, None)

PAIR_FUNCS = {
    "rg_scope": ("is_nt", "norm", "under", "resolve", "rel_of", "worktree_rel", "strip_worktree", "in_scope",
                 "path_key", "freeze_paths"),
    "rg_wt": ("workspace_of", "rollback_plan"),
    "rg_gate": ("_cwd_base", "_worktree_of", "_freeze_paths"),
}
# position of the nt argument (functions not listed take no nt argument: the flavour comes from the paths)
NT_ARG = {"rg_scope.norm": 1, "rg_scope.under": 2, "rg_scope.in_scope": 2, "rg_scope.path_key": 1,
          "rg_scope.freeze_paths": 1, "rg_scope.strip_worktree": 1, "rg_wt.rollback_plan": 2,
          "rg_gate._freeze_paths": 1}


def _mod(name):
    if HOOKS_DIR not in sys.path:
        sys.path.append(HOOKS_DIR)
    return importlib.import_module(name)


def _call(fn, *a):
    try:
        return ["ok", fn(*a)]
    except Exception as e:  # noqa: BLE001 - both sides must fail the same way
        return ["raise", type(e).__name__]


def _jsonable(v):
    if isinstance(v, tuple):
        return [_jsonable(x) for x in v]
    if isinstance(v, list):
        return [_jsonable(x) for x in v]
    return v


class _Report(object):
    def __init__(self):
        self.mismatch, self.count = [], 0

    def cmp(self, what, inp, a, b):
        if _jsonable(a) != _jsonable(b):
            self.count += 1
            if len(self.mismatch) < LIST_CAP:
                self.mismatch.append([what, _jsonable(inp), _jsonable(a), _jsonable(b)])

    def absent(self, name):
        self.count += 1
        self.mismatch.append(["absent", name, None, None])


def _core_checks(rep, s, g, p, q, roots):
    rep.cmp("is_nt", p, _call(s.is_nt, p), _call(g._is_nt, p))
    for nt in (True, False):
        rep.cmp("norm", [p, nt], _call(s.norm, p, nt), _call(g._norm, p, nt))
    for r in roots:
        rep.cmp("resolve", [p, r], _call(s.resolve, p, r), _call(g._resolve, p, r))
    for nt in (True, False):
        sc, sp = _call(s.norm, p, nt), _call(s.norm, q, nt)
        if sc[0] == "ok" and sp[0] == "ok":
            rep.cmp("under", [p, q, nt], _call(s.under, sc[1], sp[1], nt), _call(g._under, sc[1], sp[1], nt))


def _bad_norm(orig_ntpath, orig_posixpath):
    def norm(p, nt):  # case-preserving variant (drift mutant)
        if nt:
            return orig_ntpath.normpath(p)
        return orig_posixpath.normpath(p)
    return norm


def fixed(mutate=False):
    s, g = _mod("rg_scope"), _mod("rg_gate")
    orig = s.norm
    if mutate:
        import ntpath
        import posixpath
        s.norm = _bad_norm(ntpath, posixpath)
    try:
        rep, checks = _Report(), 0
        for i, p in enumerate(FIXED):
            q = FIXED[(i + 1) % len(FIXED)]
            _core_checks(rep, s, g, p, q, (ROOT_POSIX, ROOT_NT))
            checks += 7
        return {"mismatch": rep.mismatch, "inputs": len(FIXED), "checks": checks, "count": rep.count}
    finally:
        s.norm = orig


def _gen_path(rng):
    out = rng.choice(_PREFIXES)
    for i in range(rng.randint(0, 6)):
        if i:
            out += rng.choice(_SEPS)
        out += rng.choice(_SEGS)
    if rng.random() < 0.15:
        out += rng.choice(_SEPS)
    return out


def equiv(seed=0, n=2000):
    s, g = _mod("rg_scope"), _mod("rg_gate")
    rep = _Report()
    for k in range(int(seed), int(seed) + int(n)):
        rng = random.Random(k)
        p, q = _gen_path(rng), _gen_path(rng)
        base = rng.choice(_ROOTS) if rng.random() < 0.7 else _gen_path(rng)
        _core_checks(rep, s, g, p, q, (base, ""))
    return {"mismatch": rep.mismatch, "count": rep.count, "total": int(n)}


def _case(rng, seg):
    return seg.upper() if rng.random() < 0.2 else seg


def _gen_cwd(rng, root):
    """A cwd near root: inside, a worktree (valid or not), outside, re-cased, other separators, gitbash form."""
    r = rng.random()
    if r < 0.05:
        return rng.choice(("", None, "relative/x", "."))
    if r < 0.15:
        return rng.choice(("/w/other", "/w/proj2", "D:\\w\\proj", "\\\\srv\\other", D + "\\w", "/"))
    sep = rng.choice(("/", "\\")) if (len(root) > 1 and root[1] == ":") or root.startswith("\\") else "/"
    parts = []
    if rng.random() < 0.5:
        parts += [_case(rng, ".claude"), _case(rng, "worktrees"), rng.choice(_WT_NAMES)]
    for _ in range(rng.randint(0, 3)):
        parts.append(rng.choice(("src", "a", "..", ".", "deep", "B")))
    base = root
    if rng.random() < 0.2:
        base = root.upper() if rng.random() < 0.5 else root.lower()
    if rng.random() < 0.1 and len(root) > 2 and root[1] == ":":
        base = "/" + root[0].lower() + root[2:].replace("\\", "/")
    if not parts:
        return base
    return base.rstrip("/\\") + sep + sep.join(parts)


def _expected_base(s, cwd, root):
    rel = s.rel_of(cwd, root)
    if rel is None or rel == "":
        return None, None
    nt = s.is_nt(root) or s.is_nt(cwd)
    return s.resolve(cwd, root)[0], nt


def wtgate(seed=0, n=1000):
    s, g = _mod("rg_scope"), _mod("rg_gate")
    rep = _Report()
    if not hasattr(g, "_worktree_of"):
        rep.absent("rg_gate._worktree_of")
        return {"mismatch": rep.mismatch, "count": rep.count, "total": 0, "fed": 0}
    fed = 0
    for k in range(int(seed), int(seed) + int(n)):
        rng = random.Random(k)
        root = rng.choice(_ROOTS)
        cwd = _gen_cwd(rng, root)
        base, nt = _expected_base(s, cwd, root)
        if base is None:
            continue
        fed += 1
        wr = s.worktree_rel(cwd, root)
        want = None if wr is None else s.norm(s.resolve(wr, root)[0], nt)
        got = _call(g._worktree_of, base, root)
        if got[0] == "ok" and isinstance(got[1], str):
            got = ["ok", s.norm(got[1], nt)]
        rep.cmp("wtgate", [cwd, root], ["ok", want], got)
    return {"mismatch": rep.mismatch, "count": rep.count, "total": int(n), "fed": fed}


def cwdbase(seed=0, n=1000):
    s, g = _mod("rg_scope"), _mod("rg_gate")
    rep = _Report()
    if not hasattr(g, "_cwd_base"):
        rep.absent("rg_gate._cwd_base")
        return {"mismatch": rep.mismatch, "count": rep.count, "total": 0}
    for k in range(int(seed), int(seed) + int(n)):
        rng = random.Random(k)
        root = rng.choice(_ROOTS)
        cwd = _gen_cwd(rng, root)
        want, nt = _expected_base(s, cwd, root)
        got = _call(g._cwd_base, cwd, root)
        if got[0] == "ok" and isinstance(got[1], str) and nt is not None:
            got = ["ok", s.norm(got[1], nt)]
        rep.cmp("cwdbase", [cwd, root], ["ok", want], got)
    return {"mismatch": rep.mismatch, "count": rep.count, "total": int(n)}


def freezerel(seed=0, n=1000):
    s, g = _mod("rg_scope"), _mod("rg_gate")
    rep = _Report()
    if not hasattr(g, "_freeze_paths"):
        rep.absent("rg_gate._freeze_paths")
        return {"mismatch": rep.mismatch, "count": rep.count, "total": 0}
    for k in range(int(seed), int(seed) + int(n)):
        rng = random.Random(k)
        nt = rng.random() < 0.5
        if rng.random() < 0.05:
            raw = rng.choice(("src", None, {"paths": ["src"]}, []))
        else:
            raw = [rng.choice(_FREEZE_ITEMS) for _ in range(rng.randint(1, 9))]
        rep.cmp("freezerel", [raw, nt], _call(s.freeze_paths, raw, nt), _call(g._freeze_paths, raw, nt))
    return {"mismatch": rep.mismatch, "count": rep.count, "total": int(n)}


def flavours(func, args):
    s = _mod("rg_scope")
    fn = getattr(s, func)
    return {"nt": fn(*args, nt=True), "posix": fn(*args, nt=False)}


def _strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            for x in _strings(v):
                yield x
    elif isinstance(o, list):
        for v in o:
            for x in _strings(v):
                yield x


def _flavour(name, args, kwargs, is_nt):
    if isinstance(kwargs.get("nt"), bool):
        return kwargs["nt"]
    i = NT_ARG.get(name)
    if i is not None and len(args) > i and isinstance(args[i], bool):
        return args[i]
    return any(is_nt(x) for x in _strings([args, kwargs]) if "<ROOT>" not in x)


def pairs(files=None):
    s = _mod("rg_scope")
    if files is None:
        paths = sorted(glob.glob(os.path.join(CASES, "p2_*.jsonl")))
    else:
        paths = [os.path.join(REPO, f) if not os.path.isabs(f) else f for f in
                 (files if isinstance(files, list) else [files])]
    wanted = set("%s.%s" % (m, f) for m, fs in PAIR_FUNCS.items() for f in fs)
    counts = {}
    for p in paths:
        try:
            with open(p, encoding="utf-8") as f:
                lines = f.read().splitlines()
        except OSError:
            continue
        for raw in lines:
            raw = raw.strip()
            if not raw or raw.startswith("#"):
                continue
            try:
                c = json.loads(raw)
            except ValueError:
                continue
            if not isinstance(c, dict) or c.get("kind") != "pyfunc":
                continue
            args, kwargs = c.get("args") or [], c.get("kwargs") or {}
            if not isinstance(args, list) or not isinstance(kwargs, dict):
                continue
            if c.get("module") == "hooktest_scope" and c.get("func") == "flavours" and args:
                name = "rg_scope.%s" % args[0]
                if name in wanted:
                    pair = counts.setdefault(name, [0, 0])
                    pair[0] += 1
                    pair[1] += 1
                continue
            name = "%s.%s" % (c.get("module"), c.get("func"))
            if name not in wanted:
                continue
            pair = counts.setdefault(name, [0, 0])
            pair[0 if _flavour(name, args, kwargs, s.is_nt) else 1] += 1
    unequal = [[k, v[0], v[1]] for k, v in sorted(counts.items()) if v[0] != v[1]]
    return {"unequal": unequal, "counts": counts, "files": len(paths)}


if __name__ == "__main__":
    print(json.dumps({"fixed": fixed(), "equiv": equiv(), "pairs": pairs()}, sort_keys=True))
