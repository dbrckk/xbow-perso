from __future__ import annotations

import hashlib
import hmac
import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .secret_vault import SecretVaultError, get_secret, vault_enabled


class AlertDeliveryError(RuntimeError):
    pass


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _webhook_url() -> str:
    raw = os.getenv("XBOW_ALERT_WEBHOOK_URL", "").strip()
    if not raw:
        raise AlertDeliveryError("alert webhook URL is not configured")
    parsed = urlparse(raw)
    if parsed.scheme != "https" or not parsed.hostname:
        raise AlertDeliveryError("alert webhook URL must use HTTPS")
    if parsed.username or parsed.password or parsed.fragment:
        raise AlertDeliveryError("alert webhook URL contains forbidden components")
    if parsed.port not in {None, 443, 8443}:
        raise AlertDeliveryError("alert webhook port is not allowed")
    return raw


def _timeout_seconds() -> float:
    raw = os.getenv("XBOW_ALERT_WEBHOOK_TIMEOUT_SECONDS", "5").strip()
    try:
        value = float(raw)
    except ValueError as exc:
        raise AlertDeliveryError("alert webhook timeout must be numeric") from exc
    if not 1.0 <= value <= 15.0:
        raise AlertDeliveryError("alert webhook timeout must be between 1 and 15 seconds")
    return value


def _redacted_payload(alerts: dict) -> dict:
    safe_alerts = []
    for item in alerts.get("alerts") or []:
        safe_alerts.append(
            {
                "code": str(item.get("code") or "")[:64],
                "severity": str(item.get("severity") or "")[:16],
                "value": int(item.get("value") or 0),
                "threshold": int(item.get("threshold") or 0),
            }
        )
    return {
        "status": "alert" if safe_alerts else "ok",
        "alerts": safe_alerts,
        "aggregate_only": True,
    }


def _signature(body: bytes) -> str | None:
    inline = os.getenv("XBOW_ALERT_WEBHOOK_HMAC_KEY")
    try:
        use_vault = vault_enabled()
    except SecretVaultError as exc:
        raise AlertDeliveryError("alert webhook vault configuration is invalid") from exc
    if use_vault:
        if inline:
            raise AlertDeliveryError(
                "vault enabled but legacy alert webhook signing secret is forbidden"
            )
        try:
            secret = get_secret("alert_webhook_hmac_key")
        except SecretVaultError as exc:
            if str(exc) == "secret not found":
                return None
            raise AlertDeliveryError("alert webhook signing secret is unavailable") from exc
    else:
        secret = inline
    if not secret:
        return None
    return hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


_ALERT_STYLES = ("generic", "slack", "discord", "ntfy")
_DISCORD_CONTENT_LIMIT = 2000


def _webhook_style() -> str:
    raw = os.getenv("XBOW_ALERT_WEBHOOK_STYLE", "generic").strip().lower()
    style = raw or "generic"
    if style not in _ALERT_STYLES:
        raise AlertDeliveryError(
            "XBOW_ALERT_WEBHOOK_STYLE must be one of generic, slack, discord, ntfy"
        )
    return style


def _alert_message(payload: dict) -> str:
    alerts = payload.get("alerts") or []
    lines = [f"xbow-perso: {len(alerts)} active alert(s)"]
    for item in alerts:
        lines.append(
            f"- [{item.get('severity')}] {item.get('code')} "
            f"value={item.get('value')} threshold={item.get('threshold')}"
        )
    return "\n".join(lines)


def _delivery_body(payload: dict, style: str) -> tuple[bytes, dict[str, str]]:
    if style == "generic":
        body = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return body.encode("utf-8"), {"Content-Type": "application/json"}
    message = _alert_message(payload)
    if style == "slack":
        body = json.dumps({"text": message}, sort_keys=True, separators=(",", ":"))
        return body.encode("utf-8"), {"Content-Type": "application/json"}
    if style == "discord":
        body = json.dumps(
            {
                "content": message[:_DISCORD_CONTENT_LIMIT],
                "allowed_mentions": {"parse": []},
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        return body.encode("utf-8"), {"Content-Type": "application/json"}
    critical = any(
        isinstance(item, dict) and item.get("severity") == "critical"
        for item in payload.get("alerts") or []
    )
    return message.encode("utf-8"), {
        "Content-Type": "text/plain; charset=utf-8",
        "Title": "xbow-perso alerts",
        "Priority": "5" if critical else "3",
        "Tags": "rotating_light" if critical else "warning",
    }


def deliver_alerts(alerts: dict) -> dict:
    payload = _redacted_payload(alerts)
    if payload["status"] != "alert":
        return {"delivered": False, "reason": "no active alerts"}

    url = _webhook_url()
    style = _webhook_style()
    body, delivery_headers = _delivery_body(payload, style)
    headers = {
        "User-Agent": "xbow-perso-alerts/1.0",
        "Content-Length": str(len(body)),
        **delivery_headers,
    }
    signature = _signature(body)
    if signature:
        headers["X-Xbow-Signature-SHA256"] = signature

    request = Request(url, data=body, method="POST", headers=headers)
    opener = build_opener(_NoRedirect())
    try:
        with opener.open(request, timeout=_timeout_seconds()) as response:
            status = int(response.status)
    except HTTPError as exc:
        raise AlertDeliveryError(f"alert webhook returned HTTP {exc.code}") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise AlertDeliveryError("alert webhook delivery failed") from exc

    if not 200 <= status < 300:
        raise AlertDeliveryError(f"alert webhook returned HTTP {status}")
    return {"delivered": True, "status_code": status, "signed": signature is not None}
