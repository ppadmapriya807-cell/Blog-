import os
import click
from flask import Flask, render_template

from config import Config
from extensions import db, login_manager, migrate
from models import User, Category, Notification, Bookmark


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # --- Extensions ---------------------------------------------------------
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # --- Blueprints -----------------------------------------------------------
    from routes.main import main_bp
    from routes.auth import auth_bp
    from routes.blog import blog_bp
    from routes.comments import comments_bp
    from routes.dashboard import dashboard_bp
    from routes.profile import profile_bp
    from routes.admin import admin_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(blog_bp)
    app.register_blueprint(comments_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(admin_bp)

    # --- Login manager user loader -------------------------------------------
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # --- Template helpers available in every template -----------------------
    @app.context_processor
    def inject_globals():
        from datetime import datetime
        from utils.helpers import time_ago
        unread_count = 0
        from flask_login import current_user
        if current_user.is_authenticated:
            unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        return {
            "site_name": app.config["SITE_NAME"],
            "site_tagline": app.config["SITE_TAGLINE"],
            "nav_categories": Category.query.limit(7).all(),
            "time_ago": time_ago,
            "unread_notifications": unread_count,
            "now_year": datetime.utcnow().year,
        }

    # --- Error pages -----------------------------------------------------------
    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(500)
    def server_error(e):
        return render_template("errors/500.html"), 500

    # --- CLI commands -----------------------------------------------------------
    @app.cli.command("init-db")
    def init_db():
        """Create all tables (alternative to running schema.sql directly)."""
        db.create_all()
        click.echo("Database tables created.")

    @app.cli.command("seed-db")
    def seed_db():
        """Populate the database with sample categories, users, and posts."""
        from seed import run_seed
        run_seed()
        click.echo("Database seeded with sample data.")

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
