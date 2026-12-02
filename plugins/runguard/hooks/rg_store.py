"""runguard store port: per-session OS lock, commit (state replace -> events append), spill, rotation and retention.

Contract: design 2.16 (rg_store), files 2.4.2, run lifecycle and retention 2.4.3, ADR-002, ADR-011.
- Imports: rg_runs, rg_log only (never the gate). msvcrt/fcntl only inside the os.name branch.
- Lock: byte 0 of the persistent file sessions/<sk>/.lock, non-blocking attempts with 5 ms -> x2 -> 50 ms backoff
  up to store.lockTimeoutMs. os.lseek(fd, 0, 0) before every lock and unlock (msvcrt locks from the file position).
- Inside the session lock: read state -> migrate -> ensure_run -> seq = lastSeq + 1 -> mutate -> meta.writer ->
  state.json.tmp + os.replace -> one os.write append of the event line (plus the derived lines that mutate queued in
  `extra`, act-prd-phase2b D-2b-12). A failed replace keeps the previous state and spills the
  event with seq null; a failed append spills it with the assigned seq; a lock timeout spills to sessions/<sk>/_spill/.
- Never creates the act directory or its marker. Paths that are symbolic links are never written (SymlinkRefused).
- Unexpected errors outside these branches propagate to the caller (the entry point is fail-open).
- update_doc (act-prd-phase2c D-2c-11): documents beside the sessions (DOC_NAMES) under their own <name>.lock,
  read -> pure mutate -> the same atomic replace; it never raises and reports a notice code instead.
"""
import json, os, re, stat, time, datetime, errno

import rg_runs, rg_log, rg_events

LOCK_NAME = ".lock"
STATE_NAME = "state.json"
EVENTS_NAME = "events.jsonl"
ROTATED_NAME = "events.1.jsonl"
SPILL_DIR = "_spill"
SPILL_MAX_BYTES = 1048576
LINE_MAX_BYTES = 4096
EXTRA_MAX_LINES = 4      # derived event lines per commit (D-2b-12); the rest is dropped with one EmitOverflow line
REPLACE_RETRIES = 3
REPLACE_RETRY_SEC = 0.05
BACKOFF_START_SEC = 0.005
BACKOFF_MAX_SEC = 0.05

# Same values as rg_core.DEFAULTS (design 2.5); used only when cfg lacks a key. rg_core is not imported here.
_FALLBACK = {
    ("record", "eventsMaxBytes"): 5242880,
    ("record", "keepRuns"): 20,
    ("record", "keepSessions"): 20,
    ("record", "maxUnits"): 200,
    ("store", "lockTimeoutMs"): 3000,
}
_HOOK_BY_EVENT = {"PostToolUse": "record", "PostToolUseFailure": "record", "SessionStart": "record",
                  "Stop": "breaker", "SubagentStop": "breaker", "UserPromptSubmit": "breaker", "Breaker": "breaker",
                  "StopFailure": "record"}
_SK_RE = re.compile(r"^[0-9a-f]{16}$")
_RUN_RE = re.compile(r"^[0-9a-f]{12}$")
_O_BINARY = getattr(os, "O_BINARY", 0)
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_BUSY_ERRNO = tuple(getattr(errno, n) for n in ("EAGAIN", "EWOULDBLOCK", "EACCES", "EDEADLK", "EDEADLOCK")
                    if hasattr(errno, n))  # contention, not a lock error

if os.name == "nt":
    import msvcrt

    def _try_lock(fd):
        os.lseek(fd, 0, 0)
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)

    def _unlock(fd):
        os.lseek(fd, 0, 0)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
else:
    import fcntl

    def _try_lock(fd):
        os.lseek(fd, 0, 0)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def _unlock(fd):
        os.lseek(fd, 0, 0)
        fcntl.flock(fd, fcntl.LOCK_UN)


class LockTimeout(Exception):
    """The session lock was not acquired within store.lockTimeoutMs."""


