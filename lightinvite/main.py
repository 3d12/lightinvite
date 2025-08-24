from flask import (
    Blueprint, flash, redirect, render_template, request, url_for, send_from_directory
)

from lightinvite.db import get_db
from lightinvite.auth import check_valid_token, get_invitee_by_token, check_admin_key

bp = Blueprint('main', __name__)


@bp.route('/')
def index():
    """Main route - shows static content, admin panel, or RSVP form/summary based on parameters."""
    # Check for admin access first
    if check_admin_key():
        return redirect(url_for('admin.dashboard', admin=request.args.get('admin')))
    
    invitee = check_valid_token()
    
    if not invitee:
        # Show static content for users without valid tokens
        return send_from_directory('static', 'index.html')
    
    # Check if user has already submitted RSVP
    db = get_db()
    existing_rsvp = db.execute(
        'SELECT * FROM rsvp_responses WHERE invite_id = ?',
        (invitee['id'],)
    ).fetchone()

    if existing_rsvp:
        # Show summary if already RSVPed
        return show_rsvp_summary(invitee, existing_rsvp)
    else:
        # Show RSVP form
        return render_template('rsvp_form.html', invitee=invitee)


def show_rsvp_summary(invitee, rsvp):
    """Display RSVP summary with edit option."""
    db = get_db()
    
    return render_template('rsvp_summary.html', 
                         invitee=invitee, 
                         rsvp=rsvp)


@bp.route('/edit')
def edit_rsvp():
    """Show RSVP form with existing data for editing."""
    invitee = check_valid_token()
    
    if not invitee:
        flash('Invalid invitation token.')
        return redirect(url_for('main.index'))
    
    db = get_db()
    existing_rsvp = db.execute(
        'SELECT * FROM rsvp_responses WHERE invite_id = ?',
        (invitee['id'],)
    ).fetchone()
    
    if not existing_rsvp:
        # No existing RSVP, redirect to regular form
        return redirect(url_for('main.index', v=request.args.get('v')))

    return render_template('rsvp_form.html', 
                         invitee=invitee, 
                         existing_rsvp=existing_rsvp,
                         editing=True)


@bp.route('/submit', methods=['POST'])
def submit_rsvp():
    """Handle RSVP form submission."""
    invitee = check_valid_token()
    
    if not invitee:
        flash('Invalid invitation token.')
        return redirect(url_for('main.index'))
    
    group_size = request.form.get('group_size', type=int)
    
    error = None

    if not group_size or group_size < -1 or group_size > 10:
        error = 'Please select a valid group size (1-10).'

    if error is None:
        db = get_db()
        try:
            # Check if updating existing RSVP
            existing_rsvp = db.execute(
                'SELECT * FROM rsvp_responses WHERE invite_id = ?',
                (invitee['id'],)
            ).fetchone()
            
            if existing_rsvp:
                # Update existing RSVP
                db.execute(
                    'UPDATE rsvp_responses SET group_size = ?, updated = CURRENT_TIMESTAMP WHERE id = ?',
                    (group_size, existing_rsvp['id'])
                )
            else:
                # Create new RSVP
                cursor = db.execute(
                    'INSERT INTO rsvp_responses (invite_id, group_size) VALUES (?, ?)',
                    (invitee['id'], group_size)
                )
            
            db.commit()
            flash('RSVP submitted successfully!')
        except db.Error as e:
            error = f"Database error occurred: {e}"

    if error is not None:
        flash(error)

    return redirect(url_for('main.index', v=request.args.get('v')))
