#!/usr/bin/env python
"""Taxonomy E2E scenarios and spikes (TASK-B0-01). Python stdlib only.

Every `claude` CLI call runs with a fresh temporary CLAUDE_CONFIG_DIR and only local directory marketplaces built
from synthetic plugins (or a `git archive` snapshot of this repository). No model call is ever made: only
`claude plugin ...` and `claude --version` subcommands run, and ANTHROPIC_* / CLAUDE_* variables of the caller are
dropped from the child environment. Children run with CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 except the second
run of s2-optupdate, which observes the same steps with the CLI's remote configuration reachable.

Usage
  python scripts/tax_e2e.py <scenario> [--json] [--keep]
  python scripts/tax_e2e.py spikes [--write] [--json] [--keep]   # run S-1..S-6, optionally write docs/taxonomy/spikes.json
  python scripts/tax_e2e.py containslist [--json] [paths...]     # D-T-P6: stdoutContains/stdoutNotContains must be lists

Scenarios (design 2.10 / 2.8)
  s1-optional         S-1  pa(optional pb, zz-missing) + pb: install pa -> exit 0, pb enabled, "left out" in output
  s2-optupdate        S-2  pd 0.0.1 -> 0.0.2 (adds optional pb): marketplace update + plugin update -> pb installed?
  s3a-rollback-ref    S-3a pc 0.0.1 (tag) -> 0.0.2: procedure A with a `git worktree` of the tag instead of owner/repo#tag
  s3b-rollback-clone  S-3b pc 0.0.1 (tag) -> 0.0.2: procedure B with `git clone --branch <tag> --depth 1`
  s4-trim             S-4  shell(deps a, b): install shell -> uninstall shell -> do a, b stay? (cascade)
  s5-optcycle         S-5  pr <-> pdb optional cycle: install pr ends in 120 s, both enabled
  s6-details          S-6  `claude --plugin-dir <p> plugin details <p>` Always-on value equal over 3 runs
                           (plugins taken from `git archive <baseCommit>`, so concurrent edits do not matter)
  single-install-<p>  AC-006-3 copy of the working tree (.claude-plugin + plugins/) as a local directory marketplace:
                           install <p>@act -> exit 0, <p> enabled at its plugin.json version, act entries =
                           {p} + hard deps + optional deps present in the marketplace. <p> = any ./plugins entry.
  setup-rules         AC-033-1 copy of the working tree: install core, security, lang-toolkit, run core setup.py --apply
                           -> <cfg>/rules/security/common/security.md and <cfg>/rules/lang-toolkit/java/ 4 files
                           (payload sub folders kept), a leftover <cfg>/rules/dev-toolkit/ reported and kept
  shell-update        AC-008-3 dev-toolkit of `git archive <lastGaTag2x>` installed, the marketplace folder replaced by
                           the working tree, marketplace update + plugin update -> working tree version, 13 deps on
  s3b-rollback-real   AC-103-2 working tree installed, then design 7.5 procedure B with `git clone --branch <tag>
                           --depth 1` of this repository (file URL): dev-toolkit at the tag version, `architect` listed

Config directory
  CLAUDE_CONFIG_DIR, when set, is a base directory: each scenario uses <base>/<scenario>. Without it a new
  tempfile.mkdtemp() directory is used. The config directory must lie under tempfile.gettempdir(), must not be or
  contain a real ~/.claude, and must not exist yet (or be empty): otherwise the run is refused (exit 2) before any
  `claude` call.

Output (--json): one JSON object (sort_keys, default separators), paths replaced by <TMP>/<REPO>/<HOME>. A scenario
object has "verdict" ("pass" | "fail" | "deferred-conservative"), "recorded" (the docs/taxonomy/spikes.json entry or
null) and "matchesRecorded" (the observed keys equal the recorded ones).
Network
  s2-optupdate, shell-update and spikes need the network (the CLI's remote configuration). Before them a TCP probe
  (TAX_E2E_NET_PROBE host:port, default api.anthropic.com:443; the HTTPS_PROXY host when set) must connect within
  5 s, else the run is refused with "network unreachable: ...". Every run has a time budget (TAX_E2E_BUDGET seconds,
  default 540, under the harness timeoutSec 600): a `claude` call is cut at the budget left (at most 180 s). Only a
  call that may use the network (a remote-configuration run, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC not set) that
  times out refuses the run with "slow network: ...", and so does a budget such runs mostly spent (their run time is
  at least half of the time used before a later call cut short by the budget, network traffic off or not; a network
  run that ended fast does not count). Otherwise a call with network traffic off that times
  out (or uses up the budget) is a CLI hang, not a slow network: the run ends with
  {"error": "cli hang: ..."} (exit 2), which no skipWhen matches, so the harness case FAILs. The harness cases match
  the refusals with skipWhen (SKIP, counted; --fail-on-skip fails them) instead of a 600 s timeout FAIL.

Exit: 0 when the scenario ran (whatever the verdict), 2 on a refused config, a missing `claude` CLI, an unreachable or
slow network, or a broken run.
"""
import argparse, glob, io, json, os, re, shutil, socket, subprocess, sys, tarfile, tempfile, time

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPIKES = os.path.join(ROOT, "docs", "taxonomy", "spikes.json")
BASE_COMMIT = "b5af3c8064161a2d5e64d086d926481ed196c4bc"
CALL_TIMEOUT = 180
T0 = time.time()
BUDGET = 540.0          # seconds per run (TAX_E2E_BUDGET); the harness cases time out at 600
NET_PROBE = "api.anthropic.com:443"  # TAX_E2E_NET_PROBE
NET_PROBE_TIMEOUT = 5
NET_SCENARIOS = ("s2-optupdate", "shell-update", "spikes")
_NET = {}
CYCLE_LIMIT = 120
DETAILS_PLUGINS = ("security", "dev-toolkit")
DETAILS_RUNS = 3

SPIKE_OF = {"s1-optional": "S-1", "s2-optupdate": "S-2", "s3a-rollback-ref": "S-3a", "s3b-rollback-clone": "S-3b",
            "s4-trim": "S-4", "s5-optcycle": "S-5", "s6-details": "S-6"}
