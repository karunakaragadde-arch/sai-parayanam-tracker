"""
Basic application tests
"""
import pytest


def test_app_creation(app):
    """Test that the app is created successfully"""
    assert app is not None
    assert app.config['TESTING'] is True


def test_health_endpoint(client):
    """Test the health check endpoint"""
    response = client.get('/api/health')
    assert response.status_code == 200
    
    data = response.get_json()
    assert data['status'] == 'healthy'
    assert data['service'] == 'Sai Parayanam Tracker'


def test_index_page(client):
    """Test the index page loads"""
    response = client.get('/')
    assert response.status_code == 200
    assert b'Sai Parayanam Tracker' in response.data


def test_login_page(client):
    """Test the login page loads"""
    response = client.get('/auth/login')
    assert response.status_code == 200
    assert b'Sign In' in response.data