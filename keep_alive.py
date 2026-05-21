#!/usr/bin/env python3
"""
Keep-Alive Monitoring Script
Sends HTTP GET requests to configured URLs and logs the results.
Uses only Python standard library - no external dependencies required.
"""

import json
import logging
import os
import sys
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
RESULTS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")


def load_config(config_path=None):
    """Load configuration from JSON file."""
    path = config_path or CONFIG_FILE
    try:
        with open(path, "r", encoding="utf-8") as f:
            config = json.load(f)
        return config
    except FileNotFoundError:
        logger.error("Configuration file not found: %s", path)
        sys.exit(1)
    except json.JSONDecodeError as e:
        logger.error("Invalid JSON in configuration file: %s", e)
        sys.exit(1)


def check_url(url, timeout=10):
    """
    Send an HTTP GET request to the given URL.
    Returns a dict with status_code, response_time, and success flag.
    """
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
        req = urllib.request.Request(url, method="GET")
        req.add_header("User-Agent", "KeepAlive-Monitor/1.0")
        with urllib.request.urlopen(req, timeout=timeout) as response:
            result["status_code"] = response.status
            result["success"] = 200 <= response.status < 400
    except urllib.error.HTTPError as e:
        result["status_code"] = e.code
        result["error"] = str(e.reason)
        result["success"] = False
    except urllib.error.URLError as e:
        result["error"] = str(e.reason)
        result["success"] = False
    except Exception as e:
        result["error"] = str(e)
        result["success"] = False
    finally:
        elapsed = time.time() - start_time
        result["response_time_ms"] = round(elapsed * 1000, 2)

    return result


def load_previous_results():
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


def run_checks(config):
    """Run health checks for all configured URLs."""
    targets = config.get("targets", [])
    timeout = config.get("timeout", 10)

    if not targets:
        logger.warning("No targets configured. Please add URLs to config.json.")
        return []

    results = []
    previous = load_previous_results()

    for target in targets:
        name = target.get("name", "Unknown")
        url = target.get("url", "")

        if not url:
            logger.warning("Skipping target '%s': no URL provided.", name)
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

        # Update history for uptime calculation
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

        # Keep last 100 check records
        entry["checks"].append(
            {
                "timestamp": result["timestamp"],
                "status_code": result["status_code"],
                "response_time_ms": result["response_time_ms"],
                "success": result["success"],
                "error": result["error"],
            }
        )
        entry["checks"] = entry["checks"][-100:]
        entry["last_check"] = result["timestamp"]
        entry["last_status"] = result["status_code"]
        entry["last_response_time_ms"] = result["response_time_ms"]
        entry["last_success"] = result["success"]

        results.append(result)

    save_results(previous)
    return results


def main():
    """Main entry point."""
    logger.info("=" * 50)
    logger.info("Keep-Alive Monitor Starting")
    logger.info("=" * 50)

    config = load_config()
    interval = config.get("interval", 300)

    # In CI/CD mode (single run), just run once
    ci_mode = os.environ.get("CI", "false").lower() == "true"

    if ci_mode:
        logger.info("Running in CI mode (single check)")
        run_checks(config)
    else:
        logger.info("Running in continuous mode (interval: %ds)", interval)
        while True:
            run_checks(config)
            logger.info("Next check in %d seconds...", interval)
            time.sleep(interval)


if __name__ == "__main__":
    main()