# keys of the observed result that must equal the recorded spikes.json entry
COMPARE = {"S-1": ("verdict",), "S-2": ("verdict",), "S-3a": ("verdict", "syntheticResult"),
           "S-3b": ("verdict",), "S-4": ("verdict", "cascade"), "S-5": ("verdict",),
           "S-6": ("verdict", "repeatEqual")}


class Refused(Exception):
    """The run must not touch the CLI (unsafe config directory, CLI missing)."""


# ---------------------------------------------------------------- safety and environment

def _norm(p):
    return os.path.normcase(os.path.realpath(os.path.abspath(p)))


def _real_homes():
    """Candidate real home directories, also when HOME/USERPROFILE were redirected (the harness does that)."""
    homes = set()
    for v in (os.path.expanduser("~"), os.environ.get("HOME"), os.environ.get("USERPROFILE")):
        if v:
            homes.add(v)
    if os.environ.get("HOMEDRIVE") and os.environ.get("HOMEPATH"):
        homes.add(os.environ["HOMEDRIVE"] + os.environ["HOMEPATH"])
    try:
        import pwd  # POSIX only
        homes.add(pwd.getpwuid(os.getuid()).pw_dir)
    except Exception:
        pass
    return sorted(h for h in homes if h)


def _inside(child, parent):
    c, p = _norm(child), _norm(parent)
    return c == p or c.startswith(p.rstrip(os.sep) + os.sep)


def assert_safe_cfg(cfg):
    """Refuse a config directory that could be the user's real one. Called before every `claude` call."""
    tmp = tempfile.gettempdir()
    if not _inside(cfg, tmp):
        raise Refused("config dir is not under the temp dir")
    for h in _real_homes():
        real = os.path.join(h, ".claude")
        if _inside(cfg, real) or _inside(real, cfg):
            raise Refused("config dir is or contains a real ~/.claude")
    if os.path.basename(_norm(cfg)) == ".claude":
        raise Refused("config dir is named .claude")


def fresh_cfg(base, scenario):
    cfg = os.path.join(base, scenario)
    assert_safe_cfg(cfg)
    if os.path.exists(cfg) and (not os.path.isdir(cfg) or os.listdir(cfg)):
        raise Refused("config dir is not fresh (exists and is not empty)")
    os.makedirs(cfg, exist_ok=True)
    return cfg


def rmtree(path):
    """shutil.rmtree that also removes read-only files (git objects on Windows)."""
    def onerror(func, p, _exc):
        try:
            os.chmod(p, 0o700)
            func(p)
        except OSError:
            pass
    if not os.path.isdir(path):
        return
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=onerror)
    else:
        shutil.rmtree(path, onerror=onerror)


def _budget():
    try:
        return float(os.environ.get("TAX_E2E_BUDGET") or BUDGET)
    except ValueError:
        return BUDGET


def _net_spent_budget(spent):
    """True when calls that may use the network (remote-configuration runs) took the main share (at least half) of
    the `spent` seconds of the run's budget: only then is a budget too short for a later call put down to a slow
    network. A network run that ended fast (or none) leaves the shortfall to the calls with network traffic off."""
    secs = _NET.get("netSecs") or 0.0
    return secs > 0 and secs * 2 >= spent


def call_limit(timeout=CALL_TIMEOUT, net=True):
    """Timeout for one CLI call: the run's time budget left, at most timeout. When the budget is used up: Refused
    ("slow network") if the call may use the network or network runs spent most of the budget, else RuntimeError
    ("cli hang": calls with network traffic off spent it)."""
    spent = time.time() - T0
    left = _budget() - spent
    if left < 1:
        if net or _net_spent_budget(spent):
            raise Refused("slow network: run time budget %ds used up" % _budget())
        raise RuntimeError("cli hang: run time budget %ds used up by claude calls with network traffic off" % _budget())
    return min(timeout, left)


def _probe_target():
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    if proxy:
        m = re.match(r"^(?:[a-z][a-z0-9+.-]*://)?(?:[^@/]*@)?(\[[^\]]+\]|[^:/]+)(?::(\d+))?", proxy.strip(), re.I)
        if m:
            return m.group(1).strip("[]"), int(m.group(2) or 80)
    target = os.environ.get("TAX_E2E_NET_PROBE") or NET_PROBE
    host, _, port = target.rpartition(":")
    return host, int(port)


def net_check():
    """Refuse fast (instead of a harness timeout) when the network the CLI's remote configuration needs is not there."""
    if "err" not in _NET:
        try:
            host, port = _probe_target()
            socket.create_connection((host, port), timeout=NET_PROBE_TIMEOUT).close()
            _NET["err"] = None
        except (OSError, ValueError) as e:
            _NET["err"] = type(e).__name__
    if _NET["err"]:
        raise Refused("network unreachable: probe failed (%s)" % _NET["err"])


def claude_exe():
    exe = shutil.which("claude")
    if not exe:
        raise Refused("claude CLI not found on PATH")
    return exe


