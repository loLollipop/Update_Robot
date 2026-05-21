#!/usr/bin/env python3
"""
Zo Computer Free Tier Keep-Alive Script
在 Zo 内部运行，模拟系统活动防止休眠。

用法：
  # 直接运行（默认每 30 秒活动一次）
  python3 keep_alive_zo.py

  # 自定义间隔（秒）
  python3 keep_alive_zo.py --interval 20

  # 使用 nohup 后台运行
  nohup python3 keep_alive_zo.py &

  # 使用 screen/tmux 运行（推荐）
  screen -dmS keepalive python3 keep_alive_zo.py
"""

import argparse
import hashlib
import json
import logging
import os
import random
import socket
import string
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from http.server import HTTPServer, BaseHTTPRequestHandler

# ==================== Configuration ====================

DEFAULT_INTERVAL = 30  # seconds between activity bursts
HEARTBEAT_PORT = 8080  # small HTTP server for external health checks
LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "keepalive.log")

# ==================== Logging ====================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)

# ==================== Activity Simulators ====================


def cpu_activity():
    """Generate light CPU activity with calculations."""
    # Random hash computation
    data = "".join(random.choices(string.ascii_letters + string.digits, k=1000))
    for _ in range(100):
        data = hashlib.sha256(data.encode()).hexdigest()
    return data


def disk_activity():
    """Generate disk I/O activity."""
    tmp_dir = tempfile.gettempdir()
    tmp_file = os.path.join(tmp_dir, f"zo_keepalive_{os.getpid()}.tmp")

    try:
        # Write random data
        content = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "random": random.randint(0, 999999),
            "pid": os.getpid(),
        }
        with open(tmp_file, "w") as f:
            json.dump(content, f)

        # Read it back
        with open(tmp_file, "r") as f:
            _ = json.load(f)

        # Clean up
        os.remove(tmp_file)
    except Exception as e:
        logger.debug("Disk activity error (non-critical): %s", e)


def network_activity():
    """Generate network activity with DNS lookups."""
    hosts = ["dns.google", "one.one.one.one", "resolver1.opendns.com"]
    host = random.choice(hosts)
    try:
        socket.getaddrinfo(host, 80, socket.AF_INET, socket.SOCK_STREAM)
    except Exception:
        pass


def process_activity():
    """Spawn a lightweight subprocess."""
    try:
        result = subprocess.run(
            ["python3", "-c", "import os; print(os.getpid())"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        return result.stdout.strip()
    except Exception:
        pass


def memory_activity():
    """Generate some memory allocation/deallocation."""
    # Allocate ~1MB, do something, release
    data = [random.randint(0, 255) for _ in range(10000)]
    _ = sum(data)
    del data


# ==================== Heartbeat HTTP Server ====================


class HeartbeatHandler(BaseHTTPRequestHandler):
    """Simple HTTP handler for external health checks."""

    start_time = time.time()
    check_count = 0

    def do_GET(self):
        HeartbeatHandler.check_count += 1
        uptime = int(time.time() - HeartbeatHandler.start_time)

        hours = uptime // 3600
        minutes = (uptime % 3600) // 60
        seconds = uptime % 60

        response = {
            "status": "alive",
            "uptime": f"{hours}h {minutes}m {seconds}s",
            "uptime_seconds": uptime,
            "checks_performed": HeartbeatHandler.check_count,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "pid": os.getpid(),
        }

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(response, indent=2).encode())

    def log_message(self, format, *args):
        """Suppress default HTTP logging."""
        pass


def start_heartbeat_server(port):
    """Start a background HTTP server for health checks."""
    try:
        server = HTTPServer(("0.0.0.0", port), HeartbeatHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        logger.info("Heartbeat server started on port %d", port)
        return server
    except OSError as e:
        logger.warning("Could not start heartbeat server on port %d: %s", port, e)
        return None


# ==================== Main Loop ====================


def perform_keepalive(cycle_num):
    """Perform one round of keep-alive activities."""
    activities = [
        ("CPU", cpu_activity),
        ("Disk I/O", disk_activity),
        ("Network", network_activity),
        ("Process", process_activity),
        ("Memory", memory_activity),
    ]

    # Randomly pick 2-3 activities each cycle to avoid pattern detection
    selected = random.sample(activities, k=random.randint(2, 3))

    results = []
    for name, func in selected:
        try:
            func()
            results.append(name)
        except Exception as e:
            logger.debug("Activity %s failed: %s", name, e)

    logger.info(
        "Cycle #%d - Activities: [%s] - System alive",
        cycle_num,
        ", ".join(results),
    )


def main():
    parser = argparse.ArgumentParser(
        description="Zo Computer Keep-Alive Script",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3 keep_alive_zo.py                    # Default: 30s interval
  python3 keep_alive_zo.py --interval 20      # 20s interval
  python3 keep_alive_zo.py --no-server        # No HTTP heartbeat server
  python3 keep_alive_zo.py --port 9090        # Custom heartbeat port
        """,
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=DEFAULT_INTERVAL,
        help=f"Seconds between keep-alive cycles (default: {DEFAULT_INTERVAL})",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=HEARTBEAT_PORT,
        help=f"Heartbeat HTTP server port (default: {HEARTBEAT_PORT})",
    )
    parser.add_argument(
        "--no-server",
        action="store_true",
        help="Disable the heartbeat HTTP server",
    )

    args = parser.parse_args()

    logger.info("=" * 50)
    logger.info("Zo Computer Keep-Alive - Starting")
    logger.info("=" * 50)
    logger.info("Interval: %d seconds", args.interval)
    logger.info("PID: %d", os.getpid())

    # Start heartbeat server
    if not args.no_server:
        start_heartbeat_server(args.port)
        logger.info("External health check: http://localhost:%d", args.port)
    else:
        logger.info("Heartbeat server disabled")

    logger.info("-" * 50)

    # Main keep-alive loop
    cycle = 0
    try:
        while True:
            cycle += 1
            perform_keepalive(cycle)

            # Add small random jitter to interval (avoid predictable patterns)
            jitter = random.uniform(-2, 2)
            sleep_time = max(10, args.interval + jitter)
            time.sleep(sleep_time)

    except KeyboardInterrupt:
        logger.info("Keep-alive stopped by user (Ctrl+C)")
    except Exception as e:
        logger.error("Unexpected error: %s", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
