#!/usr/bin/env python
"""act release script (channel-based) - validates, bumps the version and creates tags.

Implements the 4-stage release channels as branches.
  dev-beta     developer beta  branch dev    version x.y.z-dev.N    (prerelease)
  public-beta  public beta     branch beta   version x.y.z-beta.N   (prerelease)
  rc           release cand.   branch rc     version x.y.z-rc.N     (prerelease)
  ga           general avail.  branch main   version x.y.z          (latest)
  rsr          rapid security  branch main   version x.y.z+rsr.a    (latest, absorbed by the next GA)

The stage suffix goes only on the 'marketplace version' (metadata.version in marketplace.json).
Plugin versions (plugin.json) stay plain semver (= for dependency range resolution). Claude Code looks at
changes of the plugin version string for install/update; the branch provides channel isolation.
The stage suffix and the v<version> tag are for people to read and to pin a specific seed (#vx.y.z-rc.1).

Tags
  v<marketplace version>       repository snapshot. Used to pin an install to a specific seed/GA.
                              e.g. claude plugin marketplace add myjun0731/act#v2.0.0-rc.1
  <plugin>--v<plugin version>  (ga only) per-plugin tag for dependency range resolution.

Rules
  - Each stage releases only from its assigned branch. The working tree must be clean and in sync with origin.
  - CHANGELOG.md must have a section for the 'base version' (x.y.z without suffix) (## [x.y.z]).
  - Blocks unbumped plugin versions (content changed + same version): prereleases (dev-beta, public-beta, rc) compare with
    the previous seed tag of the same base and stage (for a base's first seed on a channel: that channel's latest seed of an
    older base), ga with the <plugin>--v<version> tag. Only ga creates --v tags for changed plugins (rsr has no check).
  - An existing tag is never recreated.
  - The script bumps metadata.version and creates a 'release: <version>' commit (with --tag/--push).
  - --tag then --push: when HEAD already carries a local v<version> tag that origin lacks (left by --tag or by a failed
    push), --push pushes that commit and its tags and creates the GitHub Release without bumping again.
    Do not commit between --tag and --push: a local-only v<version> that is not at HEAD stops the run with the fix.
  - If origin's tag list cannot be read (git ls-remote fails), the run stops instead of guessing.
  - The plugin validate gate fails closed at rc/ga when the claude CLI is missing (dev/beta: warning).
  - A failed (or impossible, no gh) GitHub Release exits 1 and prints the exact gh command to retry it.
  - Pre-check 4.7: `check_neutral.py --require-terms --changed-since <previous seed>` (public hygiene incl. private
    terms) blocks rc/ga on any non-zero exit and warns at dev-beta/public-beta/rsr (stderr); `test_hooks.py -k static.`
    blocks every stage. Run the full `test_hooks.py` by hand before rc/ga.

Usage
  python scripts/release.py --stage dev-beta            # preview (changes nothing)
  python scripts/release.py --stage dev-beta --tag       # local: version commit + tag
  python scripts/release.py --stage dev-beta --push      # after --tag: push that tag (no new bump) + GitHub Release
  python scripts/release.py --stage ga --push            # commit + tag + origin push + GitHub Release
"""
import argparse, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]

STAGES = {
    "dev-beta":    {"branch": "dev",  "suffix": "dev",  "prerelease": True,  "latest": False, "kind": "pre"},
    "public-beta": {"branch": "beta", "suffix": "beta", "prerelease": True,  "latest": False, "kind": "pre"},
    "rc":          {"branch": "rc",   "suffix": "rc",   "prerelease": True,  "latest": False, "kind": "pre"},
    "ga":          {"branch": "main", "suffix": None,   "prerelease": False, "latest": True,  "kind": "ga"},
    "rsr":         {"branch": "main", "suffix": "rsr",  "prerelease": False, "latest": True,  "kind": "rsr"},
}


def git(*args, check=True):
    r = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, encoding="utf-8")
    if check and r.returncode != 0:
        sys.exit(f"[release] git {' '.join(args)} 실패:\n{r.stderr.strip()}")
    return r


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def base_version(ver):
    """Strip the suffix (-dev.1, +rsr.a etc.) and keep only the base 1.x.y."""
    return re.split(r"[-+]", ver, maxsplit=1)[0] if ver else ver


