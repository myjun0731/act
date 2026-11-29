#!/usr/bin/env python
"""PostToolUse: auto-format the edited file, but only when the project is set up to use prettier.
- Runs only when a prettier config exists (.prettierrc*, prettier.config.*, or a "prettier" key in
  package.json) and the project has node_modules/prettier; otherwise it is a silent no-op.
- Uses the node_modules/prettier closest to the edited file (works in sub-packages and monorepos
  that differ from the session folder).
- Runs only when both the run folder and the edited file are inside the session workspace and outside
  node_modules (it never runs prettier from someone else's repository or a dependency tree).
- Runs prettier's JS entry point directly with node instead of npx (a .cmd shim), so no shell or
  cmd.exe is involved and characters such as & or | in a file name are not read as commands.
Safety: projects without a prettier config are never touched."""
import sys, json, os, subprocess, shutil

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

EXTS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".json", ".css", ".scss", ".md", ".html", ".vue"}
CFG_NAMES = [".prettierrc", ".prettierrc.json", ".prettierrc.json5", ".prettierrc.yaml", ".prettierrc.yml",
             ".prettierrc.toml", ".prettierrc.js", ".prettierrc.cjs", ".prettierrc.mjs",
             ".prettierrc.ts", ".prettierrc.cts", ".prettierrc.mts",
             "prettier.config.js", "prettier.config.cjs", "prettier.config.mjs",
             "prettier.config.ts", "prettier.config.cts", "prettier.config.mts"]

def _pkg_has_prettier(d):
    try:
        with open(os.path.join(d, "package.json"), encoding="utf-8") as f:
            pkg = json.load(f)
        return isinstance(pkg, dict) and "prettier" in pkg
    except Exception:
        return False

def find_prettier_root(start):
    """Return the closest ancestor directory that has a prettier config (None if there is none)."""
    d = os.path.dirname(os.path.abspath(start))
    for _ in range(25):
        if any(os.path.exists(os.path.join(d, n)) for n in CFG_NAMES) or _pkg_has_prettier(d):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    return None

def install_root(start, fallback):
    """Closest ancestor directory with prettier installed (node_modules/prettier); otherwise the config root."""
    d = os.path.dirname(os.path.abspath(start))
    for _ in range(25):
        if os.path.isdir(os.path.join(d, "node_modules", "prettier")):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    return fallback

def _inside(child, parent):
    try:
        return os.path.commonpath([os.path.normcase(child), os.path.normcase(parent)]) == os.path.normcase(parent)
    except ValueError:  # different drive
        return False

def trusted_run_dir(path, root, workspace):
    """Folder to run prettier in. Its node_modules/prettier code gets executed, so only a folder inside the
    session workspace and outside node_modules (someone else's package tree) is allowed: editing a file in a
    downloaded repository or a dependency must not run the prettier code inside it. None (no formatting)
    when the conditions are not met."""
    ws = os.path.realpath(workspace)
    run_dir = os.path.realpath(install_root(path, root))
    target = os.path.realpath(path)
    for p in (run_dir, target):
        if not _inside(p, ws):
            return None
        rel = os.path.relpath(p, ws)
        if "node_modules" in rel.replace("\\", "/").split("/"):
            return None
    return run_dir

def prettier_entry(run_dir):
    """JS entry point named by the package.json bin of run_dir/node_modules/prettier. None if it points outside the package folder."""
    pkg_dir = os.path.realpath(os.path.join(run_dir, "node_modules", "prettier"))
    try:
        with open(os.path.join(pkg_dir, "package.json"), encoding="utf-8") as f:
            pkg = json.load(f)
    except Exception:
        return None
    b = pkg.get("bin") if isinstance(pkg, dict) else None
    rel = b if isinstance(b, str) else (b.get("prettier") if isinstance(b, dict) else None)
    if not isinstance(rel, str) or not rel:
        return None
    entry = os.path.realpath(os.path.join(pkg_dir, rel))
    if not _inside(entry, pkg_dir) or not os.path.isfile(entry):
        return None
    return entry

def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    if not isinstance(data, dict):
        sys.exit(0)
    ti = data.get("tool_input") or {}
    if not isinstance(ti, dict):
        sys.exit(0)
    path = ti.get("file_path") or ""
    if not isinstance(path, str):
        sys.exit(0)
    if not path or not os.path.isfile(path):
        sys.exit(0)
    if os.path.splitext(path)[1].lower() not in EXTS:
        sys.exit(0)
    root = find_prettier_root(path)
    if not root:
        sys.exit(0)
    run_dir = trusted_run_dir(path, root, data.get("cwd") or os.getcwd())
    if not run_dir:
        sys.exit(0)
    entry = prettier_entry(run_dir)
    node = shutil.which("node")
    if not entry or not node or not node.lower().endswith(("node", "node.exe")):
        sys.exit(0)
    try:
        # Run prettier's entry point directly with node, not through npx (a .cmd shim). On Windows cmd.exe
        # re-parses a .cmd file's arguments, so characters such as & or | in a file name could be injected as
        # commands (the BatBadBut class of bugs).
        subprocess.run([node, entry, "--write", os.path.realpath(path)],
                       cwd=run_dir, capture_output=True, timeout=30, shell=False)
    except Exception:
        pass
    sys.exit(0)

if __name__ == "__main__":
    main()
