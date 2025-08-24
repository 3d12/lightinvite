from lightinvite.db import get_db


class TestAdminAuthentication:
    """Test admin authentication and authorization."""
    
    def test_admin_dashboard_with_valid_key(self, auth):
        """Test accessing admin dashboard with valid key."""
        response = auth.get_with_admin('test_admin_key', '/admin/')
        assert response.status_code == 200
        assert b'Admin Dashboard' in response.data
        assert b'Total Invitees' in response.data
    
    def test_admin_dashboard_without_key(self, client):
        """Test accessing admin dashboard without key."""
        response = client.get('/admin/')
        assert response.status_code == 404  # Should hide admin routes
    
    def test_admin_dashboard_with_invalid_key(self, client):
        """Test accessing admin dashboard with invalid key."""
        response = client.get('/admin/?admin=wrong_key')
        assert response.status_code == 404  # Should hide admin routes
    
    def test_all_admin_routes_protected(self, client):
        """Test that all admin routes are protected."""
        admin_routes = [
            '/admin/',
            '/admin/invitee/new',
            '/admin/invitee/1',
            '/admin/invitee/1/edit'
        ]
        
        for route in admin_routes:
            response = client.get(route)
            assert response.status_code == 404


class TestAdminDashboard:
    """Test admin dashboard functionality."""
    
    def test_dashboard_shows_statistics(self, auth):
        """Test that dashboard shows correct statistics."""
        response = auth.get_with_admin('test_admin_key', '/admin/')
        assert response.status_code == 200
        
        # Check for statistics
        assert b'3' in response.data  # Total invitees
        assert b'2' in response.data  # Responses (Alice and Bob)
    
    def test_dashboard_shows_invitee_list(self, auth):
        """Test that dashboard shows list of invitees."""
        response = auth.get_with_admin('test_admin_key', '/admin/')
        assert response.status_code == 200
        
        # Check for invitee names
        assert b'Alice Johnson' in response.data
        assert b'Bob Smith' in response.data
        assert b'Carol Davis' in response.data
        
        # Check for status badges
        assert b'Responded' in response.data
        assert b'Pending' in response.data
    
    def test_dashboard_shows_rsvp_status(self, auth):
        """Test that dashboard shows RSVP status correctly."""
        response = auth.get_with_admin('test_admin_key', '/admin/')
        assert response.status_code == 200
        
        # Alice should show as responded
        assert b'status-responded' in response.data
        # Carol should show as pending
        assert b'status-pending' in response.data


class TestCreateInvitee:
    """Test creating new invitees."""
    
    def test_create_invitee_form(self, auth):
        """Test displaying the create invitee form."""
        response = auth.get_with_admin('test_admin_key', '/admin/invitee/new')
        assert response.status_code == 200
        assert b'Add New Invitee' in response.data
        assert b'<input type="text" name="name"' in response.data
    
    def test_create_invitee_success(self, auth, app):
        """Test successfully creating a new invitee."""
        response = auth.post_with_admin('test_admin_key', '/admin/invitee/create', data={
            'name': 'Eve Wilson'
        })
        
        assert response.status_code == 302  # Redirect to dashboard
        
        # Verify invitee was created
        with app.app_context():
            db = get_db()
            invitee = db.execute(
                'SELECT * FROM event_invites WHERE name = ?',
                ('Eve Wilson',)
            ).fetchone()
            
            assert invitee is not None
            assert invitee['name'] == 'Eve Wilson'
            assert len(invitee['invite_token']) == 32  # Should have generated token
    
    def test_create_invitee_validation(self, auth):
        """Test validation when creating invitee."""
        # Test empty name
        response = auth.post_with_admin('test_admin_key', '/admin/invitee/create', data={
            'name': ''
        })
        assert response.status_code == 200  # Should return form with error
        assert b'Name is required' in response.data
        
        # Test name too long
        long_name = 'x' * 201
        response = auth.post_with_admin('test_admin_key', '/admin/invitee/create', data={
            'name': long_name
        })
        assert response.status_code == 200
        assert b'Name must be 200 characters or less' in response.data


class TestViewInvitee:
    """Test viewing invitee details."""
    
    def test_view_invitee_with_rsvp(self, auth):
        """Test viewing invitee who has submitted RSVP."""
        response = auth.get_with_admin('test_admin_key', '/admin/invitee/1')  # Alice
        assert response.status_code == 200
        
        assert b'Alice Johnson' in response.data
        assert b'ujte50NLYPy35gQLCdFbKWj5MvuCtest' in response.data
        assert b'RSVP Response' in response.data
        assert b'2 person' in response.data  # Group size
    
    def test_view_invitee_without_rsvp(self, auth):
        """Test viewing invitee who hasn't submitted RSVP."""
        response = auth.get_with_admin('test_admin_key', '/admin/invitee/3')  # Carol
        assert response.status_code == 200
        
        assert b'Carol Davis' in response.data
        assert b'1MnxMaKdG7DLQc1ufIXxWfVWPOJwtest' in response.data
        assert b'No response yet' in response.data
    
    def test_view_nonexistent_invitee(self, auth):
        """Test viewing invitee that doesn't exist."""
        response = auth.get_with_admin('test_admin_key', '/admin/invitee/999')
        assert response.status_code == 302  # Redirect to dashboard


