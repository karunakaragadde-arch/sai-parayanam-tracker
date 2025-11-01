"""
Authentication routes for Google OAuth
"""
from flask import render_template, redirect, url_for, flash, current_app, session
from flask_login import login_user, logout_user, current_user
from authlib.integrations.base_client import OAuthError
from app.auth import bp
from app.models.user import User
from app import db


@bp.route('/login')
def login():
    """Initiate Google OAuth login"""
    from flask import request
    
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    # Store the next parameter for redirect after login
    next_page = request.args.get('next')
    if next_page:
        session['next'] = next_page
    
    # Check if Google OAuth is configured
    google = getattr(current_app, 'google', None)
    if not google:
        flash('Google OAuth is not configured. Please use test login for development.', 'warning')
        return render_template('auth/login.html')
    
    try:
        redirect_uri = url_for('auth.callback', _external=True)
        return google.authorize_redirect(redirect_uri)
    except Exception as e:
        current_app.logger.error(f"OAuth login error: {str(e)}")
        flash('Authentication service is currently unavailable. Please use test login.', 'error')
        return render_template('auth/login.html')


@bp.route('/test-login')
def test_login():
    """Test login route for development - bypasses Google OAuth"""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    # Create or get a test user
    test_user = User.query.filter_by(email='test@example.com').first()
    
    if not test_user:
        # Create a test user
        test_user = User(
            google_id='test-user-123',
            email='test@example.com',
            name='Test User',
            profile_picture=None
        )
        db.session.add(test_user)
        db.session.commit()
        flash('Test user created successfully!', 'success')
    
    # Log in the test user
    login_user(test_user, remember=True)
    flash(f'Logged in as {test_user.name} (Test Mode)', 'success')
    
    # Redirect to next page or dashboard
    next_page = session.pop('next', None)
    return redirect(next_page or url_for('main.dashboard'))


@bp.route('/callback')
def callback():
    """Handle Google OAuth callback"""
    try:
        google = current_app.google
        token = google.authorize_access_token()
        
        if not token:
            flash('Authentication failed. Please try again.', 'error')
            return redirect(url_for('auth.login'))
        
        # Get user info from Google
        user_info = token.get('userinfo')
        if not user_info:
            # Fallback: get user info from Google API
            resp = google.parse_id_token(token)
            user_info = resp
        
        if not user_info or not user_info.get('email'):
            flash('Unable to retrieve user information from Google. Please try again.', 'error')
            return redirect(url_for('auth.login'))
        
        # Create or get user
        user = get_or_create_user(user_info)
        if not user:
            flash('Unable to create user account. Please contact support.', 'error')
            return redirect(url_for('auth.login'))
        
        # Log in the user
        login_user(user, remember=True)
        flash(f'Welcome, {user.name}!', 'success')
        
        # Redirect to next page or dashboard
        next_page = session.pop('next', None)
        return redirect(next_page or url_for('main.index'))
        
    except OAuthError as e:
        current_app.logger.error(f"OAuth callback error: {str(e)}")
        flash('Authentication failed. Please try again.', 'error')
        return redirect(url_for('auth.login'))
    except Exception as e:
        current_app.logger.error(f"Unexpected callback error: {str(e)}")
        flash('An unexpected error occurred. Please try again.', 'error')
        return redirect(url_for('auth.login'))


@bp.route('/logout')
def logout():
    """Logout user and redirect to home page"""
    if current_user.is_authenticated:
        flash(f'Goodbye, {current_user.name}!', 'info')
        logout_user()
    return redirect(url_for('main.index'))


@bp.route('/profile')
def profile():
    """User profile page"""
    if not current_user.is_authenticated:
        flash('Please log in to view your profile.', 'warning')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/profile.html', user=current_user)


def get_or_create_user(user_info):
    """Get existing user or create new user from Google OAuth info"""
    try:
        google_id = user_info.get('sub')  # Google's unique user ID
        email = user_info.get('email')
        name = user_info.get('name')
        picture = user_info.get('picture')
        
        if not google_id or not email or not name:
            current_app.logger.error(f"Incomplete user info from Google: {user_info}")
            return None
        
        # Try to find existing user by Google ID first
        user = User.query.filter_by(google_id=google_id).first()
        
        if user:
            # Update user info in case it changed
            user.email = email
            user.name = name
            if picture:
                user.profile_picture = picture
            user.is_active = True
            db.session.commit()
            return user
        
        # Check if user exists with same email but different Google ID
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            # Update the existing user with Google ID
            existing_user.google_id = google_id
            existing_user.name = name
            if picture:
                existing_user.profile_picture = picture
            existing_user.is_active = True
            db.session.commit()
            return existing_user
        
        # Create new user
        user = User(
            google_id=google_id,
            email=email,
            name=name,
            profile_picture=picture,
            is_active=True
        )
        
        db.session.add(user)
        db.session.commit()
        
        current_app.logger.info(f"Created new user: {user.email}")
        return user
        
    except Exception as e:
        current_app.logger.error(f"Error creating/updating user: {str(e)}")
        db.session.rollback()
        return None