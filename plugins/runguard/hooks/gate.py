"""runguard PreToolUse(Bash|PowerShell) safety gate entry point (design 2.10, 2.16). Fail-closed.

stdin: hook input JSON. stdout: empty, or one PreToolUse permission decision (deny | ask) whose reason is
"[runguard] <rule id> <fixed label>" without any command text. Exit status is always 0.
RUNGUARD=off or RUNGUARD_GATE=off makes the gate a no-op; that switch is read before any runguard module is imported
so a broken install can still be bypassed. Unreadable input, a missing command or any internal error gives G0 deny.
The only file writes are a ConfigWarning line and, when freeze.json cannot be loaded, a FreezeLoad error line through
rg_log (owned act directory only). The hook input cwd, the act directory and freeze.json reach rg_gate as the reserved
cfg_gate keys rg_gate.RUNTIME_KEYS (design D-2c-04).
"""
import json
import os
import sys
import tempfile
import time

G0_REASON = "[runguard] G0 gate internal error; set RUNGUARD_GATE=off and restart to bypass"


def _emit(decision, reason):
    out = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
                                  "permissionDecisionReason": reason}}
    sys.stdout.write(json.dumps(out) + "\n")
    sys.stdout.flush()


def _switched_off(env):
    for name in ("RUNGUARD", "RUNGUARD_GATE"):
        v = env.get(name)
        if isinstance(v, str) and v.strip().lower() == "off":
            return True
    return False


def _default_allow(env):
    """OS temporary directories (design 2.5 gate.allowPaths defaults)."""
    out = []
    tmp = tempfile.gettempdir()
    for p in (tmp, os.path.realpath(tmp), env.get("TMPDIR"), "/tmp", "/private/tmp"):
        if isinstance(p, str) and os.path.isabs(p):
            out.append(p)
            if p.startswith("/var/"):
                out.append("/private" + p)
    seen, uniq = set(), []
    for p in out:
        if p not in seen:
            seen.add(p)
            uniq.append(p)
    return uniq


def _hook_cwd(rg_core, hook_input):
    """The hook input cwd when it is a string of 1-4096 characters without NUL, else None."""
    cwd = rg_core.get_typed(hook_input, "cwd", str)
    if not isinstance(cwd, str) or cwd == "" or len(cwd) > 4096 or "\0" in cwd:
        return None
    return cwd


def _act_rel(act, root):
    """"/"-separated path of the act directory relative to root when it lies strictly below root, else None."""
    try:
        if not isinstance(act, str) or not act or not isinstance(root, str) or not root:
            return None
        a = os.path.normcase(os.path.normpath(act))
        r = os.path.normcase(os.path.normpath(root))
        rel = os.path.relpath(a, r)
    except (ValueError, TypeError, OSError):
        return None
    if rel in (os.curdir, os.pardir) or rel.startswith(os.pardir + os.sep) or os.path.isabs(rel):
        return None
    return rel.replace(os.sep, "/")


def _run(raw):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import rg_core
    import rg_log
    import rg_shparse  # noqa: F401  (imported here so an import failure is a G0 deny)
    import rg_gate

    hook_input = rg_core.parse_stdin(raw)
    tool_input = rg_core.get_typed(hook_input, "tool_input", dict)
    command = rg_core.get_typed(tool_input, "command", str)
    if command is None or command.strip() == "":
        _emit("deny", G0_REASON)
        return
    tool = rg_core.get_typed(hook_input, "tool_name", str) or ""
    shell = "pwsh" if tool.lower() == "powershell" else "bash"

    env = os.environ
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    root = rg_core.project_root(hook_input, env, os.getcwd())
    home = rg_core.home_dir(env)
    act, _warn = rg_core.resolve_act_dir(root, env)
    if rg_core.act_state(act) == "owned":
        cfg, keys, sha = rg_core.load_config(act, env, home)
    else:
        cfg, keys, sha = rg_core.load_config(None)
        act = None
    gate_cfg = dict(cfg.get("gate") or {})
    user_allow = [p for p in (gate_cfg.get("allowPaths") or []) if isinstance(p, str)]
    allow = []
    for p in _default_allow(env) + user_allow:
        # an entry that is root, home or one of their ancestors would widen C2 over C1; drop it
        if rg_gate.classify(p, root, home, []) == "C1":
            if p in user_allow and "gate.allowPaths" not in keys:
                keys = list(keys) + ["gate.allowPaths"]
            continue
        if p not in allow:
            allow.append(p)
    gate_cfg["allowPaths"] = allow
    if keys and act is not None:
        rg_log.config_warn(act, "gate", keys, sha, now)

    # design D-2c-04: runtime facts go in reserved cfg_gate keys (rg_gate.RUNTIME_KEYS), always overwritten after the
    # config merge. RUNGUARD_GATE_CWD=off keeps the root as the base; RUNGUARD_FREEZE=off (or a missing, broken or
    # unreadable freeze.json) leaves freeze None, which only turns G9s off.
    sw = rg_core.switches(env)
    gate_cfg["cwd"] = _hook_cwd(rg_core, hook_input) if sw.get("gatecwd", True) else None
    gate_cfg["act"] = _act_rel(act, root)
    gate_cfg["freeze"] = None
    if act is not None and sw.get("freeze", True):
        try:
            gate_cfg["freeze"] = rg_core.read_freeze(act)
        except Exception:
            gate_cfg["freeze"] = None
            rg_log.error(act, "gate", "FreezeLoad", now)

    res = rg_gate.evaluate(command, shell, root, home, gate_cfg)
    # design D-2b-13: a trusted gate.escalateAskModes raises a G8 ask to deny in the listed permission modes
    # (rg_core drops the key for an untrusted config). Inside the caller's try, so an error is still G0 deny.
    res = rg_gate.escalate(res, rg_core.get_typed(hook_input, "permission_mode", str),
                           gate_cfg.get("escalateAskModes") or [])
    decision, rule = res.get("decision"), res.get("rule")
    if decision not in ("deny", "ask"):
        return
    label = rg_core.TEMPLATES.get(rule) if isinstance(rule, str) else None
    if not label:
        _emit("deny", G0_REASON)
        return
    _emit(decision, "[runguard] %s %s" % (rule, label))


def main():
    try:
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
        if _switched_off(os.environ):
            return 0
        raw = sys.stdin.buffer.read()
        _run(raw)
    except BaseException:
        try:
            _emit("deny", G0_REASON)
        except BaseException:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
