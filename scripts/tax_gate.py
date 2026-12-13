#!/usr/bin/env python
"""Taxonomy bundle gate (D-T-26, D-T-P4): run the fixed check sequence, record ledger/B<n>.gate.json, commit once.

Sequence (fixed order; names are stable and are the keys of --steps-file)
  0 stage     write docs/taxonomy/stage.json = {"bundle": "B<n>"} (D-T-P3). Restored on failure.
  1 validate  `claude plugin validate .` and `claude plugin validate plugins/<p>` for every plugin. Each run of
              this step uses a fresh temporary CLAUDE_CONFIG_DIR (removed afterwards); the caller's config dir is
              neither read nor written.
  2 refs      check_refs.py --strict
  3 skills    check_skills.py: exit 0, ERROR 0 and WARN <= 14 read from its `[skillcheck] ERROR n . WARN m` line
              (AC-010-1). A missing summary line fails the step (never an empty pass).
  4 neutral   check_neutral.py --require-terms --changed-since <base>
  5 taxonomy  check_taxonomy.py verify --after B<n>, meta, docs, residue --bundle B<n>, attrib --before <base>,
              preserve --bundle B<n> --before <base> (B2..B4), versions --since <base>, hooks --base <base>,
              cost check (B5 onward)
  6 gen       gen_taxonomy.py --check
  7 harness   test_hooks.py (all cases, once), run without PYTHONIOENCODING/PYTHONUTF8 (hooks see the platform
              encoding, as under Claude Code). PASS/total/xfail/skip/seconds go to gate.json "harness". A missing
              `[hooktest]` summary line, a FAIL summary or a total of 0 fails the step (never an empty pass).
  8 record    ledger/B<n>.gate.json (every command's argv, exit, ERROR and WARN counts, seconds)
  9 commit    only when 1..7 all pass: `git add -u` plus stage.json (tracked and staged changes only; new bundle
              files are `git add`-ed before the gate) and one local commit whose message ends with
              `Taxonomy-Bundle: B<n>` and the --trailer lines (attribution). Nothing is pushed or published.
              Untracked files that git would add stop the gate before step 0 (exit 2) unless --add-untracked
              (then `git add -A`), so a stray local file never lands in the bundle commit.
  The first failing step stops the run (later steps are recorded as "skipped"); no commit is made and stage.json is
  put back. Steps 1..6 are the static checks.

Revert check (--revert-check X, AC-021-2, TC-30)
  Needs a clean tracked tree. Runs `git revert --no-commit X`, then `git diff --cached --quiet X^` (tree identity),
  then the static checks 1..6 only, and compares each step's exit codes with the gate record of X^ (the bundle named
  by the `Taxonomy-Bundle:` trailer of X^, or --expect-gate FILE). Always ends with `git revert --abort`.
  --base defaults to the base recorded in that gate record. Result: ledger/B<n>.revert.json.

Steps file (test fixtures, TC-30): JSON object {step name: [[argv...], ...]} replacing the default commands of the
named steps; the order cannot change. Tokens {python} {repo} {base} {bundle} are replaced in every argv element.

Usage
  python scripts/tax_gate.py --bundle B<n> --base REV [--trailer LINE]... [--message SUBJECT]
  python scripts/tax_gate.py --bundle B<n> --revert-check COMMIT [--base REV] [--expect-gate FILE]
  common: [--repo DIR] [--ledger DIR] [--steps-file FILE]; gate mode: [--add-untracked]
Output: one `[gate] <n> <step> exit=<codes> ...` line per step; last line always
`[gate] bundle=B<n> mode=gate|revert passed=true|false ...`.
Exit: 0 passed, 1 a step failed (or tree differs / codes differ), 2 configuration error.
"""
import argparse, json, os, platform, re, shutil, subprocess, sys, tempfile, time
from datetime import datetime, timezone
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]
LEDGER_REL = ".sdlc/act-plugin-taxonomy/ledger"
STAGE_REL = "docs/taxonomy/stage.json"
BUNDLES = ("B0", "B1", "B2", "B3", "B4", "B5", "B6a", "B6b", "B6c", "B6d", "B6e")
STEPS = ("validate", "refs", "skills", "neutral", "taxonomy", "gen", "harness")
STATIC = STEPS[:6]
WARN_LIMIT = 14                      # AC-010-1
TRAILER = "Taxonomy-Bundle"
STATIC_TIMEOUT = 1800
HARNESS_TIMEOUT = 4 * 3600
TAIL_LINES = 30

