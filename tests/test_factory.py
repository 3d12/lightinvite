"""Tests for the application factory."""
from lightinvite import create_app


def test_config():
    """Test that the app is created with test config."""
    assert not create_app().testing
    assert create_app({'TESTING': True}).testing


def test_hello(client):
    """Test that the app can handle basic requests."""
    # Without any token or admin key, should serve static page
    response = client.get('/')
    assert response.status_code == 200
    assert b'RSVP' in response.data
    assert b'private event invitation system' in response.data
