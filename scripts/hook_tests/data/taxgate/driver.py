"""Fixture driver for the tax.gate.* cases (TC-30, TC-31, TC-08): scripts/tax_gate.py against a throwaway git repository.

Usage: python driver.py MODE WORKDIR
  MODE   order | fail | warn14 | revert | passcount
  WORKDIR  an empty scratch directory (the case's <TMP>); the git repository, fake checks, steps files and the ledger
           are all created under it. Nothing outside WORKDIR is written.

Every fake check is one call of this file's `check` sub-command: it appends its label to WORKDIR/calls.log, prints the
given text and exits with the given code. Prints `<mode> ok` and exits 0 when every assertion holds, otherwise prints
`DRIVER-FAIL <reason>` lines and exits 1. Standard library only.
"""
import json
import os
import subprocess
import sys

HERE = os.path.abspath(__file__)
REPO = os.path.abspath(os.path.join(os.path.dirname(HERE), "..", "..", "..", ".."))
GATE = os.path.join(REPO, "scripts", "tax_gate.py")
SKILLS_OK = "[skillcheck] ERROR 0 · WARN 14 · total 14"
SKILLS_15 = "[skillcheck] ERROR 0 · WARN 15 · total 15"
ORDER = ["validate.root", "validate.plugin", "refs", "skills", "neutral", "taxonomy.verify", "taxonomy.meta", "gen",
         "harness"]

FAILS = []


def expect(cond, why):
    if not cond:
        FAILS.append(why)
        print("DRIVER-FAIL " + why)


def sub_check(argv):
    """check LOG LABEL CODE [TEXT]"""
    log, label, code = argv[0], argv[1], int(argv[2])
    with open(log, "a", encoding="utf-8", newline="\n") as f:
        f.write(label + "\n")
    if len(argv) > 3:
        sys.stdout.buffer.write((argv[3] + "\n").encode("utf-8"))
    return code


def git(repo, *args):
    p = subprocess.run(["git"] + list(args), cwd=repo, capture_output=True)
    if p.returncode != 0:
        raise SystemExit("DRIVER-FAIL git %s: %s" % (" ".join(args), p.stderr.decode("utf-8", "replace").strip()))
    return p.stdout.decode("utf-8", "replace").strip()


