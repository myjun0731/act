"""Shell safety gate rules for runguard (design 2.10 steps 8-12, contract 2.16).

Pure: no file, time, environment or stdin access. Shell grammar comes from rg_shparse.parse (steps 1-7); this module
adds opaque-signal checks (G8), target path classes (C1-C5), the rule table (G1-G8) and the deny > ask combination.

  classify(path, root, home, allow) -> "C1" | "C2" | "C3" | "C4" | "C5"
  evaluate(command, shell, root, home, cfg_gate) -> {"decision": "deny" | "ask" | None, "rule": str | None}

Path flavour follows token grammar, not the host OS: a drive letter or a backslash means ntpath with normcase
(case-insensitive), anything else posixpath. The file system is never read, so symbolic links are not resolved.

Relative delete targets resolve against the working directory implied by earlier cd/pushd/popd (Set-Location,
Push-Location, Pop-Location) segments of the same command line, starting at root. An unknown directory (variable,
"cd -", bare cd, popd with an empty stack) makes relative recursive-delete targets opaque (G8). When control flow
is ambiguous (subshell "(", "||", background "&", cd inside a pipeline) both the old and new directories are kept and
the worst class wins.
"""
import ntpath
import posixpath
import re

import rg_shparse

# Default decision per rule. G0-G3 cannot be changed by configuration.
DEFAULT_ACTION = {"G0": "deny", "G1": "deny", "G1o": "ask", "G2": "deny", "G2o": "ask", "G3": "deny",
                  "G4": "ask", "G5": "ask", "G6": "ask", "G7": "ask", "G8": "ask"}
ADJUSTABLE = ("G1o", "G2o", "G4", "G5", "G6", "G7", "G8")
_RANK = {"deny": 2, "ask": 1}

_SYSTEM_POSIX = ("/etc", "/usr", "/bin", "/sbin", "/boot", "/var", "/lib", "/lib64", "/System", "/Library",
                 "/private/etc", "/private/var")
_SYSTEM_NT = ("c:\\windows", "c:\\program files", "c:\\program files (x86)", "c:\\programdata")

_SQL_CLIENTS = {"psql", "mysql", "mariadb", "sqlite3", "sqlcmd", "duckdb"}
_SQL_RE = re.compile(r"\b(DROP\s+(TABLE|DATABASE|SCHEMA)|TRUNCATE)\b", re.I)
_DOWNLOADERS = {"curl", "wget", "iwr", "irm", "invoke-webrequest", "invoke-restmethod"}
_PIPE_SHELLS = {"sh", "bash", "zsh", "dash", "ksh", "iex", "invoke-expression", "python", "python3", "pwsh",
                "powershell"}
_SOURCE_VERBS = {"source", "."}
_PS_LAUNCHERS = {"start-process", "saps", "start", "invoke-command", "icm", "start-job", "start-threadjob"}
_LAUNCH_DESTRUCTIVE_RE = re.compile(r"(^|[\s'\"/;&|(,])(rd|rmdir|del|erase|rm|remove-item|ri|format|format-volume|"
                                    r"diskpart|shred|dd|mkfs[\w.]*|clear-disk)(?=$|[\s'\";&|),/])")
_DOTNET_DESTRUCTIVE_RE = re.compile(r"\]::(delete|move|replace|remove|writeall|appendall|copy|encrypt|decrypt|"
                                    r"setattributes)\w*$")
