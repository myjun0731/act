#!/usr/bin/env python
"""Public hygiene check (neutral): no private IPs, user home paths or private terms in files bound for the public repo.

Rules (fixed)
  private-ip  RFC 1918 IPv4 addresses (10/8, 172.16/12, 192.168/16)
  home-path   a Windows user profile path or a POSIX home path
  term#<n>    case-insensitive substring match against entry n of the private terms file. The term itself is never
              printed, so the output is safe to keep as evidence.

Private terms file
  ACT_PRIVATE_TERMS_FILE, else ~/.config/act/private-terms.txt. One entry per line, '#' starts a comment line.
  The file must live outside the repository (its real path under `git rev-parse --show-toplevel` -> exit 2).
  Missing file: WARN and skip the term check, or exit 2 with --require-terms (no empty pass). An empty file with
  --require-terms is exit 2 as well.

Always excluded: anything under a .sdlc/ directory (by rule, not by a local exclude), binary files (NUL byte),
files over 2MB (INFO).

Allow list (for files whose subject matter is a private network or a home path, e.g. a home-lab VLAN guide)
  ACT_NEUTRAL_ALLOW_FILE, else scripts/neutral-allow.txt next to this script. One entry per line, '#' comment lines:
      <rule> <path> max=<n>  # <reason>
  rule is private-ip or home-path; private terms can never be allowed. path is relative to the git top of the allow
  file (else its directory), forward slashes, no globs. The reason is required. Findings of that rule in that file are
  allowed while their count is at most n; above n every one of them is reported. A malformed entry is exit 2; an entry
  for a missing file is a WARN. Allowed findings are counted on an `INFO allowed=<n>` line and are not in findings=.
  --no-allow ignores the list (full audit).

Usage
  python scripts/check_neutral.py [--changed-since <ref>] [--require-terms] [--no-allow] [paths...]
  --changed-since <ref>  add `git diff --name-only <ref>` (working tree vs ref, staged included) and
                         `git ls-files --others --exclude-standard` (untracked). No shell substitution needed, so the
                         command is the same in PowerShell and bash.
  paths                  files or directories (directories are walked, .git and .sdlc skipped)
Output: `ERROR <file>:<line> <rule>` per finding; last line always `[neutral] files=<n> terms=<m> findings=<k>`.
Exit: 0 no findings (WARN allowed), 1 findings, 2 configuration error.
"""
import argparse, os, re, subprocess, sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]
RULES = (
    ("private-ip", re.compile(r"\b(10\.\d+|172\.(1[6-9]|2\d|3[01])|192\.168)\.\d+\.\d+\b")),
    ("home-path", re.compile(r"[A-Za-z]:\\Users\\|/home/[a-z]")),
)
TERMS_ENV = "ACT_PRIVATE_TERMS_FILE"
ALLOW_ENV = "ACT_NEUTRAL_ALLOW_FILE"
ALLOW_DEFAULT = ROOT / "scripts" / "neutral-allow.txt"
ALLOWABLE = {name for name, _ in RULES}
ALLOW_LINE = re.compile(r"^(?P<rule>\S+)\s+(?P<path>\S+)\s+max=(?P<max>[1-9]\d*)\s*#\s*(?P<reason>\S.*)$")
MAX_BYTES = 2 * 1024 * 1024
SKIP_DIRS = {".git", ".sdlc"}


class ConfigError(Exception):
    """Configuration error: exit 2."""


def _git(args, cwd):
    """stdout of a git command, or None when git is missing or the command fails."""
    try:
        p = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if p.returncode != 0:
        return None
    return p.stdout.decode("utf-8", "replace")


def _toplevel(cwd):
    out = _git(["rev-parse", "--show-toplevel"], cwd)
    return Path(out.strip()).resolve() if out and out.strip() else None


def _is_under(path, base):
    try:
        path.relative_to(base)
        return True
    except ValueError:
        return False


def load_terms(require):
    """Return (terms list, messages). Raises ConfigError for a configuration error."""
    raw = os.environ.get(TERMS_ENV)
    p = Path(raw).expanduser() if raw else Path.home() / ".config" / "act" / "private-terms.txt"
    real = p.resolve()
    repos = {r for r in (_toplevel(os.getcwd()), _toplevel(str(ROOT))) if r is not None}
    if any(_is_under(real, r) for r in repos):
        raise ConfigError("private terms file must be outside the repository")
    if not real.is_file():
        if require:
            raise ConfigError("private terms file required")
        return [], ["WARN private terms file not found; term check skipped"]
    try:
        text = real.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as e:
        raise ConfigError(f"cannot read private terms file ({type(e).__name__})")
    terms = []
    for line in text.splitlines():
        s = line.strip()
        if s and not s.startswith("#"):
            terms.append(s.casefold())
    if not terms:
        if require:
            raise ConfigError("private terms file has no entries")
        return [], ["WARN private terms file has no entries; term check skipped"]
    return terms, []


