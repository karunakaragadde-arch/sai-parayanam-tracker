"""
API blueprint for REST endpoints
"""
from flask import Blueprint

bp = Blueprint('api', __name__)

from app.api import routes, community_routes, reporting_routes, group_routes, reading_task_routes