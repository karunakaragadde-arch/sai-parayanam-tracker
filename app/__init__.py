"""
Sai Parayanam Tracker Application Factory
"""
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_mail import Mail
from config import Config

# Initialize extensions
db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
mail = Mail()


def create_app(config_class=Config):
    """Application factory pattern"""
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Initialize extensions with app
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'warning'
    mail.init_app(app)
    
    # Initialize OAuth
    from app.auth.oauth import init_oauth
    oauth, google = init_oauth(app)
    app.oauth = oauth
    app.google = google
    
    # Set up user loader for Flask-Login
    @login_manager.user_loader
    def load_user(user_id):
        from app.models.user import User
        return User.query.get(int(user_id))
    
    # Initialize permissions system
    from app.auth.permissions import init_permissions
    init_permissions(app)
    
    # Set up logging
    if not app.debug and not app.testing:
        from app.utils.logging import setup_logging
        setup_logging(app)
    
    # Register blueprints
    from app.auth import bp as auth_bp
    app.register_blueprint(auth_bp, url_prefix='/auth')
    
    from app.main import bp as main_bp
    app.register_blueprint(main_bp)
    
    from app.api import bp as api_bp
    app.register_blueprint(api_bp, url_prefix='/api')
    
    # Register error handlers
    from app.main import errors
    app.register_error_handler(404, errors.not_found_error)
    app.register_error_handler(403, errors.forbidden_error)
    app.register_error_handler(500, errors.internal_error)
    
    return app


# Import models to ensure they are registered with SQLAlchemy
from app import models