class Ctx(object):
    def __init__(self, scenario, cfg_base, keep, remote_config=False):
        self.scenario = scenario
        if cfg_base:
            assert_safe_cfg(os.path.join(cfg_base, scenario))
        self.exe = claude_exe()
        self.work = tempfile.mkdtemp(prefix="tax_e2e_")
        self.keep = keep
        self.cfg = fresh_cfg(cfg_base or os.path.join(self.work, "cfg"), scenario)
        self.cfg_base = cfg_base
        self.home = os.path.join(self.work, "home")
        os.makedirs(self.home)
        env = {k: v for k, v in os.environ.items()
               if not k.upper().startswith(("CLAUDE", "ANTHROPIC", "GIT_"))}
        env.update({"CLAUDE_CONFIG_DIR": self.cfg, "HOME": self.home, "USERPROFILE": self.home,
                    "DISABLE_AUTOUPDATER": "1", "DISABLE_TELEMETRY": "1", "DISABLE_ERROR_REPORTING": "1",
                    "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"})
        self.net = bool(remote_config)
        if remote_config:
            net_check()
            env.pop("CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC")
        self.env = env
        self.genv = dict(env, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0",
                         GIT_AUTHOR_NAME="tax-e2e", GIT_AUTHOR_EMAIL="tax-e2e@example.invalid",
                         GIT_COMMITTER_NAME="tax-e2e", GIT_COMMITTER_EMAIL="tax-e2e@example.invalid")
        self.log = []

    def close(self):
        if not self.keep:
            rmtree(self.work)
            if self.cfg_base:
                rmtree(self.cfg)

    def clean(self, text):
        return sanitize(text, [(self.cfg, "<TMP>/cfg"), (self.work, "<TMP>")])

    def claude(self, *args, **kw):
        assert_safe_cfg(self.env["CLAUDE_CONFIG_DIR"])
        if "-p" in args or "--print" in args:
            raise Refused("model calls are not allowed")
        t0 = time.time()
        spent = t0 - T0
        want = kw.get("timeout", CALL_TIMEOUT)
        limit = call_limit(want, self.net)
        try:
            p = subprocess.run([self.exe] + list(args), env=self.env, cwd=self.work, stdin=subprocess.DEVNULL,
                               capture_output=True, timeout=limit)
        except subprocess.TimeoutExpired:
            self._spend(t0)
            self.log.append({"args": self.clean(" ".join(args)), "exit": "timeout"})
            if "timeout" in kw and limit >= want:  # the scenario's own limit (S-5 cycle): an observation, not a skip
                return {"exit": None, "out": "", "stdout": "", "secs": round(time.time() - t0, 1)}
            if limit < want and _net_spent_budget(spent):
                # cut by a budget that network runs mostly spent before (call_limit's rule, also when >= 1 s was left)
                raise Refused("slow network: run time budget %ds used up after a network run (claude %s cut at %ds)"
                              % (_budget(), " ".join(args[:2]), limit))
            if not self.net:  # network traffic off: the CLI hung, which a "slow network" SKIP must not hide
                raise RuntimeError("cli hang: claude %s timed out after %ds with network traffic off"
                                   % (" ".join(args[:2]), limit))
            raise Refused("slow network: claude %s timed out after %ds" % (" ".join(args[:2]), limit))
        self._spend(t0)
        so = p.stdout.decode("utf-8", "replace").replace("\r\n", "\n")
        out = so + p.stderr.decode("utf-8", "replace").replace("\r\n", "\n")
        secs = round(time.time() - t0, 1)
        self.log.append({"args": self.clean(" ".join(args)), "exit": p.returncode})
        return {"exit": p.returncode, "out": out, "stdout": so, "secs": secs}

    def _spend(self, t0):
        """Count the seconds of a call that may use the network: the budget share _net_spent_budget weighs."""
        if self.net:
            _NET["netSecs"] = (_NET.get("netSecs") or 0.0) + (time.time() - t0)

    def git(self, cwd, *args):
        p = subprocess.run(["git"] + list(args), cwd=cwd, env=self.genv, stdin=subprocess.DEVNULL,
                           capture_output=True)
        if p.returncode != 0:
            raise RuntimeError("git %s failed: %s" % (args[0], self.clean(p.stderr.decode("utf-8", "replace"))[-300:]))
        return p.stdout

    def installed(self, market):
        """{name: (version, enabled)} of the plugins of one marketplace."""
        r = self.claude("plugin", "list", "--json")
        if r["exit"] != 0:
            raise RuntimeError("plugin list failed: " + self.clean(r["out"])[-300:])
        out = {}
        for item in json.loads(r["stdout"][r["stdout"].index("["):]):
            pid = item.get("id", "")
            if pid.endswith("@" + market):
                out[pid.rsplit("@", 1)[0]] = (item.get("version"), bool(item.get("enabled")))
        return out


def sanitize(text, pairs):
    """Replace temp, repo and home paths (both slash styles, JSON-escaped too) with placeholders."""
    reps = list(pairs) + [(ROOT, "<REPO>"), (tempfile.gettempdir(), "<TMP>")] + [(h, "<HOME>") for h in _real_homes()]
    reps.sort(key=lambda x: -len(x[0]))
    for path, token in reps:
        if not path:
            continue
        for v in {path, path.replace("\\", "/"), path.replace("\\", "\\\\"), path.replace("/", "\\")}:
            text = text.replace(v, token)
    return text


def excerpt(ctx, r, n=300):
    return ctx.clean(r["out"]).strip()[-n:]


# ---------------------------------------------------------------- synthetic marketplaces

def write_json(path, obj):
    d = os.path.dirname(path)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(obj, indent=2, sort_keys=True) + "\n")


def make_plugin(mk, name, version="0.0.1", **extra):
    d = os.path.join(mk, "plugins", name)
    manifest = {"name": name, "version": version, "description": "synthetic plugin " + name}
    manifest.update(extra)
    write_json(os.path.join(d, ".claude-plugin", "plugin.json"), manifest)
    skill = os.path.join(d, "skills", "s-" + name)
    if not os.path.isdir(skill):
        os.makedirs(skill)
    skill_md = os.path.join(skill, "SKILL.md")
    with open(skill_md, "w", encoding="utf-8", newline="\n") as f:
        f.write("---\nname: s-%s\ndescription: synthetic skill of %s %s\n---\nbody\n" % (name, name, version))


def make_market(mk, name, plugins):
    write_json(os.path.join(mk, ".claude-plugin", "marketplace.json"),
               {"name": name, "owner": {"name": "tax-e2e"},
                "plugins": [{"name": p, "source": "./plugins/" + p, "version": v} for p, v in plugins]})


def add_market(ctx, path):
    r = ctx.claude("plugin", "marketplace", "add", path)
    if r["exit"] != 0:
        raise RuntimeError("marketplace add failed: " + excerpt(ctx, r))
    return r


# ---------------------------------------------------------------- scenarios

def s1_optional(ctx):
    mk = os.path.join(ctx.work, "mk1")
    make_plugin(mk, "pa", optionalDependencies=["pb", "zz-missing"])
    make_plugin(mk, "pb")
    make_market(mk, "tax-m1", [("pa", "0.0.1"), ("pb", "0.0.1")])
    add_market(ctx, mk)
    r = ctx.claude("plugin", "install", "pa@tax-m1")
    inst = ctx.installed("tax-m1")
    checks = {"exit0": r["exit"] == 0,
              "paEnabled": inst.get("pa", (None, False))[1],
              "pbEnabled": inst.get("pb", (None, False))[1],
              "leftOutReported": "left out" in r["out"],
              "missingNotInstalled": "zz-missing" not in inst}
    return {"verdict": "pass" if all(checks.values()) else "fail", "checks": checks,
            "installed": sorted(inst), "output": excerpt(ctx, r)}