# instance member calls such as (Get-Item x).Delete(...) or $d.Delete(...)
_INSTANCE_DESTRUCTIVE_RE = re.compile(r"\.(delete|moveto|replace|encrypt|decrypt)$", re.I)
_STDIN_OPERANDS = {"-", "/dev/stdin", "/proc/self/fd/0", "/dev/fd/0"}
_SH_FAMILY = {"sh", "bash", "zsh", "dash", "ksh"}
_PY_FAMILY = {"python", "python3"}
_PS_FAMILY = {"pwsh", "powershell"}
# Long options known per interpreter: name -> takes a separate value. Any other long option fails closed (stdin).
_LONG_OPTS = {
    "bash": {"--rcfile": True, "--init-file": True, "--login": False, "--noprofile": False, "--norc": False,
             "--posix": False, "--verbose": False, "--version": False, "--help": False, "--restricted": False,
             "--debugger": False, "--dump-strings": False, "--dump-po-strings": False, "--noediting": False,
             "--pretty-print": False},
    "zsh": {"--emulate": True, "--version": False, "--help": False},
    "python": {"--check-hash-based-pycs": True, "--version": False, "--help": False, "--help-env": False,
               "--help-xoptions": False, "--help-all": False},
}
_LONG_OPTS["python3"] = _LONG_OPTS["python"]
# short option letters that take a value, per shell (o/O everywhere; ksh -R file)
_SH_SHORT_VALUED = {"sh": "oO", "bash": "oO", "dash": "oO", "zsh": "oO", "ksh": "oOR"}
# PowerShell host parameters: name -> "program" | "valued" | "switch". Aliases are matched exactly, other spellings
# by unique case-insensitive prefix (as the host does).
_PS_PARAMS = {
    "command": "program", "file": "program", "encodedcommand": "program", "commandwithargs": "program",
    "executionpolicy": "valued", "windowstyle": "valued", "workingdirectory": "valued", "outputformat": "valued",
    "inputformat": "valued", "configurationname": "valued", "configurationfile": "valued", "settingsfile": "valued",
    "custompipename": "valued", "psconsolefile": "valued", "version": "valued", "encodedarguments": "valued",
    "noprofile": "switch", "nologo": "switch", "noninteractive": "switch", "noexit": "switch", "interactive": "switch",
    "login": "switch", "mta": "switch", "sta": "switch", "help": "switch", "noprofileloadtime": "switch",
    "sshservermode": "switch", "servermode": "switch", "socketservermode": "switch", "namedpipeservermode": "switch",
}
_PS_ALIASES = {"c": "command", "f": "file", "e": "encodedcommand", "ec": "encodedcommand", "en": "encodedcommand",
               "cwa": "commandwithargs", "ep": "executionpolicy", "ex": "executionpolicy", "w": "windowstyle",
               "wd": "workingdirectory", "o": "outputformat", "of": "outputformat", "i": "inputformat",
               "if": "inputformat", "config": "configurationname", "settings": "settingsfile", "v": "version",
               "nop": "noprofile", "nol": "nologo", "noni": "noninteractive", "l": "login", "h": "help", "?": "help"}


def _ps_param(arg):
    """Canonical PowerShell host parameter for "-Name" / "/Name", or None when unknown or ambiguous."""
    name = arg.lstrip("-/").split(":", 1)[0].lower()
    if not name:
        return None
    if name in _PS_ALIASES:
        return _PS_ALIASES[name]
    if name in _PS_PARAMS:
        return name
    hits = [p for p in _PS_PARAMS if p.startswith(name)]
    return hits[0] if len(hits) == 1 else None


def _reads_stdin(verb, args, params):
    """True when an interpreter takes its program from stdin.

    Each interpreter's options are walked the way its own parser does, up to the first operand or "--":
    sh family short clusters char by char (o/O take a value, c = inline program, s = stdin); python short clusters
    char by char (W/X take a value, c/m = inline program or module); PowerShell host parameters by alias or unique
    prefix (valued ones consume their value; -Command/-File take the program and "-" means stdin). An unknown or
    ambiguous PowerShell parameter fails closed (treated as stdin). The first operand after the options is a script
    file unless it is a stdin path."""
    if isinstance(params, dict):
        for k in ("command", "encodedcommand", "file"):
            if k in params:
                v = params.get(k)
                return isinstance(v, str) and v.strip() in _STDIN_OPERANDS
    i, n = 0, len(args)
    while i < n:
        a = args[i]
        if a == "--":
            i += 1
            break
        if verb in _PS_FAMILY:
            if not a.startswith(("-", "/")) or a in ("-", "/"):
                break
            p = _ps_param(a)
            if p is None:
                return True
            kind = _PS_PARAMS[p]
            if p == "noexit":
                return True  # stays interactive after the program and reads further input from stdin
            if kind == "program":
                inline = a.split(":", 1)[1] if ":" in a else (args[i + 1] if i + 1 < n else "")
                return p in ("command", "file") and inline.strip() in _STDIN_OPERANDS
            i += 1 if kind == "switch" or ":" in a else 2
            continue
        if not a.startswith(("-", "+")) or a in ("-", "+"):
            break
        if a.startswith("--"):
            name = a.split("=", 1)[0]
            known = _LONG_OPTS.get(verb, {})
            if name not in known:
                return True  # unknown long option: cannot tell where the program comes from, fail closed
            i += 2 if (known[name] and "=" not in a) else 1
            continue
        needed = 0  # following arguments this cluster consumes as option values
        for k, ch in enumerate(a[1:]):
            rest = a[k + 2:]
            if verb in _SH_FAMILY:
                if ch in _SH_SHORT_VALUED.get(verb, "oO"):
                    # each value letter takes the next unused argument; the rest of the cluster is still read
                    needed += 1
                    continue
                if ch == "c":
                    return False
                if ch == "s":
                    return True
            elif verb in _PY_FAMILY:
                if ch == "i":
                    return True  # interactive after the program: reads further code from stdin
                if ch in "WX":
                    needed = 0 if rest else 1
                    break
                if ch in "cm":
                    return False
        if i + needed >= n:
            return True  # option values run past the arguments: cannot tell the program source, fail closed
        i += 1 + needed
    return i >= n or args[i] in _STDIN_OPERANDS