SKILL_SUMMARY = re.compile(r"\[skillcheck\]\s+ERROR\s+(\d+)\s*\S\s*WARN\s+(\d+)")
GENERIC_SUMMARY = re.compile(r"^\[\w+\]\s+ERROR\s+(\d+)\s*\S\s*WARN\s+(\d+)", re.M)
FINDING_LINE = re.compile(r"^\s*(?:\S\s+)?\[?(ERROR|WARN)\]?[\s:]", re.M)
HARNESS_LINE = re.compile(r"\[hooktest\]\s+(PASS|FAIL)\s+(\d+)/(\d+)(?:\s+\(xfail\s+(\d+)\))?(?:\s+\(skip\s+(\d+)\))?")


class ConfigError(Exception):
    """Configuration error: exit 2."""


# ---------------------------------------------------------------- git and process helpers

def git(args, repo, check=True, stdin=None):
    try:
        p = subprocess.run(["git"] + list(args), cwd=str(repo), capture_output=True, timeout=300, input=stdin)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise ConfigError("git %s: %s" % (" ".join(args), e))
    out = p.stdout.decode("utf-8", "replace")
    if check and p.returncode != 0:
        raise ConfigError("git %s failed: %s" % (" ".join(args), p.stderr.decode("utf-8", "replace").strip()))
    return p.returncode, out


def rev(repo, ref):
    code, out = git(["rev-parse", "--verify", "--quiet", ref + "^{commit}"], repo, check=False)
    if code != 0 or not out.strip():
        raise ConfigError("unknown revision %s" % ref)
    return out.strip()


def bundle_trailer(repo, commit):
    _, out = git(["log", "-1", "--format=%B", commit], repo)
    found = None
    for line in out.splitlines():
        m = re.match(r"^%s:\s*(\S+)\s*$" % TRAILER, line.strip())
        if m:
            found = m.group(1)
    return found


def tracked_dirty(repo):
    _, out = git(["status", "--porcelain", "--untracked-files=no"], repo)
    return [l for l in out.splitlines() if l.strip()]


IO_ENCODING_VARS = ("PYTHONIOENCODING", "PYTHONUTF8")


def step_env(name, extra_env=None):
    """Environment of a step's commands. The static checks get PYTHONIOENCODING=utf-8 (their output is parsed). The
    harness runs with the encoding variables removed (also when the caller set them): Claude Code starts hooks with
    the platform's own stdin/stdout encoding (cp949 on a Korean Windows), so a hook that only works under UTF-8
    must fail here instead of passing (V085)."""
    env = dict(os.environ)
    if name == "harness":
        for k in IO_ENCODING_VARS:
            env.pop(k, None)
    else:
        env["PYTHONIOENCODING"] = "utf-8"
    if extra_env:
        env.update(extra_env)
    return env


def run_cmd(argv, repo, timeout, *, extra_env=None, step=None):
    env = step_env(step, extra_env)
    t0 = time.time()
    try:
        p = subprocess.run(argv, cwd=str(repo), capture_output=True, timeout=timeout, env=env)
        code = p.returncode
        out = p.stdout.decode("utf-8", "replace") + p.stderr.decode("utf-8", "replace")
    except FileNotFoundError as e:
        code, out = 127, "command not found: %s" % e
    except subprocess.TimeoutExpired as e:
        code = 124
        out = (e.stdout or b"").decode("utf-8", "replace") + "\n[gate] timeout after %ss" % timeout
    except OSError as e:
        code, out = 126, "cannot run: %s" % e
    return code, out, round(time.time() - t0, 2)


def counts(text):
    """(errors, warns) of a command's output: a `[tool] ERROR n . WARN m` summary line wins, else finding lines."""
    m = None
    for m in GENERIC_SUMMARY.finditer(text):
        pass
    if m:
        return int(m.group(1)), int(m.group(2))
    e = w = 0
    for f in FINDING_LINE.finditer(text):
        if f.group(1) == "ERROR":
            e += 1
        else:
            w += 1
    return e, w


# ---------------------------------------------------------------- step table

def bundle_index(bundle):
    return BUNDLES.index(bundle)