class TestEditInvitee:
    """Test editing invitees."""
    
    def test_edit_invitee_form(self, auth):
        """Test displaying the edit invitee form."""
        response = auth.get_with_admin('test_admin_key', '/admin/invitee/1/edit')
        assert response.status_code == 200
        
        assert b'Edit Invitee' in response.data
        assert b'Alice Johnson' in response.data  # Pre-filled name
        assert b'ujte50NLYPy35gQLCdFbKWj5MvuCtest' in response.data  # Current token display
    
    def test_update_invitee_success(self, auth, app):
        """Test successfully updating an invitee."""
        response = auth.post_with_admin('test_admin_key', '/admin/invitee/1/update', data={
            'name': 'Alice Johnson Updated'
        })
        
        assert response.status_code == 302  # Redirect to invitee detail
        
        # Verify update
        with app.app_context():
            db = get_db()
            invitee = db.execute(
                'SELECT * FROM event_invites WHERE id = ?',
                (1,)
            ).fetchone()
            
            assert invitee['name'] == 'Alice Johnson Updated'
            assert invitee['invite_token'] == 'ujte50NLYPy35gQLCdFbKWj5MvuCtest'  # Token unchanged
    
    def test_update_invitee_validation(self, auth):
        """Test validation when updating invitee."""
        # Test empty name
        response = auth.post_with_admin('test_admin_key', '/admin/invitee/1/update', data={
            'name': ''
        })
        assert response.status_code == 302  # Redirect back to edit form


class TestDeleteInvitee:
    """Test deleting invitees."""
    
    def test_delete_invitee_with_rsvp(self, auth, app):
        """Test deleting invitee who has RSVP data."""
        response = auth.post_with_admin('test_admin_key', '/admin/invitee/1/delete')
        assert response.status_code == 302  # Redirect to dashboard
        
        # Verify deletion (cascading)
        with app.app_context():
            db = get_db()
            
            # Invitee should be deleted
            invitee = db.execute('SELECT * FROM event_invites WHERE id = ?', (1,)).fetchone()
            assert invitee is None
            
            # RSVP should be deleted
            rsvp = db.execute('SELECT * FROM rsvp_responses WHERE invite_id = ?', (1,)).fetchone()
            assert rsvp is None
            
    def test_delete_invitee_without_rsvp(self, auth, app):
        """Test deleting invitee who has no RSVP data."""
        response = auth.post_with_admin('test_admin_key', '/admin/invitee/3/delete')
        assert response.status_code == 302
        
        # Verify deletion
        with app.app_context():
            db = get_db()
            invitee = db.execute('SELECT * FROM event_invites WHERE id = ?', (3,)).fetchone()
            assert invitee is None
    
    def test_delete_nonexistent_invitee(self, auth):
        """Test deleting invitee that doesn't exist."""
        response = auth.post_with_admin('test_admin_key', '/admin/invitee/999/delete')
        assert response.status_code == 302


class TestRegenerateToken:
    """Test token regeneration functionality."""
    
    def test_regenerate_token_success(self, auth, app):
        """Test successfully regenerating a token."""
        # Get original token
        with app.app_context():
            db = get_db()
            original_invitee = db.execute('SELECT * FROM event_invites WHERE id = ?', (1,)).fetchone()
            original_token = original_invitee['invite_token']
        
        response = auth.post_with_admin('test_admin_key', '/admin/invitee/1/regenerate-token')
        assert response.status_code == 302
        
        # Verify token was changed
        with app.app_context():
            db = get_db()
            updated_invitee = db.execute('SELECT * FROM event_invites WHERE id = ?', (1,)).fetchone()
            new_token = updated_invitee['invite_token']
            
            assert new_token != original_token
            assert len(new_token) == 32
    
    def test_regenerate_token_nonexistent_invitee(self, auth):
        """Test regenerating token for nonexistent invitee."""
        response = auth.post_with_admin('test_admin_key', '/admin/invitee/999/regenerate-token')
        assert response.status_code == 302


