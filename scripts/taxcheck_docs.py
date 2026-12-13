#!/usr/bin/env python
"""Document checks of the taxonomy checker (D-T-20, TASK-B0-14): docs | residue | attrib | anchor.

Inputs: README.md, CHANGELOG.md, .claude-plugin/marketplace.json, the plugins' README.md and notice files
(ATTRIBUTION.md, THIRD_PARTY_NOTICES.md, NOTICE*, LICENSE*), docs/taxonomy/{taxonomy.json, mapping.json, spikes.json,
stage.json, MIGRATION-3.0.md, cost-measured.json}, plugins/core/data/deprecated-plugins.json and the element inventory
(plugins/core/scripts/act_elements.scan_plugin_dir through taxcheck_map.scan_inventory, AC-028-2).

docs checks (in this order; --only / --skip take these names). A check whose first bundle is later than the stage
(docs/taxonomy/stage.json, or --stage) prints `INFO pending <check> from <bundle>` instead of a verdict; harness
fixtures run it with --stage. `breaking` follows taxcheck_stage.EXPECT_BY_STAGE (absent before B5, present from B5).
  counts     B0  README plugin rows and marketplace descriptions: version = plugin.json, "<kind noun> N" counts =
                 inventory, every marketplace plugin has a README version row (AC-023-1)   doc-version doc-count doc-row-missing doc-unknown
  roles      B1  README <!-- gen:roles --> table: columns, element count, install command (AC-030-1); checked at B0 too
                 when the marker is there                                                     roles-missing roles-columns roles-count roles-install
  install    B1  README install rows of the plugins outside allinone (taxonomy.json allinone:false with a reason):
                 command, "allinone not included", reason; runguard row: Phase 3 AC-052-3 sentence (AC-007-3)
                                                                                              install-row install-reason install-p3
  breaking   B5  CHANGELOG `## [3.0.0]` holds the breaking-change paragraph (AC-008-2)      changelog-breaking changelog-early
  removein   B5  removeIn of taxonomy.json deprecated = CHANGELOG 3.0.0, shell README, deprecated-plugins.json,
                 marketplace description (AC-034-2, AC-036-2)                                 removein-missing removein-diff
  rollback   B5  rollback command lines are the same list in MIGRATION-3.0.md, CHANGELOG 3.0.0, shell README; MIGRATION
                 keeps the reverse-order, --revert-check and no-revert-after-GA phrases (AC-103-1, D-T-P7)
                                                                                              rollback-missing rollback-diff rollback-phrase
  lastga     B5  `git tag -l <lastGaTag2x>` is one line and the three documents pin that tag (AC-103-3)
                                                                                              lastga-tag lastga-doc
  s2branch   B5  spikes S-2 fail -> sdlc partial notice "required" and CHANGELOG 3.0.0 install command per destination;
                 pass -> "advisory" (AC-102-2)                                                s2-notice s2-commands
  shellcost  B5  shell + dependencies measured sum in README and CHANGELOG 3.0.0 (AC-105-1)   cost-missing shellcost
  sdlccost   B5  sdlc + optionalDependencies measured sum in README (AC-105-3)               cost-missing sdlccost
  costrow    B5  roles table "always-on tokens" cells = cost-measured.json (AC-040-2)        cost-missing costrow
  trim       B5  README trim section: lang-toolkit and agentic rows, `claude plugin uninstall <shell>@act` (AC-105-2)
                                                                                              trim
residue [--bundle B<n>]: old `<current>:<name>` tokens of element rows that sit at their proposed plugin now (moved),
  in every file taxonomy_move may rewrite, outside ALLOW (RENAMES.md, CHANGELOG.md, the shell README, the B5 rename
  data deprecated-plugins.json and its two harness files) (AC-009-1) and
  outside the generated `gen:moved-in` / `gen:moved-out` README regions (per-plugin slices of the renames table).
  ERROR residue <path>:<line> <token>; WARN residue-pending when rows of --bundle are not moved yet.
attrib --before REV | --before-root DIR: for each element that changed plugin between the two trees, a notice entry of
  the sending plugin (its name in that plugin's notice files) must exist in the receiving plugin's notice files
  (AC-010-2). ERROR attrib-missing; WARN attrib-extra (entry only after the move).
anchor [--file F] [--write]: sha256 of the fixed blocks (ANCHORS; AC-029-3 orch-pipeline Step 0 and the two gates,
  AC-033-2 setup.py payload_sources). With F present: ERROR anchor-diff on a change; --write stores the values in F
  (default docs/taxonomy/anchors.json). ERROR anchor-missing when a heading is gone.

Pure functions: anchor_sha(path, heading, end=None), residue(paths, tokens, allow, root=None), md helpers.
pyfunc entry points: residue_repo(root=None, stage=None), changelog_breaking(root=None, stage=None).
Standard library only; every open() uses encoding="utf-8". Output carries no absolute paths. Korean document words are
written as \\u escapes so this file stays ASCII.
"""
import argparse
import fnmatch
import hashlib
import io
import json
import os
import re
import subprocess
import tarfile
import tempfile
from pathlib import Path

import check_taxonomy as ct
import taxcheck_map as tm
import taxcheck_stage
import taxonomy_move

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = "docs/taxonomy"
README = "README.md"
CHANGELOG = "CHANGELOG.md"
MARKET = ".claude-plugin/marketplace.json"
MIGRATION = "docs/taxonomy/MIGRATION-3.0.md"
RENAMES = "docs/taxonomy/RENAMES.md"
DEPRECATED = taxonomy_move.DEPRECATED_DATA                         # one definition: taxonomy_move never rewrites these
ANCHOR_FILE = "docs/taxonomy/anchors.json"
RESIDUE_DATA_ALLOW = taxonomy_move.RESIDUE_DATA_ALLOW
GA_VERSION = "3.0.0"                     # the market version of the B5 shell step (design 5)

# check -> first bundle where the repository must pass it (design 5: B1-07 install table, B5 shell and documents)
DOCS_CHECKS = ("counts", "roles", "install", "breaking", "removein", "rollback", "lastga", "s2branch", "shellcost",
               "sdlccost", "costrow", "trim")