CommitResult = dict  # {"runId": str|None, "seq": int|None, "spilled": bool,
#                       "reason": None|"LockTimeout"|"ReplaceFailed"|"AppendFailed"|"UnknownVersion",
#                       "migratedFrom": int|None}  previous schemaVersion when this commit migrated the state


# ---------------------------------------------------------------- small helpers

def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _cfg_int(cfg, section, key):
    sec = cfg.get(section) if isinstance(cfg, dict) else None
    v = sec.get(key) if isinstance(sec, dict) else None
    return v if _is_int(v) else _FALLBACK[(section, key)]


def _is_link(st):
    """Symbolic link, or a Windows symlink/junction reparse point."""
    return stat.S_ISLNK(st.st_mode) or getattr(st, "st_reparse_tag", 0) in (0xA000000C, 0xA0000003)


def _lstat(path):
    try:
        return os.lstat(path)
    except FileNotFoundError:
        return None


def _refuse_link(path):
    """True when path exists and is a symbolic link or not a regular file (never written)."""
    st = _lstat(path)
    return st is not None and (_is_link(st) or not stat.S_ISREG(st.st_mode))


def _real_dir(path):
    st = _lstat(path)
    return st is not None and not _is_link(st) and stat.S_ISDIR(st.st_mode)


def _mkdir(path):
    """Create one directory level; an existing real directory is fine, a link or file is refused."""
    try:
        os.mkdir(path)
    except FileExistsError:
        pass
    if not _real_dir(path):
        raise NotADirectoryError(path)


def _hook(ctx):
    h = ctx.get("hook") if isinstance(ctx, dict) else None
    if h in rg_log.HOOKS:
        return h
    return _HOOK_BY_EVENT.get(ctx.get("event") if isinstance(ctx, dict) else None, "record")


def _epoch(ts):
    if not isinstance(ts, str) or not ts:
        return None
    t = ts.strip()
    if t.endswith(("Z", "z")):
        t = t[:-1] + "+00:00"
    try:
        dt = datetime.datetime.fromisoformat(t)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return dt.timestamp()


def _sort_key(epoch):
    """Fixed-width text so rg_runs.plan_run_retention can sort createdAt values as strings."""
    return "%020.6f" % max(0.0, epoch)


def _read_json(path):
    with open(path, "rb") as f:
        return json.loads(f.read().decode("utf-8"))


def _rmtree(path):
    """Delete a directory tree without following links (shutil is not on the import allow list)."""
    with os.scandir(path) as it:
        entries = [e.name for e in it]
    for name in entries:
        full = os.path.join(path, name)
        st = _lstat(full)
        if st is None:
            continue
        if _is_link(st):
            # Symlink or Windows junction: remove the link itself, never descend into its target.
            try:
                os.unlink(full)
            except OSError:
                os.rmdir(full)  # a directory link / junction on Windows
        elif stat.S_ISDIR(st.st_mode):
            _rmtree(full)
        else:
            os.remove(full)
    os.rmdir(path)


# ---------------------------------------------------------------- public: paths and lock

def session_dir(act_path, session_id):
    """<act>/sessions/<sk>. The caller checks that session_id exists; a missing one raises ValueError."""
    sk = rg_runs.session_key(session_id)
    if sk is None:
        raise ValueError("no session id")
    return os.path.join(act_path, "sessions", sk)


