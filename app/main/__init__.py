"""
Main application blueprint
"""
from flask import Blueprint

bp = Blueprint('main', __name__)

from app.main import routes, community_routes, reporting_routes, group_routes, reading_task_routes, dashboard_routes