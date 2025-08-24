import sqlite3
import secrets
import click
import datetime
from flask import current_app, g


def get_db():
    """Get database connection for the current request."""
    if 'db' not in g:
        # Custom timestamp converters
        # (Python 3.12 deprecated the default timestamp converter for PARSE_DECLTYPES)
        sqlite3.register_converter("TIMESTAMP", lambda e: datetime.datetime.fromisoformat(e.decode()).replace(tzinfo=datetime.timezone.utc) if datetime.datetime.fromisoformat(e.decode()).tzinfo is None else datetime.datetime.fromisoformat(e.decode()))
        sqlite3.register_adapter(datetime, lambda e: e.replace(tzinfo=datetime.timezone.utc).astimezone(datetime.timezone.utc).isoformat().encode() if e.tzinfo is None else e.astimezone(datetime.timezone.utc).isoformat().encode())
        g.db = sqlite3.connect(
            current_app.config['DATABASE'],
            detect_types=sqlite3.PARSE_DECLTYPES
        )
        g.db.row_factory = sqlite3.Row

    return g.db


def close_db(e=None):
    """Close database connection."""
    db = g.pop('db', None)

    if db is not None:
        db.close()


def init_db():
    """Initialize the database with schema."""
    db = get_db()

    with current_app.open_resource('schema.sql') as f:
        db.executescript(f.read().decode('utf8'))


def generate_invite_token():
    """Generate a 32-character base64 token."""
    return secrets.token_urlsafe(32)[:32]


@click.command('init-db')
def init_db_command():
    """Clear the existing data and create new tables."""
    init_db()
    click.echo('Initialized the database.')


@click.command('seed-db')
def seed_db_command():
    """Add sample invitees to the database."""
    db = get_db()
    
    # Sample invitees with their tokens
    invitees = [
        ('alice123', 'Alice Johnson'),
        ('bob456', 'Bob Smith'),
        ('carol789', 'Carol Davis'),
        ('dave101', 'Dave Wilson'),
    ]
    
    for token, name in invitees:
        db.execute(
            'INSERT OR IGNORE INTO event_invites (invite_token, name) VALUES (?, ?)',
            (token, name)
        )
    
    db.commit()
    click.echo('Database seeded with sample invitees.')
    click.echo('Sample tokens: alice123, bob456, carol789, dave101')


def init_app(app):
    """Register database functions with the Flask app."""
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    app.cli.add_command(seed_db_command)