class TestAdminInputValidation:
    """Test input validation and security in admin functions."""
    
    def test_admin_xss_protection(self, auth, app):
        """Test XSS protection in admin forms."""
        malicious_script = '<script>alert("xss")</script>'
        
        response = auth.post_with_admin('test_admin_key', '/admin/invitee/create', data={
            'name': malicious_script
        })
        
        assert response.status_code == 302
        
        # Verify script is stored as plain text
        with app.app_context():
            db = get_db()
            invitee = db.execute(
                'SELECT * FROM event_invites WHERE name = ?',
                ('<script>alert("xss")</script>',)
            ).fetchone()
            
            assert invitee['name'] == malicious_script  # Stored as-is, not executed
    
    def test_admin_sql_injection_protection(self, auth, app):
        """Test SQL injection protection in admin functions."""
        malicious_input = "'; DROP TABLE event_invites; --"
        
        response = auth.post_with_admin('test_admin_key', '/admin/invitee/create', data={
            'name': malicious_input
        })
        
        # Verify table still exists
        with app.app_context():
            db = get_db()
            count = db.execute('SELECT COUNT(*) FROM event_invites').fetchone()[0]
            assert count >= 3  # Original test data should still exist


class TestAdminTokenGeneration:
    """Test token generation in admin functions."""
    
    def test_token_uniqueness(self, auth, app):
        """Test that generated tokens are unique."""
        # Create multiple invitees and check token uniqueness
        tokens = set()
        
        for i in range(5):
            response = auth.post_with_admin('test_admin_key', '/admin/invitee/create', data={
                'name': f'Test User {i}'
            })
            assert response.status_code == 302
        
        # Check all tokens are unique
        with app.app_context():
            db = get_db()
            all_tokens = db.execute('SELECT invite_token FROM event_invites').fetchall()
            
            for token_row in all_tokens:
                token = token_row['invite_token']
                assert token not in tokens
                tokens.add(token)
                assert len(token) == 32
    
    def test_token_collision_handling(self, auth, app, monkeypatch):
        """Test handling of token collisions (though very unlikely)."""
        # Mock generate_invite_token to return same token twice, then unique
        call_count = 0
        def mock_generate_token():
            nonlocal call_count
            call_count += 1
            if call_count <= 2:
                return 'duplicate_token_for_testing_purposes'
            return 'unique_token_after_collision_detected'
        
        monkeypatch.setattr('lightinvite.admin.generate_invite_token', mock_generate_token)
        
        # Create first invitee with the duplicate token
        with app.app_context():
            db = get_db()
            db.execute(
                'INSERT INTO event_invites (invite_token, name) VALUES (?, ?)',
                ('duplicate_token_for_testing_purposes', 'Existing User')
            )
            db.commit()
        
        # Try to create second invitee - should get unique token
        response = auth.post_with_admin('test_admin_key', '/admin/invitee/create', data={
            'name': 'New User'
        })
        
        assert response.status_code == 302
        
        # Verify the new user got the unique token
        with app.app_context():
            db = get_db()
            new_invitee = db.execute(
                'SELECT * FROM event_invites WHERE name = ?',
                ('New User',)
            ).fetchone()
            
            assert new_invitee['invite_token'] == 'unique_token_after_collision_detected'