DOCS_FROM = {"counts": "B0", "roles": "B1", "install": "B1", "breaking": "B0", "removein": "B5", "rollback": "B5",
             "lastga": "B5", "s2branch": "B5", "shellcost": "B5", "sdlccost": "B5", "costrow": "B5", "trim": "B5"}

# ---- document words (Korean, \u escaped) ---------------------------------------------------------------------------
W_SKILL = "\uc2a4\ud0ac"                                   # skill
W_AGENT = "\uc5d0\uc774\uc804\ud2b8"                       # agent
W_WORKFLOW = "\uc6cc\ud06c\ud50c\ub85c"                    # workflow
W_COMMAND = "\ucee4\ub9e8\ub4dc"                           # command
NOUN_KIND = {W_SKILL: "skill", W_AGENT: "agent", W_WORKFLOW: "workflow", W_COMMAND: "command"}
COUNT_RE = re.compile("(" + "|".join(NOUN_KIND) + r")\s*(\d+)\s*(?:\uac1c|\uc885)")      # "<noun> N" + count word
NOT_INCLUDED = "allinone \ubbf8\ud3ec\ud568"                # "allinone not included"
BREAKING = "\ud638\ud658\uc131\uc774 \uae68\uc9c0\ub294 \ubcc0\uacbd"   # "breaking change" (CHANGELOG 2.0.0 form)
ROLE_COLUMNS = ("\uc5ed\ud560", "\ud50c\ub7ec\uadf8\uc778", "\uc694\uc18c \uc218", "\uc124\uce58 \uba85\ub839",
                "allinone \ud3ec\ud568", "\uc0c1\uc2dc \ud1a0\ud070")
# role, plugin, element count, install command, in allinone, always-on tokens (design 6.2 tax.docs.roles)
COL_PLUGIN, COL_COUNT, COL_INSTALL, COL_TOKENS = ROLE_COLUMNS[1], ROLE_COLUMNS[2], ROLE_COLUMNS[3], ROLE_COLUMNS[5]
# Phase 3 AC-052-3: "only those who install it get ..."
P3_SENTENCE_RE = re.compile("\uc124\uce58\ud55c\\s*(?:\uc0ac\ub78c|\uc0ac\uc6a9\uc790)(?:\uc5d0\uac8c)?\\s*\ub9cc")
REMOVE_RE = re.compile("\uc81c\uac70|\uc0ad\uc81c|removeIn|\\bremoved?\\s+in\\b|\\bremoval\\b", re.I)
ROLLBACK_RE = re.compile("\ub864\ubc31|\ub418\ub3cc\ub9ac|rollback|roll back", re.I)
ROLLBACK_SUB_RE = re.compile("\ub864\ubc31|\ub418\ub3cc\ub9ac|rollback|\uc808\ucc28|procedure", re.I)
TRIM_RE = re.compile("\ucd95\uc18c|\\btrim", re.I)
# D-T-P7 key phrases of the repository-side procedure (reverse order, --revert-check, no revert after GA)
ROLLBACK_PHRASES = (("reverse-order", re.compile("\uc5ed\uc21c|reverse order", re.I)),
                    ("revert-check", re.compile(r"--revert-check")),
                    ("no-revert-after-ga", re.compile(r"GA[^\n]{0,80}(?:revert|\ub418\ub3cc\ub9ac)", re.I)))

VERSION_RE = re.compile(r"(?<![0-9A-Za-z_.])(\d+)\.(\d+)\.(\d+)(?![0-9A-Za-z_.])")   # ASCII bounds: Korean may follow
SEMVER_CELL = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.]+)?$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
GEN_ROLES = re.compile(r"<!--\s*gen:roles\s*-->")
GEN_ROLES_END = re.compile(r"<!--\s*/\s*gen:roles\s*-->")
CMD_LINE_RE = re.compile(r"^(?:claude\s+plugin\s|git\s+clone\s)")
TAG_RES = (re.compile(r"marketplace\s+add\s+\S+#(\S+)"), re.compile(r"--branch\s+(\S+)"))

# AC-029-3 (design 7.3) and AC-033-2: id -> (path, start heading or line, end line or None for a Markdown section)
ANCHORS = {
    "orch.step0": ("plugins/sdlc/skills/orch-pipeline/SKILL.md", "## Step 0 \u2014 Classify size (right-sizing)", None),
    "orch.gates": ("plugins/sdlc/skills/orch-pipeline/SKILL.md", "## The two gates", None),
    "setup.payload": ("plugins/core/skills/setup/setup.py", "def payload_sources(", "def rules_sources("),
}


class AnchorError(ValueError):
    pass


# ---- text and Markdown helpers (pure) ------------------------------------------------------------------------------

def read_text(path):
    """File text with LF line ends, or None when missing or not UTF-8."""
    try:
        with open(path, encoding="utf-8", newline="") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError):
        return None
    return text.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")


def read_text_any(path):
    """Like read_text, but a file that is not UTF-8 is still read (bytes kept as surrogates): the residue tokens are
    ASCII, so an old name in a cp949 file is found instead of the file being skipped. None only when missing."""
    try:
        with open(path, encoding="utf-8", errors="surrogateescape", newline="") as f:
            text = f.read()
    except OSError:
        return None
    return text.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")


def fenced_flags(lines):
    """in_fence flag per line (fence marker lines count as fenced)."""
    out, fence = [], None
    for line in lines:
        m = FENCE_RE.match(line)
        if m:
            if fence is None:
                fence = m.group(1)
                out.append(True)
                continue
            if m.group(1) == fence:
                fence = None
                out.append(True)
                continue
        out.append(fence is not None)
    return out


def heading_of(line):
    m = HEADING_RE.match(line)
    return (len(m.group(1)), m.group(2)) if m else None


def md_section(lines, flags, start):
    """Lines of the section opened by the heading at index start, up to the next heading of the same or higher level."""
    level = heading_of(lines[start])[0]
    end = len(lines)
    for i in range(start + 1, len(lines)):
        h = None if flags[i] else heading_of(lines[i])
        if h and h[0] <= level:
            end = i
            break
    return lines[start:end]


