"""
Database utilities and initialization
"""
from app import db


def init_database():
    """Initialize the database with tables"""
    db.create_all()


def reset_database():
    """Reset the database (drop and recreate all tables)"""
    db.drop_all()
    db.create_all()


def seed_database():
    """Seed the database with initial data"""
    # This will be implemented when models are ready
    pass