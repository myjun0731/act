#!/usr/bin/env python
"""act channel promotion - move one channel up to the next (branch merge + suffix reset).

Flow:  dev ──dev-to-beta──> beta ──beta-to-rc──> rc ──rc-to-ga──> main

Each promotion merges the upstream branch into the target branch with a plain merge (no -X theirs: a change that
exists only on the target, such as an RSR hotfix on main, is never overwritten silently), switches the stage suffix of
the marketplace version to the target channel (seed reset to 1), runs the release pre-checks of the target stage
(release.py --stage <stage> --preflight) and only then pushes.

  - The only conflict settled automatically is the marketplace metadata.version line, which both branches always
    change (the target's own seeds vs the upstream's seeds). It is resolved only when the rest of marketplace.json
    merges cleanly; the version is then set to the new one.
  - Any other conflict: the conflicting paths are printed, the merge is aborted (git merge --abort), the original branch
    is checked out again and the script exits 1. Bring the target-only change to the upstream branch first (back-merge,
    see RELEASE.md) or merge by hand, then run it again.
  - When a later step fails (version commit, pre-check, push), the local target branch is reset to the commit it had
    before the run and the original branch is checked out again, so nothing half promoted is left behind and the next
    run is not blocked by the sync check.
Tags and the GitHub Release are made afterwards on the target branch with release.py (instructions are printed).

  dev-to-beta :  1.x.y-dev.N  -> 1.x.y-beta.1   (branch beta)
  beta-to-rc  :  1.x.y-beta.N -> 1.x.y-rc.1     (branch rc)
  rc-to-ga    :  1.x.y-rc.N   -> 1.x.y          (branch main; GA)

Note: to start a new train for a point release, add the new base (1.x.(y+1)) section to CHANGELOG on main,
   back-merge into dev, and build seeds on dev again. Back-merge RSR (main hotfixes) into dev as well.

Usage
  python scripts/promote.py dev-to-beta          # preview
  python scripts/promote.py dev-to-beta --run     # real merge, pre-check, commit and push
"""
import argparse, json, os, re, subprocess, sys, tempfile
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]
MKT_REL = ".claude-plugin/marketplace.json"
MKT = ROOT / ".claude-plugin" / "marketplace.json"
PREFLIGHT_TIMEOUT = 1800

HOPS = {
    "dev-to-beta": {"source": "dev",  "target": "beta", "suffix": "beta"},
    "beta-to-rc":  {"source": "beta", "target": "rc",   "suffix": "rc"},
    "rc-to-ga":    {"source": "rc",   "target": "main", "suffix": None},
}
# release.py stage of each target branch
STAGE_OF = {"beta": "public-beta", "rc": "rc", "main": "ga"}


class PromoteError(Exception):
    """A step after the target branch was checked out failed: roll back, then exit 1 with this message."""


def git(*args, check=True):
    r = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, encoding="utf-8")
    if check and r.returncode != 0:
        sys.exit(f"[promote] git {' '.join(args)} 실패:\n{(r.stdout + r.stderr).strip()}")
    return r


def git_step(*args):
    """git for the steps after checkout: a failure raises PromoteError (rolled back by the caller) instead of exiting."""
    r = git(*args, check=False)
    if r.returncode != 0:
        raise PromoteError(f"git {' '.join(args)} 실패:\n{(r.stdout + r.stderr).strip()}")
    return r


def read_mkt_version():
    text = MKT.read_text(encoding="utf-8")
    m = re.search(r'"metadata"\s*:\s*\{', text)
    sub = text[m.end():] if m else text
    v = re.search(r'"version"\s*:\s*"([^"]*)"', sub)
    return v.group(1) if v else None


def ref_mkt_version(ref):
    """marketplace.json metadata.version as of ref (a branch). Read from the commit, not the working tree."""
    r = git("show", f"{ref}:{MKT_REL}", check=False)
    if r.returncode != 0:
        sys.exit(f"[promote] {ref} 에서 marketplace.json 을 읽지 못했습니다:\n{r.stderr.strip()}")
    return (json.loads(r.stdout).get("metadata") or {}).get("version")


def require_synced(b):
    """Local branch b must exist and be the same commit as origin/b (so a stale local branch is not promoted and pushed)."""
    local = git("rev-parse", "--verify", "--quiet", f"refs/heads/{b}", check=False)
    remote = git("rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{b}", check=False)
    if remote.returncode != 0:
        sys.exit(f"[promote] origin/{b} 가 없습니다. 먼저 push 하세요.")
    if local.returncode != 0:
        sys.exit(f"[promote] 로컬 {b} 브랜치가 없습니다. git checkout {b} 로 origin/{b} 를 받아 두세요.")
    if local.stdout.strip() != remote.stdout.strip():
        sys.exit(f"[promote] 로컬 {b} 이 origin/{b} 과 다릅니다. 먼저 push/pull 하세요.")


