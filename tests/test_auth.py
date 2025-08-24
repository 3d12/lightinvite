"""Tests for authentication functionality."""
import pytest
from lightinvite.auth import get_invitee_by_token, check_valid_token, check_admin_key
from lightinvite.db import get_db


def test_get_invitee_by_token(app):
    """Test getting invitee by token."""
    with app.app_context():
        # Test with valid token
        invitee = get_invitee_by_token('ujte50NLYPy35gQLCdFbKWj5MvuCtest')
        assert invitee is not None
        assert invitee['name'] == 'Alice Johnson'
        
        # Test with invalid token
        invitee = get_invitee_by_token('invalid_token')
        assert invitee is None
        
        # Test with None token
        invitee = get_invitee_by_token(None)
        assert invitee is None
        
        # Test with empty token
        invitee = get_invitee_by_token('')
        assert invitee is None


def test_check_valid_token(app, client):
    """Test token validation in request context."""
    with app.test_request_context('/?v=ujte50NLYPy35gQLCdFbKWj5MvuCtest'):
        invitee = check_valid_token()
        assert invitee is not None
        assert invitee['name'] == 'Alice Johnson'
    
    with app.test_request_context('/?token=invalid_token'):
        invitee = check_valid_token()
        assert invitee is None
    
    with app.test_request_context('/'):
        invitee = check_valid_token()
        assert invitee is None


def test_check_admin_key(app):
    """Test admin key validation."""
    with app.test_request_context('/?admin=test_admin_key'):
        assert check_admin_key() is True
    
    with app.test_request_context('/?admin=wrong_key'):
        assert check_admin_key() is False
    
    with app.test_request_context('/'):
        assert check_admin_key() is False


class TestAuthenticationFlow:
    """Test authentication flow scenarios."""
    
    def test_valid_token_flow(self, auth):
        """Test complete flow with valid token."""
        response = auth.get_with_token('ujte50NLYPy35gQLCdFbKWj5MvuCtest')
        assert response.status_code == 200
        # Should show RSVP summary since Alice already has an RSVP
        assert b'RSVP Confirmation' in response.data
        assert b'Alice Johnson' in response.data
    
    def test_invalid_token_flow(self, client):
        """Test flow with invalid token."""
        response = client.get('/?v=invalid_token')
        assert response.status_code == 200
        # Should show static page
        assert b'private event invitation system' in response.data
    
    def test_no_token_flow(self, client):
        """Test flow with no token."""
        response = client.get('/')
        assert response.status_code == 200
        # Should show static page
        assert b'private event invitation system' in response.data
    
    def test_admin_key_flow(self, auth):
        """Test flow with admin key."""
        response = auth.get_with_admin('test_admin_key')
        assert response.status_code == 302  # Redirect to admin dashboard
        assert '/admin/' in response.location
    
    def test_invalid_admin_key_flow(self, client):
        """Test flow with invalid admin key."""
        response = client.get('/?admin=wrong_key')
        assert response.status_code == 200
        # Should show static page, not admin
        assert b'private event invitation system' in response.data


def test_token_uniqueness_in_database(app):
    """Test that tokens are unique in the database."""
    with app.app_context():
        db = get_db()
        
        # Try to insert duplicate token (should fail)
        with pytest.raises(db.IntegrityError):
            db.execute(
                'INSERT INTO event_invites (invite_token, name) VALUES (?, ?)',
                ('ujte50NLYPy35gQLCdFbKWj5MvuCtest', 'Duplicate User')
            )


def test_sql_injection_protection(app):
    """Test that SQL injection attempts are prevented."""
    with app.app_context():
        # Attempt SQL injection through token parameter
        malicious_token = "'; DROP TABLE event_invites; --"
        invitee = get_invitee_by_token(malicious_token)
        assert invitee is None
        
        # Verify table still exists
        db = get_db()
        result = db.execute('SELECT COUNT(*) FROM event_invites').fetchone()
        assert result[0] == 3  # Should still have our test data
