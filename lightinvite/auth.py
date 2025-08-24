from flask import Blueprint, request, current_app
from lightinvite.db import get_db

bp = Blueprint('auth', __name__, url_prefix='/auth')


def get_invitee_by_token(token):
    """Get invitee information by token."""
    if not token:
        return None
    
    db = get_db()
    invitee = db.execute(
        'SELECT * FROM event_invites WHERE invite_token = ?',
        (token,)
    ).fetchone()
    
    return invitee


def check_valid_token():
    """Check if a valid invitation token is provided."""
    token = request.args.get('v')
    return get_invitee_by_token(token)


def check_admin_key():
    """Check if a valid admin key is provided."""
    admin_key = request.args.get('admin')
    return admin_key == current_app.config['ADMIN_KEY']
