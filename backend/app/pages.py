from pathlib import Path

from flask import Blueprint, abort, send_from_directory


pages = Blueprint("pages", __name__)
FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"


@pages.get("/")
def home():
    return send_from_directory(FRONTEND_DIR, "index.html")


@pages.get("/assets/<path:filename>")
def assets(filename):
    if filename not in {"styles.css", "app.js", "charts.js", "stats.js"}:
        abort(404)
    return send_from_directory(FRONTEND_DIR / "assets", filename)


@pages.get("/<path:page>")
def page(page):
    allowed = {"customers", "products", "orders", "analytics", "statistics", "recommendations"}
    if page not in allowed:
        abort(404)
    return send_from_directory(FRONTEND_DIR, "index.html")
