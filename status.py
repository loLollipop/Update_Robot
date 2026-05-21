#!/usr/bin/env python3
"""
Status Page Generator
Reads monitoring results and generates a simple HTML status page.
Uses only Python standard library.
"""

import json
import os
import sys
from datetime import datetime, timezone

RESULTS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
OUTPUT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "status.html")

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Service Status - Keep Alive Monitor</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #f5f7fa;
            color: #333;
            padding: 20px;
        }}
        .container {{
            max-width: 800px;
            margin: 0 auto;
        }}
        h1 {{
            text-align: center;
            margin-bottom: 10px;
            color: #2c3e50;
        }}
        .subtitle {{
            text-align: center;
            color: #7f8c8d;
            margin-bottom: 30px;
            font-size: 14px;
        }}
        .status-card {{
            background: white;
            border-radius: 8px;
            padding: 20px;
            margin-bottom: 15px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            display: flex;
            align-items: center;
            justify-content: space-between;
        }}
        .status-info {{
            flex: 1;
        }}
        .status-name {{
            font-size: 18px;
            font-weight: 600;
            margin-bottom: 5px;
        }}
        .status-url {{
            font-size: 12px;
            color: #95a5a6;
            margin-bottom: 8px;
        }}
        .status-details {{
            font-size: 13px;
            color: #7f8c8d;
        }}
        .status-badge {{
            padding: 6px 16px;
            border-radius: 20px;
            font-size: 14px;
            font-weight: 600;
        }}
        .badge-up {{
            background: #d4edda;
            color: #155724;
        }}
        .badge-down {{
            background: #f8d7da;
            color: #721c24;
        }}
        .badge-unknown {{
            background: #e2e3e5;
            color: #383d41;
        }}
        .metrics {{
            display: flex;
            gap: 20px;
            margin-top: 8px;
        }}
        .metric {{
            font-size: 12px;
        }}
        .metric-label {{
            color: #95a5a6;
        }}
        .metric-value {{
            font-weight: 600;
            color: #2c3e50;
        }}
        .footer {{
            text-align: center;
            margin-top: 30px;
            color: #95a5a6;
            font-size: 12px;
        }}
        .no-data {{
            text-align: center;
            padding: 40px;
            color: #95a5a6;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Service Status</h1>
        <p class="subtitle">Last updated: {generated_time}</p>
        {status_cards}
        <div class="footer">
            Powered by Keep-Alive Monitor | Auto-generated status page
        </div>
    </div>
</body>
</html>"""

STATUS_CARD_TEMPLATE = """
        <div class="status-card">
            <div class="status-info">
                <div class="status-name">{name}</div>
                <div class="status-url">{url}</div>
                <div class="metrics">
                    <div class="metric">
                        <span class="metric-label">Uptime:</span>
                        <span class="metric-value">{uptime}%</span>
                    </div>
                    <div class="metric">
                        <span class="metric-label">Response Time:</span>
                        <span class="metric-value">{response_time} ms</span>
                    </div>
                    <div class="metric">
                        <span class="metric-label">Last Check:</span>
                        <span class="metric-value">{last_check}</span>
                    </div>
                </div>
            </div>
            <span class="status-badge {badge_class}">{badge_text}</span>
        </div>"""


def load_results():
    """Load monitoring results from file."""
    try:
        with open(RESULTS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError:
        return {}


def calculate_uptime(entry):
    """Calculate uptime percentage from check history."""
    total = entry.get("total_checks", 0)
    successful = entry.get("successful_checks", 0)
    if total == 0:
        return 0.0
    return round((successful / total) * 100, 2)


def format_timestamp(iso_timestamp):
    """Format ISO timestamp for display."""
    if not iso_timestamp:
        return "N/A"
    try:
        dt = datetime.fromisoformat(iso_timestamp)
        return dt.strftime("%Y-%m-%d %H:%M:%S UTC")
    except (ValueError, TypeError):
        return iso_timestamp


def generate_status_page():
    """Generate HTML status page from results."""
    results = load_results()

    if not results:
        no_data_html = '<div class="no-data"><p>No monitoring data available yet.</p><p>Run keep_alive.py to start collecting data.</p></div>'
        html = HTML_TEMPLATE.format(
            generated_time=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            status_cards=no_data_html,
        )
    else:
        cards = []
        for key, entry in results.items():
            name = entry.get("name", key)
            url = entry.get("url", "")
            uptime = calculate_uptime(entry)
            last_check = format_timestamp(entry.get("last_check"))
            last_response_time = entry.get("last_response_time_ms", "N/A")
            last_success = entry.get("last_success", None)

            if last_success is True:
                badge_class = "badge-up"
                badge_text = "UP"
            elif last_success is False:
                badge_class = "badge-down"
                badge_text = "DOWN"
            else:
                badge_class = "badge-unknown"
                badge_text = "UNKNOWN"

            if isinstance(last_response_time, (int, float)):
                response_time_str = f"{last_response_time:.2f}"
            else:
                response_time_str = "N/A"

            card = STATUS_CARD_TEMPLATE.format(
                name=name,
                url=url,
                uptime=uptime,
                response_time=response_time_str,
                last_check=last_check,
                badge_class=badge_class,
                badge_text=badge_text,
            )
            cards.append(card)

        html = HTML_TEMPLATE.format(
            generated_time=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            status_cards="\n".join(cards),
        )

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"Status page generated: {OUTPUT_FILE}")


def main():
    """Main entry point."""
    generate_status_page()


if __name__ == "__main__":
    main()