def default_steps(bundle, repo):
    """{step: [argv template, ...]} for the real repository. Tokens are filled by fill()."""
    py = "{python}"
    plugins = sorted(p.parent.parent.relative_to(repo).as_posix()
                     for p in (repo / "plugins").glob("*/.claude-plugin/plugin.json"))
    tax = [py, "scripts/check_taxonomy.py"]
    taxonomy = [tax + ["verify", "--after", "{bundle}"], tax + ["meta"], tax + ["docs"],
                tax + ["residue", "--bundle", "{bundle}"], tax + ["attrib", "--before", "{base}"]]
    i = bundle_index(bundle)
    if bundle_index("B2") <= i <= bundle_index("B4"):
        taxonomy.append(tax + ["preserve", "--bundle", "{bundle}", "--before", "{base}"])
    taxonomy += [tax + ["versions", "--since", "{base}"], tax + ["hooks", "--base", "{base}"]]
    if i >= bundle_index("B5"):
        taxonomy.append(tax + ["cost", "check"])
    return {
        "validate": [["claude", "plugin", "validate", "."]] + [["claude", "plugin", "validate", p] for p in plugins],
        "refs": [[py, "scripts/check_refs.py", "--strict"]],
        "skills": [[py, "scripts/check_skills.py"]],
        "neutral": [[py, "scripts/check_neutral.py", "--require-terms", "--changed-since", "{base}"]],
        "taxonomy": taxonomy,
        "gen": [[py, "scripts/gen_taxonomy.py", "--check"]],
        "harness": [[py, "scripts/test_hooks.py"]],
    }


