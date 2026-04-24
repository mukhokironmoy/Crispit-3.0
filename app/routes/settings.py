from flask import Blueprint
settings_bp = Blueprint("settings", __name__, url_prefix="/settings")

@settings_bp.route("/")
def user_settings():
    return "Settings — implemented in Phase 4"

@settings_bp.route("/api-keys")
def api_keys():
    return "API key onboarding — implemented in Phase 4"