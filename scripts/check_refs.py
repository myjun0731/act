#!/usr/bin/env python
"""Plugin name-reference integrity check (refcheck).

Claude Code resolves workflow->leaf (`workflow('ns:name')`), workflow->agent (`agentType:'ns:name'`) and
any-level->skill (`... <Korean 'skill'>` / `... skill` in prompt prose) references only at runtime, after install. This static checker
scans only the local plugins in marketplace.json at install/release time, builds an inventory, extracts the three
reference kinds from workflows/*.js and matches them. Zero dependencies (Python stdlib), no node/install needed, deterministic.

Severity
  ERROR  a literal leaf or agent reference is missing from that plugin's inventory (hard runtime failure) -> exit code 1
  WARN   a prompt skill is in neither the same plugin nor a declared dependency, only in another local plugin
         (undeclared bundle drift; declaring it under dependencies clears the WARN. "apply if available")
  ERROR  a prompt skill exists nowhere (typo) - only when at least one skill in the same reference run resolves, or
         the reference is directly followed by the Korean or English word for 'guidance' (the "X skill guidance" idiom in either language), to suppress false positives
  INFO   near-duplicate skill names (e.g. database-migration vs database-migrations)

The prompt-wording checks (skill references, write requests) are language-agnostic: they catch Korean and English wording.
A regression where translating or rewriting prompts silently disables a check is caught by the --self-test canary.

Usage
  python scripts/check_refs.py                 # text, exit 1 on ERROR
  python scripts/check_refs.py --format json    # JSON output
  python scripts/check_refs.py --strict         # exit 1 on WARN too (for rc/ga)
  python scripts/check_refs.py --self-test      # canary: a temp fixture (English and Korean injections) proves both guards are alive
"""
import argparse, json, re, sys, tempfile
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]


def _read(p):
    try:
        return p.read_text(encoding="utf-8")
    except Exception:
        return ""


def _frontmatter_name(text):
    m = re.match(r"---\s*\n(.*?)\n---", text, re.S)
    if not m:
        return None
    nm = re.search(r"^name:\s*(.+?)\s*$", m.group(1), re.M)
    return nm.group(1).strip().strip("'\"") if nm else None


def _frontmatter_tools(text):
    """The tools list in an agent's frontmatter. None when absent (= all tools)."""
    m = re.match(r"---\s*\n(.*?)\n---", text, re.S)
    if not m:
        return None
    t = re.search(r"^tools:\s*(.+?)\s*$", m.group(1), re.M)
    if not t:
        return None
    raw = t.group(1).strip().strip("[]")
    return {x.strip().strip("'\"") for x in raw.split(",") if x.strip()}


