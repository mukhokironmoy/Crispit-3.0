from flask import Blueprint
auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

@auth_bp.route("/login")
def login():
    return "Login — implemented in Phase 4"

@auth_bp.route("/register")
def register():
    return "Register — implemented in Phase 4"