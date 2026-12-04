#!/usr/bin/env python
"""Taxonomy checker entry point (D-T-20, TASK-B0-12).

The entry point holds only the subcommand -> module table. Each module groups the checks that read the same inputs
(design 1.2) and is imported lazily, so a module that does not exist yet fails only its own subcommands.

  taxcheck_map   verify | ties | preserve | sdlcnames      mapping, oracle, inventory
  taxcheck_meta  meta | versions | roster | hooks           plugin.json, marketplace, roster, versions
  taxcheck_docs  docs | residue | attrib | anchor           Markdown, CHANGELOG, anchors, residue tokens, notices
  taxcheck_cost  cost                                       CLI measurement

Module contract: run(sub: str, argv: list[str]) -> list[Finding]; raise UsageError for a usage or input error.
Finding = (level, code, detail), level ERROR | WARN | INFO.

Output: one line per finding `ERROR <code> <detail>` / `WARN <code> <detail>` / `INFO <code> <detail>`, then the
last line `[taxcheck] <sub> ERROR n WARN m`. Exit 0 pass, 1 check failure (any ERROR), 2 usage or input error.
Usage
  python scripts/check_taxonomy.py <sub> [options]     # python scripts/check_taxonomy.py <sub> -h for the options
Standard library only; every open() uses encoding="utf-8".
"""
import importlib
import sys
from collections import namedtuple
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

SUBCOMMANDS = {
    "verify": "taxcheck_map", "ties": "taxcheck_map", "preserve": "taxcheck_map", "sdlcnames": "taxcheck_map",
    "meta": "taxcheck_meta", "versions": "taxcheck_meta", "roster": "taxcheck_meta", "hooks": "taxcheck_meta",
    "docs": "taxcheck_docs", "residue": "taxcheck_docs", "attrib": "taxcheck_docs", "anchor": "taxcheck_docs",
    "cost": "taxcheck_cost",
}
LEVELS = ("ERROR", "WARN", "INFO")

Finding = namedtuple("Finding", "level code detail")


class UsageError(Exception):
    """Usage or input error: exit 2, never a check verdict."""


def error(code, detail=""):
    return Finding("ERROR", code, detail)


def warn(code, detail=""):
    return Finding("WARN", code, detail)


def info(code, detail=""):
    return Finding("INFO", code, detail)


def render(sub, findings):
    """Output lines and exit code for a finished run (findings keep their order)."""
    lines = []
    for f in findings:
        lines.append(f"{f.level} {f.code} {f.detail}".rstrip())
    n_err = sum(1 for f in findings if f.level == "ERROR")
    n_warn = sum(1 for f in findings if f.level == "WARN")
    lines.append(f"[taxcheck] {sub} ERROR {n_err} WARN {n_warn}")
    return lines, (1 if n_err else 0)


def usage():
    width = max(len(s) for s in SUBCOMMANDS)
    rows = "\n".join(f"  {s.ljust(width)}  {m}" for s, m in SUBCOMMANDS.items())
    return f"usage: check_taxonomy.py <sub> [options]\nsubcommands:\n{rows}\n"


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        sys.stdout.write(usage())
        return 0 if argv else 2
    sub, rest = argv[0], argv[1:]
    if sub not in SUBCOMMANDS:
        sys.stdout.write(f"ERROR usage unknown subcommand {sub}\n" + usage())
        print(f"[taxcheck] {sub} ERROR 1 WARN 0")
        return 2
    # modules `import check_taxonomy` for Finding/UsageError: make that the running module, not a second copy
    sys.modules.setdefault("check_taxonomy", sys.modules[__name__])
    try:
        mod = importlib.import_module(SUBCOMMANDS[sub])
    except ImportError as e:
        print(f"ERROR module-unavailable {SUBCOMMANDS[sub]} ({e})")
        print(f"[taxcheck] {sub} ERROR 1 WARN 0")
        return 2
    try:
        findings = list(mod.run(sub, rest))
    except UsageError as e:
        print(f"ERROR usage {e}")
        print(f"[taxcheck] {sub} ERROR 1 WARN 0")
        return 2
    except SystemExit as e:  # argparse -h / bad option inside the module
        return 0 if e.code in (0, None) else 2
    lines, code = render(sub, findings)
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()
    return code


if __name__ == "__main__":
    sys.exit(main())
