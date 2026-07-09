import logging
import os
from datetime import datetime, timezone

from flask import Flask, jsonify, render_template_string
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# App factory
# ---------------------------------------------------------------------------
app = Flask(__name__)
CORS(app)

APP_NAME = "AlphaForge"
APP_VERSION = "1.0.0"
START_TIME = datetime.now(timezone.utc)

# ---------------------------------------------------------------------------
# In-memory data store (example)
# ---------------------------------------------------------------------------
_items: list[dict] = [
    {"id": 1, "name": "Anvil", "category": "tools", "in_stock": True},
    {"id": 2, "name": "Bellows", "category": "tools", "in_stock": True},
    {"id": 3, "name": "Crucible", "category": "equipment", "in_stock": False},
]

# ---------------------------------------------------------------------------
# HTML template for the welcome page
# ---------------------------------------------------------------------------
_INDEX_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{{ app_name }}</title>
  <style>
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: system-ui, -apple-system, sans-serif;
      background: #0f0f0f;
      color: #e8e8e8;
      display: flex;
      align-items: center;
      justify-content: center;
      min-height: 100vh;
      padding: 2rem;
    }
    .card {
      background: #1a1a1a;
      border: 1px solid #2e2e2e;
      border-radius: 12px;
      padding: 2.5rem 3rem;
      max-width: 560px;
      width: 100%;
      box-shadow: 0 8px 32px rgba(0,0,0,.4);
    }
    h1 { font-size: 2rem; font-weight: 700; color: #ffffff; }
    .badge {
      display: inline-block;
      margin-top: .5rem;
      padding: .2rem .7rem;
      background: #7c3aed;
      border-radius: 999px;
      font-size: .75rem;
      font-weight: 600;
      letter-spacing: .05em;
      color: #fff;
    }
    p { margin-top: 1.25rem; line-height: 1.65; color: #a0a0a0; }
    ul {
      margin-top: 1.25rem;
      list-style: none;
      display: flex;
      flex-direction: column;
      gap: .5rem;
    }
    li a {
      display: flex;
      align-items: center;
      gap: .5rem;
      color: #a78bfa;
      text-decoration: none;
      font-size: .9rem;
      font-weight: 500;
    }
    li a:hover { color: #c4b5fd; text-decoration: underline; }
    .method {
      font-size: .7rem;
      font-weight: 700;
      padding: .15rem .45rem;
      border-radius: 4px;
      background: #2e2e2e;
      color: #6ee7b7;
      letter-spacing: .04em;
    }
    footer { margin-top: 2rem; font-size: .75rem; color: #555; }
  </style>
</head>
<body>
  <div class="card">
    <h1>{{ app_name }}</h1>
    <span class="badge">v{{ version }}</span>
    <p>A production-ready Flask service running on Railway. Use the endpoints below to interact with the API.</p>
    <ul>
      <li><a href="/health"><span class="method">GET</span>/health</a></li>
      <li><a href="/api/info"><span class="method">GET</span>/api/info</a></li>
      <li><a href="/api/items"><span class="method">GET</span>/api/items</a></li>
    </ul>
    <footer>Started {{ started_at }} UTC</footer>
  </div>
</body>
</html>
"""

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    """Welcome page."""
    logger.info("GET /")
    return render_template_string(
        _INDEX_HTML,
        app_name=APP_NAME,
        version=APP_VERSION,
        started_at=START_TIME.strftime("%Y-%m-%d %H:%M:%S"),
    )


@app.route("/health")
def health():
    """Health check used by Railway and load balancers."""
    uptime_seconds = (datetime.now(timezone.utc) - START_TIME).total_seconds()
    return jsonify(
        {
            "status": "ok",
            "uptime_seconds": round(uptime_seconds, 2),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    ), 200


@app.route("/api/info")
def api_info():
    """Return application metadata."""
    logger.info("GET /api/info")
    return jsonify(
        {
            "app": APP_NAME,
            "version": APP_VERSION,
            "environment": os.getenv("RAILWAY_ENVIRONMENT", "local"),
            "region": os.getenv("RAILWAY_REGION", "unknown"),
            "started_at": START_TIME.isoformat(),
        }
    )


@app.route("/api/items", methods=["GET"])
def list_items():
    """Return the in-memory item catalogue."""
    logger.info("GET /api/items  count=%d", len(_items))
    return jsonify({"items": _items, "total": len(_items)})


@app.route("/api/items/<int:item_id>", methods=["GET"])
def get_item(item_id: int):
    """Return a single item by ID."""
    item = next((i for i in _items if i["id"] == item_id), None)
    if item is None:
        logger.warning("GET /api/items/%d  not found", item_id)
        return jsonify({"error": "Item not found", "id": item_id}), 404
    return jsonify(item)


# ---------------------------------------------------------------------------
# Error handlers
# ---------------------------------------------------------------------------

@app.errorhandler(404)
def not_found(exc):
    logger.warning("404  %s", exc)
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(405)
def method_not_allowed(exc):
    logger.warning("405  %s", exc)
    return jsonify({"error": "Method not allowed"}), 405


@app.errorhandler(500)
def internal_error(exc):
    logger.error("500  %s", exc, exc_info=True)
    return jsonify({"error": "Internal server error"}), 500


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    logger.info("Starting %s v%s on port %d (debug=%s)", APP_NAME, APP_VERSION, port, debug)
    app.run(host="0.0.0.0", port=port, debug=debug)
