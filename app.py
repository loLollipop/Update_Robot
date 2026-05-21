#!/usr/bin/env python3
"""
Keep-Alive Monitor - Server Edition
Provides a web interface and API for monitoring service health.
"""

import json
import logging
import os
import sys
import threading
import time
from datetime import datetime, timezone

import requests
from flask import Flask, jsonify, render_template_string, request

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# File paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")
RESULTS_FILE = os.path.join(BASE_DIR, "results.json")

# Flask app
app = Flask(__name__)

# Global state
monitor_thread = None
stop_event = threading.Event()


def load_config():
    """Load configuration from JSON file."""
    default_config = {
        "targets": [],
        "interval": 60,  # Default 60 seconds for server mode
        "timeout": 10,
        "port": 5000,
        "host": "0.0.0.0",
    }

    # Override with environment variables
    if os.environ.get("MONITOR_INTERVAL"):
        default_config["interval"] = int(os.environ.get("MONITOR_INTERVAL"))
    if os.environ.get("MONITOR_PORT"):
        default_config["port"] = int(os.environ.get("MONITOR_PORT"))
    if os.environ.get("MONITOR_HOST"):
        default_config["host"] = os.environ.get("MONITOR_HOST")

    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            file_config = json.load(f)
            default_config.update(file_config)
    except FileNotFoundError:
        logger.warning("Config file not found, using defaults")
    except json.JSONDecodeError as e:
        logger.error("Invalid JSON in config file: %s", e)

    return default_config


def save_config(config):
    """Save configuration to JSON file."""
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)


