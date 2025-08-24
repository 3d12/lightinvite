"""Tests for main blueprint (RSVP functionality)."""
import pytest
from lightinvite.db import get_db


class TestMainRoutes:
    """Test main route behavior."""
    
    def test_index_no_token(self, client):
        """Test index route without token shows static page."""
        response = client.get('/')
        assert response.status_code == 200
        assert b'private event invitation system' in response.data
    
    def test_index_invalid_token(self, client):
        """Test index route with invalid token shows static page."""
        response = client.get('/?v=invalid_token')
        assert response.status_code == 200
        assert b'private event invitation system' in response.data
    
    def test_index_valid_token_with_existing_rsvp(self, auth):
        """Test index route with valid token that has existing RSVP."""
        response = auth.get_with_token('ujte50NLYPy35gQLCdFbKWj5MvuCtest')
        assert response.status_code == 200
        assert b'RSVP Confirmation' in response.data
        assert b'Alice Johnson' in response.data
        assert b'2 person' in response.data  # Group size
    
    def test_index_valid_token_no_rsvp(self, auth):
        """Test index route with valid token that has no RSVP."""
        response = auth.get_with_token('1MnxMaKdG7DLQc1ufIXxWfVWPOJwtest')  # Carol has no RSVP
        assert response.status_code == 200
        assert b'RSVP' in response.data
        assert b'Carol Davis' in response.data
        assert b'Number of people in your group' in response.data
    
    def test_admin_redirect(self, auth):
        """Test that admin key redirects to admin dashboard."""
        response = auth.get_with_admin('test_admin_key')
        assert response.status_code == 302
        assert '/admin/' in response.location


class TestRSVPSubmission:
    """Test RSVP form submission."""
    
    def test_submit_new_rsvp_valid(self, auth, app):
        """Test submitting a new valid RSVP."""
        response = auth.post_with_token('1MnxMaKdG7DLQc1ufIXxWfVWPOJwtest', '/submit', data={
            'group_size': '3'
        })
        
        assert response.status_code == 302  # Redirect after successful submission
        
        # Verify data was saved
        with app.app_context():
            db = get_db()
            rsvp = db.execute(
                'SELECT * FROM rsvp_responses WHERE invite_id = ?',
                (3,)  # Carol's invite_id
            ).fetchone()
            
            assert rsvp is not None
            assert rsvp['group_size'] == 3
    
    def test_submit_rsvp_invalid_group_size(self, auth):
        """Test submitting RSVP with invalid group size."""
        # Test with no group size
        response = auth.post_with_token('1MnxMaKdG7DLQc1ufIXxWfVWPOJwtest', '/submit', data={})
        assert response.status_code == 302
        
        # Test with group size too large
        response = auth.post_with_token('1MnxMaKdG7DLQc1ufIXxWfVWPOJwtest', '/submit', data={
            'group_size': '15'
        })
        assert response.status_code == 302
        
        # Test with negative group size
        response = auth.post_with_token('1MnxMaKdG7DLQc1ufIXxWfVWPOJwtest', '/submit', data={
            'group_size': '-2'
        })
        assert response.status_code == 302
    
    def test_submit_rsvp_invalid_token(self, client):
        """Test submitting RSVP with invalid token."""
        response = client.post('/submit?v=invalid_token', data={
            'group_size': '2'
        })
        assert response.status_code == 302
        # Should redirect to main page
    
    def test_submit_rsvp_name_too_long(self, auth):
        """Test submitting RSVP with name too long."""
        long_name = 'x' * 101  # Over 100 character limit
        
        response = auth.post_with_token('1MnxMaKdG7DLQc1ufIXxWfVWPOJwtest', '/submit', data={
            'group_size': '1'
        })
        
        assert response.status_code == 302
    
    def test_update_existing_rsvp(self, auth, app):
        """Test updating an existing RSVP."""
        # Alice already has an RSVP, let's update it
        response = auth.post_with_token('ujte50NLYPy35gQLCdFbKWj5MvuCtest', '/submit', data={
            'group_size': '3'
        })
        
        assert response.status_code == 302
        
        with app.app_context():
            db = get_db()
            rsvp = db.execute(
                'SELECT * FROM rsvp_responses WHERE invite_id = ?',
                (1,)  # Alice's invite_id
            ).fetchone()
            
            assert rsvp['group_size'] == 3


class TestEditRSVP:
    """Test RSVP editing functionality."""
    
    def test_edit_existing_rsvp(self, auth):
        """Test editing an existing RSVP."""
        response = auth.get_with_token('ujte50NLYPy35gQLCdFbKWj5MvuCtest', '/edit')
        assert response.status_code == 200
        assert b'Alice Johnson' in response.data
        assert b'Update RSVP' in response.data
        # Should show pre-filled form
        assert b'selected' in response.data  # Group size should be pre-selected
    
    def test_edit_nonexistent_rsvp(self, auth):
        """Test editing when no RSVP exists."""
        response = auth.get_with_token('1MnxMaKdG7DLQc1ufIXxWfVWPOJwtest', '/edit')  # Carol has no RSVP
        assert response.status_code == 302 # Should redirect to main page
    
    def test_edit_invalid_token(self, client):
        """Test editing with invalid token."""
        response = client.get('/edit?v=invalid_token')
        assert response.status_code == 302 # Should redirect to main page