def _optupdate_once(ctx):
    """pd 0.0.1 installed, then pd 0.0.2 declares optional pb: does `plugin update` install pb?"""
    mk = os.path.join(ctx.work, "mk2")
    make_plugin(mk, "pd")
    make_plugin(mk, "pb")
    make_market(mk, "tax-m2", [("pd", "0.0.1"), ("pb", "0.0.1")])
    add_market(ctx, mk)
    r1 = ctx.claude("plugin", "install", "pd@tax-m2")
    before = ctx.installed("tax-m2")
    make_plugin(mk, "pd", "0.0.2", optionalDependencies=["pb"])
    make_market(mk, "tax-m2", [("pd", "0.0.2"), ("pb", "0.0.1")])
    r2 = ctx.claude("plugin", "marketplace", "update", "tax-m2")
    r3 = ctx.claude("plugin", "update", "pd@tax-m2")
    after = ctx.installed("tax-m2")
    ok_setup = r1["exit"] == 0 and before.get("pd", (None,))[0] == "0.0.1" and "pb" not in before
    updated = after.get("pd", (None,))[0] == "0.0.2"
    if not ok_setup or r2["exit"] != 0 or r3["exit"] != 0 or not updated:
        raise RuntimeError("s2 setup or update failed: " + excerpt(ctx, r3))
    return after.get("pb", (None, False))[1], excerpt(ctx, r3)


def s2_optupdate(ctx):
    # Observed (CLI 2.1.332): the result depends on the CLI's remote configuration. With
    # CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 (the default of this script) pb is not installed; with the remote
    # configuration reachable it is. Users who turn that traffic off (or whose remote configuration changes) would not
    # get the new optional dependency, so the verdict is "pass" only when both runs install it.
    offline, out_off = _optupdate_once(ctx)
    ctx2 = Ctx(ctx.scenario + "-remotecfg", ctx.cfg_base, ctx.keep, remote_config=True)
    try:
        online, out_on = _optupdate_once(ctx2)
    finally:
        ctx2.close()
        ctx.log += ctx2.log
    verdict = "pass" if (offline and online) else "fail"
    return {"verdict": verdict, "pbInstalled": {"nonessentialTrafficOff": offline, "remoteConfigOn": online},
            "detail": "plugin update installs the optional dependency added in the new version: with "
                      "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 %s, with the remote configuration reachable %s. "
                      "Verdict is pass only when both install it."
                      % ("yes" if offline else "no", "yes" if online else "no"),
            "output": out_off, "outputRemoteConfig": out_on}


def _rollback_repo(ctx):
    """A git marketplace: tag t1 = pc 0.0.1, HEAD = pc 0.0.2. Installs HEAD first (the user being on the new one)."""
    repo = os.path.join(ctx.work, "repo")
    make_plugin(repo, "pc", "0.0.1")
    make_market(repo, "tax-m3", [("pc", "0.0.1")])
    ctx.git(repo, "init", "-q")
    ctx.git(repo, "add", "-A")
    ctx.git(repo, "commit", "-q", "-m", "v1")
    ctx.git(repo, "tag", "t1")
    make_plugin(repo, "pc", "0.0.2")
    make_market(repo, "tax-m3", [("pc", "0.0.2")])
    ctx.git(repo, "add", "-A")
    ctx.git(repo, "commit", "-q", "-m", "v2")
    add_market(ctx, repo)
    r = ctx.claude("plugin", "install", "pc@tax-m3")
    now = ctx.installed("tax-m3").get("pc", (None,))[0]
    if r["exit"] != 0 or now != "0.0.2":
        raise RuntimeError("setup install of pc 0.0.2 failed: " + excerpt(ctx, r))
    return repo


def _procedure(ctx, src):
    """7.5 procedure steps after the source of the old version exists: uninstall, remove, add, install."""
    steps = [ctx.claude("plugin", "uninstall", "pc@tax-m3"),
             ctx.claude("plugin", "marketplace", "remove", "tax-m3"),
             ctx.claude("plugin", "marketplace", "add", src),
             ctx.claude("plugin", "install", "pc@tax-m3")]
    got = ctx.installed("tax-m3").get("pc", (None,))[0]
    ok = all(s["exit"] == 0 for s in steps) and got == "0.0.1"
    return ok, got, steps


def s3a_rollback_ref(ctx):
    repo = _rollback_repo(ctx)
    wt = os.path.join(ctx.work, "wt-t1")
    ctx.git(repo, "worktree", "add", "-q", "--detach", wt, "t1")
    ok, got, steps = _procedure(ctx, wt)
    # The real step is `marketplace add <owner>/<repo>#<tag>`: a remote ref. Local sources reject a #ref
    # ("Invalid marketplace source format" / "Path does not exist"), and the public marketplace is off limits
    # here, so the ref resolution itself is not observed. Keep the conservative branch: procedure B is primary.
    return {"verdict": "deferred-conservative", "syntheticResult": "pass" if ok else "fail",
            "installedVersion": got,
            "detail": "synthetic procedure A (worktree of the tag as the source) installs the old version: %s. "
                      "The remote owner/repo#tag step needs the network and is not run (local sources reject "
                      "#ref); branch kept: procedure B is the primary documented path." % ("yes" if ok else "no"),
            "output": excerpt(ctx, steps[-1])}


def s3b_rollback_clone(ctx):
    repo = _rollback_repo(ctx)
    clone = os.path.join(ctx.work, "clone-t1")
    ctx.git(ctx.work, "clone", "-q", "--branch", "t1", "--depth", "1",
            "file:///" + repo.replace("\\", "/").lstrip("/"), clone)
    ok, got, steps = _procedure(ctx, clone)
    return {"verdict": "pass" if ok else "fail", "installedVersion": got,
            "detail": "procedure B (git clone --branch <tag> --depth 1, directory marketplace) installs %s"
                      % got, "output": excerpt(ctx, steps[-1])}


