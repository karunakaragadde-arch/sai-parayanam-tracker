"""
Main application routes
"""
from flask import render_template
from app.main import bp


@bp.route('/')
@bp.route('/index')
def index():
    """Home page"""
    return render_template('index.html', title='Sai Parayanam Tracker')