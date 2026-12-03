"""Remember every GPU nvtop2i has recognized: which host, which board, which slot.

One JSON file, $XDG_STATE_HOME/nvtop2i/gpu-inventory.json (NVTOP2I_INVENTORY overrides
the path), one entry per host and card. The monitor calls `record` the first time it
sees a card in a run, so the file has when a card first showed up, when it was last
seen, and what changed in between (a new driver, another slot). Failures to read or
write the file never reach the monitor.
"""

import json
import os
import threading
import time

_LOCK = threading.Lock()
_TRACKED = ("name", "board", "board_subsystem", "pci_bus_id", "uuid", "vbios", "driver", "index")


def inventory_path():
    env = os.environ.get("NVTOP2I_INVENTORY")
    if env:
        return os.path.expanduser(env)
    base = os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state")
    return os.path.join(base, "nvtop2i", "gpu-inventory.json")


def _key(host, gpu):
    ident = gpu.get("uuid") or gpu.get("pci_bus_id")
    return f"{host}/{ident}" if ident else None


def _load(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(path, data):
    os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
    tmp = path + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, sort_keys=True)
        f.write("\n")
    os.replace(tmp, path)


def record(host, gpus, now=None):
    """Add or update the GPUs of one host. Returns [(host, index, "new" | "changed")]."""
    now = time.time() if now is None else now
    events = []
    with _LOCK:
        path = inventory_path()
        data = _load(path)
        for gpu in gpus:
            key = _key(host, gpu)
            if key is None:
                continue
            fresh = {f: gpu.get(f) for f in _TRACKED}
            fresh["memory_total_mb"] = gpu.get("memory_total_mb")
            entry = data.get(key)
            if entry is None:
                data[key] = dict(fresh, host=host, first_seen=now, last_seen=now)
                events.append((host, gpu["index"], "new"))
                continue
            diffs = [{"time": now, "field": f, "old": entry.get(f), "new": fresh[f]}
                     for f in _TRACKED if f != "index" and fresh[f] is not None
                     and entry.get(f) != fresh[f]]
            entry.update({f: v for f, v in fresh.items() if v is not None})
            entry["last_seen"] = now
            if diffs:
                entry.setdefault("changes", []).extend(diffs)
                events.append((host, gpu["index"], "changed"))
        try:
            _save(path, data)
        except OSError:
            return []
    return events
