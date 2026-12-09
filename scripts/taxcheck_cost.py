#!/usr/bin/env python
"""Cost checks of the taxonomy checker (D-T-20, D-T-23, TASK-B0-15): cost measure | cost check.

Measurement (D-T-23): the `Always-on:` line of `claude --plugin-dir <tree>/plugins/<p> plugin details <p>`. The value
is an estimate the CLI computes from the plugin's text, so the same CLI version and the same files give the same value
(S-6). One run per plugin when docs/taxonomy/spikes.json S-6 has repeatEqual true, otherwise the median of 3 runs.
Every CLI call runs with a fresh temporary CLAUDE_CONFIG_DIR (scripts/tax_e2e.Ctx); the user's settings are never read
or written and no model call is made.

Files (design 2.4 serialisation: sort_keys, indent 2, UTF-8, LF)
  docs/taxonomy/cost-baseline.json  (B0-15)  {"commit", "cliVersion", "perPlugin": {p: n}, "sum"}
      commit = spikes.json baseCommit; members = plugins of that tree - {runguard, obsidian, allinone} (design 7.3)
  docs/taxonomy/cost-measured.json  (B5-08)  {"commit", "cliVersion", "plugins": {p: {"alwaysOn": n,
      "deviationReason"?: str}}, "allinoneMembers", "allinoneSum", "shellMembers", "shellUpdate",
      "shellCostAccepted"?: true}
      allinone members = local dependencies of plugins/allinone/.claude-plugin/plugin.json;
      shell members = dev-toolkit + its local dependencies (the cost of a dev-toolkit-only user who updates, 2.10).

cost check parts (in this order; --only / --skip take these names)
  baseline   format, commit == spikes.baseCommit, sum == sum(perPlugin), members == base tree members  (AC-007-4)
             cost-baseline-format cost-baseline-commit cost-baseline-sum cost-baseline-members
  measured   stage table tax.cost.allinone: "measured" (B5 on) needs cost-measured.json; before that the file is
             optional and checked when present (B5-08 writes it before the B5 gate moves stage.json)
             cost-measured-missing cost-measured-format (INFO cost-baseline-only)
  roles      research, arch, build, qa, review, docs each <= 2,000 (AC-040-1)          cost-role cost-role-missing
  deviation  |m - e| / e > 15 % (e = analysis 3.2 estimate) needs deviationReason >= 10 chars (AC-040-2)
             cost-deviation (INFO cost-deviation-explained)
  allinone   allinoneSum = sum of its members, allinoneSum / baseline sum in 0.95..1.05 (AC-007-4)
             cost-sum cost-allinone cost-cli-mismatch (CLI versions differ and the baseline could not be re-measured)
  rebase     (ADR-046) optional cost-measured.json "rebase": {"adr", "cliVersion", "sum", "from", "reason"} replaces the
             baseline sum as the allinone reference after an intentional reduction (from > sum, reason >= 10 chars);
             with it the allinone part compares against rebase.sum and the baseline is not re-measured   cost-rebase
  shell      shellUpdate = sum of its members; > 30,800 needs shellCostAccepted: true (2.10, AC-105-1)
             cost-sum cost-shell-missing shell-cost-trigger
When the CLI version of cost-measured.json differs from the baseline's, `cost check` re-measures the baseline at its
commit with the running CLI before the allinone ratio (design 6.1), unless --no-remeasure.

Usage
  python scripts/check_taxonomy.py cost measure --out FILE [--rev REV | --tree DIR] [--set baseline|measured]
                                   [--plugins a,b] [--details-in DIR] [--runs N]
  python scripts/check_taxonomy.py cost check [--baseline F] [--measured F] [--spikes F] [--stage B<n>]
                                   [--only PART...] [--skip PART...] [--no-remeasure]
--details-in DIR replaces the CLI with fixture files DIR/<p>.txt (the text `plugin details <p>` printed).

Pure: parse_always_on, median, deviation, check_* parts, check(baseline, measured, est). I/O: base_members (git
ls-tree), local_deps, measure (CLI or fixtures), measure_tree. Case entry points (pyfunc): baseline_status,
role_status, deviation_codes, shell_codes, allinone_codes.
Standard library only; every open() uses encoding="utf-8". Output carries no absolute paths.
"""
import argparse
import io
import json
import os
import re
import statistics
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