def make_repo(work):
    repo = os.path.join(work, "repo")
    os.makedirs(repo)
    git(repo, "init", "-q")
    for k, v in (("user.name", "fixture"), ("user.email", "fixture@example.invalid"), ("commit.gpgsign", "false"),
                 ("core.autocrlf", "false")):
        git(repo, "config", k, v)
    write(os.path.join(repo, "a.txt"), "one\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    return repo


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def steps_file(work, name, codes=None, texts=None):
    """{step: [[argv], ...]} with one fake check per label of ORDER."""
    codes, texts = codes or {}, texts or {}
    log = os.path.join(work, "calls.log")
    table = {}
    for label in ORDER:
        step = label.split(".")[0]
        argv = ["{python}", HERE, "check", log, label, str(codes.get(label, 0))]
        if label in texts:
            argv.append(texts[label])
        table.setdefault(step, []).append(argv)
    path = os.path.join(work, name)
    write(path, json.dumps(table, indent=2))
    return path


def default_texts(harness_pass=5):
    return {"skills": SKILLS_OK, "harness": "[hooktest] PASS %d/%d (xfail 0) os=x" % (harness_pass, harness_pass)}


def run_gate(repo, work, *args):
    argv = [sys.executable, GATE, "--repo", repo, "--ledger", os.path.join(work, "ledger")] + list(args)
    p = subprocess.run(argv, capture_output=True, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    out = p.stdout.decode("utf-8", "replace") + p.stderr.decode("utf-8", "replace")
    sys.stdout.write(out)
    return p.returncode, out


def calls(work):
    path = os.path.join(work, "calls.log")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    os.unlink(path)
    return lines


def record(work, name):
    with open(os.path.join(work, "ledger", name), encoding="utf-8") as f:
        return json.load(f)


def gate_commit(repo, work, bundle, change, harness_pass=5):
    """Change a file, run a passing gate for bundle, return the new HEAD."""
    write(os.path.join(repo, "a.txt"), change)
    sf = steps_file(work, "steps-%s.json" % bundle, texts=default_texts(harness_pass))
    code, _ = run_gate(repo, work, "--bundle", bundle, "--base", "HEAD", "--steps-file", sf)
    expect(code == 0, "gate %s exit %s != 0" % (bundle, code))
    calls(work)
    return git(repo, "rev-parse", "HEAD")


def mode_order(work):
    repo = make_repo(work)
    base = git(repo, "rev-parse", "HEAD")
    write(os.path.join(repo, "a.txt"), "two\n")
    sf = steps_file(work, "steps.json", texts=default_texts())
    code, out = run_gate(repo, work, "--bundle", "B0", "--base", "HEAD", "--steps-file", sf)
    expect(code == 0, "exit %s != 0" % code)
    seen = calls(work)
    expect(seen == ORDER, "call order %s != %s" % (seen, ORDER))
    rec = record(work, "B0.gate.json")
    expect([s["no"] for s in rec["steps"]] == [1, 2, 3, 4, 5, 6, 7], "recorded step numbers %s"
           % [s["no"] for s in rec["steps"]])
    expect(rec["passed"] is True and rec["commit"], "gate.json passed/commit %s/%s" % (rec["passed"], rec["commit"]))
    head = git(repo, "rev-parse", "HEAD")
    expect(git(repo, "rev-list", "--count", "%s..HEAD" % base) == "1", "not exactly one new commit")
    expect(rec["commit"] == head, "gate.json commit is not HEAD")
    msg = git(repo, "log", "-1", "--format=%B")
    expect("Taxonomy-Bundle: B0" in msg.splitlines(), "commit lacks the Taxonomy-Bundle trailer")
    expect(git(repo, "status", "--porcelain") == "", "tree not clean after the commit")
    expect(rec["harness"]["pass"] == 5, "harness.pass %s != 5" % rec["harness"]["pass"])
    print("order calls=%s" % ",".join(seen))


def mode_fail(work):
    repo = make_repo(work)
    base = git(repo, "rev-parse", "HEAD")
    write(os.path.join(repo, "a.txt"), "two\n")
    sf = steps_file(work, "steps.json", codes={"skills": 1}, texts=default_texts())
    code, out = run_gate(repo, work, "--bundle", "B0", "--base", "HEAD", "--steps-file", sf)
    expect(code == 1, "exit %s != 1" % code)
    seen = calls(work)
    expect(seen == ORDER[:4], "calls %s != %s" % (seen, ORDER[:4]))
    expect(git(repo, "rev-parse", "HEAD") == base, "a commit was made")
    rec = record(work, "B0.gate.json")
    expect(rec["passed"] is False and rec["commit"] is None, "gate.json passed/commit %s/%s"
           % (rec["passed"], rec["commit"]))
    skipped = [s["step"] for s in rec["steps"] if s.get("skipped")]
    expect(skipped == ["neutral", "taxonomy", "gen", "harness"], "skipped steps %s" % skipped)
    expect(not os.path.exists(os.path.join(repo, "docs", "taxonomy", "stage.json")), "stage.json not restored")
    expect("passed=false commit=none" in out, "summary line lacks passed=false commit=none")


def mode_warn14(work):
    repo = make_repo(work)
    base = git(repo, "rev-parse", "HEAD")
    write(os.path.join(repo, "a.txt"), "two\n")
    texts = default_texts()
    texts["skills"] = SKILLS_15
    sf = steps_file(work, "steps.json", texts=texts)
    code, out = run_gate(repo, work, "--bundle", "B0", "--base", "HEAD", "--steps-file", sf)
    expect(code == 1, "exit %s != 1" % code)
    rec = record(work, "B0.gate.json")
    sk = next(s for s in rec["steps"] if s["step"] == "skills")
    expect(sk["passed"] is False and sk["warns"] == 15 and sk["exits"] == [0],
           "skills step passed=%s warns=%s exits=%s" % (sk["passed"], sk["warns"], sk["exits"]))
    expect("WARN 15 > 14" in out, "no 'WARN 15 > 14' note")
    expect(git(repo, "rev-parse", "HEAD") == base, "a commit was made")
    calls(work)


def mode_revert(work):
    repo = make_repo(work)
    parent = gate_commit(repo, work, "B0", "two\n")
    target = gate_commit(repo, work, "B1", "three\n")
    sf = steps_file(work, "steps-revert.json", texts=default_texts())
    code, out = run_gate(repo, work, "--bundle", "B1", "--revert-check", target, "--steps-file", sf)
    expect(code == 0, "revert-check exit %s != 0" % code)
    seen = calls(work)
    expect(seen == ORDER[:8], "revert ran %s, want the static checks %s" % (seen, ORDER[:8]))
    rec = record(work, "B1.revert.json")
    expect(rec["treeEqual"] is True and rec["exitDiffs"] == [] and rec["passed"] is True,
           "revert.json treeEqual=%s exitDiffs=%s passed=%s" % (rec["treeEqual"], rec["exitDiffs"], rec["passed"]))
    expect(rec["parent"] == parent and rec["target"] == target, "revert.json parent/target")
    expect(rec["aborted"] is True, "revert not aborted")
    expect(git(repo, "rev-parse", "HEAD") == target, "HEAD moved")
    expect(git(repo, "status", "--porcelain") == "", "tree not clean after git revert --abort")
    expect("mode=revert passed=true tree=equal" in out, "summary line")


def mode_passcount(work):
    repo = make_repo(work)
    gate_commit(repo, work, "B0", "two\n", harness_pass=5)
    gate_commit(repo, work, "B1", "three\n", harness_pass=6)
    before = record(work, "B0.gate.json")["harness"]["pass"]
    after = record(work, "B1.gate.json")["harness"]["pass"]
    expect(isinstance(before, int) and isinstance(after, int), "harness.pass missing (%s, %s)" % (before, after))
    expect(isinstance(before, int) and isinstance(after, int) and before <= after,
           "harness.pass decreased %s -> %s" % (before, after))
    print("passcount before=%s after=%s" % (before, after))


MODES = {"order": mode_order, "fail": mode_fail, "warn14": mode_warn14, "revert": mode_revert,
         "passcount": mode_passcount}


def main(argv):
    if argv and argv[0] == "check":
        return sub_check(argv[1:])
    if len(argv) != 2 or argv[0] not in MODES:
        print("usage: driver.py %s WORKDIR" % "|".join(MODES))
        return 2
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    MODES[argv[0]](os.path.abspath(argv[1]))
    if FAILS:
        return 1
    print("%s ok" % argv[0])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
