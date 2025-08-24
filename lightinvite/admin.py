from flask import (
    Blueprint, flash, redirect, render_template, request, url_for, abort,
    send_file
)
import qrcode
import qrcode.image.pil
from io import BytesIO
import os

from lightinvite.db import get_db, generate_invite_token
from lightinvite.auth import check_admin_key

bp = Blueprint('admin', __name__, url_prefix='/admin')


@bp.before_request
def require_admin():
    """Require admin key for all admin routes."""
    if not check_admin_key():
        abort(404)  # Hide admin routes from unauthorized users

def generate_qr_code(url, invitee_name):
    """Generate QR code for the given URL."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(url)
    qr.make(fit=True)

    # Create QR code image with PIL
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Convert to bytes for sending
    img_buffer = BytesIO()
    img.save(img_buffer, format='PNG')
    img_buffer.seek(0)
    
    return img_buffer

@bp.route('/')
def dashboard():
    """Admin dashboard showing all invitees and their RSVP status."""
    db = get_db()
    
    # Get all invitees with their RSVP status
    invitees = db.execute('''
        SELECT 
            ei.*,
            rr.id as rsvp_id,
            rr.group_size,
            rr.updated as rsvp_updated
        FROM event_invites ei
        LEFT JOIN rsvp_responses rr ON ei.id = rr.invite_id
        GROUP BY ei.id
        ORDER BY ei.created DESC
    ''').fetchall()

    return render_template('admin/dashboard.html', invitees=invitees)


@bp.route('/invitee/new')
def new_invitee():
    """Show form to create new invitee."""
    return render_template('admin/invitee_form.html')


@bp.route('/invitee/create', methods=['POST'])
def create_invitee():
    """Create a new invitee."""
    name = request.form['name'].strip()
    error = None

    if not name:
        error = 'Name is required.'
    elif len(name) > 200:
        error = 'Name must be 200 characters or less.'

    if error is None:
        db = get_db()
        try:
            # Generate unique token
            token = generate_invite_token()
            
            # Ensure token is unique (very unlikely collision, but safe)
            while db.execute('SELECT id FROM event_invites WHERE invite_token = ?', (token,)).fetchone():
                token = generate_invite_token()
            
            db.execute(
                'INSERT INTO event_invites (invite_token, name) VALUES (?, ?)',
                (token, name)
            )
            db.commit()
            flash(f'Invitee created successfully! Token: {token}')
            return redirect(url_for('admin.dashboard', admin=request.args.get('admin')))
        except db.Error as e:
            error = f"Database error: {e}"

    flash(error)
    return render_template('admin/invitee_form.html', name=name)


@bp.route('/invitee/<int:id>')
def view_invitee(id):
    """View detailed information about an invitee."""
    db = get_db()
    
    # Get invitee details
    invitee = db.execute('SELECT * FROM event_invites WHERE id = ?', (id,)).fetchone()
    if not invitee:
        flash('Invitee not found.')
        return redirect(url_for('admin.dashboard', admin=request.args.get('admin')))
    
    # Get RSVP details if exists
    rsvp = db.execute('SELECT * FROM rsvp_responses WHERE invite_id = ?', (id,)).fetchone()
    
    return render_template('admin/invitee_detail.html', 
                         invitee=invitee, 
                         rsvp=rsvp)


@bp.route('/invitee/<int:id>/edit')
def edit_invitee(id):
    """Show form to edit invitee."""
    db = get_db()
    invitee = db.execute('SELECT * FROM event_invites WHERE id = ?', (id,)).fetchone()
    
    if not invitee:
        flash('Invitee not found.')
        return redirect(url_for('admin.dashboard', admin=request.args.get('admin')))
    
    return render_template('admin/invitee_form.html', invitee=invitee, editing=True)


@bp.route('/invitee/<int:id>/update', methods=['POST'])
def update_invitee(id):
    """Update an invitee."""
    name = request.form['name'].strip()
    error = None

    if not name:
        error = 'Name is required.'
    elif len(name) > 200:
        error = 'Name must be 200 characters or less.'

    if error is None:
        db = get_db()
        try:
            db.execute(
                'UPDATE event_invites SET name = ? WHERE id = ?',
                (name, id)
            )
            db.commit()
            flash('Invitee updated successfully!')
            return redirect(url_for('admin.view_invitee', id=id, admin=request.args.get('admin')))
        except db.Error as e:
            error = f"Database error: {e}"

    flash(error)
    return redirect(url_for('admin.edit_invitee', id=id, admin=request.args.get('admin')))

@bp.route('/invitee/<int:id>/qr-code/download')
def generate_qr_code_route(id):
    """Generate and serve QR code for an invitee's invitation link."""
    db = get_db()
    invitee = db.execute('SELECT * FROM event_invites WHERE id = ?', (id,)).fetchone()
    
    if not invitee:
        flash('Invitee not found.')
        return redirect(url_for('admin.dashboard', admin=request.args.get('admin')))
    
    # Generate the invitation URL
    invite_url = url_for('main.index', v=invitee['invite_token'], _external=True)
    
    # Generate QR code
    qr_buffer = generate_qr_code(invite_url, invitee['name'])
    
    # Create filename for download
    safe_name = "".join(c for c in invitee['name'] if c.isalnum() or c in (' ', '-', '_')).rstrip()
    filename = f"invitation_qr_{safe_name.replace(' ', '_')}.png"
    
    return send_file(
        qr_buffer,
        mimetype='image/png',
        as_attachment=True,
        download_name=filename
    )

