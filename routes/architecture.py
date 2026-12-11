from pathlib import Path

from flask import Blueprint, render_template, send_file
from routes.auth import login_required


architecture_bp = Blueprint("architecture", __name__)

ARCHITECTURE_FILE = (
    Path(__file__).resolve().parent.parent
    / "docs"
    / "architecture-expanded.html"
)


@architecture_bp.route("/architecture/expanded")
@login_required
def architecture_page():
    return render_template(
        "architecture.html",
        active_page="architecture"
    )


@architecture_bp.route("/architecture/diagram")
@login_required
def architecture_diagram():
    return send_file(
        ARCHITECTURE_FILE,
        mimetype="text/html"
    )