# Wording by which a prompt asks to write a file (needs a write tool). Guards against the 0.4.0 defect (design.js writer = architect).
# Language-agnostic: catches both Korean and English wording (so translating a prompt does not switch the guard off).
# English is caught only when the destination is a file/path - prose like "write a Markdown report" (returned in the body) is not a write request.
_WRITE_KO = [
    r"에\s*쓰고", r"에\s*써라", r"파일로\s*작성", r"파일을\s*작성", r"파일에\s*기록", r"저장하라",
    r"에도\s*저장", r"(?:에|로)\s*저장", r"로\s*복사하라", r"덮어쓰기",
]
_WRITE_EN = [
    # write/save/copy/append … to|into|in|as [the] [test] file|path|disk|directory|folder
    r"\b(?:write|save|copy|dump|export|store|append)\b[^.\n]{0,80}?\b(?:to|into|in|as)\s+(?:the\s+|a\s+|this\s+)?(?:[\w-]+\s+)?(?:file|path|disk|directory|folder)\b",
    # write/save/copy/append … to ${PATH}
    r"\b(?:write|save|copy|store|append)\b[^.\n]{0,80}?\b(?:to|into|in|as)\s+[`'\"]?\$\{",
    # write/save/copy/append … to|into|in|as <literal path with an extension> (docs/ARCH.md, 01-analysis.md)
    r"\b(?:write|save|copy|store|append)\b[^.\n]{0,80}?\b(?:to|into|in|as)\s+[`'\"]?(?:\.{0,2}/)?[\w-]+(?:/[\w.-]+)*\.(?:md|json|txt|ya?ml|csv|html?|xml|sql|js|ts|py|java|kt|go|rs)\b",
    # Write ${OUT} … / overwrite ${X}
    r"\b(?:write|save|create|overwrite|append)\s+[`'\"]?\$\{",
    r"\bcreate\s+(?:the|a|this)\s+(?:[\w-]+\s+)?file\b",
    r"\boverwrite\b",
]
WRITE_INTENT = re.compile("|".join(_WRITE_KO + _WRITE_EN), re.I)
# Negation or explanation before an English write phrase ("Do not overwrite", "never write ...", "how to write to a file") is not a write request.
# It counts only when it is directly before the phrase in the same clause (after the last . ; ! ? or newline). Only 'allowed/permitted/
# supposed/required to', at most one word, and 'or/nor' may sit between ("Do not modify or overwrite", "are not allowed
# to write", "no need to save", "rather than write", "instead of saving"). When another verb is negated, as in "Do not stop and write ...",
# it is still caught as a write request. Limitation: when negation and verb are further apart, as in "Do not under any circumstances write ...",
# "Never, ever write ...", it is not treated as negated (it stays an ERROR).
_NEGATED = re.compile(
    r"(?:\b(?:do|does|did|must|should|shall|will|can|may|need|is|are|was|were)\s+not"
    r"|\b(?:don't|doesn't|mustn't|shouldn't|won't|can't|cannot|never|isn't|aren't|wasn't|weren't)"
    r"|\bhow\s+to|\bno\s+need\s+to|\brather\s+than|\binstead\s+of)"
    r"(?:\s+(?:allowed|permitted|supposed|required)\s+to)?(?:\s+\w+)?(?:\s+(?:or|nor))?\s+$", re.I)


def _write_intent(prose):
    """The first write-request match that is not in a negation/explanation context (None if none).
    finditer does not overlap, so a negated match would swallow a real write request later in the same sentence
    ("Do not write anything else; save the result to docs/ARCH.md"). It searches again from the position after each match start."""
    pos = 0
    while (m := WRITE_INTENT.search(prose, pos)):
        clause = re.split(r"[.;!?\n]", prose[:m.start()])[-1]
        if not _NEGATED.search(clause):
            return m
        pos = m.start() + 1
    return None


def _prose(text):
    """Replace string escapes in JS source (backslash + n, t, r) with spaces, so a word glued right after a backslash-n
    in a prompt, such as 'Write ...', does not lose its word boundary and slip past the wording checks."""
    return re.sub(r"\\[ntr]", " ", text)
WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit", "Bash"}


def _agent_type_windows(text):
    """Return each agentType:'ns:name' literal with the span from the preceding agent( up to agentType (= the prompt).
    A span is used instead of bracket parsing because of nested template literals (when the prompt is a variable its definition is not seen - heuristic)."""
    code = _strip_js_comments(text)
    out = []
    for m in re.finditer(r"agentType:\s*['\"]([^'\"]+)['\"]", code):
        start = code.rfind("agent(", 0, m.start())
        out.append((m.group(1), code[start if start >= 0 else m.start():m.start()]))
    return out


# Prompt skill reference: '<kebab token run>' + the Korean word for 'skill', or '<kebab token run> skill(s)' (English).
# Run separators: '·' (Korean convention) and the English list separators ', ' / ' and ' / ' or ' / ', and '.
# Tokens may be wrapped in backticks or quotes (`x` skill, 'x' + Korean 'skill'); the English keyword also matches capitalised Skill.
_SKILL_TOKEN = r"[`'\"]?[a-z0-9][a-z0-9-]*[`'\"]?"
_SKILL_SEP = r"\s*·\s*|\s*,\s*(?:(?:and|or)\s+)?|\s+(?:and|or)\s+"
SKILL_REF = re.compile(
    rf"(?<![A-Za-z0-9_'’-])({_SKILL_TOKEN}(?:(?:{_SKILL_SEP}){_SKILL_TOKEN})*)(?:\s*스킬|\s+[Ss]kills?\b)(\s*(?:지침|[Gg]uidance\b))?")