def find_headings(lines, flags, pattern):
    """Indexes of heading lines (outside fences) whose title matches the regex."""
    rx = re.compile(pattern) if isinstance(pattern, str) else pattern
    out = []
    for i, line in enumerate(lines):
        h = None if flags[i] else heading_of(line)
        if h and rx.search(h[1]):
            out.append(i)
    return out


def split_cells(line):
    """Cells of a Markdown table row: split on | outside `code` spans, `\\|` kept, outer pipes dropped."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    cells, cur, in_code, i = [], [], False, 0
    while i < len(s):
        c = s[i]
        if c == "\\" and i + 1 < len(s) and s[i + 1] == "|":
            cur.append("|")
            i += 2
            continue
        if c == "`":
            in_code = not in_code
        if c == "|" and not in_code:
            cells.append("".join(cur).strip())
            cur = []
        else:
            cur.append(c)
        i += 1
    cells.append("".join(cur).strip())
    return cells


def md_tables(lines, flags=None):
    """[{header: [cells] or None, rows: [(line index, [cells])]}] for every table outside fences."""
    flags = flags if flags is not None else fenced_flags(lines)
    tables, cur = [], None
    sep = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")
    for i, line in enumerate(lines):
        if flags[i] or not line.lstrip().startswith("|"):
            cur = None
            continue
        if sep.match(line):
            if cur is not None and cur["rows"] and cur["header"] is None and len(cur["rows"]) == 1:
                cur["header"] = cur["rows"].pop()[1]
            continue
        if cur is None:
            cur = {"header": None, "rows": []}
            tables.append(cur)
        cur["rows"].append((i, split_cells(line)))
    return tables


def plain(cell):
    """Cell text without backticks, bold markers and links."""
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", cell)
    return s.replace("`", "").replace("**", "").strip()


def first_int(cell):
    m = re.search(r"\d[\d,]*", plain(cell))
    return int(m.group(0).replace(",", "")) if m else None


def number_re(n):
    """The integer n written plain or with thousand separators, not part of a longer number."""
    alts = {str(n), f"{n:,}"}
    return re.compile(r"(?<![\d,.])(?:" + "|".join(re.escape(a) for a in sorted(alts)) + r")(?![\d,]*\d)")


def version_tuple(v):
    m = VERSION_RE.search(v)
    return tuple(int(x) for x in m.groups()) if m else None


def changelog_section(text, version):
    """Lines of the `## [version]` section of a CHANGELOG (None when absent)."""
    if text is None:
        return None
    lines = text.split("\n")
    flags = fenced_flags(lines)
    rx = re.compile(r"^\[?" + re.escape(version) + r"\]?(?:\s|$)")
    for i in find_headings(lines, flags, rx):
        if heading_of(lines[i])[0] == 2:
            return md_section(lines, flags, i)
    return None


def rollback_region(lines):
    """Lines of the rollback part of a document: from the first heading or bold line naming the rollback, to the next
    heading of the same or higher level (heading start) or to the next heading or unrelated bold paragraph (bold start).
    None when the document has no such part."""
    flags = fenced_flags(lines)
    for i, line in enumerate(lines):
        if flags[i]:
            continue
        h = heading_of(line)
        if h and ROLLBACK_RE.search(h[1]):
            return md_section(lines, flags, i)
        if line.lstrip().startswith("**") and ROLLBACK_RE.search(line):
            out = [line]
            for j in range(i + 1, len(lines)):
                if not flags[j]:
                    if heading_of(lines[j]):
                        break
                    if lines[j].lstrip().startswith("**") and not ROLLBACK_SUB_RE.search(lines[j]):
                        break
                out.append(lines[j])
            return out
    return None


def command_lines(lines):
    """`claude plugin ...` and `git clone ...` lines inside fenced blocks, whitespace collapsed, in order."""
    flags = fenced_flags(lines)
    out = []
    for line, fenced in zip(lines, flags):
        s = " ".join(line.split())
        if fenced and CMD_LINE_RE.match(s):
            out.append(s)
    return out


# ---- anchors (pure on a path) --------------------------------------------------------------------------------------

def anchor_block(path, heading, end=None):
    """Text of an anchored block, LF normalized. end None: the Markdown section of the heading line (exact line, outside
    fences) up to the next heading of the same or higher level. end given: from the first line containing heading up to
    (not including) the next line containing end."""
    text = read_text(path)
    if text is None:
        raise AnchorError(f"cannot read {Path(path).name}")
    lines = text.split("\n")
    if end is None:
        flags = fenced_flags(lines)
        hits = [i for i, line in enumerate(lines) if not flags[i] and line.rstrip() == heading.rstrip()]
        if len(hits) != 1:
            raise AnchorError(f"{Path(path).name}: heading {heading!r} found {len(hits)} times")
        block = md_section(lines, flags, hits[0])
    else:
        starts = [i for i, line in enumerate(lines) if heading in line]
        if len(starts) != 1:
            raise AnchorError(f"{Path(path).name}: start {heading!r} found {len(starts)} times")
        s = starts[0]
        e = next((j for j in range(s + 1, len(lines)) if end in lines[j]), None)
        if e is None:
            raise AnchorError(f"{Path(path).name}: end {end!r} not found after {heading!r}")
        block = lines[s:e]
    while block and not block[-1].strip():
        block = block[:-1]
    return "\n".join(block) + "\n"


def anchor_sha(path, heading, end=None):
    """sha256 hex of anchor_block (design 7.3: cut by heading, LF normalized, no line numbers)."""
    return hashlib.sha256(anchor_block(path, heading, end).encode("utf-8")).hexdigest()


def anchor_values(root=None):
    """{anchor id: sha256} of ANCHORS under root; AnchorError when a block is missing."""
    rt = Path(root) if root else ROOT
    return {aid: anchor_sha(rt / p, h, e) for aid, (p, h, e) in sorted(ANCHORS.items())}


# ---- residue -------------------------------------------------------------------------------------------------------

def token_rx(token):
    """Exact token: no ASCII word character or `-` around it (a Korean particle may follow the token)."""
    return re.compile(r"(?<![0-9A-Za-z_-])" + re.escape(token) + r"(?![0-9A-Za-z_-])")


def _mask_moved_regions(text):
    """The generated `gen:moved-in` / `gen:moved-out` README regions blanked (line count kept): they are per-plugin
    slices of the renames table and keep the old names on purpose (taxonomy_move never rewrites them either)."""
    return taxonomy_move.mask_regions(text)


def residue(paths, tokens, allow, root=None):
    """ERROR residue findings for every occurrence of a token in paths (POSIX, relative to root) outside allow (globs).
    Token match is exact: the characters around it may not be ASCII word characters or `-`."""
    rt = Path(root) if root else ROOT
    toks = sorted(set(tokens))
    if not toks:
        return []
    rules = [(t, token_rx(t)) for t in toks]
    out = []
    for rel in sorted(paths):
        if any(fnmatch.fnmatchcase(rel, g) for g in allow):
            continue
        text = read_text_any(rt / rel)
        if text is None or not any(t in text for t in toks):
            continue
        text = _mask_moved_regions(text)
        for no, line in enumerate(text.split("\n"), 1):
            for t, rx in rules:
                if rx.search(line):
                    out.append(ct.error("residue", f"{rel}:{no} {t}"))
    return out


def shell_plugins(tax):
    dep = tax.get("deprecated") if isinstance(tax, dict) else None
    return sorted(dep) if isinstance(dep, dict) else []


def residue_allow(tax):
    """AC-009-1 allow list: the renames table, CHANGELOG files, the shell README (design 6.2 tax.docs.residue.repo),
    and from B5 the rename data itself: core data/deprecated-plugins.json (generated old -> new rows, D-T-22) and the
    harness files of its two readers (tax_deprecation.jsonl, tax_migrate.jsonl feed old names on purpose)."""
    allow = [RENAMES, CHANGELOG, "*/" + CHANGELOG, DEPRECATED] + list(RESIDUE_DATA_ALLOW)
    allow += [f"plugins/{s}/README.md" for s in shell_plugins(tax)]
    return allow


def moved_rows(rows, inv_keys, bundle=None):
    """Element rows (current != proposed) whose element sits at the proposed plugin now; bundle filters by
    destination (design 2.9)."""
    out = []
    for r in rows:
        if r.get("kind") not in tm.ELEMENT_LETTERS or r.get("current") == r.get("proposed"):
            continue
        if bundle is not None and tm.bundle_of(r.get("proposed")) != bundle:
            continue
        if (r["proposed"], r["kind"], r["name"]) in inv_keys:
            out.append(r)
    return out


def residue_files(root):
    """Files taxonomy_move may rewrite (its own exclusions: docs/taxonomy, .sdlc, p3 cases, wfmock golden, the
    rename data and its harness inputs, shell READMEs)."""
    shells = taxonomy_move.shell_readmes(Path(root))
    return [f for f in taxonomy_move.list_files(Path(root)) if not taxonomy_move.excluded(f, shells)]


def run_residue(root, data, bundle=None):
    tax = tm.load_json(Path(data) / "taxonomy.json")
    rows = tm.load_mapping(Path(data) / "mapping.json")
    inv = tm.inventory_keys(tm.scan_inventory(root))
    moved = moved_rows(rows, inv, bundle)
    out = []
    if bundle is not None:
        pending = [r for r in rows if r.get("kind") in tm.ELEMENT_LETTERS and r.get("current") != r.get("proposed")
                   and tm.bundle_of(r.get("proposed")) == bundle and r not in moved]
        if pending:
            out.append(ct.warn("residue-pending", f"{bundle}: {len(pending)} element rows are not moved yet"))
    tokens = [f"{r['current']}:{r['name']}" for r in moved]
    if tokens:
        out += residue(residue_files(root), tokens, residue_allow(tax), root)
    out.append(ct.info("residue", f"moved={len(moved)} tokens={len(set(tokens))}"))
    return out


def residue_repo(root=None, stage=None):
    """tax.docs.residue.repo (stage dependent): no old token of a moved element; the bundles whose elements are moved
    equal EXPECT_BY_STAGE at the stage."""
    rt = Path(root) if root else ROOT
    st = stage or taxcheck_stage.read_stage(rt)
    want = taxcheck_stage.expect_for("tax.docs.residue.repo", st)
    rows = tm.load_mapping(rt / DATA_DIR / "mapping.json")
    inv = tm.inventory_keys(tm.scan_inventory(rt))
    moved = moved_rows(rows, inv)
    bundles = sorted({tm.bundle_of(r["proposed"]) for r in moved}, key=taxcheck_stage.bundle_index)
    found = [f for f in run_residue(rt, rt / DATA_DIR) if f.level == "ERROR"]
    return {"ok": not found and bundles == list(want), "stage": st, "expected": list(want), "bundles": bundles,
            "residue": len(found), "first": [f.detail for f in found[:5]]}


# ---- attrib --------------------------------------------------------------------------------------------------------

def _extract_plugins(root, rev, dest):
    p = subprocess.run(["git", "-C", str(root), "archive", "--format=tar", rev, "plugins"], capture_output=True)
    if p.returncode != 0:
        raise ct.UsageError(f"git archive {rev} failed: " + p.stderr.decode("utf-8", "replace").strip()[:200])
    with tarfile.open(fileobj=io.BytesIO(p.stdout)) as tf:
        if hasattr(tarfile, "data_filter"):
            tf.extractall(dest, filter="data")
        else:
            for m in tf.getmembers():
                if m.name.startswith(("/", "..")) or ".." in Path(m.name).parts:
                    raise ct.UsageError(f"unsafe path in archive: {m.name}")
            tf.extractall(dest)


def notice_index(root):
    """(elements {(kind letter, name): {plugins}}, entries {(plugin, kind letter, name)}) of root/plugins: an entry is an
    element whose name appears as a token in its own plugin's notice files."""
    entries = tm.scan_inventory(root)
    elements, texts = {}, {}
    for e in entries:
        if e["kind"] == "notice":
            t = read_text(Path(root) / "plugins" / e["plugin"] / e["path"])
            if t:
                texts.setdefault(e["plugin"], []).append(t)
            continue
        k = tm.KIND_LETTER.get(e["kind"])
        if k:
            elements.setdefault((k, e["name"]), set()).add(e["plugin"])
    found = set()
    for (k, n), plugins in elements.items():
        rx = token_rx(n)
        for p in plugins:
            if any(rx.search(t) for t in texts.get(p, ())):
                found.add((p, k, n))
    return elements, found