_DESTRUCTIVE = {"rm", "rmdir", "unlink", "shred", "remove-item", "rd", "del", "erase", "dd", "format",
                "format-volume", "diskpart"}
_XARGS_TARGETS = {"rm", "rmdir", "unlink", "shred", "del", "erase", "rd", "remove-item"}
_CMD_DELETE = {"rd", "rmdir", "del", "erase"}
_G3_VERBS = {"diskpart", "shutdown", "reboot", "format-volume", "stop-computer", "restart-computer"}

_VAR_RE = re.compile(r"\$[A-Za-z_{(]|%[A-Za-z_][A-Za-z0-9_]*%|`")
_HOME_RE = re.compile(r"\$\{HOME\}|\$HOME\b|%USERPROFILE%|\$env:USERPROFILE\b|\$env:HOME\b", re.I)
_CMD_SWITCH_RE = re.compile(r"^/[A-Za-z](:.*)?$")
_DRIVE_ONLY_RE = re.compile(r"^[A-Za-z]:$")
_GITBASH_DRIVE_RE = re.compile(r"^/([A-Za-z])(/.*)?$")
_GIT_VALUED = {"-c", "-C", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--super-prefix",
               "--config-env"}


# ---------------------------------------------------------------- paths

def _is_nt(p):
    return "\\" in p or re.match(r"^[A-Za-z]:", p) is not None


def _norm(p, nt):
    """Lexical normalization. NT paths are case-folded; a bare drive "C:" is that drive's root."""
    if nt:
        if _DRIVE_ONLY_RE.match(p):
            p += "\\"
        n = ntpath.normcase(ntpath.normpath(p))
        if re.match(r"^[a-z]:$", n):
            n += "\\"
        return n
    n = posixpath.normpath(p)
    if n.startswith("//"):
        n = "/" + n.lstrip("/")
    return n


def _is_abs(p, nt):
    if nt:
        return re.match(r"^[A-Za-z]:([\\/]|$)", p) is not None or p.startswith("\\\\")
    return p.startswith("/")


def _under(child, parent, nt):
    """child is parent or below it (both normalized, same flavour)."""
    if child == parent:
        return True
    sep = "\\" if nt else "/"
    base = parent if parent.endswith(sep) else parent + sep
    return child.startswith(base)


def _fs_root(n, nt):
    if nt:
        return re.match(r"^[a-z]:\\$", n) is not None or re.match(r"^\\\\[^\\]+(\\[^\\]+)?\\?$", n) is not None
    return n == "/"


def _resolve(path, root):
    """(normalized absolute path, is_nt) for path; relative paths are joined to root first."""
    rnt = _is_nt(root) if root else False
    p = path
    if rnt:
        m = _GITBASH_DRIVE_RE.match(p)
        if m:
            p = m.group(1) + ":\\" + (m.group(2) or "").lstrip("/")
    nt = _is_nt(p)
    if not _is_abs(p, nt) and root:
        if rnt and p.startswith(("\\", "/")) and not p.startswith("\\\\"):
            p = ntpath.splitdrive(root)[0] + p
        else:
            p = (ntpath if rnt else posixpath).join(root, p)
        nt = rnt or _is_nt(p)
    return _norm(p, nt), nt


def _classify_abs(n, nt, root, home, allow):
    if _fs_root(n, nt):
        return "C1"
    for anchor in (home, root):
        if anchor:
            an, ant = _resolve(anchor, root)
            if ant == nt and _under(an, n, nt):
                return "C1"
    for a in allow or []:
        if isinstance(a, str) and a:
            an, ant = _resolve(a, root)
            if ant == nt and _under(n, an, nt):
                return "C2"
    if root and _is_nt(root) == nt and _under(n, _norm(root, nt), nt):
        return "C3"
    for s in (_SYSTEM_NT if nt else _SYSTEM_POSIX):
        if _under(n, s, nt):
            return "C4"
    return "C5"