def set_marketplace_version(newv):
    """Precisely replace only metadata.version in marketplace.json (plugin entries are left alone)."""
    p = ROOT / ".claude-plugin" / "marketplace.json"
    text = p.read_text(encoding="utf-8")
    m = re.search(r'"metadata"\s*:\s*\{', text)
    if not m:
        sys.exit("[release] marketplace.json 에 metadata 블록이 없습니다.")
    head, tail = text[: m.end()], text[m.end():]
    tail2, n = re.subn(r'("version"\s*:\s*")[^"]*(")', r"\g<1>" + newv + r"\g<2>", tail, count=1)
    if n != 1:
        sys.exit("[release] metadata.version 을 찾지 못했습니다.")
    p.write_text(head + tail2, encoding="utf-8", newline="\n")


def changelog_section(text, ver):
    m = re.search(r"^## \[" + re.escape(ver) + r"\][^\n]*\n(.*?)(?=^## \[|\Z)", text, re.S | re.M)
    return m.group(1).strip() if m else ""


def find_gh():
    gh = shutil.which("gh")
    if gh:
        return gh
    p = Path(r"C:\Program Files\GitHub CLI\gh.exe")
    return str(p) if p.exists() else None


def next_version(stage, base, existing):
    """Build the new marketplace version string for the stage."""
    cfg = STAGES[stage]
    if cfg["kind"] == "ga":
        return base
    if cfg["kind"] == "rsr":
        letters = []
        for t in existing:
            m = re.match(r"^v" + re.escape(base) + r"\+rsr\.([a-z])$", t)
            if m:
                letters.append(m.group(1))
        nxt = chr(ord(max(letters)) + 1) if letters else "a"
        return f"{base}+rsr.{nxt}"
    # prerelease (dev/beta/rc)
    suffix = cfg["suffix"]
    seeds = []
    for t in existing:
        m = re.match(r"^v" + re.escape(base) + r"-" + suffix + r"\.(\d+)$", t)
        if m:
            seeds.append(int(m.group(1)))
    n = (max(seeds) + 1) if seeds else 1
    return f"{base}-{suffix}.{n}"


def _base_tuple(base):
    try:
        return tuple(int(x) for x in base.split("."))
    except (AttributeError, ValueError):
        return None


def previous_seed(existing, base, suffix):
    """The seed tag that users of this channel most recently received, for the unbumped-plugin check.

    The highest v<base>-<suffix>.N of the same base. When the base has no seed on this channel yet (the first
    x.y.z-dev.1, or x.y.z-beta.1 / -rc.1 right after promote.py), fall back to the highest v<older base>-<suffix>.N of
    the same channel: channel users still hold that seed's plugin cache. Other channels' seeds are not used, because a
    channel's users never received them. Returns None when the channel has no earlier seed at all."""
    same = [int(m.group(1)) for t in existing
            for m in [re.match(r"^v" + re.escape(base) + r"-" + re.escape(suffix) + r"\.(\d+)$", t)] if m]
    if same:
        return f"v{base}-{suffix}.{max(same)}"
    bt = _base_tuple(base)
    if bt is None:
        return None
    older = []
    for t in existing:
        m = re.match(r"^v(\d+(?:\.\d+)*)-" + re.escape(suffix) + r"\.(\d+)$", t)
        if m:
            ob = _base_tuple(m.group(1))
            if ob is not None and ob < bt:
                older.append((ob, int(m.group(2)), t))
    return max(older)[2] if older else None


def remote_tags():
    """(tag names on origin, None), or (None, first line of git's error) when origin cannot be listed."""
    r = git("ls-remote", "--tags", "origin", check=False)
    if r.returncode != 0:
        return None, (r.stderr.strip().splitlines() or [""])[0]
    names = set()
    for line in r.stdout.splitlines():
        if "\t" in line:
            ref = line.split("\t", 1)[1]
            if ref.startswith("refs/tags/"):
                names.add(ref[len("refs/tags/"):].removesuffix("^{}"))
    return names, None


