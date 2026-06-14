"""Background reconcile scheduler for Todoist.

Call start_scheduler(app, engine) once at app startup; the engine's
reconcile_all() runs on a configurable interval inside an app context.

Config keys (all optional):
    TODOIST_RECONCILE_ENABLED     — bool, default False
    TODOIST_RECONCILE_INTERVAL_SECONDS — int, default 60
    TODOIST_RECONCILE_DRY_RUN     — bool, default False

Worker constraint: start_scheduler() is called once per gunicorn worker
process. Running with more than one worker (-w N, N > 1) therefore starts
N concurrent reconcile loops against the same Todoist account. The
Dockerfiles/k8s bases hard-code -w 1 to avoid this. If you ever raise
worker count, gate the scheduler via an env var set on exactly one replica
(e.g. TODOIST_RECONCILE_ENABLED=true only in a dedicated "scheduler"
Deployment, TODOIST_RECONCILE_ENABLED=false everywhere else).
"""

from __future__ import annotations

import threading
from datetime import UTC, datetime

__all__ = ["start_scheduler", "stop_scheduler"]

_lock = threading.Lock()
_thread: threading.Thread | None = None
_stop_event = threading.Event()


def _to_bool(value, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ("1", "true", "yes", "on")


def _should_start(app) -> bool:
    if not _to_bool(app.config.get("TODOIST_RECONCILE_ENABLED"), default=False):
        return False
    import os
    if app.debug:
        return os.environ.get("WERKZEUG_RUN_MAIN") == "true"
    return True


def start_scheduler(app, engine) -> bool:
    """Start the background reconcile thread. Returns True if started."""
    global _thread

    if not _should_start(app):
        app.logger.info("todoist scheduler disabled")
        return False

    with _lock:
        if _thread and _thread.is_alive():
            app.logger.info("todoist scheduler already running")
            return False

        _stop_event.clear()

        interval = int(app.config.get("TODOIST_RECONCILE_INTERVAL_SECONDS", 60))
        dry_run = _to_bool(app.config.get("TODOIST_RECONCILE_DRY_RUN"), default=False)

        def _run_loop() -> None:
            app.logger.info(
                "todoist scheduler started (interval=%ss, dry_run=%s)", interval, dry_run
            )
            while not _stop_event.is_set():
                started_at = datetime.now(UTC)
                try:
                    with app.app_context():
                        report = engine.reconcile_all(dry_run=dry_run)
                    app.logger.info("todoist reconcile cycle completed: %s", report)
                except Exception as exc:
                    app.logger.exception("todoist reconcile cycle failed: %s", exc)

                elapsed = (datetime.now(UTC) - started_at).total_seconds()
                _stop_event.wait(max(1, interval - int(elapsed)))

        _thread = threading.Thread(
            target=_run_loop, name="todoist-reconcile-scheduler", daemon=True
        )
        _thread.start()

    return True


def stop_scheduler() -> None:
    """Signal the scheduler thread to stop at next interval boundary."""
    _stop_event.set()
