#!/usr/bin/env python
"""Mapping checks of the taxonomy checker (D-T-20, TASK-B0-12): verify | ties | preserve | sdlcnames.

Inputs: docs/taxonomy/{taxonomy.json, taxonomy.schema.json, mapping.json, oracle-3.2.tsv, oracle-addendum.tsv,
stage.json}, the element inventory (plugins/core/scripts/act_elements.scan_plugin_dir, the one enumeration, AC-028-2),
the skill links and workflow() calls of the plugins, and the ADR-T1 rule order line of DECISIONS.md.

Rules (analysis 3.1, ADR-T1). Priority RULE_ORDER = R0>R1>R8>R4>R6>R2>R7>R3; R5 and R9 always apply.
  mechanical  R0 fixed list, R1 link/script-call clusters, R4 when a stack keyword of the name decides, R8 packs,
              R9 non-element assets. decide() recomputes them from the inputs alone (AC-004-2).
  judgement   R2, R3, R6, R7 and R4 without a deciding keyword. decide() recomputes them from the row's candidates[]
              with RULE_ORDER, then R2_ORDER inside R2, then primary:true for split R3 (D-T-12, AC-004-3).

verify checks (in this order; --only / --skip take these names)
  schema     taxonomy.json against taxonomy.schema.json; mapping row shape (proposed is one string, R5)   schema
  fields     ruleId in R0..R9, no empty field (AC-002-2)                                                    map-field
  keys       mapping keys at their expected plugin = inventory keys (AC-002-1), no duplicate key (R5), no   map-missing map-extra map-dup
             two rows with the same destination (proposed, kind, name)                                     map-dup-dest
  oracle     oracle-3.2.tsv (310 rows, 99 moved) + addendum = mapping 4-tuples; a difference needs an adr    oracle-count oracle-diff oracle-format
  order      taxonomy.json ruleOrder and r2Order = RULE_ORDER and R2_ORDER (AC-004-4)                        rule-order
  roles      qa, security, build, review exist with layer role|object (AC-003-2)                             role-missing
  keeprule   every stack, domain and vendored plugin has keepRule R4|R8 (AC-003-3)                            keeprule
  mech       mechanical rows recomputed (AC-004-2); a row a higher mechanical rule covers must use it         mech-diff mech-rule
  judge      judgement rows: candidates, recomputed destination, reason >= 10 chars, one primary (AC-004-3)  judge-candidates judge-diff judge-reason r3-primary
  cluster    clusters cover every cross-skill link, script-call pair and orchestrator with its leaves         cluster-uncovered cluster-member
  bundles    moved element rows per bundle: B2 38, B3 27, B4 34, total 99 (AC-021-5)                          bundle-count
  sdlcnames  sdlc keeps pipeline, 7 workflows, 6 orch-*, 3 process skills and retro (AC-020-2)                 sdlc-names
  p3         retro row (R6, ADR-T5) in mapping and addendum; hitl-gate.md is a sdlc docs row (AC-106-1, 106-2) p3-retro p3-hitl
  nonelem    the analysis 3.4 assets have rows with the table's destination (AC-038-1)                         nonelem
ties checks: cases (T/data/tax_ties.json), border (T/data/tax_border.json, AC-004-1), judge, order (+ the ADR-T1
`Rule order:` line of docs/prd-ecosystem/DECISIONS.md).
preserve: (kind, name) multiset before = after, and the moves between them = the bundle ledger (AC-001-4, AC-021-5).
  Non-element assets a bundle creates (design 2.9: split payload README, generated workflows/README.md, a new notice
  file) are declared by their mapping row's `added: B<n>` and left out of the comparison (preserve-added checks them).
  A non-element asset a bundle deletes (design 2.9: the shell's workflows/README.md, B5-06) carries `removed: B<n>`;
  from that bundle on it is expected nowhere.

Expected plugin of a row (verify --after B<n> [--dest P]): `proposed` when the row's bundle (by destination, design
2.9) is B<n> or earlier, else `current`. With --dest P the rows of B<n> going elsewhere may be at either place (the
bundle's destinations move one task at a time). Without --after the bundle of docs/taxonomy/stage.json is used.

Standard library only; every open() uses encoding="utf-8". Output carries no absolute paths.
"""
import argparse
import fnmatch
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

import check_taxonomy as ct
import taxcheck_stage

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
DATA_DIR = "docs/taxonomy"
DECISIONS = "docs/prd-ecosystem/DECISIONS.md"
TIES_FILE = "scripts/hook_tests/data/tax_ties.json"
BORDER_FILE = "scripts/hook_tests/data/tax_border.json"

RULE_ORDER = ("R0", "R1", "R8", "R4", "R6", "R2", "R7", "R3")
R2_ORDER = ("security", "data", "infra", "agentic-host")
ALL_RULES = tuple(f"R{i}" for i in range(10))
MECH_RULES = ("R0", "R1", "R4", "R5", "R8", "R9")       # R4 only where a stack keyword decides
JUDGE_RULES = ("R2", "R3", "R6", "R7")
MIN_JUDGE_REASON = 10
ADR_RE = re.compile(r"^ADR-T[0-9]+$")

ELEMENT_COUNT = 310                                     # analysis 3.2 rows (AC-002-5 literal)
MOVED_COUNT = 99                                        # bold rows of 3.2
KIND_LETTER = {"skill": "S", "agent": "A", "workflow": "W", "command": "C"}
ELEMENT_LETTERS = ("S", "A", "W", "C")
NONELEM_KINDS = ("docs", "hooks", "notice", "rules-payload", "settings-payload")
KIND_ORDER = ELEMENT_LETTERS + NONELEM_KINDS
ROW_KEYS = ("current", "kind", "name", "proposed", "ruleId", "reason", "tags")
ROW_OPTIONAL = ("candidates", "adr", "added", "removed")
CAND_KEYS = ("rule", "dest", "r2", "stage", "primary")

# design 2.9: the bundle of a moved row is the bundle of its destination
BUNDLE_DESTS = {
    "B2": ("data-db", "lang-toolkit", "infra-devops", "web-frontend", "security", "core", "agentic"),
    "B3": ("research", "docs", "arch"),
    "B4": ("build", "qa", "review"),
}
BUNDLE_COUNTS = {"B2": 38, "B3": 27, "B4": 34}          # AC-021-5

# R0 (analysis 3.1): core and runguard whole, sdlc:pipeline and the seven sdlc workflows
R0_PLUGINS = ("core", "runguard")
R0_SDLC = {("S", "pipeline")} | {("W", w) for w in ("analyze", "design", "implement", "test", "review", "report",
                                                      "deliver")}
R8_LAYERS = ("domain", "vendored")
COUPLE_TYPES = ("link", "script-call")
# R9 rule payloads placed per file (analysis 3.4); the README key stays with the security copy (B0-07).
# The table covers the dev-toolkit payload only; a payload file of any other plugin (e.g. the lang-toolkit part of
# the split README, design 2.9 B2) stays with its plugin.
R9_PAYLOAD_SOURCE = "dev-toolkit"
R9_PAYLOAD = (("rules-payload/common/security.md", "security"), ("rules-payload/java/*", "lang-toolkit"),
              ("rules-payload/README.md", "security"))