def local_tag_commit(tag):
    """Commit a local tag points at (None when the tag does not exist locally)."""
    t = git("rev-parse", "--verify", "--quiet", f"refs/tags/{tag}^{{commit}}", check=False)
    return t.stdout.strip() if t.returncode == 0 else None


def pending_release(cur, head, remote, on_origin):
    """Detect a release made locally (by --tag, or by a --push that failed while pushing) but not yet on origin.

    That is: tag v<cur> exists locally, points at HEAD and is not on origin (on_origin = remote_tags(), which the
    caller has already checked is not None), and origin/<branch> is either HEAD (no version commit was needed, or
    the branch was already pushed) or HEAD's parent with HEAD being the 'release: <cur>' commit. Returns the local
    tags at HEAD that origin lacks (marketplace tag first), else None.
    --push resumes from this state instead of bumping to the next seed."""
    if not cur or not remote:
        return None
    mtag = f"v{cur}"
    if local_tag_commit(mtag) != head or mtag in on_origin:
        return None
    if remote != head:
        parent = git("rev-parse", "--verify", "--quiet", "HEAD^", check=False).stdout.strip()
        subject = git("log", "-1", "--format=%s", "HEAD").stdout.strip()
        if remote != parent or subject != f"release: {cur}":
            return None
    at_head = git("tag", "--points-at", "HEAD").stdout.split()
    return [mtag] + sorted(x for x in at_head if "--v" in x and x not in on_origin)


def stranded_seed(cur, head, on_origin):
    """A local-only v<cur> tag that is not at HEAD (commits were added after --tag): (commit, local-only tags at
    that commit, marketplace tag first), else None. Left alone, the run would skip to the next seed and v<cur>
    (and, at ga, the plugin tags made with it) would never be published."""
    if not cur:
        return None
    mtag = f"v{cur}"
    sha = local_tag_commit(mtag)
    if not sha or sha == head or mtag in on_origin:
        return None
    at = git("tag", "--points-at", sha).stdout.split()
    return sha, [mtag] + sorted(x for x in at if "--v" in x and x not in on_origin)


def show_cmd(cmd):
    return " ".join(f'"{c}"' if (" " in c or not c) else c for c in cmd)


NEUTRAL_STRICT = ("rc", "ga")
PRECHECK_TIMEOUT = 900


def neutral_policy(stage, rc):
    """Verdict for the exit code of `check_neutral.py --require-terms` (0 ok, 1 findings, 2 configuration error such
    as a missing/empty/unreadable private terms file, anything else = could not run): "ok" | "warn" | "error".
    rc and ga block on any non-zero code; dev-beta, public-beta and rsr only warn."""
    if rc == 0:
        return "ok"
    return "error" if stage in NEUTRAL_STRICT else "warn"


def neutral_ref(stage, existing, base):
    """The --changed-since ref for the hygiene check, or None to scan the whole tree.
    Prereleases: the channel's previous seed (previous_seed). ga/rsr: the highest plain v<x.y.z> tag."""
    cfg = STAGES[stage]
    if cfg["kind"] == "pre":
        return previous_seed(existing, base, cfg["suffix"]) if base else None
    best = None
    for t in existing:
        m = re.match(r"^v(\d+(?:\.\d+)*)$", t)
        if m:
            bt = _base_tuple(m.group(1))
            if bt is not None and (best is None or bt > best[0]):
                best = (bt, t)
    return best[1] if best else None