@bp.route('/invitee/<int:id>/qr-code/view')
def view_qr_code(id):
    """Display QR code in browser for an invitee's invitation link."""
    db = get_db()
    invitee = db.execute('SELECT * FROM event_invites WHERE id = ?', (id,)).fetchone()
    
    if not invitee:
        flash('Invitee not found.')
        return redirect(url_for('admin.dashboard', admin=request.args.get('admin')))
    
    # Generate the invitation URL
    invite_url = url_for('main.index', v=invitee['invite_token'], _external=True)
    
    # Generate QR code
    qr_buffer = generate_qr_code(invite_url, invitee['name'])
    
    return send_file(
        qr_buffer,
        mimetype='image/png'
    )

@bp.route('/invitee/<int:id>/delete', methods=['POST'])
def delete_invitee(id):
    """Delete an invitee and all related data."""
    db = get_db()
    try:
        # Get invitee name for confirmation message
        invitee = db.execute('SELECT name FROM event_invites WHERE id = ?', (id,)).fetchone()
        if not invitee:
            flash('Invitee not found.')
            return redirect(url_for('admin.dashboard', admin=request.args.get('admin')))
        
        # Delete related data (cascading delete)
        db.execute('DELETE FROM rsvp_responses WHERE invite_id = ?', (id,))
        
        # Delete invitee
        db.execute('DELETE FROM event_invites WHERE id = ?', (id,))
        db.commit()
        
        flash(f'Invitee "{invitee["name"]}" and all related data deleted successfully.')
    except db.Error as e:
        flash(f'Error deleting invitee: {e}')
    
    return redirect(url_for('admin.dashboard', admin=request.args.get('admin')))


@bp.route('/invitee/<int:id>/regenerate-token', methods=['POST'])
def regenerate_token(id):
    """Regenerate the invite token for an invitee."""
    db = get_db()
    try:
        # Generate new unique token
        token = generate_invite_token()
        
        # Ensure token is unique
        while db.execute('SELECT id FROM event_invites WHERE invite_token = ?', (token,)).fetchone():
            token = generate_invite_token()
        
        db.execute(
            'UPDATE event_invites SET invite_token = ? WHERE id = ?',
            (token, id)
        )
        db.commit()
        flash(f'New token generated: {token}')
    except db.Error as e:
        flash(f'Error regenerating token: {e}')
    
    return redirect(url_for('admin.view_invitee', id=id, admin=request.args.get('admin')))