import check_taxonomy as ct
import taxcheck_stage

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = "docs/taxonomy"
BASELINE_FILE = "docs/taxonomy/cost-baseline.json"
MEASURED_FILE = "docs/taxonomy/cost-measured.json"
SPIKES_FILE = "docs/taxonomy/spikes.json"

EXCLUDED = ("allinone", "obsidian", "runguard")         # design 7.3 baseline member set
ROLE_PLUGINS = ("research", "arch", "build", "qa", "review", "docs")
ROLE_LIMIT = 2000                                       # AC-040-1
DEVIATION_LIMIT = 0.15                                  # AC-040-2
MIN_REASON = 10
ALLINONE_LOW, ALLINONE_HIGH = 0.95, 1.05                # AC-007-4
SHELL_ESTIMATE = 26800
SHELL_LIMIT = 30800                                     # 26,800 x 1.15 (design 2.10)
SHELL = "dev-toolkit"
ALLINONE = "allinone"
RUNS_UNSTABLE = 3
CALL_TIMEOUT = 180

# analysis 3.2 summary (description chars x 0.37) for changed plugins, 2.1 measurement for unchanged ones.
# dev-toolkit becomes the shell (~0): no deviation check for a zero estimate.
ESTIMATES = {
    "research": 1264, "arch": 585, "build": 1395, "qa": 1522, "review": 384, "docs": 1098,
    "security": 938, "data-db": 1474, "infra-devops": 2279, "agentic": 5214, "core": 830, "sdlc": 1402,
    "runguard": 230, "lang-toolkit": 6913, "web-frontend": 2917,
    "mobile": 775, "ml": 637, "web3": 619, "media-docs": 1017, "design-eng": 857, "overkill": 326,
    "recursive-research": 114, "dev-toolkit": 0,
}

PARTS = ("baseline", "measured", "roles", "deviation", "allinone", "shell")
BASELINE_KEYS = ("cliVersion", "commit", "perPlugin", "sum")
ALWAYS_ON = re.compile(r"^[ \t]*Always-on:[ \t]*~?[ \t]*([0-9][0-9,]*(?:\.[0-9]+)?)[ \t]*([kKmM]?)[ \t]*tok", re.M)


class CostError(ValueError):
    """Measurement or input problem (not a check verdict)."""


# ---- pure ----------------------------------------------------------------------------------------------------------

def parse_always_on(text):
    """Token count of the first `Always-on:` line: "~697 tok" -> 697, "~6,190 tok" -> 6190, "~1.2k tok" -> 1200."""
    m = ALWAYS_ON.search(text or "")
    if not m:
        raise CostError("no Always-on line")
    num = float(m.group(1).replace(",", ""))
    mult = {"": 1, "k": 1000, "m": 1000000}[m.group(2).lower()]
    return int(round(num * mult))


def median(values):
    return int(round(statistics.median(values)))


def deviation(measured, estimate):
    """|m - e| / e, None for a zero or missing estimate."""
    if not estimate:
        return None
    return abs(measured - estimate) / float(estimate)


def _value(entry):
    """cost-measured.json plugins.<p> is {"alwaysOn": n, ...}; a bare int is accepted too."""
    if isinstance(entry, dict):
        entry = entry.get("alwaysOn")
    if isinstance(entry, bool) or not isinstance(entry, int):
        raise CostError("alwaysOn is not an integer")
    return entry


def _reason(entry):
    r = entry.get("deviationReason") if isinstance(entry, dict) else None
    return r.strip() if isinstance(r, str) else ""


def check_baseline(baseline, base_commit=None, members=None):
    """AC-007-4 baseline: shape, commit = spikes.baseCommit, sum, member set of the base tree."""
    if not isinstance(baseline, dict) or sorted(baseline) != sorted(BASELINE_KEYS):
        return [ct.error("cost-baseline-format", "keys must be " + ", ".join(BASELINE_KEYS))]
    per = baseline["perPlugin"]
    if not isinstance(per, dict) or not per or not all(isinstance(v, int) and not isinstance(v, bool)
                                                       for v in per.values()):
        return [ct.error("cost-baseline-format", "perPlugin must map plugin -> integer")]
    if not isinstance(baseline["cliVersion"], str) or not baseline["cliVersion"]:
        return [ct.error("cost-baseline-format", "cliVersion missing")]
    out = []
    if base_commit is not None and baseline["commit"] != base_commit:
        out.append(ct.error("cost-baseline-commit", f"{baseline['commit']} != spikes.baseCommit {base_commit}"))
    total = sum(per.values())
    if baseline["sum"] != total:
        out.append(ct.error("cost-baseline-sum", f"sum {baseline['sum']} != {total}"))
    if members is not None:
        want, got = set(members), set(per)
        for p in sorted(want - got):
            out.append(ct.error("cost-baseline-members", f"missing {p}"))
        for p in sorted(got - want):
            out.append(ct.error("cost-baseline-members", f"extra {p}"))
    return out