def attrib(before_root, after_root):
    """AC-010-2: notice entries of moved elements before (sending plugin) = after (receiving plugin)."""
    eb, nb = notice_index(before_root)
    ea, na = notice_index(after_root)
    moved = {}
    for key_, ps in eb.items():
        qs = ea.get(key_)
        if len(ps) == 1 and qs and len(qs) == 1 and ps != qs:
            moved[key_] = (next(iter(ps)), next(iter(qs)))
    out = []
    ext = 0
    for (k, n), (p, q) in sorted(moved.items()):
        before, after = (p, k, n) in nb, (q, k, n) in na
        ext += before
        if before and not after:
            out.append(ct.error("attrib-missing", f"{k}:{n} {p} -> {q}: notice entry in {p}, none in {q}"))
        elif after and not before:
            out.append(ct.warn("attrib-extra", f"{k}:{n} {p} -> {q}: notice entry in {q} only"))
    out.append(ct.info("attrib", f"moved={len(moved)} external={ext}"))
    return out


# ---- docs context --------------------------------------------------------------------------------------------------

class Ctx:
    def __init__(self, root, data, stage):
        self.root, self.data, self.stage = Path(root), Path(data), stage
        self._cache = {}

    def _get(self, name, fn):
        if name not in self._cache:
            self._cache[name] = fn()
        return self._cache[name]

    def text(self, rel):
        return self._get("t:" + rel, lambda: read_text(self.root / rel))

    def json_opt(self, path):
        p = Path(path)
        return self._get("j:" + str(p), lambda: tm.load_json(p) if p.is_file() else None)

    @property
    def tax(self):
        return self._get("tax", lambda: tm.load_json(self.data / "taxonomy.json"))

    @property
    def rows(self):
        return self._get("rows", lambda: tm.load_mapping(self.data / "mapping.json"))

    @property
    def inventory(self):
        return self._get("inv", lambda: tm.scan_inventory(self.root))

    @property
    def plugins(self):
        return self._get("plugins", lambda: sorted({e["plugin"] for e in self.inventory} | set(self._plugin_dirs())))

    def _plugin_dirs(self):
        d = self.root / "plugins"
        return [n for n in os.listdir(d) if (d / n).is_dir() and not n.startswith(".")] if d.is_dir() else []

    @property
    def counts(self):
        """{plugin: {skill|agent|workflow|command: n}}"""
        def build():
            out = {p: {k: 0 for k in NOUN_KIND.values()} for p in self.plugins}
            for e in self.inventory:
                if e["kind"] in out.get(e["plugin"], {}):
                    out[e["plugin"]][e["kind"]] += 1
            return out
        return self._get("counts", build)

    def version(self, plugin):
        pj = self.json_opt(self.root / "plugins" / plugin / ".claude-plugin" / "plugin.json")
        return pj.get("version") if isinstance(pj, dict) else None

    @property
    def market(self):
        return self.json_opt(self.root / MARKET) or {}

    @property
    def shells(self):
        return shell_plugins(self.tax)

    def changelog_ga(self):
        return changelog_section(self.text(CHANGELOG), GA_VERSION)