class _Lock(object):
    """Context manager for the 2.4.2 byte lock. __enter__ returns True (held) or False (non-blocking miss)."""

    def __init__(self, lock_path, timeout_ms, blocking):
        self.path = lock_path
        self.timeout = max(0, timeout_ms if _is_int(timeout_ms) else _FALLBACK[("store", "lockTimeoutMs")]) / 1000.0
        self.blocking = blocking
        self.fd = None
        self.held = False

    def _attempt(self):
        try:
            _try_lock(self.fd)
            return True
        except OSError as e:
            if getattr(e, "errno", None) in _BUSY_ERRNO:
                return False
            raise

    def __enter__(self):
        if _refuse_link(self.path):
            raise OSError("lock path is not a regular file: " + self.path)
        self.fd = os.open(self.path, os.O_RDWR | os.O_CREAT | _O_BINARY | _O_NOFOLLOW, 0o644)
        try:
            if self._attempt():
                self.held = True
            elif self.blocking:
                deadline = time.monotonic() + self.timeout
                delay = BACKOFF_START_SEC
                while True:
                    left = deadline - time.monotonic()
                    if left <= 0:
                        raise LockTimeout(self.path)
                    time.sleep(min(delay, left))
                    delay = min(delay * 2, BACKOFF_MAX_SEC)
                    if self._attempt():
                        self.held = True
                        break
        except BaseException:
            self._close()
            raise
        if not self.held:
            self._close()
        return self.held

    def _close(self):
        if self.fd is None:
            return
        try:
            if self.held:
                _unlock(self.fd)
        except OSError:
            pass
        finally:
            self.held = False
            try:
                os.close(self.fd)
            except OSError:
                pass
            self.fd = None

    def __exit__(self, exc_type, exc, tb):
        self._close()
        return False


def lock(lock_path, timeout_ms, blocking=True):
    """OS byte lock on lock_path (2.4.2). blocking=False: one attempt, the context value says whether it is held.
    blocking=True: retries with backoff and raises LockTimeout after timeout_ms."""
    return _Lock(lock_path, timeout_ms, blocking)


# ---------------------------------------------------------------- public: read

def read_state(act_path, session_id):
    """The session's state.json without the lock; None when missing, unreadable or not a JSON object."""
    try:
        path = os.path.join(session_dir(act_path, session_id), STATE_NAME)
        if _refuse_link(path):
            return None
        data = _read_json(path)
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


# ---------------------------------------------------------------- event lines and spill