def s4_trim(ctx):
    mk = os.path.join(ctx.work, "mk4")
    make_plugin(mk, "shell", dependencies=["a", "b"])
    make_plugin(mk, "a")
    make_plugin(mk, "b")
    make_market(mk, "tax-m4", [("shell", "0.0.1"), ("a", "0.0.1"), ("b", "0.0.1")])
    add_market(ctx, mk)
    r1 = ctx.claude("plugin", "install", "shell@tax-m4")
    before = ctx.installed("tax-m4")
    if r1["exit"] != 0 or set(before) != {"shell", "a", "b"}:
        raise RuntimeError("setup install of shell failed: " + excerpt(ctx, r1))
    r2 = ctx.claude("plugin", "uninstall", "shell@tax-m4")
    after = ctx.installed("tax-m4")
    if r2["exit"] != 0 or "shell" in after:
        raise RuntimeError("uninstall of shell failed: " + excerpt(ctx, r2))
    remaining = sorted(n for n in ("a", "b") if n in after)
    cascade = not remaining
    return {"verdict": "fail" if cascade else "pass", "cascade": cascade, "remaining": remaining,
            "pruneHint": "plugin prune" in r2["out"],
            "detail": "uninstalling the shell %s its dependencies a, b" % ("removed" if cascade else "kept"),
            "output": excerpt(ctx, r2)}


def s5_optcycle(ctx):
    mk = os.path.join(ctx.work, "mk5")
    make_plugin(mk, "pr", optionalDependencies=["pdb"])
    make_plugin(mk, "pdb", optionalDependencies=["pr"])
    make_market(mk, "tax-m5", [("pr", "0.0.1"), ("pdb", "0.0.1")])
    add_market(ctx, mk)
    r = ctx.claude("plugin", "install", "pr@tax-m5", timeout=CYCLE_LIMIT)
    inst = ctx.installed("tax-m5")
    checks = {"exit0": r["exit"] == 0, "within120s": r["exit"] is not None and r["secs"] < CYCLE_LIMIT,
              "prEnabled": inst.get("pr", (None, False))[1], "pdbEnabled": inst.get("pdb", (None, False))[1]}
    return {"verdict": "pass" if all(checks.values()) else "fail", "checks": checks, "secs": r["secs"],
            "output": excerpt(ctx, r)}


ALWAYS_ON = re.compile(r"^\s*Always-on:\s*(\S+)\s*tok", re.M)


def s6_details(ctx):
    data = subprocess.run(["git", "-C", ROOT, "archive", "--format=tar", BASE_COMMIT]
                          + ["plugins/" + p for p in DETAILS_PLUGINS], capture_output=True, env=ctx.genv)
    if data.returncode != 0:
        raise RuntimeError("git archive failed")
    snap = os.path.join(ctx.work, "snap")
    with tarfile.TarFile(fileobj=io.BytesIO(data.stdout)) as tf:
        for m in tf.getmembers():
            if m.name.startswith("/") or ".." in m.name.split("/"):
                raise RuntimeError("unsafe archive member")
        if hasattr(tarfile, "data_filter"):
            tf.extractall(snap, filter="data")
        else:
            tf.extractall(snap)
    values = {}
    for p in DETAILS_PLUGINS:
        vals = []
        for _ in range(DETAILS_RUNS):
            r = ctx.claude("--plugin-dir", os.path.join(snap, "plugins", p), "plugin", "details", p)
            m = ALWAYS_ON.search(r["out"]) if r["exit"] == 0 else None
            vals.append(m.group(1) if m else None)
        values[p] = vals
    measured = all(v is not None for vals in values.values() for v in vals)
    equal = measured and all(len(set(vals)) == 1 for vals in values.values())
    return {"verdict": "pass" if equal else "fail", "repeatEqual": equal, "runs": DETAILS_RUNS,
            "alwaysOn": values, "source": "git archive %s" % BASE_COMMIT[:7],
            "detail": "plugin details Always-on over %d runs per plugin: %s"
                      % (DETAILS_RUNS, "identical" if equal else "different or missing")}


SCENARIOS = {"s1-optional": s1_optional, "s2-optupdate": s2_optupdate, "s3a-rollback-ref": s3a_rollback_ref,
             "s3b-rollback-clone": s3b_rollback_clone, "s4-trim": s4_trim, "s5-optcycle": s5_optcycle,
             "s6-details": s6_details}


# ---------------------------------------------------------------- single-install-<p> (AC-006-3)

SINGLE_PREFIX = "single-install-"
MARKET_JSON = os.path.join(ROOT, ".claude-plugin", "marketplace.json")
COPY_IGNORE = shutil.ignore_patterns(".git", "__pycache__", "*.pyc", "node_modules", ".act", ".runguard")


def _read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def market_plugins(path=MARKET_JSON):
    """{name: source} of the marketplace entries with a local ./plugins/<name> source."""
    try:
        doc = _read_json(path)
    except (OSError, ValueError):
        return {}
    out = {}
    for e in doc.get("plugins") or []:
        src = e.get("source")
        if isinstance(src, str) and src.startswith("./"):
            out[e.get("name")] = src
    return out


def _dep_names(items, market):
    """Same-marketplace names of a dependencies/optionalDependencies list (strings or objects)."""
    out = []
    for d in items or []:
        if isinstance(d, str):
            name, _, mk = d.partition("@")
        elif isinstance(d, dict):
            name, mk = d.get("name") or "", d.get("marketplace") or ""
        else:
            continue
        if name and (not mk or mk == market):
            out.append(name)
    return out


def expected_set(mk, market, start):
    """{start} plus hard deps plus optional deps present in the marketplace, transitively (AC-006-3)."""
    entries = market_plugins(os.path.join(mk, ".claude-plugin", "marketplace.json"))
    seen, todo = set(), [start]
    while todo:
        p = todo.pop()
        if p in seen:
            continue
        seen.add(p)
        src = entries.get(p)
        if not src:
            continue
        man = _read_json(os.path.join(mk, src[2:], ".claude-plugin", "plugin.json"))
        todo += _dep_names(man.get("dependencies"), market)
        todo += [d for d in _dep_names(man.get("optionalDependencies"), market) if d in entries]
    return seen


