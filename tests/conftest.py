import os
import tempfile
import pytest
from lightinvite import create_app
from lightinvite.db import get_db, init_db


with open(os.path.join(os.path.dirname(__file__), 'data.sql'), 'rb') as f:
    _data_sql = f.read().decode('utf8')


@pytest.fixture
def app():
    """Create and configure a new app instance for each test."""
    # Create a temporary file to isolate the database for each test
    db_fd, db_path = tempfile.mkstemp()

    app = create_app({
        'TESTING': True,
        'DATABASE': db_path,
        'ADMIN_KEY': 'test_admin_key',
    })

    # Create the database and load test data
    with app.app_context():
        init_db()
        get_db().executescript(_data_sql)

    yield app

    # Clean up
    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture
def client(app):
    """A test client for the app."""
    return app.test_client()


@pytest.fixture
def runner(app):
    """A test runner for the app's Click commands."""
    return app.test_cli_runner()


class AuthActions(object):
    def __init__(self, client):
        self._client = client

    def get_with_token(self, token, path='/', **kwargs):
        """Make a GET request with a token parameter."""
        return self._client.get(path, query_string={'v': token}, **kwargs)

    def get_with_admin(self, admin_key, path='/', **kwargs):
        """Make a GET request with an admin key parameter."""
        return self._client.get(path, query_string={'admin': admin_key}, **kwargs)

    def post_with_token(self, token, path, data=None, **kwargs):
        """Make a POST request with a token parameter."""
        return self._client.post(path, query_string={'v': token}, data=data, **kwargs)

    def post_with_admin(self, admin_key, path, data=None, **kwargs):
        """Make a POST request with an admin key parameter."""
        return self._client.post(path, query_string={'admin': admin_key}, data=data, **kwargs)


@pytest.fixture
def auth(client):
    """Authentication helper for tests."""
    return AuthActions(client)