def _event_line(event):
    """One JSON line (with newline) of at most LINE_MAX_BYTES; the summary is shortened to fit."""
    ev = dict(event)
    data = (json.dumps(ev, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8", "replace")
    if len(data) <= LINE_MAX_BYTES:
        return data
    summary = ev.get("summary") if isinstance(ev.get("summary"), str) else ""
    over = len(data) - LINE_MAX_BYTES
    while summary and over > 0:
        summary = summary[:max(0, len(summary) - max(1, over // 2))]
        ev["summary"] = summary
        data = (json.dumps(ev, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8", "replace")
        over = len(data) - LINE_MAX_BYTES
    if over > 0:
        for k, v in list(ev.items()):
            if isinstance(v, str) and len(v) > 64:
                ev[k] = v[:64]
        data = (json.dumps(ev, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8", "replace")
    return data[:LINE_MAX_BYTES - 1] + b"\n" if len(data) > LINE_MAX_BYTES else data


def _trim_spill_dir(spill_dir):
    """Keep sessions/<sk>/_spill under SPILL_MAX_BYTES by deleting the oldest files."""
    files = []
    for entry in os.scandir(spill_dir):
        if entry.is_file(follow_symlinks=False) and entry.name.endswith(".jsonl"):
            st = entry.stat(follow_symlinks=False)
            files.append((st.st_mtime, entry.name, st.st_size))
    total = sum(f[2] for f in files)
    files.sort()
    for _, name, size in files:
        if total <= SPILL_MAX_BYTES:
            break
        try:
            os.remove(os.path.join(spill_dir, name))
            total -= size
        except OSError:
            pass


def _spill(directory, event, seq, is_session_spill):
    """Write the event as one line of a new spill-<pid>-<ms>.jsonl in directory. Never raises."""
    try:
        _mkdir(directory)
        ev = dict(event)
        ev["seq"] = seq
        ev["spill"] = True
        name = "spill-%d-%d.jsonl" % (os.getpid(), int(time.time() * 1000))
        path = os.path.join(directory, name)
        if _refuse_link(path):
            return False
        with open(path, "ab") as f:
            f.write(_event_line(ev))
        if is_session_spill:
            _trim_spill_dir(directory)
        return True
    except Exception:
        return False


# ---------------------------------------------------------------- state replace, append, rotation

def _write_state(path, state):
    """state.json.tmp + os.replace with PermissionError retries. True on success; the tmp file never stays."""
    tmp = path + ".tmp"
    if _refuse_link(path) or _refuse_link(tmp):
        return False
    data = (json.dumps(state, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8", "replace")
    try:
        with open(tmp, "wb") as f:
            f.write(data)
        for attempt in range(REPLACE_RETRIES + 1):
            try:
                os.replace(tmp, path)
                return True
            except PermissionError:
                if attempt == REPLACE_RETRIES:
                    raise
                time.sleep(REPLACE_RETRY_SEC)
    except OSError:
        pass
    try:
        os.remove(tmp)
    except OSError:
        pass
    return False


def _rotate(run_dir, max_bytes):
    """Before an append: events.jsonl larger than max_bytes becomes events.1.jsonl (the old .1 is deleted)."""
    events = os.path.join(run_dir, EVENTS_NAME)
    st = _lstat(events)
    if st is None or not rg_runs.should_rotate(st.st_size, max_bytes):
        return
    rotated = os.path.join(run_dir, ROTATED_NAME)
    if _refuse_link(rotated):
        return
    if _lstat(rotated) is not None:
        os.remove(rotated)
    os.rename(events, rotated)


def _run_dir(sdir, run_id):
    """sessions/<sk>/runs/<runId>, created level by level (never through a link)."""
    runs = os.path.join(sdir, "runs")
    _mkdir(runs)
    run_dir = os.path.join(runs, run_id)
    _mkdir(run_dir)
    return run_dir


def _spill_in_run(sdir, run_id, event, seq):
    try:
        run_dir = _run_dir(sdir, run_id)
    except OSError:
        return _spill(os.path.join(sdir, SPILL_DIR), event, seq, True)
    return _spill(run_dir, event, seq, False)


def _append(sdir, run_id, events_in, max_bytes):
    """Rotate if needed, then one os.write of all lines (the event and its derived lines). Returns None on success
    or the failure kind."""
    try:
        run_dir = _run_dir(sdir, run_id)
        events = os.path.join(run_dir, EVENTS_NAME)
        if _refuse_link(events):
            return "SymlinkRefused"
        try:
            _rotate(run_dir, max_bytes)
        except OSError:
            pass  # rotation is best effort; the append still goes to events.jsonl
        data = b"".join(_event_line(e) for e in events_in)
        fd = os.open(events, os.O_WRONLY | os.O_APPEND | os.O_CREAT | _O_BINARY | _O_NOFOLLOW, 0o644)
        try:
            n = os.write(fd, data)
        finally:
            os.close(fd)
        return None if n == len(data) else "AppendFailed"
    except OSError:
        return "AppendFailed"


# ---------------------------------------------------------------- retention

def _run_created(run_dir):
    """createdAt of a run directory: ts of its first event (events.1.jsonl first when rotated), else mtime."""
    for name in (ROTATED_NAME, EVENTS_NAME):
        p = os.path.join(run_dir, name)
        try:
            if _refuse_link(p) or _lstat(p) is None:
                continue
            with open(p, "rb") as f:
                first = f.readline(LINE_MAX_BYTES + 1)
            ep = _epoch(json.loads(first.decode("utf-8")).get("ts"))
            if ep is not None:
                return ep
        except (OSError, ValueError, AttributeError):
            continue
    try:
        return os.lstat(run_dir).st_mtime
    except OSError:
        return 0.0


def _retain_runs(sdir, keep, current_id, now):
    runs_dir = os.path.join(sdir, "runs")
    if not _real_dir(runs_dir):
        return
    items = []
    for entry in os.scandir(runs_dir):
        if not _RUN_RE.match(entry.name) or not entry.is_dir(follow_symlinks=False):
            continue
        if entry.name == current_id:
            ep = _epoch(now)
            ep = ep if ep is not None else time.time()
        else:
            ep = _run_created(os.path.join(runs_dir, entry.name))
        items.append((entry.name, _sort_key(ep)))
    for name in rg_runs.plan_run_retention(items, keep):
        if name == current_id:
            continue
        try:
            _rmtree(os.path.join(runs_dir, name))
        except OSError:
            pass


def _retain_sessions(act_path, own_sk, keep, timeout_ms, now):
    """Global lock, one non-blocking attempt (lock order session -> global). Skipped when it is busy."""
    with lock(os.path.join(act_path, LOCK_NAME), timeout_ms, blocking=False) as got:
        if not got:
            return False
        base = os.path.join(act_path, "sessions")
        items = []
        for entry in os.scandir(base):
            if not _SK_RE.match(entry.name) or entry.name == own_sk or not entry.is_dir(follow_symlinks=False):
                continue
            try:
                p = os.path.join(base, entry.name, STATE_NAME)
                if _refuse_link(p):
                    continue
                st = _read_json(p)
                upd = st.get("run", {}).get("updatedAt") if isinstance(st, dict) else None
            except (OSError, ValueError, AttributeError):
                continue  # activity unknown: never deleted
            if isinstance(upd, str):
                items.append((entry.name, upd))
        for sk in rg_runs.plan_session_retention(items, keep, own_sk, now):
            if sk == own_sk or not _SK_RE.match(sk):
                continue
            try:
                _rmtree(os.path.join(base, sk))
            except OSError:
                pass
        return True


# ---------------------------------------------------------------- commit

def commit(act_path, cfg, ctx, event, mutate, now, extra=None):
    """Record one event for ctx["session_id"] (design 2.16). Returns a CommitResult.

    Session lock -> read state, migrate (schemaVersion > rg_runs.SCHEMA_VERSION: nothing written, reason
    UnknownVersion) -> ensure_run (new run: run retention; new session state: session retention attempt) ->
    seq = lastSeq + 1 -> state = mutate(state, seq) -> event["seq"] = seq -> meta.writer -> state replace ->
    events append (rotation) -> unlock.

    extra (D-2b-12): None, or a list the caller passes empty and mutate fills with (action, summary) pairs. Each pair
    becomes a copy of the event with only action and summary replaced, numbered seq + 1, seq + 2, ... after the
    event, in the same lock and the same append; meta.lastSeq is the last number used. At most EXTRA_MAX_LINES pairs
    are written; the rest are dropped with one EmitOverflow log line. Pairs that are not two strings (action may be
    None) are ignored. extra=None writes the same event bytes as before.
    """
    ctx = ctx if isinstance(ctx, dict) else {}
    if not _real_dir(act_path):
        raise FileNotFoundError("act directory missing: %s" % act_path)
    hook = _hook(ctx)
    sdir = session_dir(act_path, ctx.get("session_id"))
    ev = dict(event) if isinstance(event, dict) else {}
    ev.setdefault("v", rg_events.VERSION)
    ev.setdefault("ts", now)
    timeout_ms = _cfg_int(cfg, "store", "lockTimeoutMs")

    _mkdir(os.path.join(act_path, "sessions"))
    _mkdir(sdir)
    held = lock(os.path.join(sdir, LOCK_NAME), timeout_ms)
    try:
        held.__enter__()
    except (LockTimeout, OSError) as e:
        # Timeout, or a lock error that is not contention: same spill path (ADR-002 (3)).
        _spill(os.path.join(sdir, SPILL_DIR), ev, None, True)
        rg_log.error(act_path, hook, "LockTimeout" if isinstance(e, LockTimeout) else type(e).__name__, now)
        return {"runId": None, "seq": None, "spilled": True, "reason": "LockTimeout", "migratedFrom": None}
    try:
        return _commit_locked(act_path, cfg, ctx, ev, mutate, now, sdir, hook, timeout_ms, extra)
    finally:
        held.__exit__(None, None, None)


def _derived(ev, extra, act_path, hook, now):
    """Event copies for the (action, summary) pairs in extra, at most EXTRA_MAX_LINES (overflow: one log line)."""
    if not isinstance(extra, list):
        return []
    pairs = [p for p in extra if isinstance(p, (list, tuple)) and len(p) == 2
             and (p[0] is None or isinstance(p[0], str)) and isinstance(p[1], str)]
    if len(pairs) > EXTRA_MAX_LINES:
        rg_log.error(act_path, hook, "EmitOverflow", now)
        pairs = pairs[:EXTRA_MAX_LINES]
    out = []
    for action, summary in pairs:
        d = dict(ev)
        d["action"] = action
        d["summary"] = summary
        out.append(d)
    return out


def _commit_locked(act_path, cfg, ctx, ev, mutate, now, sdir, hook, timeout_ms, extra=None):
    state_path = os.path.join(sdir, STATE_NAME)
    existed = _lstat(state_path) is not None
    state = None
    migrated_from = None
    if existed and not _refuse_link(state_path):
        try:
            state = _read_json(state_path)
        except (OSError, ValueError):
            state = None
            rg_log.error(act_path, hook, "CorruptState", now)
    if state is not None:
        before = state.get("schemaVersion", 0) if isinstance(state, dict) else None
        try:
            state = rg_runs.migrate(state)
        except ValueError as e:
            if str(e) == "unsupported":
                return {"runId": None, "seq": None, "spilled": False, "reason": "UnknownVersion",
                        "migratedFrom": None}
            state = None
            rg_log.error(act_path, hook, "CorruptState", now)
        else:
            if before != rg_runs.SCHEMA_VERSION:
                migrated_from = before

    old_id = state["run"].get("id") if isinstance(state, dict) and isinstance(state.get("run"), dict) else None
    new_state, closed = rg_runs.ensure_run(state, ctx, now, _cfg_int(cfg, "record", "maxUnits"))
    run_id = new_state["run"]["id"]
    new_run = closed is not None or run_id != old_id

    seq = new_state["meta"]["lastSeq"] + 1
    if mutate is not None:
        out = mutate(new_state, seq)
        new_state = out if isinstance(out, dict) else new_state
    ev["seq"] = seq
    lines = [ev] + _derived(ev, extra, act_path, hook, now)
    for i, d in enumerate(lines[1:], 1):
        d["seq"] = seq + i
    meta = new_state.setdefault("meta", {})
    meta["lastSeq"] = seq + len(lines) - 1
    meta["eventsFile"] = "runs/%s/%s" % (run_id, EVENTS_NAME)
    meta["writer"] = rg_runs.WRITER

    if not _write_state(state_path, new_state):
        rg_log.error(act_path, hook, "SymlinkRefused" if _refuse_link(state_path) else "ReplaceFailed", now)
        for d in lines:
            _spill_in_run(sdir, run_id, d, None)
        return {"runId": run_id, "seq": None, "spilled": True, "reason": "ReplaceFailed", "migratedFrom": None}

    result = {"runId": run_id, "seq": seq, "spilled": False, "reason": None, "migratedFrom": migrated_from}
    failure = _append(sdir, run_id, lines, _cfg_int(cfg, "record", "eventsMaxBytes"))
    if failure is not None:
        rg_log.error(act_path, hook, failure, now)
        for d in lines:
            _spill_in_run(sdir, run_id, d, d["seq"])
        result = {"runId": run_id, "seq": seq, "spilled": True, "reason": "AppendFailed",
                  "migratedFrom": migrated_from}

    if new_run:
        try:
            _retain_runs(sdir, _cfg_int(cfg, "record", "keepRuns"), run_id, now)
        except OSError:
            pass
    if not existed:
        try:
            _retain_sessions(act_path, os.path.basename(sdir), _cfg_int(cfg, "record", "keepSessions"),
                             timeout_ms, now)
        except OSError:
            pass
    return result


# ---------------------------------------------------------------- documents beside the state (act-prd-phase2c D-2c-11)

DOC_NAMES = ("claims.json",)
DOC_LOCK_SUFFIX = ".lock"


def _doc_out(ok, result=None, reset=False, notice=None):
    return {"ok": ok, "result": result, "reset": reset, "notice": notice}


def _read_doc(path, max_bytes):
    """(doc, reset): a missing file is ({}, False); unreadable, oversized, broken or non-object JSON is ({}, True)."""
    if _lstat(path) is None:
        return {}, False
    try:
        with open(path, "rb") as f:
            data = f.read(max_bytes + 1)
        if len(data) > max_bytes:
            return {}, True
        doc = json.loads(data.decode("utf-8"))
    except (OSError, ValueError):
        return {}, True
    return (doc, False) if isinstance(doc, dict) else ({}, True)


def update_doc(act, name, mutate, now, timeout_ms=200, max_bytes=65536):
    """Locked read -> pure mutate -> atomic replace of <act>/<name> (design 2.3(i), D-2c-11). Never raises.

    name must be in DOC_NAMES. The lock is <act>/<name>.lock (OS byte lock, lock()). The act directory is never
    created. A symbolic link (or non-regular file) at the document or its tmp is never read or written. A missing
    document reads as {}; a broken, oversized or non-object one reads as {} with reset True. mutate(doc) returns
    (doc2, result); doc2 must be a JSON object whose serialization is at most max_bytes, else nothing is written.
    The write is _write_state (tmp + os.replace with PermissionError retries).
    Returns {"ok", "result", "reset", "notice"}; notice is "ClaimsLockTimeout" (lock not acquired within timeout_ms),
    "ClaimsWriteFail" (refused link, mutate failure, oversized or failed write), "ClaimsReset" (the document was
    reset and then written) or None. `now` is part of the contract for callers; the document content is mutate's.
    """
    try:
        if name not in DOC_NAMES or not callable(mutate) or not _is_int(max_bytes) or max_bytes < 2:
            return _doc_out(False)
        if not _real_dir(act):
            return _doc_out(False)
        path = os.path.join(act, name)
        try:
            held = lock(path + DOC_LOCK_SUFFIX, timeout_ms)
            held.__enter__()
        except LockTimeout:
            return _doc_out(False, notice="ClaimsLockTimeout")
        except OSError:
            return _doc_out(False, notice="ClaimsWriteFail")
        try:
            return _update_doc_locked(path, mutate, max_bytes)
        finally:
            held.__exit__(None, None, None)
    except Exception:
        return _doc_out(False, notice="ClaimsWriteFail")


def _update_doc_locked(path, mutate, max_bytes):
    if _refuse_link(path) or _refuse_link(path + ".tmp"):
        return _doc_out(False, notice="ClaimsWriteFail")
    doc, reset = _read_doc(path, max_bytes)
    try:
        out = mutate(doc)
        doc2, result = out
    except Exception:
        return _doc_out(False, reset=reset, notice="ClaimsWriteFail")
    if not isinstance(doc2, dict):
        return _doc_out(False, result, reset, "ClaimsWriteFail")
    try:
        size = len((json.dumps(doc2, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8", "replace"))
    except (TypeError, ValueError):
        return _doc_out(False, result, reset, "ClaimsWriteFail")
    if size > max_bytes or not _write_state(path, doc2):
        return _doc_out(False, result, reset, "ClaimsWriteFail")
    return _doc_out(True, result, reset, "ClaimsReset" if reset else None)