def check_measured_shape(measured):
    if not isinstance(measured, dict) or not isinstance(measured.get("plugins"), dict):
        return [ct.error("cost-measured-format", "plugins must be an object")]
    out = []
    for p, entry in sorted(measured["plugins"].items()):
        try:
            _value(entry)
        except CostError as e:
            out.append(ct.error("cost-measured-format", f"{p}: {e}"))
    return out


def check_roles(measured, roles=ROLE_PLUGINS, limit=ROLE_LIMIT):
    """AC-040-1: every role plugin measured and <= limit."""
    out = []
    plugins = measured.get("plugins") or {}
    for p in roles:
        if p not in plugins:
            out.append(ct.error("cost-role-missing", p))
            continue
        v = _value(plugins[p])
        if v > limit:
            out.append(ct.error("cost-role", f"{p} {v} > {limit}"))
    return out


def check_deviation(measured, est=None, limit=DEVIATION_LIMIT):
    """AC-040-2: deviation over limit from the 3.2 estimate needs a deviationReason of MIN_REASON+ chars."""
    est = ESTIMATES if est is None else est
    out = []
    for p, entry in sorted((measured.get("plugins") or {}).items()):
        d = deviation(_value(entry), est.get(p))
        if d is None or d <= limit:
            continue
        pct = f"{p} {_value(entry)} vs {est[p]} ({d * 100:.0f}%)"
        if len(_reason(entry)) >= MIN_REASON:
            out.append(ct.info("cost-deviation-explained", pct))
        else:
            out.append(ct.error("cost-deviation", pct + " without deviationReason"))
    return out


def _member_sum(measured, members_key, sum_key, code_missing):
    plugins = measured.get("plugins") or {}
    members = measured.get(members_key)
    total = measured.get(sum_key)
    if not isinstance(members, list) or not isinstance(total, int) or isinstance(total, bool):
        return None, [ct.error(code_missing, f"{members_key} and {sum_key} required")]
    missing = [p for p in members if p not in plugins]
    if missing:
        return None, [ct.error("cost-sum", f"{sum_key}: unmeasured members " + ", ".join(sorted(missing)))]
    want = sum(_value(plugins[p]) for p in members)
    if want != total:
        return total, [ct.error("cost-sum", f"{sum_key} {total} != sum of {members_key} {want}")]
    return total, []


def _int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def check_rebase(rebase):
    """ADR-046: a rebase entry moves the allinone reference after an intentional reduction. It must name its ADR,
    the CLI version and the new reference sum, and record a larger previous sum (`from`): a rebase never hides growth."""
    if not isinstance(rebase, dict):
        return [ct.error("cost-rebase", "rebase must be an object")]
    errs = []
    if not (isinstance(rebase.get("adr"), str) and re.match(r"^ADR-T[0-9]+$", rebase["adr"])):
        errs.append("adr is not ADR-T<n>")
    if not (isinstance(rebase.get("cliVersion"), str) and rebase["cliVersion"]):
        errs.append("cliVersion missing")
    if not (_int(rebase.get("sum")) and rebase["sum"] > 0):
        errs.append("sum must be a positive integer")
    if not _int(rebase.get("from")):
        errs.append("from must be an integer")
    elif _int(rebase.get("sum")) and rebase["from"] <= rebase["sum"]:
        errs.append(f"from {rebase['from']} must be above sum {rebase['sum']} (a rebase only records a reduction)")
    reason = rebase.get("reason")
    if not (isinstance(reason, str) and len(reason.strip()) >= MIN_REASON):
        errs.append(f"reason under {MIN_REASON} characters")
    return [ct.error("cost-rebase", e) for e in errs]