def classify(path, root, home, allow):
    """Path class of one delete target (design 2.10 step 9), first match wins:
    C1 critical ancestor, C2 allowPaths, C3 inside root, C4 system directory, C5 elsewhere."""
    if not isinstance(path, str) or path == "":
        return "C5"
    root = root if isinstance(root, str) else ""
    home = home if isinstance(home, str) else ""
    n, nt = _resolve(path, root)
    sep = "\\" if nt else "/"
    parts = n.split(sep)
    # A bare "*" (or ".*") empties its directory: that is critical when the directory is root itself, an ancestor,
    # a system directory or anywhere outside root (design 2.10 C1). Other wildcards classify like a literal name.
    if len(parts) > 1 and parts[-1] in ("*", ".*"):
        base = sep.join(parts[:-1]) or sep
        if nt and re.match(r"^[a-z]:$", base):
            base += sep
        bcls = _classify_abs(base, nt, root, home, allow)
        return "C1" if bcls in ("C1", "C4", "C5") else bcls
    return _classify_abs(n, nt, root, home, allow)


# ---------------------------------------------------------------- target expansion

def _expand(arg, home):
    """Target with home references replaced, or None when it still holds an unresolved variable."""
    t = arg
    if t == "~" or t.startswith(("~/", "~\\")):
        if not home:
            return None
        t = home + t[1:]
    elif t.startswith("~"):
        return None
    if _HOME_RE.search(t):
        if not home:
            return None
        t = _HOME_RE.sub(lambda m: home, t)
    if _VAR_RE.search(t):
        return None
    return t