def _element_total(counts):
    return sum(counts.values())


def _lines(text):
    return text.split("\n") if text is not None else []


def _readme_tables(ctx):
    lines = _lines(ctx.text(README))
    return lines, md_tables(lines)


def _roles_table(ctx):
    """(header, rows) of the first table inside the gen:roles region, or None when the marker is absent."""
    lines = _lines(ctx.text(README))
    start = next((i for i, l in enumerate(lines) if GEN_ROLES.search(l)), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if GEN_ROLES_END.search(lines[i])), len(lines))
    tables = md_tables(lines[start + 1:end])
    if not tables:
        return ([], [])
    return (tables[0]["header"] or [], [cells for _, cells in tables[0]["rows"]])


def _count_findings(where, plugin, text, counts):
    out = []
    for noun, n in COUNT_RE.findall(text):
        kind = NOUN_KIND[noun]
        if int(n) != counts.get(kind, 0):
            out.append(ct.error("doc-count", f"{where} {plugin} {kind} {n} != inventory {counts.get(kind, 0)}"))
    return out


# ---- docs checks ---------------------------------------------------------------------------------------------------

def check_counts(ctx):
    out = []
    if ctx.text(README) is None:
        return [ct.error("doc-row-missing", "README.md is missing")]
    _, tables = _readme_tables(ctx)
    listed = set()
    for t in tables:
        for _, cells in t["rows"]:
            name = plain(cells[0]) if cells else ""
            if name not in ctx.counts:
                continue
            if len(cells) > 1 and SEMVER_CELL.match(plain(cells[1])):
                listed.add(name)
                v, want = plain(cells[1]), ctx.version(name)
                if v != want:
                    out.append(ct.error("doc-version", f"README {name} {v} != plugin.json {want}"))
            out += _count_findings("README", name, " | ".join(cells), ctx.counts[name])
    for e in ctx.market.get("plugins", []) if isinstance(ctx.market.get("plugins"), list) else []:
        name = e.get("name") if isinstance(e, dict) else None
        if not name:
            continue
        if name not in ctx.counts:
            out.append(ct.error("doc-unknown", f"marketplace {name} has no plugins/{name} directory"))
            continue
        out += _count_findings("marketplace", name, str(e.get("description", "")), ctx.counts[name])
        if "version" in e and e["version"] != ctx.version(name):
            out.append(ct.error("doc-version", f"marketplace {name} {e['version']} != plugin.json {ctx.version(name)}"))
        if name not in listed:
            out.append(ct.error("doc-row-missing", f"README has no plugin row with a version for {name}"))
    return out