def check_allinone(baseline, measured, low=ALLINONE_LOW, high=ALLINONE_HIGH):
    """AC-007-4: allinone members' sum within low..high of the reference sum (same CLI version). The reference is
    the baseline sum, or the `rebase` entry of cost-measured.json once an ADR has moved it (ADR-046)."""
    total, out = _member_sum(measured, "allinoneMembers", "allinoneSum", "cost-sum")
    if total is None:
        return out
    rebase = measured.get("rebase")
    if rebase is not None:
        errs = check_rebase(rebase)
        if errs:
            return out + errs
        ref_cli, base, what = rebase["cliVersion"], rebase["sum"], f"rebase {rebase['adr']}"
    else:
        ref_cli, base, what = baseline.get("cliVersion"), baseline.get("sum") or 0, "baseline"
    if measured.get("cliVersion") != ref_cli:
        return out + [ct.error("cost-cli-mismatch",
                               f"measured {measured.get('cliVersion')} vs {what} {ref_cli}")]
    ratio = total / float(base) if base else float("inf")
    detail = f"{total} / {base} = {ratio:.3f}" + (f" ({what})" if rebase is not None else "")
    if not (low <= ratio <= high):
        out.append(ct.error("cost-allinone", detail + f" outside {low}..{high}"))
    else:
        out.append(ct.info("cost-allinone-ratio", detail))
    return out


def check_shell(measured, limit=SHELL_LIMIT):
    """2.10 / AC-105-1: shell update cost over limit needs shellCostAccepted: true."""
    total, out = _member_sum(measured, "shellMembers", "shellUpdate", "cost-shell-missing")
    if total is None:
        return out
    if total > limit and measured.get("shellCostAccepted") is not True:
        out.append(ct.error("shell-cost-trigger", f"shellUpdate {total} > {limit} without shellCostAccepted"))
    return out


def check(baseline, measured, est=None, base_commit=None, members=None, mode="baseline-only", only=PARTS):
    """All parts. measured None is fine in mode baseline-only (before B5) and an error in mode measured."""
    out = []
    if "baseline" in only:
        out += check_baseline(baseline, base_commit, members)
    if measured is None:
        if "measured" in only:
            out.append(ct.error("cost-measured-missing", MEASURED_FILE) if mode == "measured"
                       else ct.info("cost-baseline-only", "no cost-measured.json yet"))
        return out
    shape = check_measured_shape(measured)
    if shape:
        return out + shape
    if "roles" in only:
        out += check_roles(measured)
    if "deviation" in only:
        out += check_deviation(measured, est)
    if "allinone" in only:
        out += check_allinone(baseline, measured)
    if "shell" in only:
        out += check_shell(measured)
    return out


# ---- I/O -----------------------------------------------------------------------------------------------------------

def load_json(path, required=True):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        if required:
            raise CostError(f"missing {Path(path).name}")
        return None
    except (OSError, ValueError) as e:
        raise CostError(f"cannot read {Path(path).name}: {e}")


def dump_json(path, obj):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=2) + "\n")


def spikes(root=None):
    return load_json(Path(root or ROOT) / SPIKES_FILE)


def _git(root, *args):
    p = subprocess.run(["git", "-C", str(root)] + list(args), capture_output=True)
    if p.returncode != 0:
        raise CostError(f"git {args[0]} failed: " + p.stderr.decode("utf-8", "replace").strip()[:200])
    return p.stdout


def base_members(rev, root=None, excluded=EXCLUDED):
    """Plugin directories of the tree at rev minus the excluded ones (design 7.3)."""
    out = _git(root or ROOT, "ls-tree", "-d", "--name-only", rev, "plugins/").decode("utf-8", "replace")
    names = [line.strip().split("/", 1)[1] for line in out.splitlines() if line.strip().startswith("plugins/")]
    return sorted(n for n in names if n and not n.startswith(".") and n not in excluded)


def tree_members(tree, excluded=EXCLUDED):
    pdir = Path(tree) / "plugins"
    return sorted(p.name for p in pdir.iterdir() if p.is_dir() and not p.name.startswith(".") and p.name not in excluded)


