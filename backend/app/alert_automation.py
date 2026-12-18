from __future__ import annotations

import os
import time
from typing import Any

from .alert_delivery import deliver_alerts
from .metrics import build_operational_metrics
from .operational_alerts import build_operational_alerts

_DEFAULT_INTERVAL_SECONDS = 0
_DEFAULT_COOLDOWN_SECONDS = 900
_MIN_ENABLED_INTERVAL_SECONDS = 30
_MAX_INTERVAL_SECONDS = 3600
_MIN_COOLDOWN_SECONDS = 60
_MAX_COOLDOWN_SECONDS = 86400


def _bounded_env(name: str, default: int, minimum: int, maximum: int) -> int:
    raw = os.getenv(name, str(default)).strip()
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc
    if not minimum <= value <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}")
    return value


def alert_delivery_interval_seconds() -> int:
    value = _bounded_env(
        "XBOW_ALERT_DELIVERY_INTERVAL_SECONDS",
        _DEFAULT_INTERVAL_SECONDS,
        0,
        _MAX_INTERVAL_SECONDS,
    )
    if value != 0 and value < _MIN_ENABLED_INTERVAL_SECONDS:
        raise ValueError(
            "XBOW_ALERT_DELIVERY_INTERVAL_SECONDS must be 0 or between "
            f"{_MIN_ENABLED_INTERVAL_SECONDS} and {_MAX_INTERVAL_SECONDS}"
        )
    return value


def alert_delivery_cooldown_seconds() -> int:
    return _bounded_env(
        "XBOW_ALERT_DELIVERY_COOLDOWN_SECONDS",
        _DEFAULT_COOLDOWN_SECONDS,
        _MIN_COOLDOWN_SECONDS,
        _MAX_COOLDOWN_SECONDS,
    )


def _alert_fingerprint(alerts: dict[str, Any]) -> tuple[tuple[str, str, int, int], ...]:
    items = alerts.get("alerts")
    if not isinstance(items, list):
        return ()
    entries: list[tuple[str, str, int, int]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        try:
            value = int(item.get("value") or 0)
            threshold = int(item.get("threshold") or 0)
        except (TypeError, ValueError):
            continue
        entries.append(
            (
                str(item.get("code") or ""),
                str(item.get("severity") or ""),
                value,
                threshold,
            )
        )
    return tuple(sorted(entries))


def maybe_deliver_operational_alerts(
    queue: Any,
    store: Any,
    state: dict[str, Any],
    *,
    now: float | None = None,
) -> dict[str, Any]:
    """Deliver aggregate alerts on a bounded cadence with in-memory cooldown."""
    current = time.monotonic() if now is None else float(now)
    interval = alert_delivery_interval_seconds()
    if interval == 0:
        return {"checked": False, "delivered": False, "reason": "disabled"}

    last_check = state.get("last_check")
    if last_check is not None and current - float(last_check) < interval:
        return {"checked": False, "delivered": False, "reason": "interval"}
    # Record the attempt before any heavy computation or outbound call so an
    # exception cannot cause a tight retry loop on the next worker cycle.
    state["last_check"] = current

    metrics = build_operational_metrics(queue, store)
    alerts = build_operational_alerts(metrics)
    if alerts.get("status") != "alert":
        state["last_fingerprint"] = None
        return {"checked": True, "delivered": False, "reason": "no active alerts"}

    fingerprint = _alert_fingerprint(alerts)
    cooldown = alert_delivery_cooldown_seconds()
    last_delivery = state.get("last_delivery")
    if (
        state.get("last_fingerprint") == fingerprint
        and last_delivery is not None
        and current - float(last_delivery) < cooldown
    ):
        return {"checked": True, "delivered": False, "reason": "cooldown"}

    result = deliver_alerts(alerts)
    delivered = bool(result.get("delivered"))
    if delivered:
        state["last_fingerprint"] = fingerprint
        state["last_delivery"] = current
    return {"checked": True, "delivered": delivered, "result": result}
