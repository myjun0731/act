#!/usr/bin/env python
"""act channel promotion - move one channel up to the next (branch merge + suffix reset).

Flow:  dev ──dev-to-beta──> beta ──beta-to-rc──> rc ──rc-to-ga──> main

Each promotion merges the upstream branch into the target branch (conflicts favour upstream content, -X theirs),
switches the stage suffix of the marketplace version to the target channel (seed reset to 1), commits and pushes.
-X theirs does not settle modify/delete or rename conflicts. When the merge still conflicts, the script prints the
conflicting paths, aborts the merge itself (git merge --abort), checks the original branch out again and exits 1, so
nothing is left half merged; resolve the conflict by hand (merge without the script) and run it again.
Tags and the GitHub Release are made afterwards on the target branch with release.py (instructions are printed).

  dev-to-beta :  1.x.y-dev.N  -> 1.x.y-beta.1   (branch beta)
  beta-to-rc  :  1.x.y-beta.N -> 1.x.y-rc.1     (branch rc)
  rc-to-ga    :  1.x.y-rc.N   -> 1.x.y          (branch main; GA)

Note: to start a new train for a point release, add the new base (1.x.(y+1)) section to CHANGELOG on main,
   back-merge into dev, and build seeds on dev again. Back-merge RSR (main hotfixes) into dev as well.

Usage
  python scripts/promote.py dev-to-beta          # preview
  python scripts/promote.py dev-to-beta --run     # real merge, commit and push
"""
import argparse, json, re, subprocess, sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]
MKT = ROOT / ".claude-plugin" / "marketplace.json"

HOPS = {
    "dev-to-beta": {"source": "dev",  "target": "beta", "suffix": "beta"},
    "beta-to-rc":  {"source": "beta", "target": "rc",   "suffix": "rc"},
    "rc-to-ga":    {"source": "rc",   "target": "main", "suffix": None},
}


def git(*args, check=True):
    r = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, encoding="utf-8")
    if check and r.returncode != 0:
        sys.exit(f"[promote] git {' '.join(args)} 실패:\n{(r.stdout + r.stderr).strip()}")
    return r


def read_mkt_version():
    text = MKT.read_text(encoding="utf-8")
    m = re.search(r'"metadata"\s*:\s*\{', text)
    sub = text[m.end():] if m else text
    v = re.search(r'"version"\s*:\s*"([^"]*)"', sub)
    return v.group(1) if v else None


def ref_mkt_version(ref):
    """marketplace.json metadata.version as of ref (a branch). Read from the commit, not the working tree."""
    r = git("show", f"{ref}:.claude-plugin/marketplace.json", check=False)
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


def set_mkt_version(newv):
    text = MKT.read_text(encoding="utf-8")
    m = re.search(r'"metadata"\s*:\s*\{', text)
    head, tail = text[: m.end()], text[m.end():]
    tail2 = re.sub(r'("version"\s*:\s*")[^"]*(")', r"\g<1>" + newv + r"\g<2>", tail, count=1)
    MKT.write_text(head + tail2, encoding="utf-8", newline="\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("hop", choices=list(HOPS.keys()))
    ap.add_argument("--run", action="store_true", help="실제로 머지·커밋·push (기본은 미리보기)")
    a = ap.parse_args()
    h = HOPS[a.hop]
    src, tgt, suffix = h["source"], h["target"], h["suffix"]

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
        print("순서: ① 대상 브랜치 checkout ② 상위 머지(-X theirs) ③ 버전 접미사 재설정 커밋 ④ push")
        nxt = {"beta": "public-beta", "rc": "rc", "main": "ga"}[tgt]
        print(f"이후: git checkout {tgt} && python scripts/release.py --stage {nxt} --push")
        return

    orig = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    git("checkout", tgt)
    m = git("merge", "-X", "theirs", "--no-ff", src, "-m", f"promote: {src} -> {tgt}", check=False)
    if m.returncode != 0:
        conflicted = git("diff", "--name-only", "--diff-filter=U", check=False).stdout.split()
        print((m.stdout + m.stderr).strip())
        in_merge = git("rev-parse", "-q", "--verify", "MERGE_HEAD", check=False).returncode == 0
        aborted = (not in_merge) or git("merge", "--abort", check=False).returncode == 0
        back = git("checkout", orig, check=False).returncode == 0 if orig != tgt else True
        print("[promote] 머지 충돌(-X theirs 로 풀리지 않는 삭제/이름변경 충돌 등):" if conflicted else "[promote] 머지 실패.")
        for f in conflicted:
            print(f"  - {f}")
        if not aborted:
            sys.exit(f"[promote] 머지 취소에 실패했습니다. {tgt} 브랜치에서 git merge --abort 를 실행한 뒤 git checkout {orig} 하세요.")
        where = (f"{orig} 브랜치로 돌아왔고" if back
                 else f"{orig} 브랜치로 돌아가지 못했고(지금 {tgt} — git checkout {orig} 하세요)")
        if in_merge:
            sys.exit(f"[promote] 머지를 취소했습니다(git merge --abort). {where} 아무것도 커밋·push 하지 않았습니다.\n"
                     f"충돌을 직접 해결해 {tgt} 에 머지·push 한 뒤 다시 실행하세요.")
        # git refused before starting (e.g. an untracked file the merge would overwrite, unrelated histories):
        # there was no merge to abort and the working tree was not touched.
        sys.exit(f"[promote] git merge 가 머지를 시작하지 않아 취소할 머지가 없습니다(원인은 위 git 메시지). {where} "
                 f"아무것도 커밋·push 하지 않았습니다.\n위 원인을 정리한 뒤 다시 실행하세요.")
    if read_mkt_version() != newv:
        set_mkt_version(newv)
        git("add", ".claude-plugin/marketplace.json")
        git("commit", "-m", f"promote: {tgt} 채널 버전 {newv}")
    git("push", "origin", tgt)
    nxt = {"beta": "public-beta", "rc": "rc", "main": "ga"}[tgt]
    print(f"{tgt} 로 승격·push 완료. 다음: python scripts/release.py --stage {nxt} --push")


if __name__ == "__main__":
    main()