def single_install(ctx, plugin):
    """Copy of the working tree (marketplace.json + plugins/) as a local directory marketplace; install plugin@act."""
    mk = os.path.join(ctx.work, "mk-act")
    shutil.copytree(os.path.join(ROOT, ".claude-plugin"), os.path.join(mk, ".claude-plugin"), ignore=COPY_IGNORE)
    shutil.copytree(os.path.join(ROOT, "plugins"), os.path.join(mk, "plugins"), ignore=COPY_IGNORE)
    market = _read_json(os.path.join(mk, ".claude-plugin", "marketplace.json")).get("name")
    if plugin not in market_plugins(os.path.join(mk, ".claude-plugin", "marketplace.json")):
        raise RuntimeError("plugin not in the marketplace: " + plugin)
    want = expected_set(mk, market, plugin)
    version = _read_json(os.path.join(mk, "plugins", plugin, ".claude-plugin", "plugin.json")).get("version")
    add_market(ctx, mk)
    r = ctx.claude("plugin", "install", "%s@%s" % (plugin, market))
    inst = ctx.installed(market)
    got = set(inst)
    checks = {"exit0": r["exit"] == 0,
              "enabled": inst.get(plugin, (None, False))[1],
              "version": inst.get(plugin, (None,))[0] == version,
              "setEqual": got == want}
    return {"verdict": "pass" if all(checks.values()) else "fail", "checks": checks, "plugin": plugin,
            "marketplace": market, "expected": sorted(want), "installed": sorted(got),
            "missing": sorted(want - got), "extra": sorted(got - want), "output": excerpt(ctx, r)}


def run_single(name, keep):
    plugin = name[len(SINGLE_PREFIX):]
    cfg_base = os.environ.get("CLAUDE_CONFIG_DIR") or None
    ctx = Ctx(name, cfg_base, keep)
    try:
        res = single_install(ctx, plugin)
    finally:
        ctx.close()
    res["scenario"] = name
    res["calls"] = ctx.log
    return res


# ---------------------------------------------------------------- B5-08 scenarios on the real tree (design 2.11)

SHELL = "dev-toolkit"
LAST_GA_TAG = "v2.1.0"                  # docs/taxonomy/taxonomy.json lastGaTag2x (read at run time when present)
TAXONOMY_JSON = os.path.join(ROOT, "docs", "taxonomy", "taxonomy.json")
SETUP_PY = ("plugins", "core", "skills", "setup", "setup.py")
SETUP_PLUGINS = ("core", "security", "lang-toolkit")
# AC-033-1: setup.py copies a payload keeping its sub folders (common/, java/), as the 2.x rules/dev-toolkit/ did
SETUP_EXPECT = {"security": ["common/security.md"],
                "lang-toolkit": ["java/coding-style.md", "java/patterns.md", "java/security.md", "java/testing.md"]}


def last_ga_tag():
    try:
        return _read_json(TAXONOMY_JSON).get("lastGaTag2x") or LAST_GA_TAG
    except (OSError, ValueError):
        return LAST_GA_TAG


def copy_head(mk):
    """The working tree's marketplace (.claude-plugin + plugins/) copied to mk (replacing what is there)."""
    for sub in (".claude-plugin", "plugins"):
        rmtree(os.path.join(mk, sub))
        shutil.copytree(os.path.join(ROOT, sub), os.path.join(mk, sub), ignore=COPY_IGNORE)
    return _read_json(os.path.join(mk, ".claude-plugin", "marketplace.json")).get("name")


def archive_rev(ctx, rev, mk):
    """`git archive <rev> .claude-plugin plugins` of this repository unpacked to mk (read-only on the repository)."""
    data = ctx.git(ROOT, "archive", "--format=tar", rev, ".claude-plugin", "plugins")
    with tarfile.TarFile(fileobj=io.BytesIO(data)) as tf:
        for m in tf.getmembers():
            if m.name.startswith("/") or ".." in m.name.split("/"):
                raise RuntimeError("unsafe archive member")
        if hasattr(tarfile, "data_filter"):
            tf.extractall(mk, filter="data")
        else:
            tf.extractall(mk)
    return _read_json(os.path.join(mk, ".claude-plugin", "marketplace.json")).get("name")


def _files(d):
    if not os.path.isdir(d):
        return []
    return sorted(os.path.relpath(os.path.join(r, f), d).replace(os.sep, "/")
                  for r, _, fs in os.walk(d) for f in fs)