def _skill_runs(text, known):
    """Extract skill reference runs from a prompt as (token list, idiom flag). known = set of resolvable skill names.
    Idiom flag = followed by the Korean or English word for 'guidance', i.e. the "X skill guidance" form in either language.
    Tokens joined by '·' are all treated as skills (Korean convention, existing behaviour). Earlier tokens joined by English
    list separators (, / and / or) count as skills only when they contain a hyphen or are known; otherwise the run is cut there
    (e.g. 'data' in "data, and mysql-patterns skill" is prose). The token right before the 'skill' keyword (Korean or English) is always included."""
    runs = []
    for m in SKILL_REF.finditer(text):
        parts = re.split(rf"({_SKILL_SEP})", m.group(1))
        toks, seps = [t.strip("`'\"") for t in parts[0::2]], parts[1::2]
        keep = [toks[-1]]
        for i in range(len(toks) - 2, -1, -1):
            t, sep = toks[i], seps[i]
            if "·" in sep or "-" in t or t in known:
                keep.append(t)
            else:
                break
        runs.append((list(reversed(keep)), bool(m.group(2))))
    return runs


def _meta_name(text):
    m = re.search(r"export\s+const\s+meta\s*=\s*\{", text)
    if not m:
        return None
    nm = re.search(r"name:\s*['\"]([^'\"]+)['\"]", text[m.end():])
    return nm.group(1) if nm else None