def load_steps_file(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ConfigError("steps file %s: %s" % (path, e))
    if not isinstance(data, dict):
        raise ConfigError("steps file must be a JSON object")
    for k, v in data.items():
        if k not in STEPS:
            raise ConfigError("steps file: unknown step %s (known: %s)" % (k, ", ".join(STEPS)))
        if not (isinstance(v, list) and v and all(isinstance(a, list) and a and all(isinstance(s, str) for s in a)
                                                  for a in v)):
            raise ConfigError("steps file: %s must be a non-empty list of argv lists" % k)
    return data


def fill(argv, tokens):
    out = []
    for s in argv:
        for k, v in tokens.items():
            s = s.replace("{%s}" % k, v)
        out.append(s)
    return out


# ---------------------------------------------------------------- running steps

def make_cfg():
    """(path, None) for a fresh temporary CLAUDE_CONFIG_DIR, or (None, reason) when it cannot be created."""
    try:
        # module attribute on purpose: the cfgfault fixture replaces tempfile.mkdtemp
        return tempfile.mkdtemp(prefix="tax_gate_cfg_"), None
    except OSError as e:
        return None, "cannot create temporary CLAUDE_CONFIG_DIR: " + type(e).__name__


def discard_cfg(path):
    """Best-effort removal of a temporary CLAUDE_CONFIG_DIR. Never raises OSError and never prints the path."""
    def retry(func, p, _exc):
        try:
            os.chmod(p, 0o700)
            func(p)
        except OSError:
            pass                          # keep removing the rest; the exists() check below reports leftovers
    failed = False
    try:
        # module attribute on purpose: the cfgfault fixture replaces shutil.rmtree
        if sys.version_info >= (3, 12):
            shutil.rmtree(path, onexc=retry)
        else:
            shutil.rmtree(path, onerror=retry)
    except OSError:
        failed = True
    if failed or os.path.exists(path):
        print("[gate] warn: temporary CLAUDE_CONFIG_DIR not removed", file=sys.stderr)


def run_step(name, cmds, repo, tokens):
    timeout = HARNESS_TIMEOUT if name == "harness" else STATIC_TIMEOUT
    rec = {"step": name, "no": STEPS.index(name) + 1, "commands": []}
    ok = True
    text_all = ""
    cfg = cfg_err = None
    try:
        if name == "validate":            # the only step that runs the claude CLI: fresh config dir per step run
            cfg, cfg_err = make_cfg()
        extra = {"CLAUDE_CONFIG_DIR": cfg} if cfg else None
        for tpl in cmds:
            argv = fill(tpl, tokens)
            if cfg_err:
                code, out, secs = 126, cfg_err, 0
            else:
                code, out, secs = run_cmd(argv, repo, timeout, extra_env=extra, step=name)
            e, w = counts(out)
            c = {"argv": argv, "exit": code, "errors": e, "warns": w, "seconds": secs}
            if code != 0:
                c["tail"] = out.splitlines()[-TAIL_LINES:]
                ok = False
            rec["commands"].append(c)
            text_all += out + "\n"
    finally:
        if cfg:
            discard_cfg(cfg)
    rec["exits"] = [c["exit"] for c in rec["commands"]]
    rec["errors"] = sum(c["errors"] for c in rec["commands"])
    rec["warns"] = sum(c["warns"] for c in rec["commands"])
    rec["seconds"] = round(sum(c["seconds"] for c in rec["commands"]), 2)
    notes = []
    if cfg_err:
        notes.append("no temporary CLAUDE_CONFIG_DIR")
    if name == "skills":
        m = None
        for m in SKILL_SUMMARY.finditer(text_all):
            pass
        if not m:
            ok = False
            notes.append("no [skillcheck] summary line")
        else:
            rec["errors"], rec["warns"] = int(m.group(1)), int(m.group(2))
            if rec["errors"]:
                ok = False
                notes.append("ERROR %d > 0" % rec["errors"])
            if rec["warns"] > WARN_LIMIT:
                ok = False
                notes.append("WARN %d > %d" % (rec["warns"], WARN_LIMIT))
        rec["warnLimit"] = WARN_LIMIT
    if name == "harness":
        m = None
        for m in HARNESS_LINE.finditer(text_all):
            pass
        h = {"seconds": rec["seconds"], "pass": None, "total": None, "failed": None, "xfail": None, "skip": None}
        if m:
            total = int(m.group(3))
            failed = 0 if m.group(1) == "PASS" else int(m.group(2))
            h.update({"total": total, "failed": failed, "pass": total - failed, "xfail": int(m.group(4) or 0),
                      "skip": int(m.group(5) or 0)})
            if h["skip"]:                     # a SKIP is not a pass: recorded and shown, never folded into PASS
                notes.append("harness skip %d (not run here)" % h["skip"])
            if failed or total == 0:          # never an empty pass, never a FAIL summary that exited 0
                ok = False
                notes.append("harness summary %s %s/%s" % (m.group(1), m.group(2), m.group(3)))
        else:
            ok = False                        # same rule as the skills step: no summary line is no pass
            notes.append("no [hooktest] summary line")
        rec["harness"] = h
    rec["passed"] = ok
    rec["notes"] = notes
    return rec


def print_step(rec):
    extra = " ".join(rec.get("notes") or [])
    print("[gate] %d %s exit=%s errors=%d warns=%d %s%s" % (
        rec["no"], rec["step"], ",".join(str(x) for x in rec["exits"]), rec["errors"], rec["warns"],
        "PASS" if rec["passed"] else "FAIL", (" " + extra) if extra else ""))


def run_sequence(names, table, repo, tokens):
    """Run steps in order, stop at the first failure. Returns (records, passed)."""
    recs, passed = [], True
    for name in names:
        if not passed:
            recs.append({"step": name, "no": STEPS.index(name) + 1, "skipped": True, "passed": False})
            print("[gate] %d %s SKIPPED" % (STEPS.index(name) + 1, name))
            continue
        rec = run_step(name, table[name], repo, tokens)
        print_step(rec)
        recs.append(rec)
        passed = rec["passed"]
    return recs, passed


def dump_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=2) + "\n"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(data)


def base_record(args, repo, mode):
    return {"bundle": args.bundle, "mode": mode, "os": platform.system(), "python": platform.python_version(),
            "startedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "warnLimit": WARN_LIMIT,
            "head": rev(repo, "HEAD")}


# ---------------------------------------------------------------- gate mode

def write_stage(repo, bundle):
    path = repo / STAGE_REL
    old = path.read_bytes() if path.exists() else None
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"bundle": bundle}, sort_keys=True, ensure_ascii=False, indent=2) + "\n")
    return old


def restore_stage(repo, old):
    path = repo / STAGE_REL
    if old is None:
        if path.exists():
            path.unlink()
    else:
        path.write_bytes(old)


def untracked(repo):
    """Untracked files git would add (not ignored), POSIX paths relative to the repo, without stage.json."""
    _, out = git(["-c", "core.quotepath=off", "ls-files", "--others", "--exclude-standard", "-z"], repo)
    return sorted(f for f in out.split("\0") if f and f != STAGE_REL)


