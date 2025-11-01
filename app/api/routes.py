"""
API routes placeholder
"""
from flask import jsonify
from app.api import bp


@bp.route('/health')
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'service': 'Sai Parayanam Tracker'})