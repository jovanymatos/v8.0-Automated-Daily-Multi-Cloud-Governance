#!/usr/bin/env python3
"""
v8.0 Live Auto-Running Multi-Cloud Policy Governance Workbench Server.

Zero-dependency Python 3 server that:
  1. Auto-runs `azure_to_wiz_mapper.py` immediately on startup (uses `--sync-all-daily`
     when Wiz API credentials are present in the environment, or `--demo` offline fallback).
  2. Schedules automatic background syncs every `--interval-minutes` (default: 60 min).
  3. Serves the interactive `azure_wiz_mapping_analyzer.html` workbench over HTTP with:
       - `GET /`            -> redirects to `/azure_wiz_mapping_analyzer.html`
       - `GET /api/status`  -> returns JSON live sync status, mode, and timestamp
       - `POST /api/sync`   -> triggers an immediate sync run and returns JSON status
"""

import argparse
import functools
import http.server
import json
import logging
import os
import subprocess
import sys
import threading
from datetime import datetime, timezone
from typing import Any, Dict

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("live_workbench")

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
MAPPER_SCRIPT = os.path.join(REPO_ROOT, "azure_to_wiz_mapper.py")


def has_live_wiz_credentials() -> bool:
    return all(
        bool(os.environ.get(var, "").strip())
        for var in ("WIZ_API_URL", "WIZ_CLIENT_ID", "WIZ_CLIENT_SECRET")
    )


class LiveSyncController:
    """Thread-safe controller that executes and tracks multi-cloud policy syncs."""

    def __init__(
        self,
        since_days: int = 1,
        reassessment_days: int = 90,
        scaffold_gaps: bool = True,
        force_demo: bool = False,
    ) -> None:
        self.since_days = since_days
        self.reassessment_days = reassessment_days
        self.scaffold_gaps = scaffold_gaps
        self.force_demo = force_demo
        self._lock = threading.Lock()
        self.state: Dict[str, Any] = {
            "status": "initializing",
            "mode": "demo" if (force_demo or not has_live_wiz_credentials()) else "sync-all-daily",
            "last_synced_at": None,
            "sync_count": 0,
            "last_error": None,
        }

    def run_sync(self) -> Dict[str, Any]:
        with self._lock:
            use_live = (not self.force_demo) and has_live_wiz_credentials()
            mode = "sync-all-daily" if use_live else "demo"
            cmd = [
                sys.executable,
                MAPPER_SCRIPT,
                "--sync-all-daily" if use_live else "--demo",
                "--since-days",
                str(self.since_days),
                "--reassessment-days",
                str(self.reassessment_days),
                "--record-metrics",
            ]
            if self.scaffold_gaps:
                cmd.append("--scaffold-gaps")

            logger.info("Starting v8.0 multi-cloud sync (%s)...", mode)
            proc = subprocess.run(
                cmd,
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            if proc.returncode == 0:
                self.state.update(
                    {
                        "status": "ok",
                        "mode": mode,
                        "last_synced_at": now_iso,
                        "sync_count": self.state["sync_count"] + 1,
                        "last_error": None,
                    }
                )
                logger.info("Sync #%d (%s) completed at %s.", self.state["sync_count"], mode, now_iso)
            else:
                err_tail = (proc.stderr or proc.stdout or "Unknown error").strip()[-500:]
                self.state.update(
                    {
                        "status": "error",
                        "mode": mode,
                        "last_synced_at": now_iso,
                        "last_error": err_tail,
                    }
                )
                logger.error("Sync (%s) failed (rc=%d): %s", mode, proc.returncode, err_tail)
            return dict(self.state)

    def get_status(self) -> Dict[str, Any]:
        return dict(self.state)


class LiveWorkbenchHandler(http.server.SimpleHTTPRequestHandler):
    """Serves the repository assets plus /api/status and /api/sync endpoints."""

    def __init__(self, *args: Any, controller: LiveSyncController, directory: str, **kwargs: Any) -> None:
        self.controller = controller
        super().__init__(*args, directory=directory, **kwargs)

    def _send_json(self, code: int, payload: Dict[str, Any]) -> None:
        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        clean_path = self.path.split("?", 1)[0]
        if clean_path in ("/", ""):
            self.send_response(302)
            self.send_header("Location", "/azure_wiz_mapping_analyzer.html")
            self.end_headers()
            return
        if clean_path == "/api/status":
            self._send_json(200, self.controller.get_status())
            return
        super().do_GET()

    def do_POST(self) -> None:
        clean_path = self.path.split("?", 1)[0]
        if clean_path == "/api/sync":
            result = self.controller.run_sync()
            self._send_json(200 if result["status"] == "ok" else 500, result)
            return
        self._send_json(404, {"error": f"Unknown endpoint: {clean_path}"})

    def log_message(self, fmt: str, *args: Any) -> None:
        logger.info("%s - %s", self.address_string(), fmt % args)


def start_scheduler(controller: LiveSyncController, interval_minutes: float, stop_event: threading.Event) -> threading.Thread:
    def _loop() -> None:
        wait_sec = max(15.0, interval_minutes * 60.0)
        while not stop_event.wait(wait_sec):
            controller.run_sync()

    t = threading.Thread(target=_loop, name="v8-live-sync-scheduler", daemon=True)
    t.start()
    return t


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the live auto-syncing v8.0 Multi-Cloud Policy Governance Workbench."
    )
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8080, help="HTTP port (default: 8080)")
    parser.add_argument(
        "--interval-minutes",
        type=float,
        default=60.0,
        help="Automatic background sync cadence in minutes (default: 60)",
    )
    parser.add_argument("--since-days", type=int, default=1, help="Daily delta lookback window in days")
    parser.add_argument("--reassessment-days", type=int, default=90, help="Exception reassessment window in days")
    parser.add_argument("--demo", action="store_true", help="Force offline demo sync even if Wiz credentials exist")
    parser.add_argument("--no-scaffold", action="store_true", help="Skip auto-scaffolding gap drafts")
    parser.add_argument("--once", action="store_true", help="Run one sync cycle and exit (no HTTP server)")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    controller = LiveSyncController(
        since_days=args.since_days,
        reassessment_days=args.reassessment_days,
        scaffold_gaps=not args.no_scaffold,
        force_demo=args.demo,
    )
    first_result = controller.run_sync()
    if args.once:
        print(json.dumps(first_result, indent=2))
        return 0 if first_result["status"] == "ok" else 1

    stop_event = threading.Event()
    start_scheduler(controller, args.interval_minutes, stop_event)

    handler_cls = functools.partial(
        LiveWorkbenchHandler,
        controller=controller,
        directory=REPO_ROOT,
    )
    server = http.server.ThreadingHTTPServer((args.host, args.port), handler_cls)
    logger.info(
        "v8.0 Live Workbench listening on http://%s:%d/azure_wiz_mapping_analyzer.html (auto-sync every %.1fm)",
        args.host,
        args.port,
        args.interval_minutes,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("Shutting down v8.0 Live Workbench...")
    finally:
        stop_event.set()
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