def commit(repo, bundle, subject, trailers, add_untracked=False):
    """Stage the tracked changes (`git add -u`) and stage.json, plus every untracked file only with
    --add-untracked (`git add -A`), then make one local commit."""
    if add_untracked:
        git(["add", "-A"], repo)
    else:
        git(["add", "-u"], repo)
        git(["add", "--", STAGE_REL], repo)
    code, _ = git(["diff", "--cached", "--quiet"], repo, check=False)
    if code == 0:
        return None, "nothing to commit"
    lines = [subject, "", "%s: %s" % (TRAILER, bundle)] + list(trailers)
    fd, tmp = tempfile.mkstemp(prefix="tax_gate_msg_", suffix=".txt")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
        code, out = git(["commit", "-q", "-F", tmp], repo, check=False)
    finally:
        os.unlink(tmp)
    if code != 0:
        return None, "git commit failed: %s" % out.strip()
    return rev(repo, "HEAD"), None


def gate(args, repo, table, ledger):
    base = rev(repo, args.base)
    stray = untracked(repo)
    if stray and not args.add_untracked:
        shown = ", ".join(stray[:5]) + (" ..." if len(stray) > 5 else "")
        raise ConfigError("%d untracked file(s) would be swept into the bundle commit: %s. `git add` the bundle's "
                          "new files first (the commit takes tracked changes only), or pass --add-untracked"
                          % (len(stray), shown))
    rec = base_record(args, repo, "gate")
    rec["base"] = base
    tokens = {"python": sys.executable, "repo": str(repo), "base": base, "bundle": args.bundle}
    old = write_stage(repo, args.bundle)
    print("[gate] 0 stage %s=%s" % (STAGE_REL, args.bundle))
    try:
        steps, passed = run_sequence(STEPS, table, repo, tokens)
    except BaseException:
        restore_stage(repo, old)
        raise
    rec["steps"] = steps
    rec["harness"] = next((s.get("harness") for s in steps if s["step"] == "harness" and "harness" in s), None)
    rec["passed"] = passed
    rec["commit"] = None
    path = ledger / ("%s.gate.json" % args.bundle)
    if not passed:
        restore_stage(repo, old)
        rec["stageRestored"] = True
        dump_json(path, rec)
        print("[gate] 8 record %s" % path.as_posix())
        print("[gate] bundle=%s mode=gate passed=false commit=none" % args.bundle)
        return 1
    dump_json(path, rec)
    print("[gate] 8 record %s" % path.as_posix())
    subject = args.message or "taxonomy(%s): bundle gate passed" % args.bundle
    sha, err = commit(repo, args.bundle, subject, args.trailer, args.add_untracked)
    if err:
        rec["passed"] = False
        rec["commitError"] = err
        dump_json(path, rec)
        print("[gate] 9 commit FAIL %s" % err)
        print("[gate] bundle=%s mode=gate passed=false commit=none" % args.bundle)
        return 1
    rec["commit"] = sha
    dump_json(path, rec)
    print("[gate] 9 commit %s" % sha)
    print("[gate] bundle=%s mode=gate passed=true commit=%s" % (args.bundle, sha[:12]))
    return 0


# ---------------------------------------------------------------- revert mode

def load_expected(args, repo, ledger, parent):
    if args.expect_gate:
        path = Path(args.expect_gate)
    else:
        b = bundle_trailer(repo, parent)
        if not b:
            raise ConfigError("parent %s has no %s trailer; pass --expect-gate FILE" % (parent[:12], TRAILER))
        path = ledger / ("%s.gate.json" % b)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ConfigError("expected gate record %s: %s" % (path, e))
    if not data.get("passed"):
        raise ConfigError("expected gate record %s did not pass" % path)
    return path, data


