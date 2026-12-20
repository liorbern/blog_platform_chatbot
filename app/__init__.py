from flask import Flask, render_template
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

from app.config import Config

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()

login_manager.login_view = "auth.login"
login_manager.login_message_category = "warning"


def create_app(config_class: type[Config] = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from app.controllers.auth import auth_bp
    from app.controllers.posts import posts_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(posts_bp)

    @app.errorhandler(403)
    def forbidden(_):
        return (
            render_template(
                "base.html",
                error_title="403 Forbidden",
                error_message="You do not have permission to perform this action.",
            ),
            403,
        )

    @app.errorhandler(404)
    def not_found(_):
        return (
            render_template(
                "base.html",
                error_title="404 Not Found",
                error_message="The page you requested could not be found.",
            ),
            404,
        )

    with app.app_context():
        db.create_all()

    return app