def base_version(ver):
    return re.split(r"[-+]", ver, maxsplit=1)[0] if ver else ver


def with_mkt_version(text, newv):
    """marketplace.json text with only metadata.version replaced, or None when there is no such field."""
    m = re.search(r'"metadata"\s*:\s*\{', text)
    if not m:
        return None
    head, tail = text[: m.end()], text[m.end():]
    tail2, n = re.subn(r'("version"\s*:\s*")[^"]*(")', lambda g: g.group(1) + newv + g.group(2), tail, count=1)
    return head + tail2 if n == 1 else None


def set_mkt_version(newv):
    text = with_mkt_version(MKT.read_text(encoding="utf-8"), newv)
    if text is None:
        raise PromoteError("marketplace.json 에서 metadata.version 을 찾지 못했습니다.")
    MKT.write_text(text, encoding="utf-8", newline="\n")


def merge_mkt_versions(base, ours, theirs, newv):
    """3-way merge of marketplace.json texts after setting metadata.version to newv in all three (that line is changed on
    both branches by every seed). Returns the merged text, or None when something else conflicts or a side has no
    metadata.version."""
    texts = [with_mkt_version(t, newv) for t in (base, ours, theirs)]
    if any(t is None for t in texts):
        return None
    d = tempfile.mkdtemp(prefix="act-promote-")
    try:
        paths = []
        for name, t in zip(("ours", "base", "theirs"), (texts[1], texts[0], texts[2])):
            p = os.path.join(d, name + ".json")
            with open(p, "w", encoding="utf-8", newline="") as f:
                f.write(t)
            paths.append(p)
        r = subprocess.run(["git", "merge-file", "-p", *paths], capture_output=True, text=True, encoding="utf-8")
        return r.stdout if r.returncode == 0 else None
    finally:
        for fn in os.listdir(d):
            os.remove(os.path.join(d, fn))
        os.rmdir(d)


def conflicted_paths():
    return git("diff", "--name-only", "--diff-filter=U", check=False).stdout.split()


def resolve_mkt_conflict(newv):
    """Settle a conflict that is only in marketplace.json's metadata.version. True when resolved (and staged)."""
    stages = []
    for n in (1, 2, 3):
        r = git("show", f":{n}:{MKT_REL}", check=False)
        if r.returncode != 0:
            return False  # add/add or modify/delete: not the version-line case
        stages.append(r.stdout)
    merged = merge_mkt_versions(*stages, newv)
    if merged is None:
        return False
    MKT.write_text(merged, encoding="utf-8", newline="\n")
    return git("add", MKT_REL, check=False).returncode == 0


def run_preflight(stage):
    """release.py --stage <stage> --preflight on the merged target branch. (passed, output)."""
    try:
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "release.py"), "--stage", stage, "--preflight"],
                           cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=PREFLIGHT_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, f"release.py 사전 점검을 실행하지 못함: {type(e).__name__}"
    return r.returncode == 0, ((r.stdout or "") + (r.stderr or "")).strip()


def rollback(tgt, tgt_sha, orig):
    """Put the local target branch back to tgt_sha and check orig out again. Returns the problems (empty = clean)."""
    problems = []
    if git("rev-parse", "-q", "--verify", "MERGE_HEAD", check=False).returncode == 0:
        if git("merge", "--abort", check=False).returncode != 0:
            problems.append("git merge --abort 실패")
    cur = git("rev-parse", "--abbrev-ref", "HEAD", check=False).stdout.strip()
    if cur == tgt:
        if git("reset", "--hard", tgt_sha, check=False).returncode != 0:
            problems.append(f"git reset --hard {tgt_sha[:7]} 실패")
    elif git("rev-parse", f"refs/heads/{tgt}", check=False).stdout.strip() != tgt_sha:
        if git("branch", "-f", tgt, tgt_sha, check=False).returncode != 0:
            problems.append(f"git branch -f {tgt} {tgt_sha[:7]} 실패")
    if orig != tgt and git("checkout", orig, check=False).returncode != 0:
        problems.append(f"git checkout {orig} 실패")
    return problems


