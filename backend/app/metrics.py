from __future__ import annotations

import math
import os
import threading
import time
from collections import Counter
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException, Response

from .api_outbox import outbox_snapshot
from .campaign_audit import verify_campaign_event_chain
from .execution_controls import emergency_stop_state
from .jobqueue import _job_lease_seconds
from .queue_recovery import MAX_RECOVERY_JOBS, analyze_queue_recovery
from .worker_watchdog import build_worker_watchdog

router = APIRouter()


class MetricsCacheConfigError(ValueError):
    pass


_METRICS_CACHE_LOCK = threading.Lock()
_METRICS_CACHE: dict[str, Any] = {"snapshot_at": None, "snapshot": None}


def metrics_cache_seconds() -> int:
    raw = os.getenv("XBOW_METRICS_CACHE_SECONDS", "5").strip()
    try:
        value = int(raw)
    except ValueError as exc:
        raise MetricsCacheConfigError(
            "XBOW_METRICS_CACHE_SECONDS must be an integer"
        ) from exc
    if not 0 <= value <= 60:
        raise MetricsCacheConfigError(
            "XBOW_METRICS_CACHE_SECONDS must be between 0 and 60"
        )
    return value


def operational_metrics_snapshot(
    queue_backend: Any,
    storage_backend: Any,
    *,
    now: float | None = None,
) -> dict[str, Any]:
    """Return the aggregate snapshot using a bounded short-lived TTL cache."""
    ttl = metrics_cache_seconds()
    if ttl == 0:
        return build_operational_metrics(queue_backend, storage_backend)
    current = time.monotonic() if now is None else float(now)
    with _METRICS_CACHE_LOCK:
        snapshot_at = _METRICS_CACHE.get("snapshot_at")
        snapshot = _METRICS_CACHE.get("snapshot")
        if (
            snapshot is not None
            and snapshot_at is not None
            and current - float(snapshot_at) < ttl
        ):
            return snapshot
    snapshot = build_operational_metrics(queue_backend, storage_backend)
    with _METRICS_CACHE_LOCK:
        _METRICS_CACHE["snapshot"] = snapshot
        _METRICS_CACHE["snapshot_at"] = current
    return snapshot


def _operational_metrics_for_response() -> dict[str, Any]:
    from .main import queue, storage

    try:
        return operational_metrics_snapshot(queue(), storage())
    except MetricsCacheConfigError as exc:
        raise HTTPException(
            status_code=503,
            detail="operational metrics cache configuration is invalid",
        ) from exc


def _age_seconds(value: Any, *, now: datetime | None = None) -> int | None:
    if not value:
        return None
    try:
        created = datetime.fromisoformat(str(value))
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        current = now or datetime.now(timezone.utc)
        return max(
            0,
            int((current - created.astimezone(timezone.utc)).total_seconds()),
        )
    except (TypeError, ValueError, OverflowError):
        return None


