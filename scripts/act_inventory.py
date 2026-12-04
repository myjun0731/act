#!/usr/bin/env python
"""Element inventory of the act marketplace (taxonomy REQ-001, REQ-038).

Every directory under <root>/plugins/ is scanned with plugins/core/scripts/act_elements.scan_plugin_dir, the only
element enumeration in the repository (AC-028-2). The plugin name is the directory name.

Usage
  python scripts/act_inventory.py                       # json: {"entries": [{kind, plugin, name, path}], "version": 1}
  python scripts/act_inventory.py --format tsv          # plugin<TAB>kind<TAB>name<TAB>path
  python scripts/act_inventory.py --counts              # json: {"counts": [{plugin, kind, count}], "version": 1}
  python scripts/act_inventory.py --counts --format tsv # plugin<TAB>kind<TAB>count, every plugin x every kind (0 included)
  python scripts/act_inventory.py --root DIR            # scan DIR/plugins instead of this repository

Output follows design 2.4: rows sorted by (plugin, kind order, name), JSON with sorted keys and indent 2, UTF-8 without
BOM, LF line ends, no time stamps or absolute paths. Running it twice gives byte-identical output (AC-001-3).
Exit codes: 0 ok, 2 usage or input error (no plugins directory under --root).
"""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins" / "core" / "scripts"))

import act_elements  # noqa: E402


def inventory(root):
    """All entries of all plugins under root/plugins, sorted by act_elements.sort_key."""
    pdir = os.path.join(str(root), "plugins")
    entries = []
    for name in sorted(os.listdir(pdir)):
        full = os.path.join(pdir, name)
        if os.path.isdir(full) and not name.startswith("."):
            entries.extend(act_elements.scan_plugin_dir(full, name))
    entries.sort(key=act_elements.sort_key)
    return entries


def plugin_names(root):
    pdir = os.path.join(str(root), "plugins")
    return sorted(n for n in os.listdir(pdir) if os.path.isdir(os.path.join(pdir, n)) and not n.startswith("."))


def counts(root, entries):
    tally = {}
    for e in entries:
        tally[(e["plugin"], e["kind"])] = tally.get((e["plugin"], e["kind"]), 0) + 1
    return [{"plugin": p, "kind": k, "count": tally.get((p, k), 0)}
            for p in plugin_names(root) for k in act_elements.KIND_ORDER]


def render(root, fmt, want_counts):
    entries = inventory(root)
    if want_counts:
        rows = counts(root, entries)
        if fmt == "tsv":
            return "".join(f"{r['plugin']}\t{r['kind']}\t{r['count']}\n" for r in rows)
        return json.dumps({"counts": rows, "version": 1}, sort_keys=True, ensure_ascii=False, indent=2) + "\n"
    if fmt == "tsv":
        return "".join(f"{e['plugin']}\t{e['kind']}\t{e['name']}\t{e['path']}\n" for e in entries)
    return json.dumps({"entries": entries, "version": 1}, sort_keys=True, ensure_ascii=False, indent=2) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="act element inventory")
    ap.add_argument("--root", default=str(ROOT), help="repository root that holds plugins/ (default: this repository)")
    ap.add_argument("--format", choices=("json", "tsv"), default="json")
    ap.add_argument("--counts", action="store_true", help="(plugin, kind, count) instead of one row per element")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return 0 if e.code == 0 else 2
    if not os.path.isdir(os.path.join(args.root, "plugins")):
        sys.stderr.write(f"act_inventory: no plugins directory under --root {args.root}\n")
        return 2
    out = render(args.root, args.format, args.counts)
    sys.stdout.buffer.write(out.encode("utf-8"))
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