def _cwd_relative(p):
    """p is resolved against the working directory (not absolute, not drive- or root-anchored)."""
    return not (p.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", p))


def _targets_class(targets, ctx):
    """("crit" | "out" | None, opaque) for delete targets: crit = any C1/C4, out = any C5.

    ctx["bases"] lists the possible working directories after earlier cd/pushd segments (None = unknown); a relative
    target is classified against each and the worst class wins. When it is None the working directory is the root.
    """
    worst, opaque = None, False
    bases = ctx.get("bases")
    for t in targets:
        if t in ("", "(", ")"):
            continue
        x = _expand(t, ctx["home"])
        if x is None:
            opaque = True
            continue
        if bases is not None and _cwd_relative(x):
            cands = []
            for b in bases:
                if b is None:
                    opaque = True
                else:
                    cands.append(_resolve(x, b)[0])
        else:
            cands = [x]
        for y in cands:
            c = classify(y, ctx["root"], ctx["home"], ctx["allow"])
            if c in ("C1", "C4"):
                worst = "crit"
            elif c == "C5" and worst is None:
                worst = "out"
    return worst, opaque


# ---------------------------------------------------------------- working directory tracking

_CD_VERBS = {"cd", "chdir", "set-location", "sl"}
_PUSHD_VERBS = {"pushd", "push-location"}
_POPD_VERBS = {"popd", "pop-location"}
_MAX_BASES = 8


def _dir_arg(seg):
    """Literal directory operand of a cd/pushd segment, or None when it cannot be known (no operand included: bare
    cd/pushd differ by shell, so the directory is treated as unknown)."""
    params = seg.get("params") or {}
    for k in ("path", "literalpath"):
        if isinstance(params.get(k), str):
            return params[k]
    if seg.get("subst"):
        return None
    ops, opts = [], True
    for a in seg.get("args") or []:
        if opts and a == "--":
            opts = False
            continue
        if opts and a.startswith("-") and a != "-":
            continue
        ops.append(a)
    if len(ops) == 2 and ops[0].lower() == "/d":  # cmd: cd /d X
        ops = ops[1:]
    if len(ops) != 1 or ops[0] == "-":
        return None
    return ops[0]


def _new_bases(arg, bases, ctx):
    """Working directories after changing to arg from each of bases (None entries stay unknown)."""
    x = _expand(arg, ctx["home"]) if arg is not None else None
    out = []
    for b in bases:
        if x is None or b is None:
            out.append(None)
        elif not _cwd_relative(x) or b:
            out.append(_resolve(x, b)[0])
        else:
            out.append(None)
    return out


def _merge(a, b):
    out = []
    for v in a + b:
        if v not in out:
            out.append(v)
    return out if len(out) <= _MAX_BASES else [None]


def _track_cwd(segs, idx, stack, ctx, ambiguous):
    """Update the working-directory stack after segment idx. stack entries are [depth, bases, pushd_stack]; bases is
    None while the directory is still the project root. Wrapper bodies (higher depth) do not leak into the caller.
    With ambiguous control flow (subshells, ||, background &) or a cd inside a pipeline, old and new directories are
    both kept so relative targets are classified against each."""
    seg = segs[idx]
    d = seg.get("depth", 0)
    while len(stack) > 1 and stack[-1][0] > d:
        stack.pop()
    verb = (seg.get("verb") or "").lower()
    if seg.get("verbDynamic") or verb not in _CD_VERBS | _PUSHD_VERBS | _POPD_VERBS:
        return
    if stack[-1][0] < d:
        top = stack[-1]
        stack.append([d, top[1], list(top[2])])
    entry = stack[-1]
    cur = entry[1] if entry[1] is not None else [ctx["root"]]
    if verb in _POPD_VERBS:
        new = entry[2].pop() if entry[2] else [None]
    else:
        new = _new_bases(_dir_arg(seg), cur, ctx)
        if verb in _PUSHD_VERBS:
            entry[2].append(cur)
    piped = seg.get("pipeFrom") is not None or any(s.get("pipeFrom") == idx for s in segs)
    entry[1] = _merge(cur, new) if (ambiguous or piped) else new


# ---------------------------------------------------------------- rules per segment

def _short_flags(a):
    return a.startswith("-") and not a.startswith("--") and len(a) > 1


def _rm_rule(args, ctx):
    recursive, targets, opts = False, [], True
    for a in args:
        if opts and a == "--":
            opts = False
            continue
        if opts and a.startswith("-") and len(a) > 1:
            if a in ("--recursive",) or (_short_flags(a) and ("r" in a[1:] or "R" in a[1:])):
                recursive = True
            continue
        targets.append(a)
    if not recursive:
        return None
    worst, opaque = _targets_class(targets, ctx)
    if worst == "crit":
        return "G1"
    if opaque:
        return "G8"
    if worst == "out":
        return "G1o"
    return None


def _truthy(v):
    return v is True or (isinstance(v, str) and v.lower() not in ("$false", "false", "0"))


def _split_computed(targets):
    """(literal targets, computed) for PowerShell/cmd delete operands. A parenthesized expression such as
    `(Get-Location).Path` (split into "(", ..., ")", ".Path") or any token carrying a parenthesis is computed at run
    time, so it is dropped from the literal list and reported as computed (opaque)."""
    out, depth, computed, after_close = [], 0, False, False
    for t in targets:
        if t == "(":
            depth += 1
            computed = True
            after_close = False
            continue
        if t == ")":
            depth = max(depth - 1, 0)
            computed = True
            after_close = True
            continue
        if depth > 0:
            continue
        if after_close and t.startswith((".", "[")):
            continue
        after_close = False
        if "(" in t or ")" in t:
            computed = True
            continue
        out.append(t)
    return out, computed


def _remove_item_rule(segs, idx, ctx):
    seg = segs[idx]
    params = seg.get("params") or {}
    targets = [v for k, v in params.items() if k in ("path", "literalpath") and isinstance(v, str)]
    targets += [a for a in seg.get("args") or []]
    recurse = _truthy(params.get("recurse", False))
    if not targets and seg.get("pipeFrom") is not None:
        # Piped input (Get-ChildItem X -Recurse | Remove-Item): the targets come from the upstream command at run
        # time, so a recursive pipeline cannot be classified statically.
        chain = _pipe_chain(segs, idx)
        if recurse or any(_truthy((s.get("params") or {}).get("recurse", False)) for s in chain):
            return "G8"
        return None
    if not recurse:
        return None
    return _g2(targets, ctx)


def _g2(targets, ctx):
    targets, computed = _split_computed(targets)
    worst, opaque = _targets_class(targets, ctx)
    opaque = opaque or computed
    if worst == "crit":
        return "G2"
    if opaque:
        return "G8"
    if worst == "out":
        return "G2o"
    return None


def _cmd_delete_rule(args, ctx):
    if not any(a.lower() == "/s" for a in args):
        return None
    return _g2([a for a in args if not _CMD_SWITCH_RE.match(a)], ctx)


def _g3(verb, args):
    if verb.startswith("mkfs") or verb in _G3_VERBS:
        return "G3"
    if verb == "dd" and any(a.startswith("of=/dev/") for a in args):
        return "G3"
    if verb == "format" and any(_DRIVE_ONLY_RE.match(a) for a in args):
        return "G3"
    return None


def _git_rule(args):
    k = 0
    while k < len(args):
        a = args[k]
        if a in _GIT_VALUED:
            k += 2
            continue
        if a.startswith("-"):
            k += 1
            continue
        break
    if k >= len(args):
        return None
    sub, rest = args[k], args[k + 1:]
    if sub == "push":
        for a in rest:
            if a in ("--force", "-f", "--force-if-includes", "--delete", "-d", "--mirror", "--prune") or \
                    a.startswith("--force-with-lease"):
                return "G4"
            if _short_flags(a) and ("f" in a[1:] or "d" in a[1:]):
                return "G4"
            if not a.startswith("-") and (a.startswith("+") or (a.startswith(":") and len(a) > 1)):
                return "G4"
        return None
    if sub == "reset" and "--hard" in rest:
        return "G5"
    if sub == "clean" and any(a == "--force" or (_short_flags(a) and "f" in a[1:]) for a in rest):
        return "G5"
    if sub == "checkout":
        paths = rest[rest.index("--") + 1:] if "--" in rest else rest
        if "." in paths or any(a in ("--force", "-f") or (_short_flags(a) and "f" in a[1:]) for a in rest
                              if "--" not in rest or rest.index(a) < rest.index("--")):
            return "G5"
    if sub == "restore" and "." in rest:
        staged = any(a in ("--staged", "-S") for a in rest)
        worktree = any(a in ("--worktree", "-W") for a in rest)
        if worktree or not staged:
            return "G5"
    if sub == "branch" and any(_short_flags(a) and "D" in a[1:] for a in rest):
        return "G5"
    return None


def _pipe_chain(segs, idx):
    out, seen = [], set()
    j = segs[idx].get("pipeFrom")
    while isinstance(j, int) and 0 <= j < len(segs) and j not in seen:
        seen.add(j)
        out.append(segs[j])
        j = segs[j].get("pipeFrom")
    return out


def _is_decode(seg):
    v, args = seg["verb"].lower(), seg.get("args") or []
    if v == "base64" and any(a in ("-d", "-D", "--decode") or (_short_flags(a) and "d" in a[1:]) for a in args):
        return True
    return v == "certutil" and any(a.lower() in ("-decode", "/decode", "-decodehex", "/decodehex") for a in args)


def _segment_rule(segs, idx, ctx):
    seg = segs[idx]
    if seg.get("verbDynamic"):
        return "G8"
    verb = (seg.get("verb") or "").lower()
    args = seg.get("args") or []
    subst = seg.get("subst") or []
    params = seg.get("params") or {}

    # G7 / encoded pipelines
    if verb in _PIPE_SHELLS:
        chain = _pipe_chain(segs, idx)
        if any(_is_decode(s) for s in chain):
            return "G8"
        if any((s.get("verb") or "").lower() in _DOWNLOADERS for s in chain):
            return "G7"
        # an interpreter reading its program from a pipe runs text the gate cannot see
        if seg.get("pipeFrom") is not None and _reads_stdin(verb, args, params):
            return "G8"
    if verb in _SOURCE_VERBS and (seg.get("pipeFrom") is not None or any(a in _STDIN_OPERANDS for a in args)):
        return "G8"
    if verb.startswith("-") and len(verb) > 1:
        # an option left in verb position means wrapper parsing was ambiguous; do not guess the command
        return "G8"
    if _INSTANCE_DESTRUCTIVE_RE.search(verb) or any(_INSTANCE_DESTRUCTIVE_RE.fullmatch(a.lower()) for a in args):
        return "G8"
    if verb in _SOURCE_VERBS and subst:
        if any(re.search(r"\b(curl|wget|iwr|irm|invoke-webrequest|invoke-restmethod)\b", args[i], re.I)
               for i in subst if i < len(args)):
            return "G7"
        return "G8"
    if verb in _PS_LAUNCHERS:
        text = " ".join([v for v in params.values() if isinstance(v, str)] + args).lower()
        if _LAUNCH_DESTRUCTIVE_RE.search(text):
            return "G8"
    if _DOTNET_DESTRUCTIVE_RE.search(verb):
        return "G8"
    if verb == "invoke-expression":
        text = " ".join([v for v in params.values() if isinstance(v, str)] + args).lower()
        if any(re.search(r"(^|[\s(])" + re.escape(d) + r"\b", text) for d in _DOWNLOADERS):
            return "G7"
        if args or isinstance(params.get("command"), str):
            if "$" in text or "(" in text:
                return "G8"
    if verb in ("bash", "sh", "zsh", "dash", "ksh", "python", "python3", "pwsh", "powershell") and subst:
        if any(re.search(r"\b(curl|wget|iwr|irm|invoke-webrequest|invoke-restmethod)\b", args[i], re.I)
               for i in subst if i < len(args)):
            return "G7"
    if _is_decode(seg) and verb == "certutil":
        return "G8"

    # opaque arguments
    if verb == "eval" and any("$" in a or "`" in a for a in args):
        return "G8"
    if (verb in _DESTRUCTIVE or verb.startswith("mkfs")) and subst:
        return "G8"
    if verb == "xargs" and any(a.lower() in _XARGS_TARGETS for a in args):
        return "G8"
    if verb == "find" and any(a == "-delete" or (a in ("-exec", "-execdir", "-ok", "-okdir") and k + 1 < len(args)
                                                 and args[k + 1].lower() in _XARGS_TARGETS)
                              for k, a in enumerate(args)):
        return "G8"

    # destructive rules
    if verb == "rm":
        return _rm_rule(args, ctx)
    if verb == "remove-item":
        return _remove_item_rule(segs, idx, ctx)
    if verb in _CMD_DELETE:
        return _cmd_delete_rule(args, ctx)
    g3 = _g3(verb, args)
    if g3:
        return g3
    if verb == "git":
        return _git_rule(args)
    if verb in _SQL_CLIENTS:
        if any(_SQL_RE.search(a) for a in args) or (seg.get("heredoc") and _SQL_RE.search(seg["heredoc"])):
            return "G6"
    return None


# ---------------------------------------------------------------- combination

def _action(rule, actions):
    if rule in ADJUSTABLE and isinstance(actions, dict):
        v = actions.get(rule)
        if v in ("deny", "ask", "off"):
            return None if v == "off" else v
    return DEFAULT_ACTION.get(rule)


def _shell_kind(shell):
    return "pwsh" if str(shell).lower() in ("pwsh", "powershell") else "bash"


_SIGNAL_G8 = ("nonascii_verb", "heredoc_interp", "definition", "depth_exceeded", "encoded", "normalized_meta")
_PROC_SUBST_RE = re.compile(r"(?<![$<>\\])[<>]\((?!\()")


def _balanced_bodies(text, opens):
    """Bodies of the substitutions starting with any prefix in opens (e.g. "$(") in a PowerShell word, matched by
    parenthesis depth outside quotes. An unterminated body runs to the end of the text."""
    out, i, n = [], 0, len(text)
    while i < n:
        hit = next((o for o in opens if text.startswith(o, i)), None)
        if hit is None:
            i += 1
            continue
        j, depth, quote = i + len(hit), 1, None
        while j < n and depth:
            c = text[j]
            if quote:
                if c == quote:
                    quote = None
            elif c in "'\"":
                quote = c
            elif c == "`":
                j += 1
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
            j += 1
        out.append(text[i + len(hit):j - 1] if not depth else text[i + len(hit):j])
        i = j
    return [b for b in out if b.strip()]


def _subst_texts(arg, kind):
    """Command texts the shell runs while expanding one argument: $(...), backticks and <(...)/>(...) in bash,
    $(...) and @(...) in PowerShell. Non-destructive outer verbs still execute these bodies (finding: a delete wrapped
    in a substitution must be judged like the same delete written as a plain segment)."""
    if kind == "bash":
        return rg_shparse._subst_bodies(_PROC_SUBST_RE.sub("$(", arg))
    return _balanced_bodies(arg, ("$(", "@("))


def _ps_group_texts(text):
    """Top-level PowerShell (...), $(...) and @(...) bodies of a command line, outside quotes ($(...) also inside
    double quotes). The parser splits a group into separate tokens and binds its -Switches to the outer cmdlet, so
    groups are taken from the raw text; nested groups are found when the body itself is evaluated."""
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if c == "`":
            i += 2
            continue
        if c == "'":
            j = text.find("'", i + 1)
            i = n if j < 0 else j + 1
            continue
        if c == '"':
            j = i + 1
            while j < n and text[j] != '"':
                if text[j] == "`":
                    j += 2
                    continue
                if text.startswith("$(", j):
                    body = _balanced_bodies(text[j:], ("$(",))[:1]
                    out.extend(body)
                    j += len(body[0]) + 3 if body else 2
                    continue
                j += 1
            i = j + 1
            continue
        if c == "(":
            body = _balanced_bodies(text[i:], ("(",))[:1]
            out.extend(body)
            i += len(body[0]) + 2 if body else 1
            continue
        i += 1
    return out


def _case_arm(seg):
    """For a bash case arm segment ("pat ) cmd args" after parsing), a copy of seg whose verb/args are the arm's
    command, or None when seg carries no arm."""
    args = seg.get("args") or []
    if ")" not in args:
        return None
    k = args.index(")")
    words = [rg_shparse._W(t, sub=("$(" in t or "`" in t or "<(" in t or ">(" in t), var="$" in t)
             for t in args[k + 1:]]
    words = rg_shparse._strip_wrappers(words)
    if not words:
        return None
    vw = words[0]
    arm = dict(seg)
    arm.update({"verb": vw.v if (vw.sub or vw.var) else rg_shparse._verb_name(vw.v, "bash"),
                "args": [w.v for w in words[1:]], "subst": [i for i, w in enumerate(words[1:]) if w.sub],
                "verbDynamic": bool(vw.sub or vw.var), "pipeFrom": None, "params": {}})
    return arm


def _nested_texts(seg, kind):
    """Command texts executed while expanding seg's arguments (bash substitution bodies). PowerShell groups are taken
    from the raw command text instead (_ps_group_texts)."""
    if kind != "bash":
        return []
    args = seg.get("args") or []
    texts = []
    for i in seg.get("subst") or []:
        if 0 <= i < len(args):
            texts.extend(_subst_texts(args[i], kind))
    return texts


def _rules(command, kind, ctx, depth, budget, bases):
    """Rule ids for one command text. Substitution bodies and case arms are evaluated recursively (budget bounds the
    nesting; running out is G8). bases is the working-directory list the text starts in (None = root)."""
    parsed = rg_shparse.parse(command, kind, depth)
    signals = parsed.get("signals") or []
    if "unparsable" in signals:
        return ["G0"] if budget is None else ["G8"]
    segs = list(parsed.get("segments") or [])
    if kind == "bash":
        in_case = False
        for i, s in enumerate(segs):
            if (s.get("verb") or "") == "case" and not s.get("verbDynamic"):
                in_case = True
            if in_case:
                arm = _case_arm(s)
                if arm is not None:
                    segs[i] = arm
    text = command if isinstance(command, str) else ""
    ambiguous = "||" in text or (kind == "bash" and re.search(r"\(|(?<![&>|])&(?![&>])", text) is not None)
    left = depth if budget is None else budget
    stack, rules = [[0, bases, []]], []
    for i in range(len(segs)):
        d = segs[i].get("depth", 0)
        while len(stack) > 1 and stack[-1][0] > d:
            stack.pop()
        ctx["bases"] = stack[-1][1]
        rules.append(_segment_rule(segs, i, ctx))
        sub_kind = "pwsh" if kind == "pwsh" else "bash"
        cur = ctx["bases"]
        for body in _nested_texts(segs[i], sub_kind):
            if left <= 0:
                rules.append("G8")
                break
            rules.extend(_rules(body, sub_kind, ctx, depth, left - 1, cur))
        ctx["bases"] = cur
        _track_cwd(segs, i, stack, ctx, ambiguous)
    if kind == "pwsh":
        for body in _ps_group_texts(text):
            if left <= 0:
                rules.append("G8")
                break
            rules.extend(_rules(body, kind, ctx, depth, left - 1, bases))
    if any(s in signals for s in _SIGNAL_G8):
        rules.append("G8")
    return rules


def evaluate(command, shell, root, home, cfg_gate):
    """{"decision": "deny"|"ask"|None, "rule": rule id | None} for one Bash/PowerShell command line.

    Segment results combine as deny > ask > None; on a tie the first rule seen wins. Any internal error is G0 deny.
    Bodies of command substitutions ($(...), backticks, <(...), PowerShell $(...)/@(...)/(...)) and bash case arms
    run as commands, so they are evaluated like plain segments even under a non-destructive verb.
    """
    try:
        cfg = cfg_gate if isinstance(cfg_gate, dict) else {}
        depth = cfg.get("maxUnwrapDepth", 2)
        if not isinstance(depth, int) or isinstance(depth, bool):
            depth = 2
        allow = [a for a in (cfg.get("allowPaths") or []) if isinstance(a, str) and a]
        actions = cfg.get("ruleActions") if isinstance(cfg.get("ruleActions"), dict) else {}
        ctx = {"root": root if isinstance(root, str) else "", "home": home if isinstance(home, str) else "",
               "allow": allow}
        rules = _rules(command, _shell_kind(shell), ctx, depth, None, None)
        if "G0" in rules:
            return {"decision": "deny", "rule": "G0"}
        best = {"decision": None, "rule": None}
        for r in rules:
            if r is None:
                continue
            d = _action(r, actions)
            if d is None:
                continue
            if best["decision"] is None or _RANK[d] > _RANK[best["decision"]]:
                best = {"decision": d, "rule": r}
        return best
    except Exception:
        return {"decision": "deny", "rule": "G0"}