def build_operational_metrics(queue_backend, storage_backend) -> dict[str, Any]:
    queue_stats = queue_backend.stats()
    campaigns = storage_backend.list_campaigns()
    states = Counter(str(item.get("state") or "unknown") for item in campaigns)

    by_status = dict(queue_stats.get("by_status") or {})
    oldest_queued_age_seconds = _age_seconds(queue_stats.get("oldest_queued_at"))
    oldest_running_lease_age_seconds = _age_seconds(
        queue_stats.get("oldest_running_claimed_at")
    )

    pending_outbox_total = 0
    pending_outbox_by_kind: Counter[str] = Counter()
    oldest_outbox_age_seconds = None
    invalid_campaign_audit_chains = 0
    campaigns_with_legacy_audit_events = 0
    legacy_audit_events_total = 0
    for campaign in campaigns:
        events = campaign.get("events") or []
        if not isinstance(events, list):
            continue
        audit = verify_campaign_event_chain(events)
        if not bool(audit.get("valid")):
            invalid_campaign_audit_chains += 1
        legacy_count = int(audit.get("legacy_unsealed") or 0)
        if legacy_count:
            campaigns_with_legacy_audit_events += 1
            legacy_audit_events_total += legacy_count

        snapshot = outbox_snapshot(events, max_items=1)
        pending_outbox_total += int(snapshot["pending_total"])
        pending_outbox_by_kind.update(snapshot["pending_by_kind"])
        age = _age_seconds(snapshot.get("oldest_pending_at"))
        if age is not None:
            oldest_outbox_age_seconds = (
                age
                if oldest_outbox_age_seconds is None
                else max(oldest_outbox_age_seconds, age)
            )

    queue_recovery_available = False
    queue_recovery_safe_to_resume = None
    queue_recovery_issues_total = 0
    queue_recovery_critical_issues = 0
    queue_recovery_warning_issues = 0
    queue_recovery_assessment_truncated = False
    recovery_snapshot = getattr(queue_backend, "recovery_snapshot", None)
    if callable(recovery_snapshot):
        try:
            recovery = analyze_queue_recovery(
                recovery_snapshot(limit=MAX_RECOVERY_JOBS),
                lease_seconds=_job_lease_seconds(),
                total_jobs=int(queue_stats.get("total") or 0),
            )
        except (TypeError, ValueError, RuntimeError):
            pass
        else:
            queue_recovery_available = True
            queue_recovery_safe_to_resume = bool(recovery.get("safe_to_resume"))
            queue_recovery_issues_total = int(recovery.get("issues_total") or 0)
            severities = recovery.get("issues_by_severity") or {}
            queue_recovery_critical_issues = int(severities.get("critical") or 0)
            queue_recovery_warning_issues = int(severities.get("warning") or 0)
            queue_recovery_assessment_truncated = bool(
                recovery.get("assessment_truncated")
            )

    metrics = {
        "campaigns_total": len(campaigns),
        "campaigns_by_state": dict(sorted(states.items())),
        "jobs_total": int(queue_stats.get("total") or 0),
        "jobs_by_status": {
            key: int(value)
            for key, value in sorted(by_status.items())
        },
        "queue_storage": str(queue_stats.get("storage") or "unknown"),
        "oldest_queued_age_seconds": oldest_queued_age_seconds,
        "oldest_running_lease_age_seconds": oldest_running_lease_age_seconds,
        "pending_outbox_total": pending_outbox_total,
        "pending_outbox_by_kind": dict(sorted(pending_outbox_by_kind.items())),
        "oldest_outbox_pending_age_seconds": oldest_outbox_age_seconds,
        "invalid_campaign_audit_chains": invalid_campaign_audit_chains,
        "campaigns_with_legacy_audit_events": campaigns_with_legacy_audit_events,
        "legacy_audit_events_total": legacy_audit_events_total,
        "queue_recovery_available": queue_recovery_available,
        "queue_recovery_safe_to_resume": queue_recovery_safe_to_resume,
        "queue_recovery_issues_total": queue_recovery_issues_total,
        "queue_recovery_critical_issues": queue_recovery_critical_issues,
        "queue_recovery_warning_issues": queue_recovery_warning_issues,
        "queue_recovery_assessment_truncated": queue_recovery_assessment_truncated,
        "emergency_stop_active": bool(emergency_stop_state()["active"]),
        "read_only": True,
        "contains_targets": False,
        "contains_payloads": False,
        "contains_secrets": False,
        "contains_outbox_identities": False,
    }
    try:
        watchdog = build_worker_watchdog(metrics)
    except ValueError:
        watchdog = {
            "status": "error",
            "issues": [{"code": "watchdog_configuration_invalid", "severity": "error"}],
            "read_only": True,
            "contains_targets": False,
            "contains_payloads": False,
            "contains_secrets": False,
        }
    metrics["worker_watchdog"] = watchdog
    return metrics


_PROMETHEUS_METRICS_CONTENT_TYPE = "text/plain; version=0.0.4; charset=utf-8"
_PROMETHEUS_LABEL_VALUE_LIMIT = 128


def _prometheus_label_value(value: Any) -> str:
    """Escape and bound a label value for Prometheus text exposition."""
    text = str(value).replace("\r", " ").replace("\n", " ")
    if len(text) > _PROMETHEUS_LABEL_VALUE_LIMIT:
        text = text[:_PROMETHEUS_LABEL_VALUE_LIMIT]
    return text.replace("\\", "\\\\").replace('"', '\\"')


def _prometheus_number(value: Any) -> str | None:
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if math.isnan(value):
            return "NaN"
        if math.isinf(value):
            return "+Inf" if value > 0 else "-Inf"
        return repr(value)
    return None