def load_results():
    """Load previous check results from file."""
    try:
        with open(RESULTS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_results(results):
    """Save check results to file."""
    with open(RESULTS_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)


def check_url(url, timeout=10):
    """Send an HTTP GET request to the given URL."""
    start_time = time.time()
    result = {
        "url": url,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status_code": None,
        "response_time_ms": None,
        "success": False,
        "error": None,
    }

    try:
        response = requests.get(
            url,
            timeout=timeout,
            headers={"User-Agent": "KeepAlive-Monitor/2.0"},
            allow_redirects=True,
        )
        result["status_code"] = response.status_code
        result["success"] = 200 <= response.status_code < 400
    except requests.exceptions.HTTPError as e:
        result["status_code"] = e.response.status_code if e.response else None
        result["error"] = str(e)
    except requests.exceptions.ConnectionError as e:
        result["error"] = f"Connection failed: {e}"
    except requests.exceptions.Timeout:
        result["error"] = "Request timeout"
    except Exception as e:
        result["error"] = str(e)
    finally:
        elapsed = time.time() - start_time
        result["response_time_ms"] = round(elapsed * 1000, 2)

    return result


def run_checks(config):
    """Run health checks for all configured URLs."""
    targets = config.get("targets", [])
    timeout = config.get("timeout", 10)

    if not targets:
        return []

    results = []
    previous = load_results()

    for target in targets:
        name = target.get("name", "Unknown")
        url = target.get("url", "")

        if not url:
            continue

        logger.info("Checking: %s (%s)", name, url)
        result = check_url(url, timeout=timeout)
        result["name"] = name

        if result["success"]:
            logger.info(
                "  OK - Status: %d, Response Time: %.2f ms",
                result["status_code"],
                result["response_time_ms"],
            )
        else:
            logger.warning(
                "  FAIL - Status: %s, Error: %s, Response Time: %.2f ms",
                result["status_code"],
                result["error"],
                result["response_time_ms"],
            )

        # Update history
        history_key = name
        if history_key not in previous:
            previous[history_key] = {
                "name": name,
                "url": url,
                "checks": [],
                "total_checks": 0,
                "successful_checks": 0,
            }

        entry = previous[history_key]
        entry["total_checks"] += 1
        if result["success"]:
            entry["successful_checks"] += 1

        # Keep last 500 check records (more for server mode)
        entry["checks"].append(
            {
                "timestamp": result["timestamp"],
                "status_code": result["status_code"],
                "response_time_ms": result["response_time_ms"],
                "success": result["success"],
                "error": result["error"],
            }
        )
        entry["checks"] = entry["checks"][-500:]
        entry["last_check"] = result["timestamp"]
        entry["last_status"] = result["status_code"]
        entry["last_response_time_ms"] = result["response_time_ms"]
        entry["last_success"] = result["success"]

        results.append(result)

    save_results(previous)
    return results


def monitor_loop():
    """Background thread for continuous monitoring."""
    while not stop_event.is_set():
        config = load_config()
        interval = config.get("interval", 60)

        run_checks(config)

        # Use wait instead of sleep for responsive shutdown
        stop_event.wait(interval)


def start_monitor():
    """Start the monitoring thread."""
    global monitor_thread
    if monitor_thread is None or not monitor_thread.is_alive():
        stop_event.clear()
        monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
        monitor_thread.start()
        logger.info("Monitor thread started")


# ==================== Web Routes ====================

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="refresh" content="30">
    <title>Keep-Alive Monitor</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container { max-width: 900px; margin: 0 auto; }
        h1 { text-align: center; color: white; margin-bottom: 10px; }
        .subtitle { text-align: center; color: rgba(255,255,255,0.8); margin-bottom: 30px; }
        .config-info {
            background: rgba(255,255,255,0.1);
            border-radius: 8px;
            padding: 15px;
            margin-bottom: 20px;
            color: white;
            text-align: center;
        }
        .status-card {
            background: white;
            border-radius: 12px;
            padding: 20px;
            margin-bottom: 15px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        .status-header { display: flex; justify-content: space-between; align-items: center; }
        .status-name { font-size: 20px; font-weight: 600; color: #2c3e50; }
        .status-url { font-size: 13px; color: #95a5a6; margin-top: 5px; }
        .status-badge {
            padding: 8px 20px;
            border-radius: 25px;
            font-size: 14px;
            font-weight: 600;
        }
        .badge-up { background: #d4edda; color: #155724; }
        .badge-down { background: #f8d7da; color: #721c24; }
        .badge-unknown { background: #e2e3e5; color: #383d41; }
        .metrics { display: flex; gap: 30px; margin-top: 15px; }
        .metric { text-align: center; }
        .metric-value { font-size: 24px; font-weight: 700; color: #2c3e50; }
        .metric-label { font-size: 12px; color: #95a5a6; margin-top: 5px; }
        .footer { text-align: center; margin-top: 30px; color: rgba(255,255,255,0.7); font-size: 12px; }
        .api-links { margin-top: 20px; text-align: center; }
        .api-links a { color: rgba(255,255,255,0.8); margin: 0 10px; text-decoration: none; }
        .api-links a:hover { text-decoration: underline; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🚀 Keep-Alive Monitor</h1>
        <p class="subtitle">服务健康监控面板 | 最后更新: {{ generated_time }}</p>

        <div class="config-info">
            ⏱️ 检查间隔: <strong>{{ interval }}秒</strong> |
            📊 监控目标: <strong>{{ target_count }}个</strong>
        </div>

        {% if results %}
            {% for key, entry in results.items() %}
            <div class="status-card">
                <div class="status-header">
                    <div>
                        <div class="status-name">{{ entry.name }}</div>
                        <div class="status-url">{{ entry.url }}</div>
                    </div>
                    <span class="status-badge {{ 'badge-up' if entry.last_success else 'badge-down' if entry.last_success is false else 'badge-unknown' }}">
                        {{ 'UP' if entry.last_success else 'DOWN' if entry.last_success is false else 'UNKNOWN' }}
                    </span>
                </div>
                <div class="metrics">
                    <div class="metric">
                        <div class="metric-value">{{ (entry.successful_checks / entry.total_checks * 100) | round(1) if entry.total_checks > 0 else 0 }}%</div>
                        <div class="metric-label">可用率</div>
                    </div>
                    <div class="metric">
                        <div class="metric-value">{{ entry.last_response_time_ms | round(0) if entry.last_response_time_ms else 'N/A' }}</div>
                        <div class="metric-label">响应时间 (ms)</div>
                    </div>
                    <div class="metric">
                        <div class="metric-value">{{ entry.total_checks }}</div>
                        <div class="metric-label">总检查次数</div>
                    </div>
                    <div class="metric">
                        <div class="metric-value">{{ entry.checks[-1].timestamp[:16] if entry.checks else 'N/A' }}</div>
                        <div class="metric-label">最后检查</div>
                    </div>
                </div>
            </div>
            {% endfor %}
        {% else %}
            <div class="status-card" style="text-align: center; padding: 40px;">
                <p>暂无监控数据</p>
                <p style="color: #95a5a6; margin-top: 10px;">请添加监控目标开始监控</p>
            </div>
        {% endif %}

        <div class="api-links">
            <a href="/api/status">📊 API: 状态</a>
            <a href="/api/targets">🎯 API: 目标列表</a>
        </div>

        <div class="footer">
            Keep-Alive Monitor v2.0 | 服务端部署版
        </div>
    </div>
</body>
</html>
"""


@app.route("/")
def index():
    """Render the main status page."""
    config = load_config()
    results = load_results()
    return render_template_string(
        HTML_TEMPLATE,
        results=results,
        generated_time=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        interval=config.get("interval", 60),
        target_count=len(config.get("targets", [])),
    )


@app.route("/api/status")
def api_status():
    """Return current monitoring status."""
    results = load_results()
    config = load_config()

    status_summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "interval_seconds": config.get("interval", 60),
        "total_targets": len(config.get("targets", [])),
        "targets": [],
    }

    for key, entry in results.items():
        total = entry.get("total_checks", 0)
        successful = entry.get("successful_checks", 0)
        uptime = round((successful / total) * 100, 2) if total > 0 else 0

        status_summary["targets"].append(
            {
                "name": entry.get("name"),
                "url": entry.get("url"),
                "status": "UP" if entry.get("last_success") else "DOWN",
                "uptime_percent": uptime,
                "last_check": entry.get("last_check"),
                "last_response_time_ms": entry.get("last_response_time_ms"),
                "total_checks": total,
            }
        )

    return jsonify(status_summary)


@app.route("/api/targets", methods=["GET"])
def api_get_targets():
    """Get list of monitoring targets."""
    config = load_config()
    return jsonify({"targets": config.get("targets", [])})


@app.route("/api/targets", methods=["POST"])
def api_add_target():
    """Add a new monitoring target."""
    data = request.get_json()
    if not data or "url" not in data:
        return jsonify({"error": "URL is required"}), 400

    config = load_config()
    target = {
        "name": data.get("name", data["url"]),
        "url": data["url"],
    }

    # Check for duplicates
    for existing in config.get("targets", []):
        if existing["url"] == target["url"]:
            return jsonify({"error": "Target already exists"}), 400

    config.setdefault("targets", []).append(target)
    save_config(config)

    return jsonify({"success": True, "target": target}), 201


@app.route("/api/targets/<path:url>", methods=["DELETE"])
def api_delete_target(url):
    """Delete a monitoring target."""
    config = load_config()
    original_count = len(config.get("targets", []))

    config["targets"] = [t for t in config.get("targets", []) if t["url"] != url]

    if len(config["targets"]) == original_count:
        return jsonify({"error": "Target not found"}), 404

    save_config(config)
    return jsonify({"success": True})


@app.route("/api/config", methods=["GET"])
def api_get_config():
    """Get current configuration."""
    config = load_config()
    # Hide sensitive info if needed
    return jsonify(config)


@app.route("/api/config", methods=["PUT"])
def api_update_config():
    """Update configuration."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400

    config = load_config()

    if "interval" in data:
        config["interval"] = max(10, int(data["interval"]))  # Minimum 10 seconds
    if "timeout" in data:
        config["timeout"] = max(1, int(data["timeout"]))

    save_config(config)
    return jsonify({"success": True, "config": config})


@app.route("/health")
def health_check():
    """Health check endpoint."""
    return jsonify({"status": "healthy", "timestamp": datetime.now(timezone.utc).isoformat()})


def main():
    """Main entry point."""
    logger.info("=" * 50)
    logger.info("Keep-Alive Monitor - Server Edition")
    logger.info("=" * 50)

    config = load_config()
    start_monitor()

    host = config.get("host", "0.0.0.0")
    port = config.get("port", 5000)

    logger.info("Starting web server on %s:%s", host, port)
    logger.info("Open http://localhost:%s in your browser", port)

    app.run(host=host, port=port, debug=False, threaded=True)


if __name__ == "__main__":
    main()