def check_roles(ctx):
    table = _roles_table(ctx)
    if table is None:
        if taxcheck_stage.bundle_index(ctx.stage) < taxcheck_stage.bundle_index(DOCS_FROM["roles"]):
            return [ct.info("pending", f"roles from {DOCS_FROM['roles']} (no <!-- gen:roles --> marker yet)")]
        return [ct.error("roles-missing", "README has no <!-- gen:roles --> table")]
    header, rows = table
    hdr = [plain(c) for c in header]
    if tuple(hdr) != ROLE_COLUMNS:
        return [ct.error("roles-columns", f"columns {'|'.join(hdr)} != {'|'.join(ROLE_COLUMNS)}")]
    out = []
    ip, ic, ii = hdr.index(COL_PLUGIN), hdr.index(COL_COUNT), hdr.index(COL_INSTALL)
    for cells in rows:
        if len(cells) != len(hdr):
            out.append(ct.error("roles-columns", f"row {'|'.join(cells)} has {len(cells)} cells"))
            continue
        p = plain(cells[ip])
        if p not in ctx.counts:
            out.append(ct.error("roles-count", f"roles row plugin {p} is not in the inventory"))
            continue
        n, want = first_int(cells[ic]), _element_total(ctx.counts[p])
        if n != want:
            out.append(ct.error("roles-count", f"roles {p} {n} != inventory {want}"))
        if f"claude plugin install {p}@act" not in plain(cells[ii]):
            out.append(ct.error("roles-install", f"roles {p} has no `claude plugin install {p}@act`"))
    return out


def outside_plugins(tax):
    """Plugins left out of allinone with a stated reason (taxonomy.json plugins.*.allinoneReason, AC-007-3)."""
    ps = tax.get("plugins", {}) if isinstance(tax, dict) else {}
    return sorted(p for p, v in ps.items() if isinstance(v, dict) and v.get("allinone") is False
                  and v.get("allinoneReason"))


def check_install(ctx):
    out = []
    lines = _lines(ctx.text(README))
    rows = [(cells, lines[i]) for t in md_tables(lines) for i, cells in t["rows"]]
    for p in outside_plugins(ctx.tax):
        cmd = f"claude plugin install {p}@act"
        hit = [line for cells, line in rows if cmd in plain(line)]
        if not hit:
            out.append(ct.error("install-row", f"README install table has no row with `{cmd}`"))
            continue
        line = plain(hit[0])
        if NOT_INCLUDED not in line:
            out.append(ct.error("install-reason", f"{p} row lacks '{NOT_INCLUDED}'"))
        rest = line.replace(cmd, "").replace(NOT_INCLUDED, "")
        rest = re.sub(r"[|\s`*.,()\-]", "", rest.replace(p, ""))
        if len(rest) < 10:
            out.append(ct.error("install-reason", f"{p} row has no reason"))
        if p == "runguard" and not P3_SENTENCE_RE.search(line):
            out.append(ct.error("install-p3", "runguard row lacks the Phase 3 AC-052-3 reach sentence"))
    return out


def breaking_present(ctx):
    sec = ctx.changelog_ga()
    return sec is not None and any(BREAKING in l for l in sec)


def check_breaking(ctx):
    want = taxcheck_stage.expect_for("tax.docs.changelog.breaking", ctx.stage)
    got = breaking_present(ctx)
    if want and not got:
        return [ct.error("changelog-breaking", f"CHANGELOG ## [{GA_VERSION}] has no '{BREAKING}' paragraph")]
    if got and not want:
        return [ct.error("changelog-early", f"CHANGELOG ## [{GA_VERSION}] breaking paragraph before B5 ({ctx.stage})")]
    return []


def changelog_breaking(root=None, stage=None):
    """tax.docs.changelog.breaking (stage dependent): presence of the 3.0.0 breaking paragraph = EXPECT_BY_STAGE."""
    rt = Path(root) if root else ROOT
    st = stage or taxcheck_stage.read_stage(rt)
    ctx = Ctx(rt, rt / DATA_DIR, st)
    want = taxcheck_stage.expect_for("tax.docs.changelog.breaking", st)
    got = breaking_present(ctx)
    return {"ok": got == want, "stage": st, "expected": want, "actual": got}


def _removal_versions(lines, plugin=None):
    vs = set()
    for l in lines:
        if REMOVE_RE.search(l) and (plugin is None or plugin in l):
            vs |= {".".join(m) for m in VERSION_RE.findall(l)}
    return vs


def _removein_verdict(where, plugin, versions, value):
    if not versions:
        return [ct.error("removein-missing", f"{where} states no removal version for {plugin}")]
    vt = version_tuple(value)
    later = sorted(v for v in versions if v != value and version_tuple(v) >= vt)
    if value not in versions or later:
        return [ct.error("removein-diff", f"{where} {plugin} {','.join(sorted(versions))} != taxonomy.json {value}")]
    return []


def check_removein(ctx):
    out = []
    dep = ctx.json_opt(ctx.root / DEPRECATED)
    market = {e.get("name"): e for e in ctx.market.get("plugins", []) if isinstance(e, dict)}
    for p in ctx.shells:
        value = (ctx.tax["deprecated"][p] or {}).get("removeIn")
        if not isinstance(value, str) or not version_tuple(value):
            out.append(ct.error("removein-missing", f"taxonomy.json deprecated.{p}.removeIn is not a version"))
            continue
        sec = ctx.changelog_ga()
        if sec is None:
            out.append(ct.error("removein-missing", f"CHANGELOG has no ## [{GA_VERSION}] section"))
        else:
            out += _removein_verdict("CHANGELOG", p, _removal_versions(sec, p), value)
        readme = ctx.text(f"plugins/{p}/README.md")
        if readme is None:
            out.append(ct.error("removein-missing", f"plugins/{p}/README.md is missing"))
        else:
            out += _removein_verdict("shell README", p, _removal_versions(_lines(readme)), value)
        ent = next((e for e in (dep or {}).get("plugins", []) if isinstance(e, dict) and e.get("name") == p), None)
        if ent is None:
            out.append(ct.error("removein-missing", f"deprecated-plugins.json has no {p} entry"))
        elif ent.get("removeIn") != value:
            out.append(ct.error("removein-diff", f"deprecated-plugins.json {p} {ent.get('removeIn')} != {value}"))
        desc = str((market.get(p) or {}).get("description", ""))
        out += _removein_verdict("marketplace", p, _removal_versions([desc]), value)
    return out