def _prometheus_sample(
    name: str,
    value: Any,
    labels: dict[str, Any] | None = None,
) -> str | None:
    number = _prometheus_number(value)
    if number is None:
        return None
    if not labels:
        return f"{name} {number}"
    rendered_labels = ",".join(
        f'{key}="{_prometheus_label_value(labels[key])}"' for key in sorted(labels)
    )
    return f"{name}{{{rendered_labels}}} {number}"


def _append_prometheus_family(
    lines: list[str],
    name: str,
    help_text: str,
    samples: list[str | None],
) -> None:
    rendered = [sample for sample in samples if sample is not None]
    if not rendered:
        return
    lines.append(f"# HELP {name} {help_text}")
    lines.append(f"# TYPE {name} gauge")
    lines.extend(rendered)


def _labelled_metric_samples(
    name: str,
    values: Any,
    label_key: str,
) -> list[str | None]:
    if not isinstance(values, dict):
        return []
    return [
        _prometheus_sample(name, values[key], {label_key: key})
        for key in sorted(values, key=str)
    ]


def render_operational_metrics_prometheus(metrics: dict[str, Any]) -> str:
    """Render the aggregate operational snapshot as Prometheus text exposition."""
    lines: list[str] = []

    _append_prometheus_family(
        lines,
        "xbow_campaigns_stored",
        "Current number of stored campaigns.",
        [_prometheus_sample("xbow_campaigns_stored", metrics.get("campaigns_total"))],
    )
    _append_prometheus_family(
        lines,
        "xbow_campaigns_by_state",
        "Current number of stored campaigns grouped by state.",
        _labelled_metric_samples(
            "xbow_campaigns_by_state",
            metrics.get("campaigns_by_state"),
            "state",
        ),
    )
    _append_prometheus_family(
        lines,
        "xbow_jobs_stored",
        "Current number of stored queue jobs.",
        [_prometheus_sample("xbow_jobs_stored", metrics.get("jobs_total"))],
    )
    _append_prometheus_family(
        lines,
        "xbow_jobs_by_status",
        "Current number of stored queue jobs grouped by status.",
        _labelled_metric_samples(
            "xbow_jobs_by_status",
            metrics.get("jobs_by_status"),
            "status",
        ),
    )
    storage = metrics.get("queue_storage")
    if isinstance(storage, str) and storage:
        _append_prometheus_family(
            lines,
            "xbow_queue_storage_info",
            "Queue storage backend information.",
            [_prometheus_sample("xbow_queue_storage_info", 1, {"storage": storage})],
        )
    _append_prometheus_family(
        lines,
        "xbow_emergency_stop_active",
        "Whether the server-side execution emergency stop marker is active.",
        [
            _prometheus_sample(
                "xbow_emergency_stop_active",
                metrics.get("emergency_stop_active"),
            )
        ],
    )
    _append_prometheus_family(
        lines,
        "xbow_queue_oldest_queued_age_seconds",
        "Age in seconds of the oldest queued job.",
        [
            _prometheus_sample(
                "xbow_queue_oldest_queued_age_seconds",
                metrics.get("oldest_queued_age_seconds"),
            )
        ],
    )
    _append_prometheus_family(
        lines,
        "xbow_queue_oldest_running_lease_age_seconds",
        "Age in seconds of the oldest running job lease.",
        [
            _prometheus_sample(
                "xbow_queue_oldest_running_lease_age_seconds",
                metrics.get("oldest_running_lease_age_seconds"),
            )
        ],
    )
    _append_prometheus_family(
        lines,
        "xbow_outbox_pending",
        "Current number of pending API outbox intents.",
        [_prometheus_sample("xbow_outbox_pending", metrics.get("pending_outbox_total"))],
    )
    _append_prometheus_family(
        lines,
        "xbow_outbox_pending_by_kind",
        "Current number of pending API outbox intents grouped by kind.",
        _labelled_metric_samples(
            "xbow_outbox_pending_by_kind",
            metrics.get("pending_outbox_by_kind"),
            "kind",
        ),
    )
    _append_prometheus_family(
        lines,
        "xbow_outbox_oldest_pending_age_seconds",
        "Age in seconds of the oldest pending API outbox intent.",
        [
            _prometheus_sample(
                "xbow_outbox_oldest_pending_age_seconds",
                metrics.get("oldest_outbox_pending_age_seconds"),
            )
        ],
    )
    _append_prometheus_family(
        lines,
        "xbow_campaign_audit_invalid_chains",
        "Current number of stored campaigns with an invalid audit chain.",
        [
            _prometheus_sample(
                "xbow_campaign_audit_invalid_chains",
                metrics.get("invalid_campaign_audit_chains"),
            )
        ],
    )
    _append_prometheus_family(
        lines,
        "xbow_campaigns_with_legacy_audit_events",
        "Current number of stored campaigns containing legacy unsealed audit events.",
        [
            _prometheus_sample(
                "xbow_campaigns_with_legacy_audit_events",
                metrics.get("campaigns_with_legacy_audit_events"),
            )
        ],
    )
    _append_prometheus_family(
        lines,
        "xbow_legacy_audit_events",
        "Current number of legacy unsealed audit events across stored campaigns.",
        [
            _prometheus_sample(
                "xbow_legacy_audit_events",
                metrics.get("legacy_audit_events_total"),
            )
        ],
    )
    _append_prometheus_family(
        lines,
        "xbow_queue_recovery_available",
        "Whether a bounded queue recovery snapshot is available.",
        [
            _prometheus_sample(
                "xbow_queue_recovery_available",
                metrics.get("queue_recovery_available"),
            )
        ],
    )
    _append_prometheus_family(
        lines,
        "xbow_queue_recovery_safe_to_resume",
        "Whether the bounded queue recovery snapshot is safe to resume from.",
        [
            _prometheus_sample(
                "xbow_queue_recovery_safe_to_resume",
                metrics.get("queue_recovery_safe_to_resume"),
            )
        ],
    )
    _append_prometheus_family(
        lines,
        "xbow_queue_recovery_issues_total",
        "Total queue recovery consistency issues in the bounded snapshot.",
        [
            _prometheus_sample(
                "xbow_queue_recovery_issues_total",
                metrics.get("queue_recovery_issues_total"),
            )
        ],
    )
    _append_prometheus_family(
        lines,
        "xbow_queue_recovery_issues",
        "Queue recovery consistency issues in the bounded snapshot by severity.",
        [
            _prometheus_sample(
                "xbow_queue_recovery_issues",
                metrics.get("queue_recovery_critical_issues"),
                {"severity": "critical"},
            ),
            _prometheus_sample(
                "xbow_queue_recovery_issues",
                metrics.get("queue_recovery_warning_issues"),
                {"severity": "warning"},
            ),
        ],
    )
    _append_prometheus_family(
        lines,
        "xbow_queue_recovery_assessment_truncated",
        "Whether the bounded queue recovery assessment was truncated.",
        [
            _prometheus_sample(
                "xbow_queue_recovery_assessment_truncated",
                metrics.get("queue_recovery_assessment_truncated"),
            )
        ],
    )

    watchdog = metrics.get("worker_watchdog")
    if isinstance(watchdog, dict):
        status = str(watchdog.get("status") or "unknown")
        _append_prometheus_family(
            lines,
            "xbow_worker_watchdog_healthy",
            "Whether the aggregate worker watchdog reports ok status.",
            [_prometheus_sample("xbow_worker_watchdog_healthy", status == "ok")],
        )
        issue_severities: Counter[str] = Counter()
        raw_issues = watchdog.get("issues")
        if isinstance(raw_issues, list):
            for issue in raw_issues:
                if isinstance(issue, dict):
                    issue_severities[str(issue.get("severity") or "unknown")] += 1
        issue_severities.setdefault("warning", 0)
        issue_severities.setdefault("error", 0)
        _append_prometheus_family(
            lines,
            "xbow_worker_watchdog_issues_total",
            "Total aggregate worker watchdog issues.",
            [
                _prometheus_sample(
                    "xbow_worker_watchdog_issues_total",
                    sum(issue_severities.values()),
                )
            ],
        )
        _append_prometheus_family(
            lines,
            "xbow_worker_watchdog_issues",
            "Aggregate worker watchdog issues by severity.",
            [
                _prometheus_sample(
                    "xbow_worker_watchdog_issues",
                    issue_severities[severity],
                    {"severity": severity},
                )
                for severity in sorted(issue_severities)
            ],
        )

    if not lines:
        return ""
    return "\n".join(lines) + "\n"


@router.get("/api/metrics")
def operational_metrics():
    return _operational_metrics_for_response()


@router.get("/api/metrics/prometheus")
def operational_metrics_prometheus():
    metrics = _operational_metrics_for_response()
    return Response(
        content=render_operational_metrics_prometheus(metrics),
        media_type=_PROMETHEUS_METRICS_CONTENT_TYPE,
    )