def setup_rules(ctx):
    """AC-033-1: install core, security, lang-toolkit from a copy of the working tree, run core:setup --apply with the
    temporary config dir: rules land under <cfg>/rules/security/ and <cfg>/rules/lang-toolkit/ (sub folders kept,
    README not copied), and a leftover <cfg>/rules/dev-toolkit/ is reported and kept."""
    mk = os.path.join(ctx.work, "mk-act")
    market = copy_head(mk)
    add_market(ctx, mk)
    steps = [ctx.claude("plugin", "install", "%s@%s" % (p, market)) for p in SETUP_PLUGINS]
    old = os.path.join(ctx.cfg, "rules", SHELL, "java")
    os.makedirs(old)
    with open(os.path.join(old, "coding-style.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("old copy from 2.x\n")
    assert_safe_cfg(ctx.cfg)
    env = dict(ctx.env, PYTHONIOENCODING="utf-8")
    p = subprocess.run([sys.executable, os.path.join(mk, *SETUP_PY), "--apply"], env=env, cwd=ctx.work,
                       stdin=subprocess.DEVNULL, capture_output=True, timeout=CALL_TIMEOUT)
    out = (p.stdout + p.stderr).decode("utf-8", "replace").replace("\r\n", "\n")
    ctx.log.append({"args": "python <TMP>/mk-act/plugins/core/skills/setup/setup.py --apply", "exit": p.returncode})
    got = {n: _files(os.path.join(ctx.cfg, "rules", n)) for n in SETUP_EXPECT}
    same = all(open(os.path.join(ctx.cfg, "rules", n, f), "rb").read()
               == open(os.path.join(ROOT, "plugins", n, "rules-payload", *f.split("/")), "rb").read()
               for n, fs in got.items() for f in fs if f in SETUP_EXPECT[n])
    checks = {"installExit0": all(s["exit"] == 0 for s in steps), "setupExit0": p.returncode == 0,
              "security": got["security"] == SETUP_EXPECT["security"],
              "langToolkit": got["lang-toolkit"] == SETUP_EXPECT["lang-toolkit"],
              "sameContent": same,
              "oldReported": "rules/dev-toolkit" in out.replace("\\", "/"),
              "oldKept": os.path.isfile(os.path.join(old, "coding-style.md"))}
    return {"verdict": "pass" if all(checks.values()) else "fail", "checks": checks, "rules": got,
            "expected": SETUP_EXPECT, "output": ctx.clean(out).strip()[-400:]}


def _shell_deps(mk):
    man = _read_json(os.path.join(mk, "plugins", SHELL, ".claude-plugin", "plugin.json"))
    return sorted(d for d in man.get("dependencies") or [] if isinstance(d, str))


# dev-toolkit's role plugins (taxonomy mapping, AC-008-3): the shell must depend on exactly these.
SHELL_DEPS = sorted(["agentic", "arch", "build", "core", "data-db", "docs", "infra-devops", "lang-toolkit", "qa",
                     "research", "review", "security", "web-frontend"])


def _shell_update_once(ctx):
    """One run: dev-toolkit of the last 2.x GA tag installed, folder replaced by the working tree, updated."""
    tag = last_ga_tag()
    mk = os.path.join(ctx.work, "mk-act")
    market = archive_rev(ctx, tag, mk)
    old_version = _read_json(os.path.join(mk, "plugins", SHELL, ".claude-plugin", "plugin.json")).get("version")
    add_market(ctx, mk)
    r0 = ctx.claude("plugin", "install", "%s@%s" % (SHELL, market))
    before = ctx.installed(market).get(SHELL, (None, False))
    copy_head(mk)
    want_version = _read_json(os.path.join(mk, "plugins", SHELL, ".claude-plugin", "plugin.json")).get("version")
    deps = _shell_deps(mk)
    r1 = ctx.claude("plugin", "marketplace", "update", market)
    r2 = ctx.claude("plugin", "update", "%s@%s" % (SHELL, market))
    inst = ctx.installed(market)
    missing = [d for d in deps if not inst.get(d, (None, False))[1]]
    checks = {"oldInstalled": r0["exit"] == 0 and before[0] == old_version,
              "updateExit0": r1["exit"] == 0 and r2["exit"] == 0,
              "shellVersion": inst.get(SHELL, (None,))[0] == want_version,
              # the expected names, not a fixed count: the shell's dependencies equal its role plugins (SHELL_DEPS)
              "deps13": deps == SHELL_DEPS and not missing}
    return {"checks": checks, "tag": tag, "fromVersion": old_version, "toVersion": want_version,
            "installedVersion": inst.get(SHELL, (None,))[0], "dependencies": deps, "missing": missing,
            "unresolvedReported": "unresolved" in r2["out"], "output": excerpt(ctx, r2)}


def shell_update(ctx):
    """AC-008-3 (D-T-P5): dev-toolkit of the last 2.x GA tag installed, the marketplace folder replaced by the working
    tree, `marketplace update` + `plugin update`: dev-toolkit at the working tree version and its 13 dependencies
    enabled. Like S-2 the dependency install depends on the CLI's remote configuration, so it runs twice: with
    CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 and with the remote configuration reachable. Verdict: pass when the
    reachable run updates the shell and enables all 13, and the other run still updates the shell and reports the
    unresolved dependencies (the user is told; the SessionStart notice and CHANGELOG carry the install commands)."""
    off = _shell_update_once(ctx)
    ctx2 = Ctx(ctx.scenario + "-remotecfg", ctx.cfg_base, ctx.keep, remote_config=True)
    try:
        on = _shell_update_once(ctx2)
    finally:
        ctx2.close()
        ctx.log += ctx2.log
    c_off, c_on = off["checks"], on["checks"]
    ok = (all(c_on.values()) and c_off["oldInstalled"] and c_off["updateExit0"] and c_off["shellVersion"]
          and (c_off["deps13"] or off["unresolvedReported"]))
    return {"verdict": "pass" if ok else "fail", "checks": c_on, "checksNonessentialOff": c_off,
            "depsInstalled": {"nonessentialTrafficOff": c_off["deps13"], "remoteConfigOn": c_on["deps13"]},
            "tag": on["tag"], "fromVersion": on["fromVersion"], "toVersion": on["toVersion"],
            "installedVersion": on["installedVersion"], "dependencies": on["dependencies"],
            "missing": on["missing"], "missingNonessentialOff": off["missing"],
            "unresolvedReportedNonessentialOff": off["unresolvedReported"],
            "output": on["output"], "outputNonessentialOff": off["output"]}


def s3b_rollback_real(ctx):
    """AC-103-2, real form of S-3b (design 7.5 procedure B): on the working tree with dev-toolkit installed, clone the
    last 2.x GA tag of this repository (`git clone --branch <tag> --depth 1`, a local file URL instead of the public
    address) and run the documented lines: uninstall, marketplace remove, marketplace add <dir>, install. dev-toolkit
    is then at the tag's version and `plugin details` lists the `architect` agent."""
    tag = last_ga_tag()
    mk = os.path.join(ctx.work, "mk-act")
    market = copy_head(mk)
    add_market(ctx, mk)
    r0 = ctx.claude("plugin", "install", "%s@%s" % (SHELL, market))
    clone = os.path.join(ctx.work, "clone")
    ctx.git(ctx.work, "clone", "-q", "--branch", tag, "--depth", "1",
            "file:///" + ROOT.replace("\\", "/").lstrip("/"), clone)
    tag_version = _read_json(os.path.join(clone, "plugins", SHELL, ".claude-plugin", "plugin.json")).get("version")
    steps = [ctx.claude("plugin", "uninstall", "%s@%s" % (SHELL, market)),
             ctx.claude("plugin", "marketplace", "remove", market),
             ctx.claude("plugin", "marketplace", "add", clone),
             ctx.claude("plugin", "install", "%s@%s" % (SHELL, market))]
    got = ctx.installed(market).get(SHELL, (None, False))
    det = ctx.claude("plugin", "details", "%s@%s" % (SHELL, market))
    checks = {"headInstalled": r0["exit"] == 0, "stepsExit0": all(s["exit"] == 0 for s in steps),
              "tagVersion": got[0] == tag_version and got[1],
              "architect": "architect" in det["out"]}
    return {"verdict": "pass" if all(checks.values()) else "fail", "checks": checks, "tag": tag,
            "tagVersion": tag_version, "installedVersion": got[0], "output": excerpt(ctx, steps[-1])}


REAL_SCENARIOS = {"setup-rules": setup_rules, "shell-update": shell_update, "s3b-rollback-real": s3b_rollback_real}


def run_real(name, keep):
    cfg_base = os.environ.get("CLAUDE_CONFIG_DIR") or None
    ctx = Ctx(name, cfg_base, keep)
    try:
        res = REAL_SCENARIOS[name](ctx)
    finally:
        ctx.close()
    res["scenario"] = name
    res["calls"] = ctx.log
    return res


# ---------------------------------------------------------------- running

def load_recorded():
    try:
        with open(SPIKES, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def run_scenario(name, keep):
    cfg_base = os.environ.get("CLAUDE_CONFIG_DIR") or None
    ctx = Ctx(name, cfg_base, keep)
    try:
        res = SCENARIOS[name](ctx)
    finally:
        ctx.close()
    res["scenario"] = name
    res["spike"] = SPIKE_OF[name]
    res["calls"] = ctx.log
    rec_all = load_recorded() or {}
    rec = rec_all.get(SPIKE_OF[name])
    res["recorded"] = rec
    res["matchesRecorded"] = bool(rec) and all(rec.get(k) == res.get(k) for k in COMPARE[SPIKE_OF[name]])
    return res


def cli_version():
    work = tempfile.mkdtemp(prefix="tax_e2e_v_")
    try:
        cfg = fresh_cfg(work, "cfg")
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("CLAUDE", "ANTHROPIC"))}
        env.update({"CLAUDE_CONFIG_DIR": cfg, "HOME": work, "USERPROFILE": work, "DISABLE_AUTOUPDATER": "1"})
        assert_safe_cfg(cfg)
        p = subprocess.run([claude_exe(), "--version"], env=env, capture_output=True, stdin=subprocess.DEVNULL,
                           timeout=CALL_TIMEOUT)
        m = re.search(r"\d+\.\d+\.\d+", p.stdout.decode("utf-8", "replace"))
        return m.group(0) if m else None
    finally:
        rmtree(work)


def spike_entry(res):
    keep = {"verdict", "detail", "cascade", "repeatEqual", "syntheticResult", "remaining", "alwaysOn", "checks",
            "installedVersion", "pbInstalled", "secs", "runs", "source"}
    out = {k: v for k, v in res.items() if k in keep}
    out["scenario"] = res["scenario"]
    return out


def run_spikes(write, keep):
    results = {}
    for name in SCENARIOS:
        results[SPIKE_OF[name]] = run_scenario(name, keep)
    doc = {"baseCommit": BASE_COMMIT, "cliVersion": cli_version(), "recordedAt": time.strftime("%Y-%m-%d"),
           "note": "Written by scripts/tax_e2e.py spikes --write (temporary CLAUDE_CONFIG_DIR, local directory "
                   "marketplaces, no model calls). Do not edit by hand."}
    for spike in ("S-1", "S-2", "S-3a", "S-3b", "S-4", "S-5", "S-6"):
        doc[spike] = spike_entry(results[spike])
    if write:
        write_json(SPIKES, doc)
    return {"spikes": doc, "written": bool(write),
            "s1": "pass" if doc["S-1"]["verdict"] == "pass" else "S-1 FAILED"}


# ---------------------------------------------------------------- D-T-P6 hygiene

CONTAINS_KEYS = ("stdoutContains", "stdoutNotContains")


def _walk(obj, path, found):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in CONTAINS_KEYS and isinstance(v, str):
                found.append(path + "." + k)
            _walk(v, path + "." + k, found)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _walk(v, "%s[%d]" % (path, i), found)


def containslist(paths):
    files = []
    for p in paths or [os.path.join(ROOT, "scripts", "hook_tests", "tax_*.jsonl")]:
        files += sorted(glob.glob(p)) if any(c in p for c in "*?[") else [p]
    string_valued, bad, cases = [], [], 0
    for f in files:
        with open(f, encoding="utf-8") as fh:
            for n, line in enumerate(fh, 1):
                s = line.strip()
                if not s or s.startswith("#"):
                    continue
                try:
                    case = json.loads(s)
                except ValueError:
                    bad.append("%s:%d" % (os.path.basename(f), n))
                    continue
                cases += 1
                found = []
                _walk(case, "", found)
                cid = case.get("id", "?") if isinstance(case, dict) else "?"
                string_valued += ["%s %s%s" % (os.path.basename(f), cid, x) for x in found]
    return {"files": len(files), "cases": cases, "stringValued": string_valued, "badLines": bad,
            "count": len(string_valued)}


# ---------------------------------------------------------------- main

def emit(obj, as_json):
    text = sanitize(json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=1), [])
    if as_json:
        print(text)
    else:
        v = obj.get("verdict") or obj.get("s1") or obj.get("count")
        print("[tax_e2e] %s %s" % (obj.get("scenario") or obj.get("mode", ""), v))