def local_deps(tree, plugin):
    """Local (same marketplace) dependencies of plugins/<plugin>/.claude-plugin/plugin.json, in file order."""
    manifest = load_json(Path(tree) / "plugins" / plugin / ".claude-plugin" / "plugin.json")
    return [d for d in manifest.get("dependencies") or [] if isinstance(d, str)]


def extract_rev(rev, dest, root=None, plugins=None):
    """`git archive <rev> plugins/...` unpacked under dest (read-only snapshot; the work tree is not touched)."""
    paths = ["plugins/" + p for p in plugins] if plugins else ["plugins"]
    data = _git(root or ROOT, "archive", "--format=tar", rev, *paths)
    with tarfile.TarFile(fileobj=io.BytesIO(data)) as tf:
        for m in tf.getmembers():
            if m.name.startswith("/") or ".." in m.name.split("/"):
                raise CostError("unsafe archive member")
        if hasattr(tarfile, "data_filter"):
            tf.extractall(dest, filter="data")
        else:
            tf.extractall(dest)
    return dest


def runs_from_spikes(sp):
    """S-6 repeatEqual true -> 1 run, otherwise the median of RUNS_UNSTABLE runs (design 7.3 AC-040-2)."""
    s6 = (sp or {}).get("S-6") or {}
    return 1 if s6.get("repeatEqual") is True else RUNS_UNSTABLE


def _cli_ctx():
    import tax_e2e
    try:
        return tax_e2e, tax_e2e.Ctx("cost", None, False)
    except tax_e2e.Refused as e:
        raise CostError(str(e))


def cli_version():
    import tax_e2e
    try:
        return tax_e2e.cli_version()
    except tax_e2e.Refused as e:
        raise CostError(str(e))


def measure(plugins, details_in=None, tree=None, runs=1):
    """{plugin: Always-on tokens}. details_in: fixture texts <dir>/<p>.txt; else the CLI on <tree>/plugins/<p>."""
    out = {}
    if details_in:
        for p in plugins:
            try:
                with open(Path(details_in) / f"{p}.txt", encoding="utf-8") as f:
                    out[p] = parse_always_on(f.read())
            except OSError:
                raise CostError(f"no fixture for {p}")
            except CostError as e:
                raise CostError(f"{p}: {e}")
        return out
    if tree is None:
        raise CostError("measure needs a tree or --details-in")
    mod, ctx = _cli_ctx()
    try:
        for p in plugins:
            vals = []
            for _ in range(max(1, runs)):
                r = ctx.claude("--plugin-dir", str(Path(tree) / "plugins" / p), "plugin", "details", p,
                               timeout=CALL_TIMEOUT)
                if r["exit"] != 0:
                    raise CostError(f"plugin details {p} exit {r['exit']}: " + mod.excerpt(ctx, r, 200))
                try:
                    vals.append(parse_always_on(r["out"]))
                except CostError:
                    raise CostError(f"plugin details {p}: no Always-on line: " + mod.excerpt(ctx, r, 200))
            out[p] = median(vals)
    finally:
        ctx.close()
    return out


def baseline_doc(commit, cli, per):
    return {"commit": commit, "cliVersion": cli, "perPlugin": dict(sorted(per.items())), "sum": sum(per.values())}


def measured_doc(commit, cli, per, tree):
    """cost-measured.json skeleton for B5-08 (deviationReason and shellCostAccepted are added by hand)."""
    doc = {"commit": commit, "cliVersion": cli, "plugins": {p: {"alwaysOn": v} for p, v in sorted(per.items())}}
    if (Path(tree) / "plugins" / ALLINONE).is_dir():
        members = local_deps(tree, ALLINONE)
        doc["allinoneMembers"] = members
        doc["allinoneSum"] = sum(per[p] for p in members if p in per)
    if (Path(tree) / "plugins" / SHELL).is_dir():
        members = [SHELL] + [p for p in local_deps(tree, SHELL) if p != SHELL]
        doc["shellMembers"] = members
        doc["shellUpdate"] = sum(per[p] for p in members if p in per)
    return doc


def measure_rev(rev, root=None, details_in=None, plugins=None, runs=1):
    """Baseline-shaped measurement of the base member set at rev (git archive snapshot)."""
    root = Path(root or ROOT)
    commit = _git(root, "rev-parse", rev).decode().strip()
    members = plugins or base_members(commit, root)
    if details_in:
        return baseline_doc(commit, "fixture", measure(members, details_in=details_in))
    work = tempfile.mkdtemp(prefix="taxcost_")
    try:
        extract_rev(commit, work, root, members)
        per = measure(members, tree=work, runs=runs)
    finally:
        import tax_e2e
        tax_e2e.rmtree(work)
    return baseline_doc(commit, cli_version(), per)