def load_allow(disabled):
    """Return ({(normcased real path, rule): max}, messages). Raises ConfigError for a malformed list."""
    if disabled:
        return {}, []
    raw = os.environ.get(ALLOW_ENV)
    p = Path(raw).expanduser() if raw else ALLOW_DEFAULT
    if not p.is_file():
        if raw:
            raise ConfigError("allow file not found")
        return {}, []
    base = _toplevel(str(p.resolve().parent)) or p.resolve().parent
    try:
        text = p.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as e:
        raise ConfigError(f"cannot read allow file ({type(e).__name__})")
    allow, msgs = {}, []
    for n, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        m = ALLOW_LINE.match(s)
        if not m:
            raise ConfigError(f"allow file line {n}: expected '<rule> <path> max=<n>  # <reason>'")
        rule, rel = m.group("rule"), m.group("path")
        if rule not in ALLOWABLE:
            raise ConfigError(f"allow file line {n}: rule {rule!r} cannot be allowed")
        if "\\" in rel or any(c in rel for c in "*?[") or rel.startswith("/") or ".." in rel.split("/"):
            raise ConfigError(f"allow file line {n}: path must be relative, forward slashes, no globs")
        target = (base / rel).resolve()
        if not target.is_file():
            msgs.append(f"WARN allow entry for missing file: {rel}")
            continue
        key = (os.path.normcase(str(target)), rule)
        if key in allow:
            raise ConfigError(f"allow file line {n}: duplicate entry")
        allow[key] = int(m.group("max"))
    return allow, msgs


def apply_allow(path, found, allow):
    """Split findings into (reported, allowed count) using the allow list."""
    if not allow or not found:
        return found, 0
    key = os.path.normcase(str(path.resolve()))
    reported, allowed = [], 0
    for rule in {r for _, r in found}:
        hits = [f for f in found if f[1] == rule]
        cap = allow.get((key, rule))
        if cap is not None and len(hits) <= cap:
            allowed += len(hits)
        else:
            reported += hits
    reported.sort()
    return reported, allowed


def _excluded(path, top):
    """True when a .sdlc/.git directory is on the path, counted from the repository top when the file is inside it."""
    real = path.resolve()
    parts = real.relative_to(top).parts if top is not None and _is_under(real, top) else path.parts
    return any(part in SKIP_DIRS for part in parts[:-1])


def changed_files(ref):
    cwd = os.getcwd()
    top = _toplevel(cwd)
    if top is None:
        raise ConfigError("--changed-since needs a git repository")
    diff = _git(["-c", "core.quotepath=off", "diff", "--name-only", "-z", ref], str(top))
    if diff is None:
        raise ConfigError(f"git diff failed for ref {ref!r}")
    others = _git(["-c", "core.quotepath=off", "ls-files", "--others", "--exclude-standard", "-z"], str(top))
    if others is None:
        raise ConfigError("git ls-files failed")
    out = []
    for name in (diff + others).split("\0"):
        if name:
            p = top / name
            if p.is_file():          # a deleted file is listed by diff but has nothing to scan
                out.append(p)
    return out


def expand(paths):
    out = []
    for raw in paths:
        p = Path(raw)
        if p.is_file():
            out.append(p)
        elif p.is_dir():
            for dp, dns, fns in os.walk(p):
                dns[:] = sorted(d for d in dns if d not in SKIP_DIRS)
                out += [Path(dp) / fn for fn in sorted(fns)]
        else:
            raise ConfigError(f"path not found: {raw}")
    return out


def _display(p):
    try:
        rel = os.path.relpath(p)
    except ValueError:       # another drive on Windows
        rel = str(p)
    if rel.startswith(".."):
        rel = str(p)
    return rel.replace(os.sep, "/")


def scan(path, terms):
    """Return (scanned: bool, findings list of (line, rule), info message or None)."""
    try:
        size = path.stat().st_size
        if size > MAX_BYTES:
            return False, [], f"INFO {_display(path)} skipped (over 2MB)"
        data = path.read_bytes()
    except OSError as e:
        return False, [], f"INFO {_display(path)} unreadable ({type(e).__name__})"
    if b"\0" in data:
        return False, [], None
    text = data.decode("utf-8", "replace")
    found = []
    for n, line in enumerate(text.splitlines(), 1):
        for name, rx in RULES:
            if rx.search(line):
                found.append((n, name))
        if terms:
            low = line.casefold()
            for i, t in enumerate(terms, 1):
                if t in low:
                    found.append((n, f"term#{i}"))
    return True, found, None


def run(a):
    terms, msgs = load_terms(a.require_terms)
    allow, amsgs = load_allow(a.no_allow)
    for m in msgs + amsgs:
        print(m)
    if not a.paths and not a.changed_since:
        raise ConfigError("nothing to check: give paths or --changed-since <ref>")
    files = expand(a.paths)
    if a.changed_since:
        files += changed_files(a.changed_since)
    top = _toplevel(os.getcwd())
    seen, scanned, findings, allowed = set(), 0, 0, 0
    for p in files:
        key = os.path.normcase(str(p.resolve()))
        if key in seen or _excluded(p, top):
            continue
        seen.add(key)
        ok, found, info = scan(p, terms)
        if info:
            print(info)
        if not ok:
            continue
        scanned += 1
        found, ok_n = apply_allow(p, found, allow)
        allowed += ok_n
        for n, rule in found:
            print(f"ERROR {_display(p)}:{n} {rule}")
        findings += len(found)
    if allowed:
        print(f"INFO allowed={allowed} (allow list)")
    return scanned, len(terms), findings


def main():
    ap = argparse.ArgumentParser(description="public hygiene check (private IP, home path, private terms)")
    ap.add_argument("--changed-since", metavar="REF", help="also check files changed since REF plus untracked files")
    ap.add_argument("--require-terms", action="store_true", help="fail (exit 2) when the private terms file is missing")
    ap.add_argument("--no-allow", action="store_true", help="ignore the allow list (full audit)")
    ap.add_argument("paths", nargs="*")
    a = ap.parse_args()
    try:
        scanned, nterms, findings = run(a)
    except ConfigError as e:
        print(f"ERROR {e}")
        print("[neutral] files=0 terms=0 findings=0")
        sys.exit(2)
    print(f"[neutral] files={scanned} terms={nterms} findings={findings}")
    sys.exit(1 if findings else 0)


if __name__ == "__main__":
    main()