def _run_check(argv):
    """(exit code, last output lines) of a check script; -1 when it could not run."""
    try:
        r = subprocess.run([sys.executable, *argv], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=PRECHECK_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as e:
        return -1, f"{type(e).__name__}"
    lines = ((r.stdout or "") + (r.stderr or "")).strip().splitlines()
    return r.returncode, " / ".join(lines[-3:])


def precheck_neutral(stage, ref):
    """4.7: public hygiene (check_neutral --require-terms) and the static hook cases (test_hooks -k static.).
    Returns (errors, warns). The hygiene verdict follows neutral_policy; a static failure blocks at every stage.
    A hygiene warning is also written to stderr right away."""
    errors, warns = [], []
    scope = ["--changed-since", ref] if ref else ["."]
    rc, out = _run_check([str(ROOT / "scripts" / "check_neutral.py"), "--require-terms", *scope])
    verdict = neutral_policy(stage, rc)
    if verdict != "ok":
        what = "기준 " + ref if ref else "저장소 전체"
        msg = (f"check_neutral({what}) 종료 코드 {rc}: {out} "
               "(금칙어 파일: ACT_PRIVATE_TERMS_FILE 또는 ~/.config/act/private-terms.txt)")
        if verdict == "error":
            errors.append(msg)
        else:
            warns.append(msg)
            print(f"[release] 경고: {msg}", file=sys.stderr)
    rc, out = _run_check([str(ROOT / "scripts" / "test_hooks.py"), "-k", "static."])
    if rc != 0:
        errors.append(f"test_hooks -k static. 실패(종료 코드 {rc}): {out}")
    return errors, warns


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True, choices=list(STAGES.keys()), help="릴리스 채널 단계")
    ap.add_argument("--tag", action="store_true", help="로컬: 버전 커밋 + 태그")
    ap.add_argument("--push", action="store_true", help="커밋 + 태그 후 origin push (+ GitHub Release)")
    a = ap.parse_args()
    cfg = STAGES[a.stage]
    make = a.tag or a.push
    errors, warns = [], []

    # 1) branch and working tree
    branch = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if branch != cfg["branch"]:
        errors.append(f"{a.stage} 단계는 '{cfg['branch']}' 브랜치에서만 릴리스합니다 (지금: {branch}).")
    if git("status", "--porcelain").stdout.strip():
        errors.append("커밋하지 않은 변경이 있습니다. 먼저 정리하세요(스크립트가 버전 커밋을 만듭니다).")
    fetch = git("fetch", "--quiet", "--tags", "origin", check=False)
    if fetch.returncode != 0:
        why = (fetch.stderr.strip().splitlines() or [""])[0]
        msg = f"git fetch origin 실패 — origin 과 동기화를 확인할 수 없습니다: {why}"
        (errors if make else warns).append(msg)
    head = git("rev-parse", "HEAD").stdout.strip()
    r = git("rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{cfg['branch']}", check=False)
    remote = r.stdout.strip() if r.returncode == 0 else ""

    mkt = load(ROOT / ".claude-plugin" / "marketplace.json")
    cur = (mkt.get("metadata") or {}).get("version")
    # Tags on origin decide whether a local v<cur> is still unpublished. Without that list the run cannot tell a
    # pending release from a new one (it would bump past it), so it stops instead of guessing.
    # Stop right here, before any version is computed or printed: every later step (planned bump, sync check) would
    # be a guess, and their messages would contradict this one.
    on_origin, ls_err = remote_tags()
    if on_origin is None:
        print(f"[release] stage={a.stage}  branch={branch}  HEAD {head[:7]}")
        print(f"  ✘ origin 태그 목록을 읽지 못했습니다(git ls-remote --tags origin 실패: {ls_err}).\n"
              f"    로컬 릴리스{f' v{cur}' if cur else ''} 가 이미 push 됐는지 판단할 수 없어 아무것도 바꾸지 않고 멈춥니다. "
              "네트워크와 origin 주소(git remote -v)를 확인하고 다시 실행하세요.")
        sys.exit(1)
    pending = stranded = None
    if branch == cfg["branch"]:
        # A release already made locally (--tag) but not pushed: --push resumes it instead of bumping again.
        pending = pending_release(cur, head, remote, on_origin)
        if not pending:
            stranded = stranded_seed(cur, head, on_origin)
    existing = set(git("tag", "--list").stdout.split()) - set(pending or [])

    if stranded:
        sha, tags = stranded
        b, t = cfg["branch"], f"v{cur}"
        # Offer only the fixes that work in the current state. Resetting to the tagged commit resumes only while
        # origin/<branch> has none of the extra commits (pending_release needs origin at that commit or its parent);
        # once any of them were pushed, the reset leaves HEAD behind origin and the run stops on the sync check.
        reset_ok = bool(remote) and git("merge-base", "--is-ancestor", remote, sha, check=False).returncode == 0
        # All extra commits already on origin: deleting the tags is enough, no branch push needed.
        pushed = bool(remote) and git("merge-base", "--is-ancestor", head, remote, check=False).returncode == 0
        # ga has no next seed (the version stays x.y.z), so v<cur> simply cannot be published as things are.
        lead = (f"이대로는 {t} 를 발행할 수 없습니다." if cfg["kind"] == "ga"
                else f"이대로 push 하면 {t} 는 발행되지 않고 다음 시드로 건너뜁니다.")
        opt1 = (f"추가한 커밋까지 {t} 로 발행: git tag -d {' '.join(tags)}"
                + ("" if pushed else f" && git push origin {b}") + " 후 같은 명령을 --push 로")
        msg = (f"{t} 태그가 로컬에만 있고 HEAD 가 아닌 커밋 {sha[:7]} 을 가리킵니다 — --tag 뒤에 커밋을 추가한 것으로 보입니다.\n"
               f"    {lead} ")
        if reset_ok:
            msg += (f"둘 중 하나로 정리한 뒤 다시 실행하세요:\n    (1) {opt1}\n"
                    f"    (2) 태그한 커밋만 발행: git reset --hard {t} 후 같은 명령을 --push 로, "
                    f"그다음 git cherry-pick {t}..{head[:7]}")
        else:
            msg += (f"이렇게 정리한 뒤 다시 실행하세요:\n    {opt1}\n"
                    f"    (추가한 커밋이 이미 origin/{b} 에 있어 git reset --hard {t} 로 되돌리는 방법은 쓸 수 없습니다.)")
        errors.append(msg)
    elif not remote:
        errors.append(f"origin/{cfg['branch']} 가 없습니다. 먼저 push 하세요.")
    elif remote != head and not pending:
        errors.append(f"로컬 {cfg['branch']} 이 origin/{cfg['branch']} 과 다릅니다. 먼저 push/pull 하세요.")

    # 2) version computation
    base = base_version(cur)
    if not base:
        errors.append("marketplace.json 의 metadata.version 이 없습니다.")
    if pending:
        newv = cur
    else:
        newv = next_version(a.stage, base, existing) if base else None
    mtag = f"v{newv}" if newv else None

    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8") if (ROOT / "CHANGELOG.md").exists() else ""
    if base and f"## [{base}]" not in changelog:
        errors.append(f"CHANGELOG.md 에 베이스 버전 섹션 '## [{base}]' 이 없습니다.")
    if mtag and mtag in existing and not stranded:  # stranded: already explained (at ga mtag is that same tag)
        errors.append(f"{mtag} 태그가 이미 있습니다.")

    # 3) ga only: check plugin version bumps + prepare plugin tags
    plugin_tags = []
    if cfg["kind"] == "ga":
        for e in mkt.get("plugins", []):
            src = e.get("source")
            if not (isinstance(src, str) and src.startswith("./")):
                continue
            pdir = (ROOT / src).resolve()
            rel = pdir.relative_to(ROOT).as_posix()
            pj = load(pdir / ".claude-plugin" / "plugin.json")
            name, ver = pj["name"], pj.get("version")
            if not ver:
                errors.append(f"{name}: plugin.json 에 version 이 없습니다.")
                continue
            tag = f"{name}--v{ver}"
            if tag in existing:
                if git("diff", "--quiet", tag, "HEAD", "--", rel, check=False).returncode != 0:
                    errors.append(f"{name}: {tag} 이후 내용이 바뀌었는데 version 이 {ver} 그대로입니다. 올리세요.")
            else:
                plugin_tags.append((tag, f"{name} {ver}"))

    # 3-b) prerelease: a plugin whose content changed since the previous seed must also change its version.
    # Claude Code keys the plugin cache by version, so if content changes under the same version, PCs that got the previous seed
    # see it as "already latest" and keep the old content (actually happened with core 0.5.1 from 2.1.0-dev.4 -> dev.5).
    # The first seed of a base on a channel is compared with that channel's latest seed of an older base (previous_seed).
    if cfg["kind"] == "pre" and base:
        prev = previous_seed(existing, base, cfg["suffix"])
        for e in (mkt.get("plugins", []) if prev else []):
            src = e.get("source")
            if not (isinstance(src, str) and src.startswith("./")):
                continue
            pdir = (ROOT / src).resolve()
            rel = pdir.relative_to(ROOT).as_posix()
            pj = load(pdir / ".claude-plugin" / "plugin.json")
            old = git("show", f"{prev}:{rel}/.claude-plugin/plugin.json", check=False)
            if old.returncode != 0:
                continue  # a new plugin that was not in the previous seed
            try:
                old_ver = json.loads(old.stdout).get("version")
            except Exception:
                continue
            changed = git("diff", "--quiet", prev, "HEAD", "--", rel, check=False).returncode != 0
            if changed and old_ver == pj.get("version"):
                errors.append(f"{pj['name']}: {prev} 이후 내용이 바뀌었는데 version 이 {old_ver} 그대로입니다 — "
                              f"이전 시드를 받은 PC 가 갱신되지 않습니다. 올리세요.")

    # 4) plugin manifest validation. Without the claude CLI the gate cannot run: rc/ga fail closed, dev/beta only warn.
    strict = a.stage in ("rc", "ga")
    claude = shutil.which("claude")
    if claude:
        targets = ["."] + [e["source"] for e in mkt.get("plugins", []) if isinstance(e.get("source"), str)]
        for t in targets:
            r = subprocess.run([claude, "plugin", "validate", t], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
            if r.returncode != 0 or "✘" in (r.stdout + r.stderr):
                errors.append(f"claude plugin validate {t} 실패")
    elif strict:
        errors.append("claude CLI 가 없어 plugin validate 를 실행할 수 없음 — rc/ga 는 차단")
    else:
        warns.append("claude CLI 가 없어 검증을 건너뜀")

    # 4.5) name-reference integrity (refcheck). ERROR always blocks, WARN blocks only at rc/ga.
    sys.path.insert(0, str(ROOT / "scripts"))  # shared by check_refs and check_skills
    try:
        import check_refs
        for rf in check_refs.check(ROOT):
            if rf["severity"] == "ERROR":
                errors.append(f"refcheck {rf['file']}: {rf['detail']}")
            elif rf["severity"] == "WARN":
                (errors if strict else warns).append(f"refcheck {rf['file']}: {rf['detail']}")
    except Exception as e:
        # If the gate cannot run, that is a failure, not a pass (fail closed, same as 4.6 skillcheck).
        errors.append(f"refcheck 를 실행하지 못함: {type(e).__name__}: {e}")

    # 4.6) skill lint (skillcheck): frontmatter + ECC runtime coupling in SKILL.md bodies. ERRORs outside the baseline always block.
    #      WARNs (including baseline entries) are only printed as warnings - so debt from the lint's introduction does not block rc/ga.
    #      If the lint itself fails (e.g. a corrupt list file), the release is blocked.
    try:
        import check_skills
        sfs = check_skills.check_with_baseline(ROOT)
        for sf in sfs:
            if sf["severity"] == "ERROR":
                errors.append(f"skillcheck {sf['file']}: {sf['detail']}")
            elif sf["severity"] == "WARN" and not sf["kind"].endswith(":baseline"):
                warns.append(f"skillcheck {sf['file']}: {sf['detail']}")
        n_base = sum(1 for sf in sfs if sf["kind"].endswith(":baseline"))
        if n_base:
            warns.append(f"skillcheck 베이스라인 부채 {n_base}건 (python scripts/check_skills.py 로 확인)")
    except Exception as e:
        # If the gate cannot run, that is a failure, not a pass (fail closed).
        errors.append(f"skillcheck 를 실행하지 못함: {type(e).__name__}: {e}")

    # 4.7) public hygiene + static hook cases. check_neutral --require-terms checks files changed since the channel's
    #      previous seed (ga/rsr: the last plain v<x.y.z>; none: the whole tree); a non-zero exit (findings, missing or
    #      empty private terms file, cannot run) blocks rc/ga and only warns at dev-beta/public-beta/rsr.
    #      test_hooks -k static. failing blocks every stage. The full harness (test_hooks.py) is a manual rc/ga step.
    try:
        e47, w47 = precheck_neutral(a.stage, neutral_ref(a.stage, existing, base))
        errors += e47
        warns += w47
    except Exception as e:
        errors.append(f"4.7 사전 점검을 실행하지 못함: {type(e).__name__}: {e}")

    # 5) output
    print(f"[release] stage={a.stage}  branch={branch}  HEAD {head[:7]}")
    print(f"          {cur}  ->  {newv}   (tag {mtag}, prerelease={cfg['prerelease']}, latest={cfg['latest']})")
    if pending:
        print(f"          로컬에만 있는 릴리스 {', '.join(pending)} 를 이어서 진행합니다(버전을 다시 올리지 않음).")
    for w in warns:
        print("  ! " + w)
    if errors:
        for e in errors:
            print("  ✘ " + e)
        sys.exit(1)
    if cfg["kind"] == "ga" and plugin_tags:
        for t, _ in plugin_tags:
            if t not in (pending or []):  # tags already made by --tag are listed in the resume line above
                print(f"  + 플러그인 태그 {t}")
    if not make:
        if pending:
            print("\n미리보기입니다. push 와 GitHub Release 까지 하려면 --push.")
        else:
            print("\n미리보기입니다. 적용하려면 --tag, push 까지 하려면 --push.")
        return

    # 6) version commit + tag (skipped when resuming a pending local release)
    if pending:
        if not a.push:
            print(f"{mtag} 는 이미 로컬에 만들어져 있습니다. push 하려면 --push 로 다시 실행하세요.")
            return
    elif cur != newv:
        set_marketplace_version(newv)
        git("add", ".claude-plugin/marketplace.json")
        git("commit", "-m", f"release: {newv}")
        head = git("rev-parse", "HEAD").stdout.strip()
    if not pending:
        git("tag", "-a", mtag, "-m", f"act {newv}")
    for t, msg in plugin_tags:
        if t not in (pending or []):
            git("tag", "-a", t, "-m", msg)
    if not pending:
        print(f"로컬 태그 생성: {mtag}" + (f" + 플러그인 {len(plugin_tags)}개" if plugin_tags else ""))

    if not a.push:
        print("push 하려면 같은 명령을 --push 로 다시 실행하세요(버전을 다시 올리지 않고 이 태그를 push 합니다).")
        return

    # 7) push + GitHub Release
    git("push", "origin", cfg["branch"])
    git("push", "origin", mtag, *[t for t, _ in plugin_tags])
    print(f"origin/{cfg['branch']} 과 태그 push 완료.")

    notes = changelog_section(changelog, base) or f"act {newv}"
    notes += (
        f"\n\n단계: {a.stage}\n설치를 이 버전으로 고정하려면:\n```\n"
        f"claude plugin marketplace add myjun0731/act#{mtag}\n"
        "claude plugin install allinone@act\n```\n")
    notes_file = Path(tempfile.gettempdir()) / f"act-release-notes-{mtag}.md"
    notes_file.write_text(notes, encoding="utf-8", newline="\n")
    gh = find_gh()
    cmd = [gh or "gh", "release", "create", mtag, "--verify-tag", "--title", f"act {newv}", "--notes-file", str(notes_file)]
    if cfg["prerelease"]:
        cmd.append("--prerelease")
    if cfg["latest"]:
        cmd.append("--latest")
    if not gh:
        print("gh 가 없어 GitHub Release 를 만들지 못했습니다(태그는 올라갔음). gh 를 설치한 뒤 이 명령으로 만드세요:")
        print("  " + show_cmd(cmd))
        sys.exit(1)
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        print("GitHub Release 생성 실패 (태그는 올라갔음): " + (r.stderr.strip() or r.stdout.strip()))
        print("release.py 를 다시 실행하면 다음 시드로 넘어갑니다. 이 릴리스는 이 명령으로 다시 만드세요:")
        print("  " + show_cmd(cmd))
        sys.exit(1)
    notes_file.unlink(missing_ok=True)
    print("GitHub Release 생성: " + r.stdout.strip())


if __name__ == "__main__":
    main()