def main():
    ap = argparse.ArgumentParser(description="taxonomy E2E scenarios and spikes")
    ap.add_argument("scenario", choices=sorted(SCENARIOS) + sorted(REAL_SCENARIOS) + ["spikes", "containslist"]
                    + sorted(SINGLE_PREFIX + p for p in market_plugins()))
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--keep", action="store_true", help="keep the temporary directories")
    ap.add_argument("--write", action="store_true", help="spikes: write docs/taxonomy/spikes.json")
    a = ap.parse_intermixed_args()
    if a.scenario == "containslist":
        res = containslist(a.paths)
        res["mode"] = "containslist"
        emit(res, a.json)
        return 0
    try:
        if a.scenario in NET_SCENARIOS:
            net_check()
        if a.scenario == "spikes":
            res = run_spikes(a.write, a.keep)
            res["mode"] = "spikes"
        elif a.scenario.startswith(SINGLE_PREFIX):
            res = run_single(a.scenario, a.keep)
        elif a.scenario in REAL_SCENARIOS:
            res = run_real(a.scenario, a.keep)
        else:
            res = run_scenario(a.scenario, a.keep)
    except Refused as e:
        print(json.dumps({"refused": str(e), "scenario": a.scenario}, sort_keys=True))
        return 2
    except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as e:
        print(json.dumps({"error": sanitize(str(e), []), "scenario": a.scenario}, sort_keys=True))
        return 2
    emit(res, a.json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
