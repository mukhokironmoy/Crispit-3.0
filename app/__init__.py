
"""
app/__init__.py — Flask application factory
"""

from flask import Flask
from config.settings import settings
from config.logging_setup import setup_logging, get_app_logger

# Initialize logging
setup_logging(context="app")
logger = get_app_logger()


def create_app():
    app = Flask(__name__)
    app.secret_key = settings.FLASK_SECRET_KEY
    app.config["ENV"]   = settings.FLASK_ENV
    app.config["DEBUG"] = settings.FLASK_DEBUG

    logger.info(f"Creating Flask app in {settings.FLASK_ENV} environment")

    # Validate all required env variables at startup.
    # This fails loudly immediately rather than silently mid-request later.
    settings.validate()

    from app.routes.auth      import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.channels  import channels_bp
    from app.routes.settings  import settings_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(channels_bp)
    app.register_blueprint(settings_bp)

    logger.info("✅ Flask app created successfully")

    return app