def rollback_docs(ctx):
    """[(name, command lines or None)] of the three rollback documents (design 7.5)."""
    docs = []
    mig = ctx.text(MIGRATION)
    docs.append(("MIGRATION-3.0.md", None if mig is None else rollback_region(_lines(mig))))
    sec = ctx.changelog_ga()
    docs.append(("CHANGELOG", None if sec is None else rollback_region(sec)))
    for p in ctx.shells:
        t = ctx.text(f"plugins/{p}/README.md")
        docs.append((f"{p} README", None if t is None else rollback_region(_lines(t))))
    return [(n, None if region is None else command_lines(region)) for n, region in docs]


def check_rollback(ctx):
    out = []
    docs = rollback_docs(ctx)
    for name, cmds in docs:
        if not cmds:
            out.append(ct.error("rollback-missing", f"{name} has no rollback commands"))
    base = docs[0][1]
    if base:
        for name, cmds in docs[1:]:
            if cmds and cmds != base:
                miss = [c for c in base if c not in cmds]
                extra = [c for c in cmds if c not in base]
                what = f"missing {miss} extra {extra}" if miss or extra else "order differs"
                out.append(ct.error("rollback-diff", f"{name} vs MIGRATION-3.0.md: {what}"))
    mig = ctx.text(MIGRATION)
    if mig is not None:
        for code, rx in ROLLBACK_PHRASES:
            if not rx.search(mig):
                out.append(ct.error("rollback-phrase", f"MIGRATION-3.0.md lacks the {code} rule (D-T-P7)"))
    return out


def check_lastga(ctx):
    out = []
    tag = ctx.tax.get("lastGaTag2x")
    if not isinstance(tag, str) or not tag:
        return [ct.error("lastga-tag", "taxonomy.json has no lastGaTag2x")]
    p = subprocess.run(["git", "-C", str(ctx.root), "tag", "-l", tag], capture_output=True)
    got = [l for l in p.stdout.decode("utf-8", "replace").splitlines() if l.strip()]
    if p.returncode != 0 or got != [tag]:
        out.append(ct.error("lastga-tag", f"git tag -l {tag} gave {len(got)} lines"))
    for name, cmds in rollback_docs(ctx):
        tags = sorted({m.group(1) for c in cmds or [] for rx in TAG_RES for m in rx.finditer(c)})
        if tags != [tag]:
            out.append(ct.error("lastga-doc", f"{name} pins {','.join(tags) or 'no tag'} != {tag}"))
    return out


def sdlc_partial_dests(rows, source="sdlc"):
    return sorted({r["proposed"] for r in rows if r.get("current") == source and r.get("proposed") != source
                   and r.get("kind") in tm.ELEMENT_LETTERS})


def check_s2branch(ctx):
    spikes = ctx.json_opt(ctx.data / "spikes.json")
    verdict = ((spikes or {}).get("S-2") or {}).get("verdict")
    if verdict not in ("pass", "fail"):
        return [ct.error("s2-notice", f"spikes.json S-2 verdict {verdict!r} is not pass|fail")]
    want = "required" if verdict == "fail" else "advisory"
    out = []
    dep = ctx.json_opt(ctx.root / DEPRECATED) or {}
    ent = next((e for e in dep.get("partial", []) if isinstance(e, dict) and e.get("from") == "sdlc"), None)
    if ent is None or ent.get("notice") != want:
        out.append(ct.error("s2-notice", f"deprecated-plugins.json sdlc partial notice "
                                         f"{(ent or {}).get('notice')!r} != {want!r} (S-2 {verdict})"))
    if verdict == "fail":
        sec = "\n".join(ctx.changelog_ga() or [])
        miss = [d for d in sdlc_partial_dests(ctx.rows) if f"claude plugin install {d}@act" not in sec]
        if miss:
            out.append(ct.error("s2-commands", f"CHANGELOG {GA_VERSION} lacks install commands for {','.join(miss)}"))
    return out


def measured(ctx):
    """{plugin: always-on tokens} from cost-measured.json (plugins.<p> is a number or an object with alwaysOn|tokens|
    measured|value). None when the file is missing."""
    data = ctx.json_opt(ctx.data / "cost-measured.json")
    if not isinstance(data, dict):
        return None
    out = {}
    for p, v in (data.get("plugins") or {}).items():
        if isinstance(v, dict):
            v = next((v[k] for k in ("alwaysOn", "tokens", "measured", "value") if isinstance(v.get(k), int)), None)
        if isinstance(v, int) and not isinstance(v, bool):
            out[p] = v
    return out


def shell_deps(rows, shell):
    return sorted({r["proposed"] for r in rows if r.get("current") == shell and r.get("proposed") != shell})


def _sum_or_error(m, names, code, what):
    miss = [n for n in names if n not in m]
    if miss:
        return None, [ct.error(code, f"{what}: cost-measured.json lacks {','.join(miss)}")]
    return sum(m[n] for n in names), []


def check_shellcost(ctx):
    m = measured(ctx)
    if m is None:
        return [ct.error("cost-missing", "docs/taxonomy/cost-measured.json is missing")]
    out = []
    for s in ctx.shells:
        total, errs = _sum_or_error(m, [s] + shell_deps(ctx.rows, s), "shellcost", f"{s} update cost")
        out += errs
        if total is None:
            continue
        rx = number_re(total)
        if not rx.search(ctx.text(README) or ""):
            out.append(ct.error("shellcost", f"README lacks the {s} update cost {total}"))
        if not rx.search("\n".join(ctx.changelog_ga() or [])):
            out.append(ct.error("shellcost", f"CHANGELOG {GA_VERSION} lacks the {s} update cost {total}"))
    return out


def check_sdlccost(ctx):
    m = measured(ctx)
    if m is None:
        return [ct.error("cost-missing", "docs/taxonomy/cost-measured.json is missing")]
    pj = ctx.json_opt(ctx.root / "plugins" / "sdlc" / ".claude-plugin" / "plugin.json") or {}
    opt = [d if isinstance(d, str) else d.get("name") for d in pj.get("optionalDependencies", [])]
    names = ["sdlc"] + sorted(n for n in opt if isinstance(n, str) and "@" not in n and n in ctx.counts)
    total, out = _sum_or_error(m, names, "sdlccost", "sdlc standalone cost")
    if total is not None and not number_re(total).search(ctx.text(README) or ""):
        out.append(ct.error("sdlccost", f"README lacks the sdlc standalone cost {total}"))
    return out