def promote(src, tgt, newv, stage):
    """Merge src into the checked-out tgt, set the version, pre-check and push. Raises PromoteError on any failure."""
    m = git("merge", "--no-ff", "--no-commit", src, check=False)
    in_merge = git("rev-parse", "-q", "--verify", "MERGE_HEAD", check=False).returncode == 0
    if m.returncode != 0:
        conflicted = conflicted_paths()
        if not in_merge:
            # git refused before starting (e.g. an untracked file the merge would overwrite, unrelated histories)
            raise PromoteError(f"git merge 가 머지를 시작하지 않았습니다(원인은 아래 git 메시지).\n{(m.stdout + m.stderr).strip()}")
        if conflicted == [MKT_REL] and resolve_mkt_conflict(newv):
            print(f"[promote] {MKT_REL} 의 metadata.version 충돌만 있어 {newv} 로 정리했습니다.")
        else:
            others = [f for f in conflicted if f != MKT_REL] or conflicted
            lines = "\n".join(f"  - {f}" for f in others) or "  (충돌 파일 없음)"
            raise PromoteError(
                f"머지 충돌 — {tgt} 에만 있는 변경(예: RSR 핫픽스)과 {src} 의 변경이 겹칩니다. 덮어쓰지 않고 멈춥니다:\n"
                f"{lines}\n{tgt} 의 변경을 {src} 로 먼저 back-merge 하거나 직접 머지·해결한 뒤 다시 실행하세요.")
    if read_mkt_version() != newv:
        set_mkt_version(newv)
    git_step("add", MKT_REL)
    staged = git("diff", "--cached", "--quiet", check=False).returncode != 0
    if in_merge or staged:
        git_step("commit", "--no-edit", "-m", f"promote: {src} -> {tgt} ({newv})")
    ok, out = run_preflight(stage)
    if out:
        print("\n".join("  | " + ln for ln in out.splitlines()))
    if not ok:
        raise PromoteError(f"release.py --stage {stage} --preflight 가 실패해 push 하지 않습니다(위 출력).")
    git_step("push", "origin", tgt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("hop", choices=list(HOPS.keys()))
    ap.add_argument("--run", action="store_true", help="실제로 머지·사전 점검·커밋·push (기본은 미리보기)")
    a = ap.parse_args()
    h = HOPS[a.hop]
    src, tgt, suffix = h["source"], h["target"], h["suffix"]
    stage = STAGE_OF[tgt]

    if git("status", "--porcelain").stdout.strip():
        sys.exit("[promote] 커밋하지 않은 변경이 있습니다. 먼저 정리하세요.")
    if git("fetch", "--quiet", "origin", check=False).returncode != 0:
        if a.run:
            sys.exit("[promote] git fetch origin 실패. origin 과 동기화를 확인할 수 없습니다.")
        print("[promote] ! git fetch origin 실패 — 마지막으로 받은 origin 기준으로 미리 봅니다.")
    for b in (src, tgt):
        require_synced(b)

    # The new version is computed from the upstream (src) branch's version, not from the checked-out branch
    # (so running it on the target branch does not roll back to the target's old version).
    cur = ref_mkt_version(src)
    if not cur:
        sys.exit(f"[promote] {src} 의 marketplace.json 에 metadata.version 이 없습니다.")
    base = base_version(cur)
    newv = base if suffix is None else f"{base}-{suffix}.1"

    print(f"[promote] {a.hop}:  {src} -> {tgt}")
    print(f"          버전  {cur}  ->  {newv}")
    if not a.run:
        print("\n미리보기입니다. 실제로 하려면 --run.")
        print(f"순서: ① 대상 브랜치 checkout ② 상위 머지(충돌이면 중단, 버전 줄만 자동 정리) ③ 버전 접미사 재설정 커밋 "
              f"④ release.py --stage {stage} --preflight ⑤ push — ②~⑤ 가 실패하면 {tgt} 를 원래 커밋으로 되돌립니다")
        print(f"이후: git checkout {tgt} && python scripts/release.py --stage {stage} --push")
        return

    orig = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if orig == "HEAD":  # detached: come back to the same commit
        orig = git("rev-parse", "HEAD").stdout.strip()
    tgt_sha = git("rev-parse", f"refs/heads/{tgt}").stdout.strip()
    git("checkout", tgt)
    try:
        promote(src, tgt, newv, stage)
    except Exception as e:  # PromoteError, or anything unexpected after checkout: always roll back
        msg = str(e) if isinstance(e, PromoteError) else f"{type(e).__name__}: {e}"
        problems = rollback(tgt, tgt_sha, orig)
        print(f"[promote] {msg}", file=sys.stderr)
        if problems:
            sys.exit(f"[promote] 되돌리기 일부 실패({'; '.join(problems)}). 직접 정리하세요: "
                     f"git checkout {tgt} && git merge --abort; git reset --hard {tgt_sha} && git checkout {orig}")
        sys.exit(f"[promote] 로컬 {tgt} 를 원래 커밋 {tgt_sha[:7]} 로 되돌리고 {orig} 로 돌아왔습니다. 아무것도 push 하지 않았습니다.")
    print(f"{tgt} 로 승격·push 완료. 다음: python scripts/release.py --stage {stage} --push")


if __name__ == "__main__":
    main()