class TestQRCodeGeneration:
    """Test QR code generation functionality."""
    
    def test_view_qr_code_success(self, auth):
        """Test viewing QR code in browser."""
        response = auth.get_with_admin('test_admin_key', '/admin/invitee/1/qr-code/view')
        assert response.status_code == 200
        assert response.content_type == 'image/png'
        
        # Verify we got image data
        assert len(response.data) > 0
        
        # Basic check that it's PNG data (starts with PNG signature)
        assert response.data.startswith(b'\x89PNG')
    
    def test_download_qr_code_success(self, auth):
        """Test downloading QR code as PNG file."""
        response = auth.get_with_admin('test_admin_key', '/admin/invitee/1/qr-code/download')
        assert response.status_code == 200
        assert response.content_type == 'image/png'
        
        # Check Content-Disposition header for download
        assert 'attachment' in response.headers.get('Content-Disposition', '')
        assert 'invitation_qr_Alice_Johnson.png' in response.headers.get('Content-Disposition', '')
        
        # Verify we got PNG image data
        assert len(response.data) > 0
        assert response.data.startswith(b'\x89PNG')
    
    def test_qr_code_with_special_characters_in_name(self, auth, app):
        """Test QR code generation with special characters in name."""
        # Create invitee with special characters
        with app.app_context():
            from lightinvite.db import generate_invite_token
            db = get_db()
            token = generate_invite_token()
            db.execute(
                'INSERT INTO event_invites (invite_token, name) VALUES (?, ?)',
                (token, 'María José & John-Smith!')
            )
            db.commit()
            
            # Get the ID of the new invitee
            invitee = db.execute(
                'SELECT id FROM event_invites WHERE invite_token = ?',
                (token,)
            ).fetchone()
            invitee_id = invitee['id']
        
        response = auth.get_with_admin('test_admin_key', f'/admin/invitee/{invitee_id}/qr-code/download')
        assert response.status_code == 200
        
        # Check that filename was sanitized properly
        content_disposition = response.headers.get('Content-Disposition', '')
        assert 'invitation_qr_Mara_Jos__John-Smith.png' in content_disposition or \
               'invitation_qr_Maria_Jose__John-Smith.png' in content_disposition
    
    def test_qr_code_nonexistent_invitee(self, auth):
        """Test QR code generation for nonexistent invitee."""
        response = auth.get_with_admin('test_admin_key', '/admin/invitee/999/qr-code/download')
        assert response.status_code == 302  # Redirect to dashboard
        
        response = auth.get_with_admin('test_admin_key', '/admin/invitee/999/qr-code/view')
        assert response.status_code == 302  # Redirect to dashboard
    
    def test_qr_code_unauthorized_access(self, client):
        """Test that QR code routes are protected."""
        # Without admin key
        response = client.get('/admin/invitee/1/qr-code')
        assert response.status_code == 404
        
        response = client.get('/admin/invitee/1/qr-code/view')
        assert response.status_code == 404
        
        # With wrong admin key
        response = client.get('/admin/invitee/1/qr-code?admin=wrong_key')
        assert response.status_code == 404
    
    def test_qr_code_content_validity(self, auth, app):
        """Test that QR code contains correct URL."""
        import qrcode
        from flask import url_for
        from PIL import Image, ImageChops
        from io import BytesIO
        
        response = auth.get_with_admin('test_admin_key', '/admin/invitee/1/qr-code/view')
        assert response.status_code == 200
        
        # Verify the QR code can be decoded back to the original URL
        actual_img = Image.open(BytesIO(response.data))
        
        assert actual_img.format == 'PNG'
        assert actual_img.size[0] > 0 and actual_img.size[1] > 0
        assert actual_img.size[0] == actual_img.size[1]

        # Generate expected QR code using same settings
        with app.test_request_context('/'):
            test_url = url_for('main.index', v='ujte50NLYPy35gQLCdFbKWj5MvuCtest', _external=True)
        qr_expected = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr_expected.add_data(test_url)
        qr_expected.make(fit=True)
        expected_img = qr_expected.make_image(fill_color="black", back_color="white")
        
        # Verify content match
        # If images are identical, diff should be completely black
        img_diff = ImageChops.difference(expected_img, actual_img)
        assert img_diff.getbbox() is None, "Generated QR code doesn't match expected QR code"


class TestQRCodeUI:
    """Test QR code UI integration."""
    
    def test_dashboard_shows_qr_buttons(self, auth):
        """Test that admin dashboard shows QR code buttons."""
        response = auth.get_with_admin('test_admin_key', '/admin/')
        assert response.status_code == 200
        
        # Check for QR code buttons
        assert b'QR' in response.data
        
        # Check for proper URLs
        assert b'/admin/invitee/1/qr-code/view' in response.data
        assert b'/admin/invitee/1/qr-code' in response.data
    
    def test_invitee_detail_shows_qr_options(self, auth):
        """Test that invitee detail page shows QR code options."""
        response = auth.get_with_admin('test_admin_key', '/admin/invitee/1')
        assert response.status_code == 200
        
        # Check for QR code section
        assert b'QR Code Options' in response.data
        assert b'View QR Code' in response.data
        assert b'Download QR Code' in response.data
        assert b'View opens QR code in new tab' in response.data
        assert b'Download saves as PNG file' in response.data


class TestQRCodeGenerationFunction:
    """Test the QR code generation function itself."""
    
    def test_generate_qr_code_function(self, app):
        """Test the generate_qr_code function directly."""
        import qrcode
        from PIL import Image, ImageChops
        from io import BytesIO
        from lightinvite.admin import generate_qr_code
        
        test_url = "http://example.com/test"
        test_name = "Test User"
        
        qr_buffer = generate_qr_code(test_url, test_name)
        
        # Verify we got a BytesIO object with PNG data
        assert qr_buffer is not None
        qr_buffer.seek(0)
        data = qr_buffer.read()
        
        assert len(data) > 0
        assert data.startswith(b'\x89PNG')

        # Generate expected QR code using same settings
        qr_expected = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr_expected.add_data(test_url)
        qr_expected.make(fit=True)
        expected_img = qr_expected.make_image(fill_color="black", back_color="white")
        
        # Verify content match
        # If images are identical, diff should be completely black
        qr_buffer.seek(0)
        actual_img = Image.open(qr_buffer)
        img_diff = ImageChops.difference(expected_img, actual_img)
        assert img_diff.getbbox() is None, "Generated QR code doesn't match expected QR code"