# ---- case entry points (pyfunc) ------------------------------------------------------------------------------------

def _codes(findings):
    return sorted({f.code for f in findings if f.level != "INFO"})


def baseline_status(root=None):
    """tax.cost.baseline: cost-baseline.json commit = spikes.baseCommit, members = base tree - exclusions, sum."""
    rt = Path(root or ROOT)
    sp = spikes(rt)
    base = load_json(rt / BASELINE_FILE)
    members = base_members(sp["baseCommit"], rt)
    f = check_baseline(base, sp["baseCommit"], members)
    return {"ok": not f, "codes": _codes(f), "commitMatches": base.get("commit") == sp["baseCommit"],
            "members": len(members), "cliVersion": bool(base.get("cliVersion"))}


def role_status(plugin, root=None, stage=None):
    """tax.cost.role.<p> (stage dependent through tax.cost.allinone): measured value <= 2,000 once
    cost-measured.json is required; before that the plugin is checked when measured, and the limit itself is
    exercised on a fixture (2,000 passes, 2,001 fails) so the case never passes without a verdict."""
    rt = Path(root or ROOT)
    st = stage or taxcheck_stage.read_stage(rt)
    mode = taxcheck_stage.expect_for("tax.cost.allinone", st)
    measured = load_json(rt / MEASURED_FILE, required=False)
    edge = {"at": _codes(check_roles({"plugins": {plugin: ROLE_LIMIT}}, roles=(plugin,))),
            "over": _codes(check_roles({"plugins": {plugin: ROLE_LIMIT + 1}}, roles=(plugin,)))}
    limit_ok = edge == {"at": [], "over": ["cost-role"]}
    if measured is None:
        return {"ok": limit_ok and mode != "measured", "mode": mode, "measured": None, "limitOk": limit_ok}
    codes = _codes(check_roles(measured, roles=(plugin,)))
    present = plugin in (measured.get("plugins") or {})
    ok = limit_ok and not codes if (present or mode == "measured") else limit_ok
    value = _value(measured["plugins"][plugin]) if present else None
    return {"ok": ok, "mode": mode, "measured": value, "codes": codes, "limitOk": limit_ok}


def deviation_codes(measured, est=None):
    return {"codes": _codes(check_deviation(measured, est)),
            "info": sorted(f.code for f in check_deviation(measured, est) if f.level == "INFO")}


def shell_codes(measured):
    return {"codes": _codes(check_shell(measured))}


def allinone_codes(baseline, measured):
    return {"codes": _codes(check_allinone(baseline, measured))}


# ---- CLI -----------------------------------------------------------------------------------------------------------

def _parser():
    ap = argparse.ArgumentParser(prog="check_taxonomy.py cost")
    sp = ap.add_subparsers(dest="action")
    m = sp.add_parser("measure", help="measure Always-on tokens and write a cost JSON")
    m.add_argument("--out", required=True)
    m.add_argument("--root", default=str(ROOT), help="repository root (default: this repository)")
    g = m.add_mutually_exclusive_group()
    g.add_argument("--rev", help="git revision to measure (default: spikes.json baseCommit)")
    g.add_argument("--tree", help="directory holding plugins/ to measure as it is (e.g. the work tree for B5-08)")
    m.add_argument("--set", choices=("baseline", "measured"), default="baseline",
                   help="output shape: cost-baseline.json or cost-measured.json")
    m.add_argument("--plugins", help="comma list (default: the tree's plugins - " + ", ".join(EXCLUDED) + ")")
    m.add_argument("--details-in", help="fixture directory of <p>.txt plugin details outputs instead of the CLI")
    m.add_argument("--runs", type=int, help="runs per plugin (default: 1 if spikes S-6 repeatEqual else 3)")
    c = sp.add_parser("check", help="judge cost-baseline.json and cost-measured.json")
    c.add_argument("--root", default=str(ROOT))
    c.add_argument("--baseline", help=f"default: {BASELINE_FILE}")
    c.add_argument("--measured", help=f"default: {MEASURED_FILE} (optional before B5)")
    c.add_argument("--spikes", help=f"default: {SPIKES_FILE}")
    c.add_argument("--stage", help="bundle (default: docs/taxonomy/stage.json)")
    c.add_argument("--only", nargs="+", default=[], choices=PARTS, metavar="PART")
    c.add_argument("--skip", nargs="+", default=[], choices=PARTS, metavar="PART")
    c.add_argument("--no-members", action="store_true", help="skip the git member-set comparison (fixtures)")
    c.add_argument("--no-remeasure", action="store_true",
                   help="report cost-cli-mismatch instead of re-measuring the baseline with the running CLI")
    return ap


