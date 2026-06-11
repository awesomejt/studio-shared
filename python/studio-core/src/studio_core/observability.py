"""Observability: JSON structured logging, /healthz, and /metrics.

Extracted from the monorepo's routes_health.py and app.py logging setup. /metrics
uses prometheus_client if available; otherwise the endpoint is omitted gracefully.
"""

from __future__ import annotations

import logging
import sys

from flask import Flask, jsonify
from sqlalchemy import text

__all__ = ["setup_json_logging", "register_healthz", "register_metrics"]


class _JsonFormatter(logging.Formatter):
    """Emit log records as single-line JSON objects for stdout aggregation."""

    def format(self, record: logging.LogRecord) -> str:
        import json
        from datetime import UTC, datetime

        payload: dict = {
            "time": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "service": getattr(record, "service", "studio"),
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(payload)


def setup_json_logging(service_name: str = "studio") -> logging.Logger:
    """Configure root logger to emit JSON on stdout. Returns the root logger.

    Safe to call multiple times (idempotent — adds the handler only once).
    """
    root = logging.getLogger()
    if any(isinstance(h, logging.StreamHandler) and isinstance(h.formatter, _JsonFormatter)
           for h in root.handlers):
        return root  # already configured

    handler = logging.StreamHandler(sys.stdout)
    formatter = _JsonFormatter()
    handler.setFormatter(formatter)
    root.addHandler(handler)
    root.setLevel(logging.INFO)

    # propagate the service name on all records via a filter
    class _ServiceFilter(logging.Filter):
        def filter(self, record: logging.LogRecord) -> bool:
            record.service = service_name  # type: ignore[attr-defined]
            return True

    root.addFilter(_ServiceFilter())
    return root


def register_healthz(app: Flask, db) -> None:
    """Register GET /healthz. Returns 200 when Postgres is reachable, 500 otherwise."""

    @app.get("/healthz")
    def healthz():
        logger = logging.getLogger("studio.healthz")
        try:
            db.session.execute(text("SELECT 1"))
            return jsonify({"status": "ok", "database": "connected"}), 200
        except Exception as exc:
            logger.error("health check failed: %s", exc)
            return jsonify({"status": "error", "database": "disconnected", "error": str(exc)}), 500


def register_metrics(app: Flask) -> bool:
    """Register GET /metrics (Prometheus text format). Returns True if registered.

    Requires ``prometheus_client`` to be installed. If not present, the endpoint is
    silently omitted and this function returns False.
    """
    try:
        from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
    except ImportError:
        return False

    from flask import Response

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)

    return True
