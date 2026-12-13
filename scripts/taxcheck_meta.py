#!/usr/bin/env python
"""Meta checks of the taxonomy checker (D-T-20, TASK-B0-13): meta | versions | roster | hooks.

Inputs: plugins/*/.claude-plugin/plugin.json, .claude-plugin/marketplace.json, docs/taxonomy/{taxonomy.json,
mapping.json, stage.json, spikes.json}, docs/skill-intake/tier-map.json, plugins/core/data/roster.json, git history.

meta checks (in this order; --only / --skip take these names)
  noalias   plugin.json has no aliases, replaces or deprecated key (AC-008-6)                       alias-key
  cycle     the hard dependency graph (`dependencies` inside this marketplace) has no cycle (AC-011-3)  dep-cycle dep-unknown
  allinone  allinone does not install a shell (AC-011-3), directly or through the transitive closure of
            dependencies + optionalDependencies (both install); its official dependencies are the 8 of     allinone-shell
            taxonomy.json (AC-007-2); its local set is the AC-007-1 formula from B5, a subset before   allinone-official
            (the other plugins join allinone with the B5 shell step)                                    allinone-set allinone-unknown
  mkt       marketplace sources = directories holding a plugin.json, names match (AC-101-1); every     mkt-source-missing mkt-source-extra
            description non-empty, a deprecated plugin's starts with `[deprecated → ` from B5 (AC-101-2) mkt-name mkt-desc
  tiermap   tier-map keys and `-` counts unchanged; each other plugin value = the plugin where mapping  tiermap-count tiermap-dash
            puts that skill at the stage (AC-101-3). A key without a mapping skill row is a WARN        tiermap-plugin (WARN tiermap-unmapped)
  shell     dev-toolkit elements (act_elements kinds; ignored leftovers do not count) present before B5, gone from B5 (taxcheck_stage table)     shell
  sdlcdeps  sdlc optionalDependencies count and the hard dev-toolkit dependency (taxcheck_stage table)  sdlc-deps
versions --since REV [--bump [--kind patch|minor|major]] [--market]
  The release.py same-version rule (`release.py:404-425`) on the working tree: a plugin whose directory differs from
  REV (tracked diff or untracked file) must have a different, higher version (AC-008-4). A plugin missing at REV is
  skipped. --bump raises the version of each such plugin instead of reporting it. --market also checks
  marketplace metadata.version against the bundle of stage.json (market_version_ok, AC-034-1, AC-021-4).
                                                                       version-same version-down market-version
roster [--file F]  slot defaults resolve in the inventory or, for agent slots, name the builtin general-purpose
  agent (AC-015-3, design 2.6), and the slot rules of design 2.2 hold:
  roster-unresolved roster-field roster-slot-ref slot-override slot-depth slot-id slot-parent. Without --file and no
  plugins/core/data/roster.json the result is INFO roster-absent before B6b and ERROR roster-absent from B6b.
hooks [--base REV]  no R or D line in `git diff --name-status REV -- plugins/core/hooks plugins/runguard/hooks`
  and the hook script paths named in both hooks.json files are the same as at REV (AC-038-2). Default REV is the
  baseCommit of docs/taxonomy/spikes.json.                             hook-path

Pure helpers for pyfunc cases: bump(ver, kind), market_version_ok(bundle, version), find_cycles(graph),
roster_findings(roster, inventory), route_enabled(env, roster) (AC-107-1), registry_superset(schemas_dir) (AC-012-5).
Standard library only; every open() uses encoding="utf-8". Output carries no absolute paths.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import check_taxonomy as ct
import taxcheck_stage

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = "docs/taxonomy"
MARKETPLACE = ".claude-plugin/marketplace.json"
TIERMAP = "docs/skill-intake/tier-map.json"
ROSTER = "plugins/core/data/roster.json"
SCHEMAS_DIR = "docs/prd-ecosystem/schemas"
REGISTRY_V1 = "registry.v1.schema.json"
HOOK_DIRS = ("plugins/core/hooks", "plugins/runguard/hooks")
MARKET_NAME = "act"

ALIAS_KEYS = ("aliases", "replaces", "deprecated")                 # AC-008-6
ALLINONE = "allinone"
ALLINONE_OUT = ("runguard", "obsidian", ALLINONE)                   # AC-007-1
ELEMENT_DIRS = ("skills", "agents", "workflows", "commands")
DEPRECATED_PREFIX = "[deprecated → "                                 # AC-101-2
TIERMAP_KEYS = 275                                                  # AC-101-3
TIERMAP_DASH = 96                                                   # measured at baseCommit (design text says 124)
SHELL_PLUGIN = "dev-toolkit"

# first bundle from which a rule holds in full (before it, the weaker form described in the module docstring)
FROM_BUNDLE = {"allinone-set": "B5", "mkt-deprecated": "B5", "roster-required": "B6b"}

# AC-034-1, AC-021-4, D-T-02, D-T-P12: marketplace metadata.version per bundle
MARKET_RULES = (
    (("B0", "B1"), "2.2.0", ("dev",)),
    (("B2", "B3", "B4"), "3.0.0", ("dev",)),
    (("B5",), "3.0.0", ("dev", "beta", "rc", None)),
    (("B6a", "B6b", "B6c", "B6d"), "3.1.0", ("dev",)),
    (("B6e",), "3.1.0", ("dev", "beta", "rc", None)),
)
BUMP_KINDS = ("patch", "minor", "major")
SEMVER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
MARKET_RE = re.compile(r"^(\d+\.\d+\.\d+)(?:-(dev|beta|rc)\.(\d+))?$")

# roster (design 2.2)
SLOT_INHERITED = ("stage", "kind", "write", "gate", "stackMatch", "select")
SLOT_KIND_LETTER = {"skill": "S", "agent": "A", "workflow": "W", "command": "C"}
REF_RE = re.compile(r"^([a-z0-9][a-z0-9_-]*):([A-Za-z0-9][A-Za-z0-9_.-]*)$")
# Host builtin agents a slot may name without a plugin prefix (design 2.5 step 5, 2.6: the intended generic agent).
BUILTIN_AGENTS = ("general-purpose",)
HOOK_REF_RE = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/(hooks/[A-Za-z0-9_./-]+)")

META_CHECKS = ("noalias", "cycle", "allinone", "mkt", "tiermap", "shell", "sdlcdeps")


# ---- loading -------------------------------------------------------------------------------------------------------

def load_json(path, what=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except OSError as e:
        raise ct.UsageError(f"cannot read {what or Path(path).name}: {e.strerror}")
    except ValueError as e:
        raise ct.UsageError(f"{what or Path(path).name} is not JSON: {e}")


def git(root, *args, check=True):
    p = subprocess.run(["git", "-C", str(root)] + list(args), capture_output=True)
    if check and p.returncode != 0:
        raise ct.UsageError(f"git {args[0]} failed: " + p.stderr.decode("utf-8", "replace").strip()[:200])
    return p


def plugin_dirs(root):
    """Directory names under root/plugins that hold .claude-plugin/plugin.json, sorted."""
    pdir = Path(root) / "plugins"
    if not pdir.is_dir():
        raise ct.UsageError("no plugins directory under the root")
    return sorted(n for n in os.listdir(pdir)
                  if not n.startswith(".") and (pdir / n / ".claude-plugin" / "plugin.json").is_file())


def read_plugins(root):
    """{dir name: plugin.json object}; an unreadable file becomes a plugin-json ERROR, not a usage error."""
    out, errs = {}, []
    for n in plugin_dirs(root):
        path = Path(root) / "plugins" / n / ".claude-plugin" / "plugin.json"
        try:
            with open(path, encoding="utf-8") as f:
                obj = json.load(f)
        except (OSError, ValueError) as e:
            errs.append(ct.error("plugin-json", f"{n} plugin.json unreadable: {e}"))
            continue
        if not isinstance(obj, dict):
            errs.append(ct.error("plugin-json", f"{n} plugin.json is not an object"))
            continue
        out[n] = obj
    return out, errs


def dep_name(d):
    """(name, local?) of one dependencies entry: a string or {name, marketplace}."""
    if isinstance(d, str):
        return d, True
    if isinstance(d, dict) and isinstance(d.get("name"), str):
        return d["name"], d.get("marketplace") in (None, MARKET_NAME)
    return None, False


def local_deps(pj, key="dependencies"):
    out = []
    for d in pj.get(key) or []:
        n, local = dep_name(d)
        if n and local:
            out.append(n)
    return out


ELEMENT_KINDS = ("skill", "agent", "workflow", "command")


def _scanner():
    """plugins/core/scripts/act_elements of this repository: the one element enumerator (D-T-07, AC-028-2)."""
    sdir = str(ROOT / "plugins" / "core" / "scripts")
    if sdir not in sys.path:
        sys.path.insert(0, sdir)
    import act_elements
    return act_elements


def has_elements(root, plugin):
    """True when the plugin directory holds a real element (skills/<n>/SKILL.md, agents/*.md, workflows/*.js,
    commands/*.md) as act_elements enumerates them. Leftovers such as an ignored __pycache__ do not count."""
    pdir = Path(root) / "plugins" / plugin
    if not any((pdir / d).is_dir() for d in ELEMENT_DIRS):
        return False
    return any(e["kind"] in ELEMENT_KINDS for e in _scanner().scan_plugin_dir(str(pdir), plugin))


class Ctx:
    """Lazy inputs of the meta checks (fixture roots carry only what their checks read)."""

    def __init__(self, root, data, stage=None, tiermap=None, marketplace=None):
        self.root, self.data = Path(root), Path(data)
        self._stage = stage
        self.tiermap_path = Path(tiermap) if tiermap else self.root / TIERMAP
        self.mkt_path = Path(marketplace) if marketplace else self.root / MARKETPLACE
        self._plugins = self._tax = self._mkt = None
        self.plugin_errors = []

    @property
    def stage(self):
        if self._stage is None:
            try:
                self._stage = taxcheck_stage.read_stage(self.root)
            except taxcheck_stage.StageError as e:
                raise ct.UsageError(str(e))
        return self._stage

    def since(self, rule):
        return taxcheck_stage.bundle_index(self.stage) >= taxcheck_stage.bundle_index(FROM_BUNDLE[rule])

    @property
    def plugins(self):
        if self._plugins is None:
            self._plugins, self.plugin_errors = read_plugins(self.root)
        return self._plugins

    @property
    def tax(self):
        if self._tax is None:
            self._tax = load_json(self.data / "taxonomy.json")
        return self._tax

    @property
    def mkt(self):
        if self._mkt is None:
            self._mkt = load_json(self.mkt_path, "marketplace.json")
            if not isinstance(self._mkt, dict) or not isinstance(self._mkt.get("plugins"), list):
                raise ct.UsageError("marketplace.json must be an object with a plugins list")
        return self._mkt

    def deprecated(self):
        d = self.tax.get("deprecated") or {}
        return set(d) if isinstance(d, dict) else set()

    def shells(self):
        """Deprecated plugins that no longer hold elements (the B5 shell)."""
        return {p for p in self.deprecated() if p in self.plugins and not has_elements(self.root, p)}


# ---- meta checks ---------------------------------------------------------------------------------------------------

def check_noalias(ctx):
    out = []
    for n, pj in sorted(ctx.plugins.items()):
        for k in ALIAS_KEYS:
            if k in pj:
                out.append(ct.error("alias-key", f"{n} plugin.json has {k} (no alias field, AC-008-6)"))
    return out


def find_cycles(graph):
    """Cycles of a directed graph {node: [node]}, each as a list rotated to start at its smallest node, sorted."""
    seen, out = set(), set()
    color = {}

    def visit(n, path):
        color[n] = 1
        path.append(n)
        for m in sorted(set(graph.get(n, ()))):
            if color.get(m) == 1:
                cyc = path[path.index(m):]
                i = cyc.index(min(cyc))
                out.add(tuple(cyc[i:] + cyc[:i]))
            elif color.get(m) is None:
                visit(m, path)
        path.pop()
        color[n] = 2
        seen.add(n)

    for n in sorted(graph):
        if color.get(n) is None:
            visit(n, [])
    return [list(c) for c in sorted(out)]


def hard_graph(plugins):
    return {n: local_deps(pj) for n, pj in plugins.items()}


def install_paths(plugins, start, targets):
    """{target: [start, ..., target]} for each target reached from start over dependencies + optionalDependencies
    (local names), shortest path first (breadth-first, sorted neighbours)."""
    graph = {n: sorted(set(local_deps(pj)) | set(local_deps(pj, "optionalDependencies"))) for n, pj in plugins.items()}
    prev, queue, seen = {}, [start], {start}
    while queue:
        n = queue.pop(0)
        for m in graph.get(n, ()):
            if m not in seen:
                seen.add(m)
                prev[m] = n
                queue.append(m)
    out = {}
    for t in targets:
        if t in seen and t != start:
            path, cur = [t], t
            while cur != start:
                cur = prev[cur]
                path.append(cur)
            out[t] = path[::-1]
    return out


def check_cycle(ctx):
    out = []
    graph = hard_graph(ctx.plugins)
    names = {pj.get("name", n) for n, pj in ctx.plugins.items()} | set(ctx.plugins)
    for n, deps in sorted(graph.items()):
        for d in deps:
            if d not in names:
                out.append(ct.error("dep-unknown", f"{n} depends on {d}, which is not a plugin of this marketplace"))
    for c in find_cycles(graph):
        out.append(ct.error("dep-cycle", " -> ".join(c + [c[0]])))
    return out


def check_allinone(ctx):
    out = []
    pj = ctx.plugins.get(ALLINONE)
    if pj is None:
        return [ct.error("allinone-unknown", "plugins/allinone has no plugin.json")]
    local = local_deps(pj)
    official = sorted(d["name"] for d in pj.get("dependencies") or []
                      if isinstance(d, dict) and d.get("marketplace") not in (None, MARKET_NAME) and d.get("name"))
    for s in sorted(set(local) & ctx.shells()):
        out.append(ct.error("allinone-shell", f"allinone depends on the shell {s} (AC-011-3)"))
    # Installing allinone installs dependencies and optionalDependencies transitively (S-1), so a shell reached
    # through a member (allinone -> data-db -> dev-toolkit) is installed as well.
    for s, path in sorted(install_paths(ctx.plugins, ALLINONE, ctx.shells()).items()):
        if s not in local:
            out.append(ct.error("allinone-shell", f"allinone installs the shell {s} through {' -> '.join(path)} "
                                                  f"(dependencies and optionalDependencies install transitively)"))
    want_off = sorted(o["name"] for o in ctx.tax.get("official") or [] if isinstance(o, dict) and o.get("name"))
    if official != want_off:
        out.append(ct.error("allinone-official", f"official dependencies {official} != taxonomy.json {want_off}"))
    market = [e.get("name") for e in ctx.mkt["plugins"] if isinstance(e, dict)]
    for d in sorted(set(local) - set(market)):
        out.append(ct.error("allinone-unknown", f"allinone depends on {d}, which the marketplace does not list"))
    want = set(market) - set(ALLINONE_OUT) - ctx.deprecated()
    allowed = set(market) - set(ALLINONE_OUT)
    if ctx.since("allinone-set"):
        if set(local) != want:
            out.append(ct.error("allinone-set", f"missing {sorted(want - set(local))}, extra {sorted(set(local) - want)}"
                                                f" (AC-007-1)"))
    else:
        for d in sorted(set(local) - allowed):
            out.append(ct.error("allinone-set", f"allinone depends on {d}, outside marketplace - {list(ALLINONE_OUT)}"))
        if set(local) != want:
            out.append(ct.info("allinone-set-pending", f"{ctx.stage}: {len(want - set(local))} plugins join allinone "
                                                       f"at {FROM_BUNDLE['allinone-set']}"))
    return out


def check_mkt(ctx):
    out = []
    dirs = set(ctx.plugins)
    srcs = {}
    for e in ctx.mkt["plugins"]:
        if not isinstance(e, dict):
            out.append(ct.error("mkt-source-extra", f"marketplace entry is not an object: {e!r}"))
            continue
        src = e.get("source")
        m = re.fullmatch(r"\./plugins/([^/]+)/?", src) if isinstance(src, str) else None
        if not m:
            out.append(ct.error("mkt-source-extra", f"{e.get('name')} source {src!r} is not ./plugins/<dir>"))
            continue
        srcs[m.group(1)] = e
    for d in sorted(dirs - set(srcs)):
        out.append(ct.error("mkt-source-missing", f"plugins/{d} has a plugin.json but no marketplace entry (AC-101-1)"))
    for d in sorted(set(srcs) - dirs):
        out.append(ct.error("mkt-source-extra", f"marketplace source ./plugins/{d} has no plugin.json (AC-101-1)"))
    dep = ctx.deprecated()
    for d, e in sorted(srcs.items()):
        name = e.get("name")
        if d in ctx.plugins and ctx.plugins[d].get("name") != name:
            out.append(ct.error("mkt-name", f"marketplace {name} != plugin.json name {ctx.plugins[d].get('name')}"))
        desc = e.get("description")
        if not isinstance(desc, str) or not desc.strip():
            out.append(ct.error("mkt-desc", f"{name} has no description (AC-101-2)"))
        elif name in dep and ctx.since("mkt-deprecated") and not desc.startswith(DEPRECATED_PREFIX):
            out.append(ct.error("mkt-desc", f"{name} description does not start with {DEPRECATED_PREFIX!r} (AC-101-2)"))
    return out


def check_tiermap(ctx):
    import taxcheck_map
    out = []
    tm = load_json(ctx.tiermap_path, "tier-map.json")
    if not isinstance(tm, dict):
        raise ct.UsageError("tier-map.json must be an object")
    dash = sum(1 for v in tm.values() if isinstance(v, dict) and v.get("plugin") == "-")
    if len(tm) != TIERMAP_KEYS:
        out.append(ct.error("tiermap-count", f"{len(tm)} keys, expected {TIERMAP_KEYS} (AC-101-3)"))
    if dash != TIERMAP_DASH:
        out.append(ct.error("tiermap-dash", f"{dash} '-' values, expected {TIERMAP_DASH} (AC-101-3)"))
    rows = taxcheck_map.load_mapping(ctx.data / "mapping.json")
    by_name = {}
    for r in rows:
        if r.get("kind") == "S":
            by_name.setdefault(r.get("name"), []).append(r)
    for k in sorted(tm):
        v = tm[k]
        plug = v.get("plugin") if isinstance(v, dict) else None
        if plug == "-":
            continue
        rs = by_name.get(k)
        if not rs:
            out.append(ct.warn("tiermap-unmapped", f"{k} ({plug}) has no mapping skill row"))
            continue
        places = set()
        for r in rs:
            places.update(taxcheck_map.expected_places(r, ctx.stage))
        if plug not in places:
            out.append(ct.error("tiermap-plugin", f"{k} plugin {plug}, mapping puts it at {sorted(places)} at "
                                                  f"{ctx.stage} (AC-101-3)"))
    return out


def check_shell(ctx):
    want = taxcheck_stage.expect_for("tax.meta.shell", ctx.stage)
    got = has_elements(ctx.root, SHELL_PLUGIN)
    if got != want["elementDirs"]:
        return [ct.error("shell", f"{SHELL_PLUGIN} element directories present={got}, expected "
                                  f"{want['elementDirs']} at {ctx.stage}")]
    return []


def sdlc_deps(pj):
    return {"optional": len(pj.get("optionalDependencies") or []), "hardDevToolkit": SHELL_PLUGIN in local_deps(pj)}


def check_sdlcdeps(ctx):
    pj = ctx.plugins.get("sdlc")
    if pj is None:
        return [ct.error("sdlc-deps", "plugins/sdlc has no plugin.json")]
    want = taxcheck_stage.expect_for("tax.meta.sdlcdeps", ctx.stage)
    got = sdlc_deps(pj)
    if got != want:
        return [ct.error("sdlc-deps", f"sdlc {got} != {want} at {ctx.stage}")]
    return []


META_RUNNERS = {"noalias": check_noalias, "cycle": check_cycle, "allinone": check_allinone, "mkt": check_mkt,
                "tiermap": check_tiermap, "shell": check_shell, "sdlcdeps": check_sdlcdeps}


def meta(repo=ROOT, data=None, stage=None, only=(), skip=(), tiermap=None, marketplace=None):
    ctx = Ctx(repo, data or Path(repo) / DATA_DIR, stage=stage, tiermap=tiermap, marketplace=marketplace)
    out = []
    for n in META_CHECKS:
        if (not only or n in only) and n not in skip:
            out += META_RUNNERS[n](ctx)
    return list(ctx.plugin_errors) + out


# ---- versions ------------------------------------------------------------------------------------------------------

def parse_semver(ver):
    m = SEMVER_RE.match(ver or "") if isinstance(ver, str) else None
    if not m:
        raise ValueError(f"not a x.y.z version: {ver!r}")
    return tuple(int(x) for x in m.groups())


def bump(ver, kind):
    """bump("0.12.6", "minor") == "0.13.0"; kind patch | minor | major."""
    if kind not in BUMP_KINDS:
        raise ValueError(f"bump kind must be one of {BUMP_KINDS}: {kind!r}")
    a, b, c = parse_semver(ver)
    if kind == "major":
        return f"{a + 1}.0.0"
    if kind == "minor":
        return f"{a}.{b + 1}.0"
    return f"{a}.{b}.{c + 1}"


def market_version_ok(bundle, version):
    """AC-034-1 / AC-021-4: B0~B1 2.2.0-dev.N, B2~B4 3.0.0-dev.N, B5 3.0.0 (or its prereleases), B6a~B6d
    3.1.0-dev.N, B6e 3.1.0 (or its prereleases)."""
    m = MARKET_RE.match(version or "") if isinstance(version, str) else None
    if not m:
        return False
    base, channel = m.group(1), m.group(2)
    for bundles, want_base, channels in MARKET_RULES:
        if bundle in bundles:
            return base == want_base and channel in channels
    return False


def changed_plugins(since, root=ROOT):
    """Plugin directories whose content differs from `since` in the working tree (tracked diff or untracked file)."""
    out = []
    for n in plugin_dirs(root):
        rel = f"plugins/{n}"
        p = git(root, "diff", "--quiet", since, "--", rel, check=False)
        if p.returncode not in (0, 1):
            raise ct.UsageError(f"git diff {since} failed: " + p.stderr.decode("utf-8", "replace").strip()[:200])
        if p.returncode == 1:
            out.append(n)
            continue
        u = git(root, "ls-files", "--others", "--exclude-standard", "--", rel)
        if u.stdout.strip():
            out.append(n)
    return out


def set_version(path, old, new):
    """Replace the top-level version string in plugin.json text (other bytes kept)."""
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    pat = re.compile(r'("version"\s*:\s*")' + re.escape(old) + r'"')
    text2, n = pat.subn(lambda m: m.group(1) + new + '"', text, count=1)
    if n != 1 or json.loads(text2).get("version") != new:
        raise ct.UsageError(f"cannot rewrite the version of {Path(path).parent.parent.name}")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text2)


def versions(since, root=ROOT, do_bump=False, kind="patch", market=None):
    root = Path(root)
    if git(root, "rev-parse", "--verify", "--quiet", f"{since}^{{commit}}", check=False).returncode != 0:
        raise ct.UsageError(f"unknown revision {since}")
    out = []
    changed = changed_plugins(since, root)
    for n in changed:
        path = root / "plugins" / n / ".claude-plugin" / "plugin.json"
        old_p = git(root, "show", f"{since}:plugins/{n}/.claude-plugin/plugin.json", check=False)
        if old_p.returncode != 0:
            out.append(ct.info("version-new", f"{n} is not in {since}, skipped (release.py rule)"))
            continue
        try:
            old = json.loads(old_p.stdout.decode("utf-8")).get("version")
        except ValueError:
            out.append(ct.info("version-new", f"{n} plugin.json at {since} unreadable, skipped"))
            continue
        cur = load_json(path, f"{n} plugin.json").get("version")
        if cur == old:
            if do_bump:
                try:
                    new = bump(cur, kind)
                except ValueError as e:
                    raise ct.UsageError(f"{n}: {e}")
                set_version(path, cur, new)
                out.append(ct.info("version-bump", f"{n} {cur} -> {new}"))
            else:
                out.append(ct.error("version-same", f"{n} {cur} unchanged though content changed since {since} "
                                                    f"(AC-008-4)"))
            continue
        try:
            if parse_semver(cur) < parse_semver(old):
                out.append(ct.error("version-down", f"{n} {old} -> {cur}"))
        except ValueError:
            pass
    if market:
        mk = load_json(root / MARKETPLACE, "marketplace.json")
        ver = (mk.get("metadata") or {}).get("version") if isinstance(mk, dict) else None
        if not market_version_ok(market, ver):
            out.append(ct.error("market-version", f"metadata.version {ver} does not fit {market} (AC-034-1)"))
    out.append(ct.info("versions-count", f"changed={len(changed)} since {since}"))
    return out


# ---- roster --------------------------------------------------------------------------------------------------------

def child_id(parent_id, stack):
    head, sep, tail = parent_id.partition("/")
    return f"{head}.{stack}{sep}{tail}" if sep else None


def _resolved(ref, kind, inventory):
    if kind == "agent" and ref in BUILTIN_AGENTS:
        return True
    m = REF_RE.match(ref) if isinstance(ref, str) else None
    if not m:
        return False
    letter = SLOT_KIND_LETTER.get(kind)
    if letter is None:
        return any((m.group(1), k, m.group(2)) in inventory for k in SLOT_KIND_LETTER.values())
    return (m.group(1), letter, m.group(2)) in inventory


def roster_findings(roster, inventory):
    """Slot rules (design 2.2) and default resolution (AC-015-3). inventory: {(plugin, kind letter, name)} or the
    scanner's entries."""
    inv = set()
    for e in inventory or ():
        if isinstance(e, dict):
            inv.add((e.get("plugin"), {"skill": "S", "agent": "A", "workflow": "W", "command": "C"}.get(
                e.get("kind"), e.get("kind")), e.get("name")))
        else:
            inv.add(tuple(e))
    out = []
    if not isinstance(roster, dict):
        return [ct.error("roster-field", "roster is not an object")]
    if roster.get("version") != 1:
        out.append(ct.error("roster-field", f"version {roster.get('version')!r} != 1"))
    if not isinstance(roster.get("defaultEnabled"), bool):
        out.append(ct.error("roster-field", "defaultEnabled must be true or false"))
    slots = roster.get("slots")
    if not isinstance(slots, dict):
        return out + [ct.error("roster-field", "slots must be an object")]
    for sid in sorted(slots):
        s = slots[sid]
        if not isinstance(s, dict):
            out.append(ct.error("roster-field", f"{sid} is not an object"))
            continue
        par = s.get("parent")
        kind = s.get("kind")
        if par is not None:
            ps = slots.get(par)
            if not isinstance(ps, dict):
                out.append(ct.error("slot-parent", f"{sid} parent {par} is not a slot"))
                continue
            if ps.get("parent") is not None:
                out.append(ct.error("slot-depth", f"{sid} -> {par} -> {ps.get('parent')} (depth is 1)"))
            for k in SLOT_INHERITED:
                if k in s:
                    out.append(ct.error("slot-override", f"{sid} redefines {k} of {par}"))
            stack = s.get("stack")
            if not isinstance(stack, str) or not stack:
                out.append(ct.error("roster-field", f"{sid} child slot has no stack"))
            elif child_id(par, stack) != sid:
                out.append(ct.error("slot-id", f"{sid} != {child_id(par, stack)} (parent id with .{stack})"))
            kind = ps.get("kind")
        d = s.get("default")
        if d is not None and not _resolved(d, kind, inv):
            out.append(ct.error("roster-unresolved", f"{sid} default {d} is not in the inventory (AC-015-3)"))
    for i, kw in enumerate(roster.get("keywords") or []):
        for ref in (kw.get("slots") or []) if isinstance(kw, dict) else ():
            if ref not in slots:
                out.append(ct.error("roster-slot-ref", f"keywords[{i}] names unknown slot {ref}"))
    return out


def route_enabled(env=None, roster=None):
    """AC-107-1: ACT_ROUTE on/off wins; any other or no value follows roster.defaultEnabled. Returns "on" | "off"."""
    env = os.environ if env is None else env
    v = env.get("ACT_ROUTE") if isinstance(env, dict) or hasattr(env, "get") else None
    if isinstance(v, str) and v.strip().lower() in ("on", "off"):
        return v.strip().lower()
    return "on" if isinstance(roster, dict) and roster.get("defaultEnabled") is True else "off"


# ---- registry superset (AC-012-5, Phase 3 AC-052-4) ----------------------------------------------------------------

def _schema_fields(schema):
    props = schema.get("properties") or {}
    entries = ((props.get("entries") or {}).get("items") or {}).get("properties") or {}
    return set(props), set(entries)


def registry_superset(schemas_dir=None):
    """Every registry schema other than registry.v1 has registry.v1's top-level and entries[] field names.
    Zero such schemas is a failure (the opposite of the Phase 3 tripwire, never an unconditional pass)."""
    d = Path(schemas_dir) if schemas_dir else ROOT / SCHEMAS_DIR
    base = load_json(d / REGISTRY_V1)
    top, ent = _schema_fields(base)
    checked, missing = [], {}
    for n in sorted(os.listdir(d)):
        if "registry" not in n or not n.endswith(".json") or n == REGISTRY_V1:
            continue
        t, e = _schema_fields(load_json(d / n))
        checked.append(n)
        lack = sorted(top - t) + sorted(f"entries.{x}" for x in ent - e)
        if lack:
            missing[n] = lack
    return {"ok": bool(checked) and not missing, "checked": checked, "missing": missing}


# ---- hooks ---------------------------------------------------------------------------------------------------------

def hook_refs(text):
    return sorted(set(HOOK_REF_RE.findall(text or "")))


def hooks(base, root=ROOT):
    root = Path(root)
    if git(root, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}", check=False).returncode != 0:
        raise ct.UsageError(f"unknown revision {base}")
    out = []
    p = git(root, "diff", "--name-status", "-M", base, "--", *HOOK_DIRS)
    for line in p.stdout.decode("utf-8", "replace").splitlines():
        cells = line.split("\t")
        if cells and cells[0][:1] in ("R", "D"):
            out.append(ct.error("hook-path", f"{cells[0][:1]} {' -> '.join(cells[1:])} (AC-038-2)"))
    for d in HOOK_DIRS:
        rel = f"{d}/hooks.json"
        old = git(root, "show", f"{base}:{rel}", check=False)
        if old.returncode != 0:
            continue
        try:
            with open(root / rel, encoding="utf-8") as f:
                now = f.read()
        except OSError:
            continue  # the deletion is already a D line
        a, b = hook_refs(old.stdout.decode("utf-8", "replace")), hook_refs(now)
        missing = sorted(set(a) - set(b))  # adding a reference (e.g. the hooks/run-py.sh launcher) is allowed
        if missing:
            out.append(ct.error("hook-path", f"{rel} script paths removed {missing} (AC-038-2)"))
    return out


def spikes_base(root):
    data = load_json(Path(root) / DATA_DIR / "spikes.json", "spikes.json")
    base = data.get("baseCommit") if isinstance(data, dict) else None
    if not isinstance(base, str) or not base:
        raise ct.UsageError("spikes.json has no baseCommit; pass --base")
    return base


# ---- CLI -----------------------------------------------------------------------------------------------------------

def _parser(sub):
    ap = argparse.ArgumentParser(prog=f"check_taxonomy.py {sub}")
    ap.add_argument("--root", default=str(ROOT), help="repository root (default: this repository)")
    if sub in ("meta", "roster"):
        ap.add_argument("--data", help="directory of taxonomy.json and mapping.json (default: <root>/docs/taxonomy)")
    if sub in ("meta", "roster", "versions"):
        ap.add_argument("--stage", help="bundle to judge at (default: docs/taxonomy/stage.json)")
    if sub == "meta":
        ap.add_argument("--only", nargs="+", default=[], choices=META_CHECKS, metavar="CHECK")
        ap.add_argument("--skip", nargs="+", default=[], choices=META_CHECKS, metavar="CHECK")
        ap.add_argument("--tiermap", help=f"tier-map file (default: <root>/{TIERMAP})")
        ap.add_argument("--marketplace", help=f"marketplace file (default: <root>/{MARKETPLACE})")
    if sub == "versions":
        ap.add_argument("--since", required=True, help="git revision of the bundle start")
        ap.add_argument("--bump", action="store_true", help="raise the version of every unbumped changed plugin")
        ap.add_argument("--kind", default="patch", choices=BUMP_KINDS)
        ap.add_argument("--market", action="store_true", help="also check metadata.version for the stage bundle")
    if sub == "roster":
        ap.add_argument("--file", help=f"roster file (default: <root>/{ROSTER})")
    if sub == "hooks":
        ap.add_argument("--base", help="git revision (default: baseCommit of docs/taxonomy/spikes.json)")
    return ap


def _stage(args, root):
    if args.stage:
        try:
            taxcheck_stage.bundle_index(args.stage)
        except taxcheck_stage.StageError as e:
            raise ct.UsageError(str(e))
        return args.stage
    try:
        return taxcheck_stage.read_stage(root)
    except taxcheck_stage.StageError as e:
        raise ct.UsageError(str(e))


def run(sub, argv):
    args = _parser(sub).parse_args(argv)
    root = Path(args.root)
    if sub == "meta":
        if args.stage:
            _stage(args, root)
        return meta(root, Path(args.data) if args.data else None, stage=args.stage, only=args.only,
                    skip=args.skip, tiermap=args.tiermap, marketplace=args.marketplace)
    if sub == "versions":
        market = _stage(args, root) if args.market else None
        return versions(args.since, root, do_bump=args.bump, kind=args.kind, market=market)
    if sub == "roster":
        path = Path(args.file) if args.file else root / ROSTER
        if not path.is_file():
            if args.file:
                raise ct.UsageError(f"cannot read {path.name}")
            st = _stage(args, root)
            need = taxcheck_stage.bundle_index(st) >= taxcheck_stage.bundle_index(FROM_BUNDLE["roster-required"])
            return [(ct.error if need else ct.info)("roster-absent", f"{ROSTER} does not exist at {st}")]
        import taxcheck_map
        return roster_findings(load_json(path, "roster.json"), taxcheck_map.scan_inventory(root))
    if sub == "hooks":
        return hooks(args.base or spikes_base(root), root)
    raise ct.UsageError(f"taxcheck_meta does not handle {sub}")