def revert_check(args, repo, table, ledger):
    target = rev(repo, args.revert_check)
    parent = rev(repo, target + "^")
    dirty = tracked_dirty(repo)
    if dirty:
        raise ConfigError("tracked tree not clean (%d entries); commit or stash first" % len(dirty))
    exp_path, expected = load_expected(args, repo, ledger, parent)
    base = rev(repo, args.base) if args.base else rev(repo, expected.get("base") or parent)
    rec = base_record(args, repo, "revert")
    rec.update(target=target, parent=parent, base=base, expectedRecord=exp_path.as_posix())
    tokens = {"python": sys.executable, "repo": str(repo), "base": base, "bundle": args.bundle}
    code, out = git(["revert", "--no-commit", target], repo, check=False)
    try:
        if code != 0:
            rec.update(passed=False, revertError=out.strip() or "git revert failed")
            print("[gate] revert FAIL git revert --no-commit %s" % target[:12])
            steps, tree_equal, diffs = [], False, []
        else:
            code, _ = git(["diff", "--cached", "--quiet", parent], repo, check=False)
            tree_equal = code == 0
            print("[gate] revert tree %s %s" % ("EQUAL" if tree_equal else "DIFFERS", parent[:12]))
            steps = []
            for name in STATIC:
                s = run_step(name, table[name], repo, tokens)
                print_step(s)
                steps.append(s)
            exp_by = {s["step"]: s.get("exits") for s in expected.get("steps", [])}
            diffs = []
            for s in steps:
                want = exp_by.get(s["step"])
                if want != s["exits"]:
                    diffs.append({"step": s["step"], "expected": want, "actual": s["exits"]})
                    print("[gate] revert %s exit %s != expected %s" % (s["step"], s["exits"], want))
            rec["passed"] = tree_equal and not diffs
        rec.update(treeEqual=tree_equal, steps=steps, exitDiffs=diffs)
    finally:
        acode, aout = git(["revert", "--abort"], repo, check=False)
        if acode != 0:
            git(["reset", "-q", "--merge"], repo, check=False)
        rec["aborted"] = not tracked_dirty(repo)
    if not rec["aborted"]:
        rec["passed"] = False
        print("[gate] revert abort left the tree dirty")
    path = ledger / ("%s.revert.json" % args.bundle)
    dump_json(path, rec)
    print("[gate] record %s" % path.as_posix())
    print("[gate] bundle=%s mode=revert passed=%s tree=%s" % (
        args.bundle, "true" if rec["passed"] else "false", "equal" if rec.get("treeEqual") else "differs"))
    return 0 if rec["passed"] else 1


# ---------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description="Taxonomy bundle gate (D-T-26)")
    ap.add_argument("--bundle", required=True, help="B0..B5, B6a..B6e")
    ap.add_argument("--base", help="bundle base revision (required unless --revert-check)")
    ap.add_argument("--revert-check", metavar="COMMIT", help="revert tree-identity check of a bundle commit")
    ap.add_argument("--expect-gate", metavar="FILE", help="gate record to compare in --revert-check")
    ap.add_argument("--repo", default=str(ROOT), help="repository root (default: this repo)")
    ap.add_argument("--ledger", help="ledger directory (default: <repo>/%s)" % LEDGER_REL)
    ap.add_argument("--steps-file", help="JSON {step: [[argv...], ...]} replacing default commands")
    ap.add_argument("--message", help="commit subject")
    ap.add_argument("--trailer", action="append", default=[], help="extra commit trailer line (repeatable)")
    ap.add_argument("--add-untracked", action="store_true",
                    help="gate mode: commit untracked files too (git add -A); without it untracked files stop the gate")
    args = ap.parse_args(argv)
    mode = "revert" if args.revert_check else "gate"
    try:
        if args.bundle not in BUNDLES:
            raise ConfigError("unknown bundle %s (known: %s)" % (args.bundle, ", ".join(BUNDLES)))
        if mode == "gate" and not args.base:
            raise ConfigError("--base is required")
        if mode == "gate" and args.expect_gate:
            raise ConfigError("--expect-gate needs --revert-check")
        repo = Path(args.repo).resolve()
        code, top = git(["rev-parse", "--show-toplevel"], repo, check=False)
        if code != 0:
            raise ConfigError("%s is not a git repository" % repo)
        repo = Path(top.strip()).resolve()
        ledger = Path(args.ledger).resolve() if args.ledger else repo / LEDGER_REL
        table = default_steps(args.bundle, repo)
        if args.steps_file:
            table.update(load_steps_file(args.steps_file))
        return revert_check(args, repo, table, ledger) if mode == "revert" else gate(args, repo, table, ledger)
    except ConfigError as e:
        print("CONFIG %s" % e)
        print("[gate] bundle=%s mode=%s passed=false config-error" % (args.bundle, mode))
        return 2


if __name__ == "__main__":
    sys.exit(main())