# AC-020-2: the 17 sdlc names of 3.2 plus retro (addendum, ADR-T5)
SDLC_KEEP = frozenset({"pipeline", "analyze", "design", "implement", "test", "review", "report", "deliver",
                       "orch-add-feature", "orch-build-mvp", "orch-change-feature", "orch-fix-defect",
                       "orch-pipeline", "orch-refine-code", "brownfield-retrospective", "opensource-pipeline",
                       "story-lifecycle", "retro"})
ROLE_OBJECT_REQUIRED = ("qa", "security", "build", "review")   # AC-003-2
KEEP_LAYERS = ("stack", "domain", "vendored")                  # AC-003-3
ORCHESTRATORS = ("pre-merge-gate", "migration-readiness", "onboard-pack", "deliver")   # AC-005-1

# analysis 3.4 (AC-038-1): (current, kind, name glob, destination, minimum rows)
NONELEM_TABLE = (
    ("core", "hooks", "hooks/*.py", "core", 1),
    ("core", "hooks", "hooks/hooks.json", "core", 1),
    ("core", "settings-payload", "settings/base.json", "core", 1),
    ("runguard", "hooks", "hooks/*", "runguard", 1),
    ("dev-toolkit", "rules-payload", "rules-payload/common/security.md", "security", 1),
    ("dev-toolkit", "rules-payload", "rules-payload/java/*.md", "lang-toolkit", 4),
    ("dev-toolkit", "rules-payload", "rules-payload/README.md", "security", 1),
    ("qa", "docs", "docs/*.md", "qa", 3),
    ("dev-toolkit", "docs", "workflows/README.md", "dev-toolkit", 1),
    ("*", "notice", "*", "<current>", 1),
    ("*", "docs", "README.md", "<current>", 1),
)

P3_RETRO = ("sdlc", "S", "retro", "sdlc", "R6", "ADR-T5")
P3_HITL = ("sdlc", "docs", "skills/pipeline/hitl-gate.md", "sdlc")

VERIFY_CHECKS = ("schema", "fields", "keys", "oracle", "order", "roles", "keeprule", "mech", "judge", "cluster",
                 "bundles", "sdlcnames", "p3", "nonelem")
TIES_CHECKS = ("cases", "border", "judge", "order")


class DecideError(Exception):
    def __init__(self, code, detail=""):
        super().__init__(f"{code} {detail}".strip())
        self.code, self.detail = code, detail


# ---- small helpers -------------------------------------------------------------------------------------------------

def key(row):
    return (row.get("current"), row.get("kind"), row.get("name"))


def key_str(k):
    return "|".join(str(x) for x in k)


def sort_key(row):
    k = row.get("kind")
    return (str(row.get("current")), KIND_ORDER.index(k) if k in KIND_ORDER else len(KIND_ORDER), str(row.get("name")))


def bundle_of(dest):
    for b, dests in BUNDLE_DESTS.items():
        if dest in dests:
            return b
    return None


def _rel(path, root):
    try:
        return Path(path).resolve().relative_to(Path(root).resolve()).as_posix()
    except ValueError:
        return Path(path).name


# ---- loading -------------------------------------------------------------------------------------------------------

def load_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except OSError as e:
        raise ct.UsageError(f"cannot read {Path(path).name}: {e.strerror}")
    except ValueError as e:
        raise ct.UsageError(f"{Path(path).name} is not JSON: {e}")


def load_mapping(path):
    data = load_json(path)
    if not isinstance(data, dict) or not isinstance(data.get("rows"), list):
        raise ct.UsageError(f"{Path(path).name} must be an object with a rows list")
    return data["rows"]


def load_tsv(path, ncols):
    """Rows of a tab-separated file; `#` lines and blank lines are skipped. Wrong column count -> UsageError."""
    try:
        with open(path, encoding="utf-8", newline="") as f:
            text = f.read()
    except OSError as e:
        raise ct.UsageError(f"cannot read {Path(path).name}: {e.strerror}")
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        cells = line.split("\t")
        if len(cells) != ncols:
            raise ct.UsageError(f"{Path(path).name}:{n} has {len(cells)} columns, expected {ncols}")
        out.append(tuple(c.strip() for c in cells))
    return out


def _scanner():
    sdir = str(ROOT / "plugins" / "core" / "scripts")
    if sdir not in sys.path:
        sys.path.insert(0, sdir)
    import act_elements
    return act_elements


def scan_inventory(root):
    """All entries of root/plugins (repository scanner, also for fixture roots)."""
    ae = _scanner()
    pdir = Path(root) / "plugins"
    if not pdir.is_dir():
        raise ct.UsageError("no plugins directory under the root")
    out = []
    for name in sorted(os.listdir(pdir)):
        if (pdir / name).is_dir() and not name.startswith("."):
            out.extend(ae.scan_plugin_dir(str(pdir / name), name))
    out.sort(key=ae.sort_key)
    return out


def inventory_keys(entries):
    """{(plugin, kind letter or non-element kind, name)}"""
    return {(e["plugin"], KIND_LETTER.get(e["kind"], e["kind"]), e["name"]) for e in entries}


def inventory_at(root, rev):
    """Inventory of the plugins tree of a git revision (git archive into a temporary directory, read only)."""
    p = subprocess.run(["git", "-C", str(root), "archive", "--format=tar", rev, "plugins"], capture_output=True)
    if p.returncode != 0:
        raise ct.UsageError(f"git archive {rev} failed: " + p.stderr.decode("utf-8", "replace").strip()[:200])
    with tempfile.TemporaryDirectory(prefix="taxcheck-") as tmp:
        with tarfile.open(fileobj=io.BytesIO(p.stdout)) as tf:
            if hasattr(tarfile, "data_filter"):
                tf.extractall(tmp, filter="data")
            else:
                for m in tf.getmembers():
                    if m.name.startswith(("/", "..")) or ".." in Path(m.name).parts:
                        raise ct.UsageError(f"unsafe path in archive: {m.name}")
                tf.extractall(tmp)
        return scan_inventory(tmp)


# ---- mini JSON Schema (the keywords taxonomy.schema.json uses) -----------------------------------------------------

def _type_ok(v, t):
    return {"object": isinstance(v, dict), "array": isinstance(v, list), "string": isinstance(v, str),
            "boolean": isinstance(v, bool), "null": v is None,
            "integer": isinstance(v, int) and not isinstance(v, bool),
            "number": isinstance(v, (int, float)) and not isinstance(v, bool)}.get(t, False)


def _ref(root_schema, ref):
    if not ref.startswith("#/"):
        raise ct.UsageError(f"schema $ref {ref} is not local")
    node = root_schema
    for part in ref[2:].split("/"):
        node = node[part]
    return node