def build_inventory(root):
    """Inventory only the local (source='./...') plugins of marketplace.json."""
    mkt = json.loads((root / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    plugins = {}
    skills_global = {}  # skill name -> set(plugin)
    for e in mkt.get("plugins", []):
        src = e.get("source")
        if not (isinstance(src, str) and src.startswith("./")):
            continue  # external (github/git-subdir) plugins are out of scope
        pdir = (root / src).resolve()
        pj_path = pdir / ".claude-plugin" / "plugin.json"
        if not pj_path.exists():
            continue
        pj = json.loads(pj_path.read_text(encoding="utf-8"))
        name = pj.get("name") or e.get("name")
        deps = set()  # declared local dependency plugins (bare names in the same marketplace, or objects with no marketplace)
        for d in (pj.get("dependencies") or []):
            if isinstance(d, str):
                deps.add(d)
            elif isinstance(d, dict) and not d.get("marketplace") and d.get("name"):
                deps.add(d["name"])
        inv = {"workflows": set(), "agents": set(), "agent_tools": {}, "skills": set(), "orchestrators": set(), "dir": pdir, "deps": deps}
        wf_dir = pdir / "workflows"
        if wf_dir.is_dir():
            for f in wf_dir.glob("*.js"):
                txt = _read(f)
                n = _meta_name(txt)
                if n:
                    inv["workflows"].add(n)
                    if re.search(r"\bworkflow\(", _strip_js_comments(txt)):  # a file that *calls* workflow() is an orchestrator. Comments are stripped first so a workflow( inside a comment is not a false hit (calling it as a child is a two-level nesting throw)
                        inv["orchestrators"].add(n)
        ag_dir = pdir / "agents"
        if ag_dir.is_dir():
            for f in ag_dir.glob("*.md"):
                atxt = _read(f)
                n = _frontmatter_name(atxt) or f.stem
                inv["agents"].add(n)
                inv["agent_tools"][n] = _frontmatter_tools(atxt)
        sk_dir = pdir / "skills"
        if sk_dir.is_dir():
            for d in sk_dir.iterdir():
                if d.is_dir() and (d / "SKILL.md").exists():
                    inv["skills"].add(d.name)
                    skills_global.setdefault(d.name, set()).add(name)
        plugins[name] = inv
    return plugins, skills_global


def _strip_js_comments(text):
    """Strip comments (block /* */ and line //) from JS source. Used when detecting orchestrators so that
    'workflow(' written in a comment or string is not mistaken for a real call (removing it is harmless when it is not a call).
    // and /* inside string literals ('...' "..." `...`, including nested ${...} in templates) are not comments - comments are
    removed only outside strings, so a URL (https://...) in a prompt does not cut off a write request or agentType after it."""
    out, i, n = [], 0, len(text)
    quote, depth = None, []   # quote: open string quote char, depth: open { count per template ${...}
    while i < n:
        c = text[i]
        if quote:
            if c == "\\" and i + 1 < n:
                out.append(text[i:i + 2]); i += 2; continue
            if quote == "`" and text.startswith("${", i):
                out.append("${"); i += 2; depth.append(0); quote = None; continue
            if c == quote or (c == "\n" and quote != "`"):
                quote = None
            out.append(c); i += 1; continue
        if text.startswith("/*", i):                     # block comment
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2; continue
        if text.startswith("//", i):                     # line comment
            j = text.find("\n", i)
            i = n if j < 0 else j; continue
        if c in "'\"`":
            quote = c
        elif depth and c == "{":
            depth[-1] += 1
        elif depth and c == "}":
            if depth[-1] == 0:                           # ${...} closed -> back in the template string
                depth.pop(); quote = "`"
            else:
                depth[-1] -= 1
        out.append(c); i += 1
    return "".join(out)


def _plain_string_arrays(text):
    """Collect the elements of plain string-array literals in a file (LEAVES etc.)."""
    out = []
    for m in re.finditer(r"=\s*\[\s*((?:['\"][a-z0-9][a-z0-9-]*['\"]\s*,?\s*)+)\]", text):
        out += re.findall(r"['\"]([a-z0-9][a-z0-9-]*)['\"]", m.group(1))
    return out


def extract_and_check(root, plugins, skills_global):
    findings = []

    def add(sev, kind, ref, file, detail):
        findings.append({"severity": sev, "kind": kind, "ref": ref, "file": file, "detail": detail})

    for pname, inv in plugins.items():
        wf_dir = inv["dir"] / "workflows"
        if not wf_dir.is_dir():
            continue
        for f in sorted(wf_dir.glob("*.js")):
            text = _read(f)
            rel = f.relative_to(root).as_posix()

            # 1) literal workflow('ns:name') - unresolved is an ERROR
            lit_wf = set(re.findall(r"workflow\(\s*['\"]([^'\"]+)['\"]", text))
            # template workflow(`ns:${...}`) -> combine ns with the plain string-array elements in the same file (cross product, an "estimate").
            # With several ns templates in one file the cross products mix, so unresolved template estimates are not ERRORs;
            # only "orchestrator two-level nesting among the references that resolve" is caught (only literals are strict).
            tmpl_wf = set()
            for ns in set(re.findall(r"workflow\(\s*`([a-z0-9-]+):\$\{", text)):
                for elem in _plain_string_arrays(text):
                    tmpl_wf.add(f"{ns}:{elem}")

            def _chk_wf(ref, strict):
                ns, _, nm = ref.partition(":")
                if ns not in plugins:
                    if strict:
                        add("ERROR", "workflow", ref, rel, f"워크플로 참조 '{ref}' — 알 수 없는 플러그인 '{ns}'")
                    return
                if nm not in plugins[ns]["workflows"]:
                    if strict:
                        add("ERROR", "workflow", ref, rel, f"워크플로 참조 '{ref}' — '{ns}'에 워크플로 '{nm}' 없음")
                    return
                if nm in plugins[ns].get("orchestrators", set()):
                    add("ERROR", "workflow", ref, rel,
                        f"워크플로 참조 '{ref}' — 대상이 오케스트레이터(workflow() 호출)라 workflow()로 부르면 워크플로→워크플로(workflow-to-workflow) 2단 중첩(런타임 throw). 리프만 호출하라. 이 규칙은 워크플로 중첩에만 적용되며 서브에이전트 Agent 중첩은 CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH 이내에서 허용된다(docs/prd-ecosystem/LAYERING.md)")

            for ref in sorted(lit_wf):
                _chk_wf(ref, True)
            for ref in sorted(tmpl_wf - lit_wf):
                _chk_wf(ref, False)

            # 2) agentType: 'ns:name'
            for ref in sorted(set(re.findall(r"agentType:\s*['\"]([^'\"]+)['\"]", text))):
                ns, _, nm = ref.partition(":")
                if ns not in plugins:
                    add("ERROR", "agent", ref, rel, f"agentType '{ref}' — 알 수 없는 플러그인 '{ns}'")
                elif nm not in plugins[ns]["agents"]:
                    add("ERROR", "agent", ref, rel, f"agentType '{ref}' — '{ns}'에 에이전트 '{nm}' 없음")

            # 2.5) write capability: the prompt asks for a file write but the agentType agent's tools have no write tool -> ERROR
            for ref, window in _agent_type_windows(text):
                ns, _, nm = ref.partition(":")
                if ns not in plugins or nm not in plugins[ns]["agents"]:
                    continue  # already an ERROR in 2) above
                tools = plugins[ns]["agent_tools"].get(nm)
                hit = _write_intent(_prose(window))
                if hit and tools is not None and not (tools & WRITE_TOOLS):
                    add("ERROR", "agent-write", ref, rel,
                        f"agentType '{ref}' — 프롬프트가 파일 쓰기('{hit.group(0)}')를 요구하지만 tools({', '.join(sorted(tools))})에 쓰기 도구가 없음")

            # 3) prompt skills: '<kebab token run>' + Korean 'skill' / '<kebab token run> skill'
            for tokens, guided in _skill_runs(_prose(text), inv["skills"] | set(skills_global)):
                resolved = [t for t in tokens if t in inv["skills"] or t in skills_global]
                if not resolved and not guided:
                    continue  # treated as prose and skipped (false-positive suppression). With the "X skill guidance" idiom a lone typo is still caught
                for t in tokens:
                    if t in inv["skills"]:
                        continue  # same plugin, OK
                    elif t in skills_global:
                        providers = skills_global[t]
                        if providers & inv.get("deps", set()):
                            continue  # provided by a declared dependency plugin -> installed together, not a warning
                        other = ",".join(sorted(providers))
                        add("WARN", "skill", t, rel,
                            f"스킬 '{t}' — '{pname}'에 없고 '{other}'에만 있음(의존성 미선언, 단독 설치 시 누락)")
                    else:
                        add("ERROR", "skill", t, rel, f"스킬 '{t}' — 어느 로컬 플러그인에도 없음(오타 의심)")

    # 4) near-duplicate skill names (singular/plural) - applied to every local plugin, with or without workflows.
    #    (The loop above skips plugins without a workflows directory via continue, so this is a separate loop
    #     to avoid missing singular/plural confusion in the skills of plugins that have no workflows.)
    for pname, inv in plugins.items():
        sk = inv["skills"]
        for s in sorted(sk):
            if s + "s" in sk:
                add("INFO", "dup", s, pname, f"유사 스킬명 '{s}' / '{s}s' 공존 — 혼동 주의")

    # remove duplicate findings
    seen, uniq = set(), []
    for fnd in findings:
        key = (fnd["severity"], fnd["kind"], fnd["ref"], fnd["file"])
        if key not in seen:
            seen.add(key)
            uniq.append(fnd)
    return uniq


def check(root=ROOT):
    plugins, skills_global = build_inventory(Path(root))
    return extract_and_check(Path(root), plugins, skills_global)


_SELFTEST_CASES = [
    # (file name, workflow source, expected (severity, kind, ref) or None = there must be no finding)
    # A skill typo is an ERROR only when at least one skill in the same run resolves (false-positive rule) -> real-skill is put in the run.
    ("skill_en.js", "await agent('Apply the real-skill and cannary-skill skill guidance if available.')",
     ("ERROR", "skill", "cannary-skill")),
    ("skill_ko.js", "await agent('있으면 real-skill·cannary-skill 스킬 지침을 적용하라.')",
     ("ERROR", "skill", "cannary-skill")),
    ("skill_lone_en.js", "await agent('Apply the codebase-onbaording skill guidance if available.')",
     ("ERROR", "skill", "codebase-onbaording")),
    ("skill_lone_ko.js", "await agent('codebase-onbaording 스킬 지침이 있으면 적용하라.')",
     ("ERROR", "skill", "codebase-onbaording")),
    ("skill_list_en.js", "await agent('Apply the real-skill, other-skill and typo-skil skill guidance if available.')",
     ("ERROR", "skill", "typo-skil")),
    ("write_en.js", "await agent(`Write the finished document to the file ${p}.`, { agentType: 'canary:reader' })",
     ("ERROR", "agent-write", "canary:reader")),
    ("write_esc_en.js", "await agent(`Review it.\\nWrite ${OUT} as Markdown.`, { agentType: 'canary:reader' })",
     ("ERROR", "agent-write", "canary:reader")),
    ("write_ko.js", "await agent(`완성본을 ${p} 에 파일로 작성하라.`, { agentType: 'canary:reader' })",
     ("ERROR", "agent-write", "canary:reader")),
    ("write_copy_en.js", "await agent(`Copy the content of ${a} verbatim to ${b} (overwrite).`, { agentType: 'canary:reader' })",
     ("ERROR", "agent-write", "canary:reader")),
    ("write_litpath_en.js", "await agent(`Write the result to docs/ARCH.md.`, { agentType: 'canary:reader' })",
     ("ERROR", "agent-write", "canary:reader")),
    ("write_saveas_en.js", "await agent(`Save the analysis as 01-analysis.md in the work folder.`, { agentType: 'canary:reader' })",
     ("ERROR", "agent-write", "canary:reader")),
    ("write_append_en.js", "await agent(`Append the summary to ${p}.`, { agentType: 'canary:reader' })",
     ("ERROR", "agent-write", "canary:reader")),
    ("write_url_en.js", "await agent(`See https://example.com for context. Write the finished document to the file ${p}.`, { agentType: 'canary:reader' })",
     ("ERROR", "agent-write", "canary:reader")),
    ("write_negother_en.js", "await agent(`Do not stop early; write the result to docs/ARCH.md.`, { agentType: 'canary:reader' })",
     ("ERROR", "agent-write", "canary:reader")),
    ("skill_tick_en.js", "await agent('Apply the `codebase-onbaording` Skill guidance if available.')",
     ("ERROR", "skill", "codebase-onbaording")),
    ("skill_dq_en.js", "await agent(`Apply the \"codebase-onbaording\" skill guidance if available.`)",
     ("ERROR", "skill", "codebase-onbaording")),
    # A negated write verb must not swallow a real write request later in the same sentence (re-checked at each match start).
    ("write_negswallow_en.js", "await agent(`Do not write anything else; save the result to docs/ARCH.md.`, { agentType: 'canary:reader' })",
     ("ERROR", "agent-write", "canary:reader")),
    ("write_negswallow2_en.js", "await agent(`Never copy the input verbatim, write the summary to docs/ARCH.md.`, { agentType: 'canary:reader' })",
     ("ERROR", "agent-write", "canary:reader")),
    # when other words follow the negation word, it is not a negation
    ("write_isnot_en.js", "await agent(`The draft is not final, so write the result to docs/ARCH.md.`, { agentType: 'canary:reader' })",
     ("ERROR", "agent-write", "canary:reader")),
    ("write_rather_en.js", "await agent(`Rather than summarizing, write the result to docs/ARCH.md.`, { agentType: 'canary:reader' })",
     ("ERROR", "agent-write", "canary:reader")),
    # negative controls: there must be no false positives
    ("ok_skill.js", "await agent('Apply the real-skill and other-skill skill guidance. Review naming skills and data, and real-skill skill.')", None),
    ("ok_prose.js", "await agent('Write a Markdown report in the user\\'s language. Write from an architect\\'s perspective.', { agentType: 'canary:reader' })", None),
    ("ok_writer.js", "await agent(`Write the finished document to the file ${p}.`, { agentType: 'canary:writer' })", None),
    ("ok_negated.js", "await agent('Do not overwrite anything; report only. Never write to the file ${p}.', { agentType: 'canary:reader' })", None),
    ("ok_howto.js", "await agent('Explain how to write to a file in Java as part of the review.', { agentType: 'canary:reader' })", None),
    ("ok_copy_answer.js", "await agent('Copy the error message into your answer. See https://example.com/a.md for context.', { agentType: 'canary:reader' })", None),
    ("ok_comment.js", "await agent(`Review only.`, // then write the result to docs/ARCH.md\n  { agentType: 'canary:reader' })", None),
    ("ok_neg_or.js", "await agent(`Do not modify or overwrite any file; report only.`, { agentType: 'canary:reader' })", None),
    ("ok_neg_allowed.js", "await agent(`You only read; you are not allowed to write to the file.`, { agentType: 'canary:reader' })", None),
    ("ok_noneed.js", "await agent(`There is no need to save it to a file; return the text.`, { agentType: 'canary:reader' })", None),
    ("ok_rather.js", "await agent(`Rather than write to a file, return the text.`, { agentType: 'canary:reader' })", None),
    ("ok_instead.js", "await agent(`Instead of a copy to the file, return the text as a diff.`, { agentType: 'canary:reader' })", None),
    # the s of a possessive 's is not a skill token
    ("ok_possessive.js", "await agent(`Apply each plugin's skill guidance if available. Apply the reviewer’s skill guidance too.`)", None),
]


def self_test():
    """Canary: inject English and Korean defects into a temp marketplace fixture and check that both guards (skill
    references, write capability) catch them and that the negative controls have no false positives. exit 1 on failure."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / ".claude-plugin").mkdir()
        (root / ".claude-plugin" / "marketplace.json").write_text(
            json.dumps({"name": "canary", "plugins": [{"name": "canary", "source": "./p"}]}), encoding="utf-8", newline="\n")
        p = root / "p"
        (p / ".claude-plugin").mkdir(parents=True)
        (p / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "canary"}), encoding="utf-8", newline="\n")
        (p / "agents").mkdir()
        (p / "agents" / "reader.md").write_text("---\nname: reader\ntools: Read, Grep, Glob\n---\nread-only\n", encoding="utf-8", newline="\n")
        (p / "agents" / "writer.md").write_text("---\nname: writer\ntools: Read, Write\n---\nwriter\n", encoding="utf-8", newline="\n")
        for sk in ("real-skill", "other-skill"):
            (p / "skills" / sk).mkdir(parents=True)
            (p / "skills" / sk / "SKILL.md").write_text(f"---\nname: {sk}\ndescription: x\n---\n", encoding="utf-8", newline="\n")
        (p / "workflows").mkdir()
        for fn, body, _ in _SELFTEST_CASES:
            name = fn[:-3].replace("_", "-")
            (p / "workflows" / fn).write_text(
                f"export const meta = {{ name: '{name}' }}\n{body}\n", encoding="utf-8", newline="\n")
        found = check(root)
    bad = 0
    for fn, _, want in _SELFTEST_CASES:
        rel = f"p/workflows/{fn}"
        got = [(f["severity"], f["kind"], f["ref"]) for f in found if f["file"] == rel and f["severity"] in ("ERROR", "WARN")]
        ok = (want in got) if want else (not got)
        bad += not ok
        print(f"  {'ok ' if ok else 'FAIL'} {fn}: expected {want or 'no finding'}, got {got or 'none'}")
    print(f"[refcheck self-test] {'PASS' if not bad else f'FAIL ({bad})'}")
    return bad == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--format", choices=["text", "json"], default="text")
    ap.add_argument("--strict", action="store_true", help="WARN 도 실패(exit 1)로 취급")
    ap.add_argument("--self-test", action="store_true", help="카나리 픽스처로 언어 무관 가드가 동작하는지 확인")
    a = ap.parse_args()
    if a.self_test:
        sys.exit(0 if self_test() else 1)
    findings = check(ROOT)
    n_err = sum(1 for f in findings if f["severity"] == "ERROR")
    n_warn = sum(1 for f in findings if f["severity"] == "WARN")

    if a.format == "json":
        print(json.dumps(findings, ensure_ascii=False, indent=2))
    else:
        if not findings:
            print("[refcheck] 이름 참조 무결성 OK")
        for f in findings:
            mark = {"ERROR": "✘", "WARN": "!", "INFO": "·"}[f["severity"]]
            print(f"  {mark} [{f['severity']}] {f['file']}: {f['detail']}")
        print(f"[refcheck] ERROR {n_err} · WARN {n_warn} · 총 {len(findings)}")

    fail = n_err > 0 or (a.strict and n_warn > 0)
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
