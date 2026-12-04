"""Workflow result from a <task-notification> prompt: signal values only, no strings stored (REQ-011, REQ-008).

parse(text)           -> {taskId, toolUseId, status, result: dict | None} or None (not a usable notification)
on_notify(state, x)   -> None; closes the matching launched Workflow unit and records its signals

The notification arrives inline in the UserPromptSubmit prompt (x["noteText"], parsed only, never stored):
  <task-notification> <task-id>T</task-id> <tool-use-id>U</tool-use-id> <status>completed</status>
                      <result>{...returned JSON...}</result> ... </task-notification>
Only the first MAX_BYTES of the prompt are read. The ids must match ID_RE and the status STATUS_RE; the header tags are
looked up outside the <result> body. A result body that is not a JSON object, or that does not close within the first
MAX_BYTES, gives result None.

on_notify (caps WORKFLOW_RESULT_IN_NOTIFICATION must be True): the target is the one unit with kind "workflow",
loopState "launched" and every MATCH_KEYS field equal to the notification (unitId <- toolUseId, taskId <- taskId).
completed + dict result: rg_signals._workflow_signals -> rg_signals.apply_signals, unit done. Any other status: unit
failed with exitReason "workflow_<status>". completed without a usable result: nothing changes (the abandoned rule
closes the unit later). Only bool/int signal values, loopState, endedAt and exitReason are written.

Pure module: no files, time, environment or stdin; everything arrives in x.
Imports only the standard library and rg_events / rg_signals / rg_mask (case p2.hooks.skel.imports).
"""
import json, re

import rg_signals

PREFIX = "<task-notification>"
MAX_BYTES = 65536                  # only the first 64 KiB of the prompt is read
MATCH_KEYS = ("unitId", "taskId")  # both must match the target unit
CAP = "WORKFLOW_RESULT_IN_NOTIFICATION"
ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
STATUS_RE = re.compile(r"^[a-z_]{1,32}$")
COMPLETED = "completed"

# unit field -> parse() field
_NOTE_FIELD = {"unitId": "toolUseId", "taskId": "taskId"}
_RESULT_OPEN, _RESULT_CLOSE = "<result>", "</result>"
_TAGS = (("taskId", "task-id"), ("toolUseId", "tool-use-id"), ("status", "status"))


def _head(text):
    """text cut to its first MAX_BYTES UTF-8 bytes (a split character at the cut is dropped)."""
    raw = text.encode("utf-8", "surrogatepass")
    if len(raw) <= MAX_BYTES:
        return text
    return raw[:MAX_BYTES].decode("utf-8", "ignore")


def _tag(text, name):
    """Stripped body of the first <name>...</name>, or None."""
    m = re.search(r"<" + name + r">([^<]{0,256})</" + name + r">", text)
    return m.group(1).strip() if m else None


def _result(body):
    try:
        d = json.loads(body)
    except (ValueError, RecursionError):
        return None
    return d if isinstance(d, dict) else None


def parse(text):
    """{taskId, toolUseId, status, result: dict | None} or None when text is not a usable notification."""
    if not isinstance(text, str):
        return None
    text = _head(text)
    if not text.lstrip().startswith(PREFIX):
        return None
    result, header = None, text
    start = text.find(_RESULT_OPEN)
    if start >= 0:
        end = text.rfind(_RESULT_CLOSE)
        if end >= start + len(_RESULT_OPEN):
            result = _result(text[start + len(_RESULT_OPEN):end])
            header = text[:start] + text[end + len(_RESULT_CLOSE):]
        else:
            header = text[:start]          # unclosed (cut) result: no result, header tags before it only
    out = {}
    for key, tag in _TAGS:
        v = _tag(header, tag)
        if v is None or not (STATUS_RE if key == "status" else ID_RE).match(v):
            return None
        out[key] = v
    out["result"] = result
    return out


def _target(units, note):
    """The one launched Workflow unit matching note on every MATCH_KEYS field, or None (none or several)."""
    if not isinstance(units, list):
        return None
    found = []
    for u in units:
        if not isinstance(u, dict) or u.get("kind") != "workflow" or u.get("loopState") != "launched":
            continue
        if all(isinstance(u.get(k), str) and u.get(k) == note.get(_NOTE_FIELD.get(k, k)) for k in MATCH_KEYS):
            found.append(u)
    return found[0] if len(found) == 1 else None


def on_notify(state, x):
    caps = x.get("caps") if isinstance(x, dict) else None
    if not isinstance(state, dict) or not isinstance(caps, dict) or caps.get(CAP) is not True:
        return None
    note = parse(x.get("noteText"))
    if note is None:
        return None
    unit = _target(state.get("units"), note)
    if unit is None:
        return None
    now = x.get("now") if isinstance(x.get("now"), str) else None
    if note["status"] == COMPLETED:
        if not isinstance(note["result"], dict):
            return None
        sigs = rg_signals._workflow_signals(note["result"])
        rg_signals.apply_signals(state, sigs, x.get("seq"))
        unit["loopState"], unit["endedAt"], unit["exitReason"] = "done", now, None
    else:
        unit["loopState"], unit["endedAt"], unit["exitReason"] = "failed", now, "workflow_" + note["status"]
    return None
