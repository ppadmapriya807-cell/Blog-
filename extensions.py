"""
Flask extension instances, created here (not bound to an app yet) so that
models.py, routes/*.py, and app.py can all import them without circular
import issues. Each extension is bound to the app inside create_app().
"""

from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate

db = SQLAlchemy()
login_manager = LoginManager()
migrate = Migrate()

login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to continue."
login_manager.login_message_category = "info"
