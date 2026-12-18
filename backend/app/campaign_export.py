from __future__ import annotations

import hashlib
import json
from typing import Any

from fastapi import APIRouter

from .campaign_audit import verify_campaign_event_chain
from .observation_graph import load_observation_graph
from .report_readiness import build_report_readiness
from .storage import ArtifactIntegrityError
from .storage_core import utcnow
from .submission_state import submission_status

router = APIRouter()

_EXPORT_SCHEMA = "xbow-campaign-export-v1"
_REPORT_METADATA_FIELDS = (
    "id",
    "kind",
    "media_type",
    "sha256",
    "size_bytes",
    "created_at",
    "finding_id",
)


def build_campaign_export(campaign: Any, version: int, store: Any) -> dict[str, Any]:
    """Build a read-only, integrity-digested JSON export for an authorized campaign."""
    graph = load_observation_graph(store, campaign.id)
    readiness = [
        item.to_dict()
        for item in build_report_readiness(campaign.findings, graph)
    ]
    reports: list[dict[str, Any]] = []
    for artifact in store.list_artifacts(campaign.id):
        if artifact.get("kind") != "report":
            continue
        entry = {
            key: artifact.get(key)
            for key in _REPORT_METADATA_FIELDS
        }
        entry["integrity_verified"] = False
        entry["submission"] = None
        try:
            verified, _content = store.read_artifact(
                campaign.id,
                str(artifact.get("id") or ""),
            )
        except (ArtifactIntegrityError, KeyError, ValueError):
            reports.append(entry)
            continue
        entry["integrity_verified"] = True
        entry["submission"] = submission_status(campaign, verified).to_dict()
        reports.append(entry)

    audit = verify_campaign_event_chain(campaign.events)
    export: dict[str, Any] = {
        "schema": _EXPORT_SCHEMA,
        "generated_at": utcnow(),
        "read_only": True,
        "campaign": {
            "id": campaign.id,
            "version": version,
            "state": campaign.state.value,
            "created_at": campaign.created_at,
            "updated_at": campaign.updated_at,
            "target": campaign.target.model_dump(mode="json"),
        },
        "findings": [
            finding.model_dump(mode="json")
            for finding in campaign.findings
        ],
        "report_readiness": readiness,
        "reports": reports,
        "audit": {
            "events_total": len(campaign.events),
            "chain": {
                "valid": audit.get("valid"),
                "checked": audit.get("checked"),
                "legacy_unsealed": audit.get("legacy_unsealed"),
                "reason": audit.get("reason"),
            },
        },
    }
    canonical = json.dumps(
        export,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    export["export_sha256"] = hashlib.sha256(canonical).hexdigest()
    return export


@router.get("/api/campaigns/{campaign_id}/export")
def campaign_export(campaign_id: str):
    from .main import assert_campaign_record, storage

    campaign, version = assert_campaign_record(campaign_id)
    return build_campaign_export(campaign, version, storage())
