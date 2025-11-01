"""
Google OAuth configuration and client setup
"""
from authlib.integrations.flask_client import OAuth
from flask import current_app


def init_oauth(app):
    """Initialize OAuth with the Flask app"""
    oauth = OAuth(app)
    
    # Check if Google OAuth credentials are configured
    client_id = app.config.get('GOOGLE_CLIENT_ID')
    client_secret = app.config.get('GOOGLE_CLIENT_SECRET')
    
    if not client_id or not client_secret or client_id == 'your-google-client-id':
        # OAuth not configured, create a dummy client
        app.logger.warning("Google OAuth not configured. Use /auth/test-login for testing.")
        google = None
    else:
        # Configure Google OAuth client
        google = oauth.register(
            name='google',
            client_id=client_id,
            client_secret=client_secret,
            server_metadata_url='https://accounts.google.com/.well-known/openid_configuration',
            client_kwargs={
                'scope': 'openid email profile'
            }
        )
    
    return oauth, google


def get_google_client():
    """Get the configured Google OAuth client"""
    from flask import current_app
    oauth = current_app.extensions.get('authlib.integrations.flask_client')
    if oauth:
        return oauth.google
    return None