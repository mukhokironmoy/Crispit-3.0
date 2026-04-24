from flask import Blueprint
channels_bp = Blueprint("channels", __name__, url_prefix="/channels")

@channels_bp.route("/")
def list_channels():
    return "Channel management — implemented in Phase 4"