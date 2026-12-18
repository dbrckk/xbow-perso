from __future__ import annotations

import os
import stat
from pathlib import Path
from typing import Any


def emergency_stop_state() -> dict[str, Any]:
    """Return fail-closed emergency-stop state from a server-side marker file."""
    raw = os.getenv("XBOW_EMERGENCY_STOP_FILE", "").strip()
    if not raw:
        return {"configured": False, "active": False, "reason": "not_configured"}
    path = Path(raw)
    try:
        info = path.lstat()
    except FileNotFoundError:
        try:
            parent_ok = path.parent.is_dir()
        except OSError:
            parent_ok = False
        if not parent_ok:
            return {
                "configured": True,
                "active": True,
                "reason": "marker_parent_missing",
            }
        return {"configured": True, "active": False, "reason": "clear"}
    except OSError:
        return {"configured": True, "active": True, "reason": "marker_probe_failed"}
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
        return {"configured": True, "active": True, "reason": "unsafe_marker_path"}
    return {"configured": True, "active": True, "reason": "marker_present"}


def emergency_stop_active() -> bool:
    return bool(emergency_stop_state()["active"])