def _run_measure(a):
    root = Path(a.root)
    sp = load_json(root / SPIKES_FILE, required=False)
    runs = a.runs or runs_from_spikes(sp)
    plugins = [p for p in (a.plugins or "").split(",") if p] or None
    if a.tree:
        tree = Path(a.tree)
        members = plugins or (tree_members(tree, ()) if a.set == "measured" else tree_members(tree))
        per = measure(members, details_in=a.details_in, tree=tree, runs=runs)
        cli = "fixture" if a.details_in else cli_version()
        try:
            commit = _git(root, "rev-parse", "HEAD").decode().strip()
        except CostError:
            commit = None
        doc = measured_doc(commit, cli, per, tree) if a.set == "measured" else baseline_doc(commit, cli, per)
    else:
        rev = a.rev or (sp or {}).get("baseCommit")
        if not rev:
            raise ct.UsageError("no --rev and no spikes.json baseCommit")
        doc = measure_rev(rev, root, a.details_in, plugins, runs)
        if a.set == "measured":
            work = tempfile.mkdtemp(prefix="taxcost_")
            try:
                extract_rev(doc["commit"], work, root)
                doc = measured_doc(doc["commit"], doc["cliVersion"], doc["perPlugin"], work)
            finally:
                import tax_e2e
                tax_e2e.rmtree(work)
    dump_json(a.out, doc)
    per = doc.get("perPlugin") or {p: e["alwaysOn"] for p, e in doc["plugins"].items()}
    out = [ct.info("cost-measured", f"{p} {v}") for p, v in sorted(per.items())]
    out.append(ct.info("cost-sum", f"{len(per)} plugins {sum(per.values())} (runs {runs})"))
    return out


def _run_check(a):
    root = Path(a.root)
    sp = load_json(Path(a.spikes) if a.spikes else root / SPIKES_FILE)
    baseline = load_json(Path(a.baseline) if a.baseline else root / BASELINE_FILE)
    measured = load_json(Path(a.measured) if a.measured else root / MEASURED_FILE, required=False)
    try:
        stage = a.stage or taxcheck_stage.read_stage(root)
        mode = taxcheck_stage.expect_for("tax.cost.allinone", stage)
    except taxcheck_stage.StageError as e:
        raise ct.UsageError(str(e))
    only = tuple(p for p in PARTS if (not a.only or p in a.only) and p not in a.skip)
    members = None if a.no_members or "baseline" not in only else base_members(sp["baseCommit"], root)
    out = []
    if (measured is not None and "allinone" in only and not a.no_remeasure and isinstance(measured, dict)
            and measured.get("rebase") is None and measured.get("cliVersion") != baseline.get("cliVersion")):
        out += check_baseline(baseline, sp["baseCommit"], members) if "baseline" in only else []
        only = tuple(p for p in only if p != "baseline")
        fresh = measure_rev(sp["baseCommit"], root, runs=runs_from_spikes(sp), plugins=sorted(baseline["perPlugin"]))
        out.append(ct.info("cost-remeasured", f"baseline at {fresh['cliVersion']} sum {fresh['sum']}"))
        baseline = fresh
    return out + check(baseline, measured, ESTIMATES, sp.get("baseCommit"), members, mode, only)


def run(sub, argv):
    if sub != "cost":
        raise ct.UsageError(f"taxcheck_cost does not handle {sub}")
    a = _parser().parse_args(argv)
    if a.action is None:
        raise ct.UsageError("cost needs measure or check")
    try:
        return _run_measure(a) if a.action == "measure" else _run_check(a)
    except CostError as e:
        raise ct.UsageError(str(e))
