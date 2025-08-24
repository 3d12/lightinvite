"""Tests for database operations."""
import sqlite3
import pytest
import datetime
from lightinvite.db import get_db, generate_invite_token


def test_get_close_db(app):
    """Test database connection handling."""
    with app.app_context():
        db = get_db()
        assert db is get_db()

    # After context, connection should be closed
    with pytest.raises(sqlite3.ProgrammingError) as e:
        db.execute('SELECT 1')

    assert 'closed' in str(e.value)

def test_timestamp_handling(app):
    """Test that timestamps are handled correctly without deprecation warnings."""
    with app.app_context():
        db = get_db()
        
        # Insert a record and verify timestamp handling
        cursor = db.execute(
            'INSERT INTO event_invites (invite_token, name) VALUES (?, ?)',
            ('test_timestamp_token', 'Test User')
        )
        db.commit()
        
        # Retrieve the record and check that created timestamp is a datetime object
        invitee = db.execute(
            'SELECT * FROM event_invites WHERE invite_token = ?',
            ('test_timestamp_token',)
        ).fetchone()
        
        assert invitee is not None
        assert isinstance(invitee['created'], datetime.datetime)
        
        # Clean up
        db.execute('DELETE FROM event_invites WHERE invite_token = ?', ('test_timestamp_token',))
        db.commit()

def test_init_db_command(runner, monkeypatch):
    """Test the init-db command."""
    class Recorder(object):
        called = False

    def fake_init_db():
        Recorder.called = True

    monkeypatch.setattr('lightinvite.db.init_db', fake_init_db)
    result = runner.invoke(args=['init-db'])
    assert 'Initialized' in result.output
    assert Recorder.called


def test_seed_db_command(app, runner):
    """Test the seed-db command."""
    with app.app_context():
        db = get_db()
        result = runner.invoke(args=['seed-db'])
        assert 'Database seeded' in result.output
        assert 'Sample tokens' in result.output


def test_generate_invite_token():
    """Test invite token generation."""
    token1 = generate_invite_token()
    token2 = generate_invite_token()
    
    # Tokens should be 32 characters
    assert len(token1) == 32
    assert len(token2) == 32
    
    # Tokens should be unique
    assert token1 != token2
    
    # Tokens should be URL-safe base64 (alphanumeric + - and _)
    import re
    assert re.match(r'^[A-Za-z0-9_-]+$', token1)
    assert re.match(r'^[A-Za-z0-9_-]+$', token2)


def test_database_schema(app):
    """Test that the database schema is created correctly."""
    with app.app_context():
        db = get_db()
        
        # Test that all tables exist
        tables = db.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        
        table_names = [table['name'] for table in tables]
        assert 'event_invites' in table_names
        assert 'rsvp_responses' in table_names
        
        # Test that indexes exist
        indexes = db.execute(
            "SELECT name FROM sqlite_master WHERE type='index'"
        ).fetchall()
        
        index_names = [index['name'] for index in indexes]
        assert 'idx_invite_token' in index_names
        assert 'idx_invite_id' in index_names