def schema_errors(inst, schema, root_schema=None, where="$"):
    """Validation errors (empty = valid). Supports type, enum, const, pattern, minLength, minItems, uniqueItems,
    items, required, properties, additionalProperties, propertyNames, $ref, allOf, anyOf, not, if/then/else."""
    root_schema = root_schema if root_schema is not None else schema
    if schema is True or schema == {}:
        return []
    if schema is False:
        return [f"{where}: not allowed"]
    errs = []
    if "$ref" in schema:
        errs += schema_errors(inst, _ref(root_schema, schema["$ref"]), root_schema, where)
    t = schema.get("type")
    if t is not None:
        ts = t if isinstance(t, list) else [t]
        if not any(_type_ok(inst, x) for x in ts):
            return errs + [f"{where}: {type(inst).__name__} is not {t}"]
    if "const" in schema and inst != schema["const"]:
        errs.append(f"{where}: != {schema['const']!r}")
    if "enum" in schema and inst not in schema["enum"]:
        errs.append(f"{where}: {inst!r} not in {schema['enum']}")
    if isinstance(inst, str):
        if len(inst) < schema.get("minLength", 0):
            errs.append(f"{where}: shorter than {schema['minLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], inst):
            errs.append(f"{where}: {inst!r} !~ {schema['pattern']}")
    if isinstance(inst, list):
        if len(inst) < schema.get("minItems", 0):
            errs.append(f"{where}: fewer than {schema['minItems']} items")
        if schema.get("uniqueItems"):
            seen = [json.dumps(x, sort_keys=True) for x in inst]
            if len(seen) != len(set(seen)):
                errs.append(f"{where}: items are not unique")
        if "items" in schema:
            for i, v in enumerate(inst):
                errs += schema_errors(v, schema["items"], root_schema, f"{where}[{i}]")
    if isinstance(inst, dict):
        for k in schema.get("required", []):
            if k not in inst:
                errs.append(f"{where}: required {k!r} missing")
        props = schema.get("properties", {})
        for k, v in inst.items():
            if "propertyNames" in schema:
                errs += schema_errors(k, schema["propertyNames"], root_schema, f"{where}<{k}>")
            if k in props:
                errs += schema_errors(v, props[k], root_schema, f"{where}.{k}")
            elif "additionalProperties" in schema:
                errs += schema_errors(v, schema["additionalProperties"], root_schema, f"{where}.{k}")
    for sub in schema.get("allOf", []):
        errs += schema_errors(inst, sub, root_schema, where)
    if "anyOf" in schema and all(schema_errors(inst, s, root_schema, where) for s in schema["anyOf"]):
        errs.append(f"{where}: matches no anyOf branch")
    if "not" in schema and not schema_errors(inst, schema["not"], root_schema, where):
        errs.append(f"{where}: matches a 'not' schema")
    if "if" in schema:
        branch = "then" if not schema_errors(inst, schema["if"], root_schema, where) else "else"
        if branch in schema:
            errs += schema_errors(inst, schema[branch], root_schema, where)
    return errs


# ---- rule constants and decide() -----------------------------------------------------------------------------------

class Consts:
    """Everything decide() reads: rule order, layers, stack keywords, clusters and the mapping rows by key."""

    def __init__(self, tax, rows, rule_order=None, r2_order=None):
        self.rule_order = tuple(rule_order or RULE_ORDER)
        self.r2_order = tuple(r2_order or R2_ORDER)
        plugins = tax.get("plugins", {}) if isinstance(tax, dict) else {}
        self.layer = {p: (d or {}).get("layer") for p, d in plugins.items() if isinstance(d, dict)}
        stack_plugin = {}
        for p, d in plugins.items():
            for st in (d or {}).get("stacks", []) if isinstance(d, dict) else []:
                stack_plugin[st] = p
        self.keyword_plugins = {}
        for st, words in (tax.get("stackKeywords", {}) if isinstance(tax, dict) else {}).items():
            for w in words:
                self.keyword_plugins.setdefault(w, set()).add(stack_plugin.get(st))
        self.couple = [c for c in (tax.get("clusters", []) if isinstance(tax, dict) else [])
                       if isinstance(c, dict) and c.get("type", "link") in COUPLE_TYPES]
        self.by_key = {key(r): r for r in rows}
        self.by_kind_name = {}
        for r in rows:
            if r.get("kind") in ELEMENT_LETTERS:
                self.by_kind_name.setdefault((r["kind"], r["name"]), r)


def keyword_dest(row, c):
    """The stack plugin a keyword of the name decides (one plugin), else None."""
    hits = set()
    for tok in str(row.get("name", "")).split("-"):
        hits |= c.keyword_plugins.get(tok, set())
    hits.discard(None)
    return next(iter(hits)) if len(hits) == 1 else None


def r0_applies(row):
    return row.get("kind") in ELEMENT_LETTERS and (
        row.get("current") in R0_PLUGINS or (row.get("current") == "sdlc" and (row["kind"], row["name"]) in R0_SDLC))


def decide_candidates(cands, rule_order=RULE_ORDER, r2_order=R2_ORDER):
    """Destination chosen from candidates: rule order, then R2 order inside R2, then the single primary."""
    if not isinstance(cands, list) or not cands:
        raise DecideError("judge-candidates", "no candidates")
    ranked = [x for x in cands if isinstance(x, dict) and x.get("rule") in rule_order and isinstance(x.get("dest"), str)]
    if not ranked:
        raise DecideError("judge-candidates", "no candidate with a ranked rule")
    best = min(rule_order.index(x["rule"]) for x in ranked)
    top = [x for x in ranked if rule_order.index(x["rule"]) == best]
    if top[0]["rule"] == "R2":
        rank = lambda x: r2_order.index(x["r2"]) if x.get("r2") in r2_order else len(r2_order)
        r = min(rank(x) for x in top)
        top = [x for x in top if rank(x) == r]
    dests = sorted({x["dest"] for x in top})
    if len(dests) == 1:
        return dests[0]
    prim = sorted({x["dest"] for x in top if x.get("primary") is True})
    if len(prim) == 1:
        return prim[0]
    code = "r3-ambiguous" if top[0]["rule"] == "R3" else "tie-ambiguous"
    raise DecideError(code, f"{top[0]['rule']} between {','.join(dests)}")


def _decide_r1(row, c):
    if row.get("kind") != "S":
        raise DecideError("mech-rule", "R1 holds skills only")
    for cl in c.couple:
        names = [str(m).split(":", 1)[-1] for m in cl.get("members", [])]
        if row["name"] in names:
            break
    else:
        raise DecideError("mech-rule", "no link or script-call cluster holds it")
    partners = [c.by_kind_name.get(("S", n)) for n in names if n != row["name"]]
    if any(p is None for p in partners):
        raise DecideError("mech-rule", f"cluster {cl.get('id')} has a member without a mapping row")
    anchors = {p["proposed"] for p in partners if p.get("ruleId") != "R1"}
    if len(anchors) == 1:
        return anchors.pop()
    if anchors:
        raise DecideError("mech-rule", f"cluster {cl.get('id')} partners go to {','.join(sorted(anchors))}")
    currents = {p["current"] for p in partners} | {row["current"]}
    if len(currents) == 1:
        return currents.pop()
    raise DecideError("mech-rule", f"cluster {cl.get('id')} members come from {','.join(sorted(currents))}")


def _decide_r9(row, c):
    kind, name, cur = row.get("kind"), str(row.get("name")), row.get("current")
    if kind in ELEMENT_LETTERS:
        raise DecideError("mech-rule", "R9 holds non-element assets only")
    if kind == "rules-payload":
        if cur != R9_PAYLOAD_SOURCE:
            return cur
        for pat, dest in R9_PAYLOAD:
            if fnmatch.fnmatchcase(name, pat):
                return dest
        return cur
    if kind == "docs" and name.startswith("skills/") and name.count("/") >= 2:
        owner = c.by_key.get((cur, "S", name.split("/")[1]))
        return owner["proposed"] if owner else cur
    return cur


def decide(row, consts):
    """Destination of one mapping row recomputed from its inputs (design 2.3). Raises DecideError."""
    rule = row.get("ruleId")
    if rule == "R0":
        if not r0_applies(row):
            raise DecideError("mech-rule", "R0 covers core, runguard, sdlc:pipeline and the 7 sdlc workflows")
        return row["current"]
    if rule == "R1":
        return _decide_r1(row, consts)
    if rule == "R8":
        if row.get("kind") not in ELEMENT_LETTERS or consts.layer.get(row.get("current")) not in R8_LAYERS:
            raise DecideError("mech-rule", "R8 covers elements of domain and vendored packs")
        return row["current"]
    if rule == "R9":
        return _decide_r9(row, consts)
    if rule == "R5":
        raise DecideError("mech-rule", "R5 names no destination")
    if rule == "R4" and not row.get("candidates"):
        kd = keyword_dest(row, consts)
        if kd is not None:
            return kd
    return decide_candidates(row.get("candidates"), consts.rule_order, consts.r2_order)


def is_mechanical(row, consts):
    """R4 is mechanical where a stack keyword decides and the row records no judgement (no candidates); an R4 row
    whose keyword is overruled (e.g. a Kotlin element kept in mobile) carries candidates and is judged by them."""
    rule = row.get("ruleId")
    return rule in ("R0", "R1", "R5", "R8", "R9") or (
        rule == "R4" and not row.get("candidates") and keyword_dest(row, consts) is not None)


# ---- run context ---------------------------------------------------------------------------------------------------

class Ctx:
    def __init__(self, root, data, after=None, dest=None):
        self.root = Path(root)
        self.data = Path(data)
        self.after, self.dest = after, dest
        self._cache = {}

    def _get(self, name, fn):
        if name not in self._cache:
            self._cache[name] = fn()
        return self._cache[name]

    @property
    def tax(self):
        return self._get("tax", lambda: load_json(self.data / "taxonomy.json"))

    @property
    def schema(self):
        return self._get("schema", lambda: load_json(self.data / "taxonomy.schema.json"))

    @property
    def rows(self):
        return self._get("rows", lambda: load_mapping(self.data / "mapping.json"))

    @property
    def good_rows(self):
        """Rows whose shape is valid (the other checks read only these)."""
        return self._get("good", lambda: [r for r in self.rows if not row_shape_errors(r)])

    @property
    def oracle(self):
        return self._get("oracle", lambda: load_tsv(self.data / "oracle-3.2.tsv", 4))

    @property
    def addendum(self):
        return self._get("addendum", lambda: load_tsv(self.data / "oracle-addendum.tsv", 5))

    @property
    def inventory(self):
        return self._get("inv", lambda: scan_inventory(self.root))

    @property
    def consts(self):
        return self._get("consts", lambda: Consts(self.tax, self.good_rows))

    @property
    def stage(self):
        def get():
            if self.after:
                return self.after
            try:
                return taxcheck_stage.read_stage(self.root)
            except taxcheck_stage.StageError:
                return taxcheck_stage.BUNDLES[0]
        return self._get("stage", get)


# ---- verify checks -------------------------------------------------------------------------------------------------

def row_shape_errors(row):
    if not isinstance(row, dict):
        return ["row is not an object"]
    errs = []
    for k in ROW_KEYS:
        if k not in row:
            errs.append(f"missing {k}")
    for k in row:
        if k not in ROW_KEYS + ROW_OPTIONAL:
            errs.append(f"unknown field {k}")
    for k in ("current", "kind", "name", "proposed", "ruleId", "reason"):
        if k in row and not isinstance(row[k], str):
            errs.append(f"{k} is {type(row[k]).__name__}, not one string")
    if "tags" in row and not (isinstance(row["tags"], list) and all(isinstance(t, str) for t in row["tags"])):
        errs.append("tags is not a list of strings")
    if "candidates" in row:
        cs = row["candidates"]
        if not isinstance(cs, list) or not all(isinstance(x, dict) for x in cs):
            errs.append("candidates is not a list of objects")
        else:
            for x in cs:
                bad = set(x) - set(CAND_KEYS)
                if bad or not isinstance(x.get("rule"), str) or not isinstance(x.get("dest"), str):
                    errs.append(f"candidate {json.dumps(x, sort_keys=True)} needs rule and dest only from {CAND_KEYS}")
    if "adr" in row and not (isinstance(row["adr"], str) and ADR_RE.match(row["adr"])):
        errs.append("adr is not ADR-T<n>")
    if "added" in row:
        try:
            taxcheck_stage.bundle_index(row["added"])
        except (taxcheck_stage.StageError, TypeError, ValueError):
            errs.append("added is not a bundle name")
        if row.get("current") != row.get("proposed") or row.get("kind") in ELEMENT_LETTERS:
            errs.append("added holds only for a non-element asset that stays where it is created")
    if "removed" in row:
        try:
            ri = taxcheck_stage.bundle_index(row["removed"])
        except (taxcheck_stage.StageError, TypeError, ValueError):
            ri = None
            errs.append("removed is not a bundle name")
        if row.get("current") != row.get("proposed") or row.get("kind") in ELEMENT_LETTERS:
            errs.append("removed holds only for a non-element asset that stays where it is until deleted")
        if ri is not None and "added" in row:
            try:
                if taxcheck_stage.bundle_index(row["added"]) >= ri:
                    errs.append("removed must come after added")
            except (taxcheck_stage.StageError, TypeError, ValueError):
                pass
    return errs


def check_schema(ctx):
    out = []
    probs = schema_errors(ctx.tax, ctx.schema)
    out += [ct.error("schema", f"taxonomy.json {p}") for p in probs]
    for r in ctx.rows:
        for p in row_shape_errors(r):
            out.append(ct.error("schema", f"mapping {key_str(key(r)) if isinstance(r, dict) else '?'} {p}"))
    return out


def check_fields(ctx):
    out = []
    for r in ctx.good_rows:
        k = key_str(key(r))
        if r["ruleId"] not in ALL_RULES:
            out.append(ct.error("map-field", f"{k} ruleId {r['ruleId']!r} is not R0..R9"))
        for f in ("current", "kind", "name", "proposed", "ruleId", "reason"):
            if not r[f].strip():
                out.append(ct.error("map-field", f"{k} empty {f}"))
        if r["kind"] not in KIND_ORDER:
            out.append(ct.error("map-field", f"{k} kind {r['kind']!r} is not one of {','.join(KIND_ORDER)}"))
    return out


def expected_places(row, stage, dest=None):
    """Plugins where the row's asset may sit at stage (one, or two for an unmoved destination of the running bundle)."""
    cur, prop = row["current"], row["proposed"]
    added = row.get("added")
    if added and taxcheck_stage.bundle_index(added) > taxcheck_stage.bundle_index(stage):
        return ()                       # created by a later bundle (design 2.9): not expected anywhere yet
    removed = row.get("removed")
    if removed and taxcheck_stage.bundle_index(removed) <= taxcheck_stage.bundle_index(stage):
        return ()                       # deleted by that bundle (design 2.9, B5 shell): expected nowhere from then on
    if cur == prop:
        return (cur,)
    b = bundle_of(prop)
    if b is None:
        return (cur,)
    bi, si = taxcheck_stage.bundle_index(b), taxcheck_stage.bundle_index(stage)
    if bi > si:
        return (cur,)
    if bi == si and dest is not None and prop != dest:
        return (cur, prop)
    return (prop,)


def check_keys(ctx):
    out = []
    seen = {}
    for r in ctx.good_rows:
        seen[key(r)] = seen.get(key(r), 0) + 1
    for k, n in sorted(seen.items()):
        if n > 1:
            out.append(ct.error("map-dup", f"{key_str(k)} has {n} rows (R5: one row per element)"))
    # two rows that land on the same destination element would make taxonomy_move nest one inside the other
    dest = {}
    for r in ctx.good_rows:
        if not r.get("removed"):
            dest.setdefault((r.get("proposed"), r.get("kind"), r.get("name")), []).append(r.get("current"))
    for k, curs in sorted(dest.items(), key=lambda kv: tuple(str(x) for x in kv[0])):
        if len(curs) > 1:
            out.append(ct.error("map-dup-dest", f"{key_str(k)} is the destination of {len(curs)} rows "
                                                f"(from {', '.join(sorted(str(c) for c in curs))})"))
    inv = inventory_keys(ctx.inventory)
    matched = set()
    for r in sorted(ctx.good_rows, key=sort_key):
        places = expected_places(r, ctx.stage, ctx.dest)
        hits = {(p, r["kind"], r["name"]) for p in places} & inv
        if not places:
            continue
        if not hits:
            out.append(ct.error("map-extra", f"{key_str(key(r))} expected in {'|'.join(places)} at {ctx.stage}, "
                                             f"not in the inventory"))
        matched |= hits
    for k in sorted(inv - matched, key=lambda k: (k[0], KIND_ORDER.index(k[1]) if k[1] in KIND_ORDER else 99, k[2])):
        out.append(ct.error("map-missing", f"{key_str(k)} is in the inventory but no mapping row places it there"))
    return out


def check_oracle(ctx):
    out = []
    oracle, add = ctx.oracle, ctx.addendum
    moved = sum(1 for o in oracle if o[0] != o[3])
    if len(oracle) != ELEMENT_COUNT or moved != MOVED_COUNT:
        out.append(ct.error("oracle-count", f"oracle-3.2.tsv rows={len(oracle)} moved={moved}, "
                                            f"expected {ELEMENT_COUNT} and {MOVED_COUNT}"))
    add_adr = {}
    for a in add:
        if not ADR_RE.match(a[4]):
            out.append(ct.error("oracle-format", f"addendum {key_str(a[:3])} adr {a[4]!r} is not ADR-T<n>"))
        add_adr[a[:3]] = a[4]
    want = {o[:4] for o in oracle} | {a[:4] for a in add}
    rows = {key(r): r for r in ctx.good_rows if r["kind"] in ELEMENT_LETTERS}
    have = {k + (r["proposed"],) for k, r in rows.items()}
    for t in sorted(have - want):
        r = rows[t[:3]]
        if not r.get("adr"):
            out.append(ct.error("oracle-diff", f"{key_str(t[:3])} proposed {t[3]} is in neither the oracle nor the "
                                               f"addendum and has no adr"))
    for t in sorted(want - have):
        r = rows.get(t[:3])
        if r is None:
            out.append(ct.error("oracle-diff", f"{key_str(t[:3])} oracle proposes {t[3]}; mapping has no such row"))
        elif not r.get("adr"):
            out.append(ct.error("oracle-diff", f"{key_str(t[:3])} oracle proposes {t[3]}, mapping {r['proposed']}, "
                                               f"no adr"))
    for k, adr in sorted(add_adr.items()):
        r = rows.get(k)
        if r is not None and r.get("adr") != adr:
            out.append(ct.error("oracle-diff", f"{key_str(k)} addendum adr {adr}, mapping adr {r.get('adr')}"))
    return out


def check_order(ctx):
    out = []
    want = ">".join(RULE_ORDER)
    got = ctx.tax.get("ruleOrder") if isinstance(ctx.tax, dict) else None
    if got != want:
        out.append(ct.error("rule-order", f"taxonomy.json ruleOrder {got!r} != RULE_ORDER {want}"))
    r2 = ctx.tax.get("r2Order") if isinstance(ctx.tax, dict) else None
    if r2 != list(R2_ORDER):
        out.append(ct.error("rule-order", f"taxonomy.json r2Order {r2!r} != R2_ORDER {list(R2_ORDER)}"))
    return out


def check_roles(ctx):
    plugins = ctx.tax.get("plugins", {}) if isinstance(ctx.tax, dict) else {}
    out = []
    for p in ROLE_OBJECT_REQUIRED:
        d = plugins.get(p)
        if not isinstance(d, dict) or d.get("layer") not in ("role", "object"):
            out.append(ct.error("role-missing", f"{p} (layer {d.get('layer') if isinstance(d, dict) else None})"))
    return out


def check_keeprule(ctx):
    plugins = ctx.tax.get("plugins", {}) if isinstance(ctx.tax, dict) else {}
    out = []
    for p, d in sorted(plugins.items()):
        if isinstance(d, dict) and d.get("layer") in KEEP_LAYERS and d.get("keepRule") not in ("R4", "R8"):
            out.append(ct.error("keeprule", f"{p} layer {d.get('layer')} keepRule {d.get('keepRule')!r}"))
    return out


def check_mech(ctx):
    c = ctx.consts
    out = []
    for r in sorted(ctx.good_rows, key=sort_key):
        k = key_str(key(r))
        rule, kind = r["ruleId"], r["kind"]
        if kind in ELEMENT_LETTERS:
            if r0_applies(r) and rule != "R0":
                out.append(ct.error("mech-rule", f"{k} R0 covers it, row says {rule}"))
                continue
            if c.layer.get(r["current"]) in R8_LAYERS and rule not in ("R0", "R1", "R8"):
                out.append(ct.error("mech-rule", f"{k} R8 keeps the {r['current']} pack whole, row says {rule}"))
                continue
            if rule in ("R5", "R9"):
                out.append(ct.error("mech-rule", f"{k} {rule} is not an element rule"))
                continue
        elif rule != "R9":
            out.append(ct.error("mech-rule", f"{k} non-element asset must use R9, row says {rule}"))
            continue
        if not is_mechanical(r, c):
            continue
        try:
            got = decide(r, c)
        except DecideError as e:
            out.append(ct.error(e.code if e.code != "judge-candidates" else "mech-rule", f"{k} {e.detail}"))
            continue
        if got != r["proposed"]:
            out.append(ct.error("mech-diff", f"{k} {rule} recomputes {got}, mapping says {r['proposed']}"))
    return out


def needs_candidates(row, c):
    return row["kind"] in ELEMENT_LETTERS and (
        row["ruleId"] in JUDGE_RULES or (row["ruleId"] == "R4" and keyword_dest(row, c) is None))


def check_judge(ctx, consts=None):
    c = consts or ctx.consts
    out = []
    for r in sorted(ctx.good_rows, key=sort_key):
        if not (needs_candidates(r, c) or (r["ruleId"] == "R4" and r.get("candidates"))):
            continue
        k = key_str(key(r))
        if r["ruleId"] in JUDGE_RULES and len(r["reason"].strip()) < MIN_JUDGE_REASON:
            out.append(ct.error("judge-reason", f"{k} reason has {len(r['reason'].strip())} chars "
                                                f"(< {MIN_JUDGE_REASON})"))
        cands = r.get("candidates")
        if not cands:
            out.append(ct.error("judge-candidates", f"{k} {r['ruleId']} row has no candidates"))
            continue
        r3_stages = {x.get("stage") for x in cands if x.get("rule") == "R3"}
        r3_prim = [x for x in cands if x.get("rule") == "R3" and x.get("primary") is True]
        if len(r3_stages) > 1 and len(r3_prim) != 1:
            out.append(ct.error("r3-primary", f"{k} R3 candidates span {len(r3_stages)} stages with "
                                              f"{len(r3_prim)} primary"))
        try:
            got = decide_candidates(cands, c.rule_order, c.r2_order)
        except DecideError as e:
            out.append(ct.error(e.code, f"{k} {e.detail}"))
            continue
        if got != r["proposed"]:
            if r.get("adr"):
                out.append(ct.info("judge-adr", f"{k} candidates pick {got}, mapping {r['proposed']} by {r['adr']}"))
            else:
                out.append(ct.error("judge-diff", f"{k} candidates pick {got}, mapping says {r['proposed']}"))
    return out


# cluster inputs from the plugins (link grep, script-call grep, workflow() orchestrators)
LINK_RE = re.compile(r"\]\((\.\./[^)\s#]+)")
SCRIPT_RE = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/skills/([a-z0-9][a-z0-9-]*)")
LEAF_RE = re.compile(r"const\s+LEAF\s*=\s*\{([^}]*)\}")
LEAF_KEY_RE = re.compile(r"['\"]([a-z0-9][a-z0-9-]*)['\"]\s*:")


def skill_couplings(root):
    """[(plugin, from skill, to skill, how)] for links and ${CLAUDE_PLUGIN_ROOT}/skills/ calls between two skills."""
    out = set()
    pdir = Path(root) / "plugins"
    for plugin in sorted(os.listdir(pdir)) if pdir.is_dir() else []:
        sroot = pdir / plugin / "skills"
        if not sroot.is_dir():
            continue
        skills = {s for s in os.listdir(sroot) if (sroot / s / "SKILL.md").is_file()}
        for s in sorted(skills):
            for dp, dns, fns in os.walk(sroot / s):
                dns[:] = sorted(d for d in dns if d not in ("__pycache__", ".git", "node_modules"))
                for fn in sorted(fns):
                    if not fn.lower().endswith(".md"):
                        continue
                    full = Path(dp) / fn
                    try:
                        text = full.read_text(encoding="utf-8", errors="replace")
                    except OSError:
                        continue
                    for m in LINK_RE.finditer(text):
                        target = os.path.normpath(os.path.join(dp, m.group(1)))
                        rel = os.path.relpath(target, sroot).replace(os.sep, "/")
                        other = rel.split("/")[0]
                        if other in skills and other != s and not rel.startswith(".."):
                            out.add((plugin, s, other, "link"))
                    for m in SCRIPT_RE.finditer(text):
                        if m.group(1) in skills and m.group(1) != s:
                            out.add((plugin, s, m.group(1), "script-call"))
    return sorted(out)


def orchestrators(root):
    """[(plugin, workflow, [leaf names])] for workflows that call workflow()."""
    out = []
    pdir = Path(root) / "plugins"
    for plugin in sorted(os.listdir(pdir)) if pdir.is_dir() else []:
        wdir = pdir / plugin / "workflows"
        if not wdir.is_dir():
            continue
        for fn in sorted(os.listdir(wdir)):
            if not fn.endswith(".js"):
                continue
            try:
                text = (wdir / fn).read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if "workflow(" not in text:
                continue
            m = LEAF_RE.search(text)
            leaves = sorted(set(LEAF_KEY_RE.findall(m.group(1)))) if m else []
            out.append((plugin, fn[:-3], leaves))
    return out


def check_cluster(ctx):
    c = ctx.consts
    out = []
    clusters = [cl for cl in (ctx.tax.get("clusters", []) if isinstance(ctx.tax, dict) else []) if isinstance(cl, dict)]
    by_ref = {}
    for r in ctx.good_rows:
        if r["kind"] in ELEMENT_LETTERS:
            by_ref.setdefault(f"{r['proposed']}:{r['name']}", r)
    for cl in clusters:
        for m in cl.get("members", []) + ([cl["orchestrator"]] if cl.get("orchestrator") else []):
            if m not in by_ref:
                out.append(ct.error("cluster-member", f"{cl.get('id')} member {m} has no mapping row going there"))

    def ref_of(kind, name):
        r = c.by_kind_name.get((kind, name))
        return f"{r['proposed']}:{name}" if r else None

    couple_sets = [set(cl.get("members", [])) for cl in clusters if cl.get("type", "link") in COUPLE_TYPES]
    for plugin, a, b, how in skill_couplings(ctx.root):
        ra, rb = ref_of("S", a), ref_of("S", b)
        if not any(ra in s and rb in s for s in couple_sets):
            out.append(ct.error("cluster-uncovered", f"{how} {plugin}:{a} -> {plugin}:{b} ({ra} -> {rb}) "
                                                     f"is in no link or script-call cluster"))
    orch = {cl.get("orchestrator"): set(cl.get("members", [])) for cl in clusters if cl.get("type") == "orchestrator"}
    found = orchestrators(ctx.root)
    names = {w for _, w, _ in found}
    for w in ORCHESTRATORS:
        if w not in names:
            found.append((None, w, []))
    for plugin, w, leaves in found:
        ref = ref_of("W", w)
        if ref not in orch:
            out.append(ct.error("cluster-uncovered", f"orchestrator {w} ({ref}) has no orchestrator cluster"))
            continue
        member_names = {m.split(":", 1)[-1] for m in orch[ref]}
        for leaf in leaves:
            if leaf not in member_names:
                out.append(ct.error("cluster-uncovered", f"orchestrator {ref} leaf {leaf} is not a cluster member"))
    return out


def bundle_counts(rows):
    counts = {b: 0 for b in BUNDLE_DESTS}
    stray = []
    for r in rows:
        if r.get("kind") in ELEMENT_LETTERS and r["current"] != r["proposed"]:
            b = bundle_of(r["proposed"])
            if b is None:
                stray.append(key_str(key(r)))
            else:
                counts[b] += 1
    return counts, stray


def repo_bundle_counts(root=None):
    """tax.map.preserve.count: moved element rows of the repository mapping.json per bundle and in total."""
    counts, stray = bundle_counts(load_mapping(Path(root or ROOT) / DATA_DIR / "mapping.json"))
    return dict(counts, total=sum(counts.values()) + len(stray), stray=stray)


def check_bundles(ctx):
    counts, stray = bundle_counts(ctx.good_rows)
    out = [ct.error("bundle-count", f"{k} moves to a plugin of no bundle (design 2.9)") for k in stray]
    for b, want in BUNDLE_COUNTS.items():
        if counts[b] != want:
            out.append(ct.error("bundle-count", f"{b} moves {counts[b]}, expected {want}"))
    total = sum(counts.values()) + len(stray)
    if total != MOVED_COUNT:
        out.append(ct.error("bundle-count", f"moved total {total}, expected {MOVED_COUNT}"))
    return out


def check_sdlcnames(ctx):
    out = []
    staying = {r["name"] for r in ctx.good_rows if r["kind"] in ELEMENT_LETTERS and r["proposed"] == "sdlc"}
    for n in sorted(staying - SDLC_KEEP):
        out.append(ct.error("sdlc-names", f"mapping keeps {n} in sdlc; not in the AC-020-2 set"))
    for n in sorted(SDLC_KEEP - staying):
        out.append(ct.error("sdlc-names", f"{n} of the AC-020-2 set does not stay in sdlc in the mapping"))
    inv = {e["name"] for e in ctx.inventory if e["plugin"] == "sdlc" and e["kind"] in KIND_LETTER}
    for n in sorted(SDLC_KEEP - inv):
        out.append(ct.error("sdlc-names", f"sdlc:{n} is not in the inventory"))
    return out


def check_p3(ctx):
    out = []
    cur, kind, name, prop, rule, adr = P3_RETRO
    r = next((x for x in ctx.good_rows if key(x) == (cur, kind, name)), None)
    if r is None or (r["proposed"], r["ruleId"], r.get("adr")) != (prop, rule, adr):
        got = None if r is None else (r["proposed"], r["ruleId"], r.get("adr"))
        out.append(ct.error("p3-retro", f"mapping {cur}|{kind}|{name} is {got}, expected {(prop, rule, adr)}"))
    if (cur, kind, name, prop, adr) not in set(ctx.addendum):
        out.append(ct.error("p3-retro", f"oracle-addendum.tsv lacks {cur}\\t{kind}\\t{name}\\t{prop}\\t{adr}"))
    hc, hk, hn, hp = P3_HITL
    h = next((x for x in ctx.good_rows if key(x) == (hc, hk, hn)), None)
    if h is None or h["proposed"] != hp:
        out.append(ct.error("p3-hitl", f"mapping lacks {hc}|{hk}|{hn} -> {hp}"))
    if any(x["kind"] in ELEMENT_LETTERS and x["name"] == "hitl-gate" for x in ctx.good_rows):
        out.append(ct.error("p3-hitl", "hitl-gate is mapped as an element; it is a pipeline document (R9 -> R0)"))
    return out


def check_nonelem(ctx):
    out = []
    rows = [r for r in ctx.good_rows if r["kind"] in NONELEM_KINDS]
    plugins = sorted({r["current"] for r in ctx.good_rows})
    for cur, kind, pat, dest, least in NONELEM_TABLE:
        if cur == "*":
            if kind == "docs":   # every plugin keeps its README (REQ-030)
                for p in plugins:
                    hit = [r for r in rows if (r["current"], r["kind"], r["name"]) == (p, "docs", pat)]
                    if any(r["proposed"] != p for r in hit):
                        out.append(ct.error("nonelem", f"{p}|docs|{pat} must stay with {p}"))
            else:
                for r in rows:
                    if r["kind"] == kind and fnmatch.fnmatchcase(r["name"], pat) and r["proposed"] != r["current"]:
                        out.append(ct.error("nonelem", f"{key_str(key(r))} must stay with {r['current']} (3.4)"))
            continue
        hit = [r for r in rows if r["current"] == cur and r["kind"] == kind and fnmatch.fnmatchcase(r["name"], pat)]
        if len(hit) < least:
            out.append(ct.error("nonelem", f"{cur}|{kind}|{pat} has {len(hit)} rows, analysis 3.4 needs {least}"))
        for r in hit:
            if r["proposed"] != dest:
                out.append(ct.error("nonelem", f"{key_str(key(r))} proposed {r['proposed']}, analysis 3.4 says {dest}"))
    return out


VERIFY_RUNNERS = {"schema": check_schema, "fields": check_fields, "keys": check_keys, "oracle": check_oracle,
                  "order": check_order, "roles": check_roles, "keeprule": check_keeprule, "mech": check_mech,
                  "judge": check_judge, "cluster": check_cluster, "bundles": check_bundles,
                  "sdlcnames": check_sdlcnames, "p3": check_p3, "nonelem": check_nonelem}


def verify(inv, mapping, oracle, after, tax=None, addendum=(), root=None, dest=None, only=None):
    """Pure entry (design 2.3): run the verify checks on in-memory inputs. Returns findings."""
    ctx = Ctx(root or ROOT, ROOT / DATA_DIR, after=after, dest=dest)
    ctx._cache.update({"inv": list(inv), "rows": list(mapping), "oracle": list(oracle), "addendum": list(addendum)})
    if tax is not None:
        ctx._cache["tax"] = tax
    out = []
    for n in only or VERIFY_CHECKS:
        if n == "schema" and tax is None:
            continue
        out += VERIFY_RUNNERS[n](ctx)
    return out


# ---- ties ----------------------------------------------------------------------------------------------------------

def run_tie_cases(cases, rule_order=RULE_ORDER, r2_order=R2_ORDER):
    """[(id, ok, detail)] for tax_ties.json cases: {id, candidates, expect | expectError}."""
    res = []
    for cs in cases:
        cid = cs.get("id")
        try:
            got, err = decide_candidates(cs.get("candidates"), tuple(rule_order), tuple(r2_order)), None
        except DecideError as e:
            got, err = None, e.code
        if "expectError" in cs:
            ok = err == cs["expectError"]
            detail = f"expected ERROR {cs['expectError']}, got {err or got}"
        else:
            ok = err is None and got == cs.get("expect")
            detail = f"expected {cs.get('expect')}, got {got if err is None else 'ERROR ' + err}"
        res.append((cid, ok, detail))
    return res


def ties_mutation(path=None, swap=("R6", "R2"), upto=10):
    """tax.ties.mutation: run cases 1..upto with two rules of RULE_ORDER swapped; the failing case ids."""
    data = load_json(Path(path) if path else ROOT / TIES_FILE)
    order = list(RULE_ORDER)
    i, j = order.index(swap[0]), order.index(swap[1])
    order[i], order[j] = order[j], order[i]
    cases = [c for c in data.get("cases", []) if isinstance(c.get("id"), int) and c["id"] <= upto]
    failed = [cid for cid, ok, _ in run_tie_cases(cases, order) if not ok]
    return {"order": ">".join(order), "ran": len(cases), "failed": failed, "anyFailed": bool(failed)}


def check_cases(ctx, path):
    data = load_json(path)
    cases = data.get("cases") if isinstance(data, dict) else None
    if not isinstance(cases, list) or not cases:
        raise ct.UsageError(f"{Path(path).name} has no cases list")
    out = []
    for cid, ok, detail in run_tie_cases(cases, ctx.consts.rule_order, ctx.consts.r2_order):
        if not ok:
            out.append(ct.error("tie-case", f"#{cid} {detail}"))
    return out


def check_border(ctx, path):
    data = load_json(path)
    rows = data.get("rows") if isinstance(data, dict) else None
    if not isinstance(rows, list) or not rows:
        raise ct.UsageError(f"{Path(path).name} has no rows list")
    by_key = {key(r): r for r in ctx.good_rows}
    out = []
    for b in rows:
        k = (b.get("current"), b.get("kind"), b.get("name"))
        r = by_key.get(k)
        if r is None:
            out.append(ct.error("border-missing", f"{key_str(k)} (analysis 3.3) has no mapping row"))
            continue
        if r["proposed"] != b.get("dest") and not r.get("adr"):
            out.append(ct.error("border-diff", f"{key_str(k)} 3.3 says {b.get('dest')}, mapping {r['proposed']}, "
                                               f"no adr"))
        if b.get("rule") and r["ruleId"] != b["rule"] and not r.get("adr"):
            out.append(ct.error("border-rule", f"{key_str(k)} 3.3 rule {b['rule']}, mapping {r['ruleId']}"))
    return out


def adr_rule_order(path):
    """`Rule order:` line of the ADR whose body has `Taxonomy-ID: ADR-T1` (None when absent)."""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return None
    sections = re.split(r"^### ", text, flags=re.M)
    for s in sections:
        if re.search(r"^- Taxonomy-ID: ADR-T1\s*$", s, re.M):
            m = re.search(r"^- Rule order:\s*(\S+)\s*$", s, re.M)
            return m.group(1) if m else None
    return None


def check_ties_order(ctx, decisions):
    out = check_order(ctx)
    want = ">".join(RULE_ORDER)
    got = adr_rule_order(decisions)
    if got != want:
        out.append(ct.error("rule-order", f"ADR-T1 'Rule order:' {got!r} != RULE_ORDER {want}"))
    return out


# ---- preserve ------------------------------------------------------------------------------------------------------

def norm_entries(entries):
    return [(e["plugin"], KIND_LETTER.get(e["kind"], e["kind"]), e["name"]) for e in entries]


def bundle_ledger(rows, bundle):
    """Moves of a bundle derived from mapping: {(kind, name, from, to)}."""
    return {(r["kind"], r["name"], r["current"], r["proposed"]) for r in rows
            if r["current"] != r["proposed"] and bundle_of(r["proposed"]) == bundle}


def bundle_additions(rows, bundle):
    """Non-element assets a bundle creates (mapping rows with added == bundle, design 2.9): {(plugin, kind, name)}.
    AC-001-4 (r2): the difference of the key sets is the bundle ledger's moves plus its declared additions."""
    return {(r["current"], r["kind"], r["name"]) for r in rows if r.get("added") == bundle}


def load_ledger(path):
    data = load_json(path)
    rows = data.get("rows") if isinstance(data, dict) else data
    if not isinstance(rows, list):
        raise ct.UsageError(f"{Path(path).name} must hold a rows list")
    out = set()
    for x in rows:
        if not isinstance(x, dict) or not all(isinstance(x.get(k), str) for k in ("kind", "name", "from", "to")):
            raise ct.UsageError(f"{Path(path).name} row needs kind, name, from, to: {x!r}")
        out.add((KIND_LETTER.get(x["kind"], x["kind"]), x["name"], x["from"], x["to"]))
    return out


def preserve(before, after, ledger, additions=()):
    """AC-001-4: (kind, name) multisets equal; moves (same kind+name, other plugin) = ledger exactly.
    additions: (plugin, kind, name) assets the bundle declares as created (mapping `added`); each must exist after
    the bundle and not before, and is left out of the comparison."""
    out = []
    additions = set(additions)
    for a in sorted(additions):
        if a in set(before):
            out.append(ct.error("preserve-added", f"{a[1]}:{a[2]} at {a[0]} is declared added but existed before"))
        elif a not in set(after):
            out.append(ct.error("preserve-added", f"{a[1]}:{a[2]} at {a[0]} is declared added but does not exist"))
    after = [e for e in after if e not in additions]
    bm, am = {}, {}
    for p, k, n in before:
        bm.setdefault((k, n), []).append(p)
    for p, k, n in after:
        am.setdefault((k, n), []).append(p)
    for kn in sorted(set(bm) | set(am), key=lambda x: (str(x[0]), x[1])):
        if len(bm.get(kn, [])) != len(am.get(kn, [])):
            out.append(ct.error("preserve-set", f"{kn[0]}:{kn[1]} before {sorted(bm.get(kn, []))}, "
                                                f"after {sorted(am.get(kn, []))}"))
    moves = set()
    for kn in set(bm) & set(am):
        gone = sorted(set(bm[kn]) - set(am[kn]))
        new = sorted(set(am[kn]) - set(bm[kn]))
        if len(gone) == 1 and len(new) == 1:
            moves.add((kn[0], kn[1], gone[0], new[0]))
    for m in sorted(moves - ledger):
        out.append(ct.error("preserve-extra", f"{m[0]}:{m[1]} {m[2]} -> {m[3]} is not in the ledger"))
    for m in sorted(ledger - moves):
        out.append(ct.error("preserve-missing", f"{m[0]}:{m[1]} {m[2]} -> {m[3]} of the ledger did not happen"))
    out.append(ct.info("preserve-count", f"moves={len(moves)} ledger={len(ledger)}"))
    return out


# ---- CLI -----------------------------------------------------------------------------------------------------------

def _parser(sub):
    ap = argparse.ArgumentParser(prog=f"check_taxonomy.py {sub}")
    ap.add_argument("--root", default=str(ROOT), help="repository root holding plugins/ (default: this repository)")
    ap.add_argument("--data", help="directory of taxonomy.json, mapping.json and the oracles (default: <root>/docs/taxonomy)")
    if sub == "verify":
        ap.add_argument("--after", help="bundle whose moves are done (default: docs/taxonomy/stage.json)")
        ap.add_argument("--dest", help="with --after: the destination plugin moved last inside that bundle")
    if sub in ("verify", "ties"):
        names = VERIFY_CHECKS if sub == "verify" else TIES_CHECKS
        ap.add_argument("--only", nargs="+", default=[], choices=names, metavar="CHECK")
        ap.add_argument("--skip", nargs="+", default=[], choices=names, metavar="CHECK")
    if sub == "ties":
        ap.add_argument("--cases", help=f"tie cases (default: {TIES_FILE})")
        ap.add_argument("--border", help=f"3.3 boundary rows (default: {BORDER_FILE})")
        ap.add_argument("--decisions", help=f"ADR file with the ADR-T1 rule order (default: {DECISIONS})")
    if sub == "preserve":
        ap.add_argument("--bundle", required=True)
        g = ap.add_mutually_exclusive_group(required=True)
        g.add_argument("--before", help="git revision before the bundle")
        g.add_argument("--before-root", help="directory holding plugins/ as it was before the bundle (fixtures)")
        ap.add_argument("--ledger", help="moves JSON {rows: [{kind, name, from, to}]} (default: from mapping.json)")
    return ap


def run(sub, argv):
    args = _parser(sub).parse_args(argv)
    root = Path(args.root)
    data = Path(args.data) if args.data else root / DATA_DIR
    if sub == "verify":
        try:
            if args.after:
                taxcheck_stage.bundle_index(args.after)
        except taxcheck_stage.StageError as e:
            raise ct.UsageError(str(e))
        ctx = Ctx(root, data, after=args.after, dest=args.dest)
        out = []
        for n in VERIFY_CHECKS:
            if (not args.only or n in args.only) and n not in args.skip:
                out += VERIFY_RUNNERS[n](ctx)
        return out
    if sub == "ties":
        ctx = Ctx(root, data)
        pick = lambda n: (not args.only or n in args.only) and n not in args.skip
        out = []
        if pick("cases"):
            out += check_cases(ctx, Path(args.cases) if args.cases else root / TIES_FILE)
        if pick("border"):
            out += check_border(ctx, Path(args.border) if args.border else root / BORDER_FILE)
        if pick("judge"):
            out += check_judge(ctx)
        if pick("order"):
            out += check_ties_order(ctx, Path(args.decisions) if args.decisions else root / DECISIONS)
        return out
    if sub == "sdlcnames":
        return check_sdlcnames(Ctx(root, data))
    if sub == "preserve":
        try:
            taxcheck_stage.bundle_index(args.bundle)
        except taxcheck_stage.StageError as e:
            raise ct.UsageError(str(e))
        before = scan_inventory(args.before_root) if args.before_root else inventory_at(root, args.before)
        after = scan_inventory(root)
        rows = load_mapping(data / "mapping.json") if (data / "mapping.json").is_file() else []
        ledger = load_ledger(args.ledger) if args.ledger else bundle_ledger(rows, args.bundle)
        return preserve(norm_entries(before), norm_entries(after), ledger, bundle_additions(rows, args.bundle))
    raise ct.UsageError(f"taxcheck_map does not handle {sub}")