def check_costrow(ctx):
    m = measured(ctx)
    if m is None:
        return [ct.error("cost-missing", "docs/taxonomy/cost-measured.json is missing")]
    table = _roles_table(ctx)
    if not table or not table[0]:
        return [ct.error("costrow", "README has no <!-- gen:roles --> table")]
    hdr = [plain(c) for c in table[0]]
    if COL_TOKENS not in hdr or COL_PLUGIN not in hdr:
        return [ct.error("costrow", "roles table lacks the plugin or always-on tokens column")]
    ip, it = hdr.index(COL_PLUGIN), hdr.index(COL_TOKENS)
    out = []
    for cells in table[1]:
        if len(cells) <= max(ip, it):
            continue
        p = plain(cells[ip])
        if p in m and first_int(cells[it]) != m[p]:
            out.append(ct.error("costrow", f"roles {p} tokens {first_int(cells[it])} != measured {m[p]}"))
    return out


def check_trim(ctx):
    lines = _lines(ctx.text(README))
    flags = fenced_flags(lines)
    heads = find_headings(lines, flags, TRIM_RE)
    if not heads:
        return [ct.error("trim", "README has no trim section")]
    sec = md_section(lines, flags, heads[0])
    out = []
    firsts = {plain(cells[0]) for t in md_tables(sec) for _, cells in t["rows"] if cells}
    for p in ("lang-toolkit", "agentic"):
        if p not in firsts:
            out.append(ct.error("trim", f"trim table has no {p} row"))
    text = "\n".join(sec)
    for s in ctx.shells:
        if f"claude plugin uninstall {s}@act" not in text:
            out.append(ct.error("trim", f"trim section lacks `claude plugin uninstall {s}@act`"))
    return out


DOCS_RUNNERS = {"counts": check_counts, "roles": check_roles, "install": check_install, "breaking": check_breaking,
                "removein": check_removein, "rollback": check_rollback, "lastga": check_lastga,
                "s2branch": check_s2branch, "shellcost": check_shellcost, "sdlccost": check_sdlccost,
                "costrow": check_costrow, "trim": check_trim}


def docs(ctx, only=(), skip=()):
    out = []
    si = taxcheck_stage.bundle_index(ctx.stage)
    for n in DOCS_CHECKS:
        if (only and n not in only) or n in skip:
            continue
        first = DOCS_FROM[n]
        if n != "roles" and si < taxcheck_stage.bundle_index(first):
            out.append(ct.info("pending", f"{n} from {first}"))
            continue
        out += DOCS_RUNNERS[n](ctx)
    return out


# ---- anchor --------------------------------------------------------------------------------------------------------

def run_anchor(root, file, write):
    out = []
    values = {}
    for aid, (p, h, e) in sorted(ANCHORS.items()):
        try:
            values[aid] = anchor_sha(Path(root) / p, h, e)
            out.append(ct.info("anchor", f"{aid} {values[aid]}"))
        except AnchorError as ex:
            out.append(ct.error("anchor-missing", f"{aid} {ex}"))
    path = Path(file)
    if write:
        if any(f.level == "ERROR" for f in out):
            return out
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"anchors": values, "version": 1}, sort_keys=True, ensure_ascii=False, indent=2) + "\n")
        out.append(ct.info("anchor-written", path.name))
        return out
    if path.is_file():
        pinned = (tm.load_json(path) or {}).get("anchors", {})
        for aid in sorted(pinned):
            if aid not in ANCHORS:
                out.append(ct.error("anchor-unknown", f"{aid} is not an anchor of this checker"))
            elif aid in values and pinned[aid] != values[aid]:
                out.append(ct.error("anchor-diff", f"{aid} {values[aid]} != pinned {pinned[aid]}"))
    return out


# ---- CLI -----------------------------------------------------------------------------------------------------------

def _parser(sub):
    ap = argparse.ArgumentParser(prog=f"check_taxonomy.py {sub}")
    ap.add_argument("--root", default=str(ROOT), help="repository root (default: this repository)")
    ap.add_argument("--data", help="directory of taxonomy.json and mapping.json (default: <root>/docs/taxonomy)")
    if sub == "docs":
        ap.add_argument("--stage", help="bundle to judge at (default: docs/taxonomy/stage.json)")
        ap.add_argument("--only", nargs="+", default=[], choices=DOCS_CHECKS, metavar="CHECK")
        ap.add_argument("--skip", nargs="+", default=[], choices=DOCS_CHECKS, metavar="CHECK")
    if sub == "residue":
        ap.add_argument("--bundle", help="only the rows whose destination belongs to this bundle")
    if sub == "attrib":
        g = ap.add_mutually_exclusive_group(required=True)
        g.add_argument("--before", help="git revision before the moves")
        g.add_argument("--before-root", help="directory holding plugins/ as it was before the moves (fixtures)")
    if sub == "anchor":
        ap.add_argument("--file", help=f"pinned anchor values (default: <root>/{ANCHOR_FILE})")
        ap.add_argument("--write", action="store_true", help="store the current values in the file")
    return ap


def _stage(root, given):
    try:
        if given:
            taxcheck_stage.bundle_index(given)
            return given
        return taxcheck_stage.read_stage(root)
    except taxcheck_stage.StageError as e:
        raise ct.UsageError(str(e))


def run(sub, argv):
    args = _parser(sub).parse_args(argv)
    root = Path(args.root)
    data = Path(args.data) if args.data else root / DATA_DIR
    if sub == "docs":
        return docs(Ctx(root, data, _stage(root, args.stage)), args.only, args.skip)
    if sub == "residue":
        if args.bundle:
            _stage(root, args.bundle)
        return run_residue(root, data, args.bundle)
    if sub == "attrib":
        if args.before_root:
            return attrib(Path(args.before_root), root)
        with tempfile.TemporaryDirectory(prefix="taxdocs-") as tmp:
            _extract_plugins(root, args.before, tmp)
            return attrib(Path(tmp), root)
    if sub == "anchor":
        return run_anchor(root, Path(args.file) if args.file else root / ANCHOR_FILE, args.write)
    raise ct.UsageError(f"taxcheck_docs does not handle {sub}")
