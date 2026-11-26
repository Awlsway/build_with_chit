"""Tests for authentication guards."""
import time
import pytest
from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient

from backend.app.core.guards import (
    get_current_user, require_clinical_access, optional_user
)
from backend.app.core.errors import authentication_required, clinical_access_denied


def test_get_current_user_valid_session():
    """Test get_current_user with valid session."""
    app = FastAPI()
    app.state.sessions = {
        'valid_token': {
            'user': {'username': 'testuser', 'role': 'admin'},
            'expires': time.monotonic() + 900,
            'scheme': 'http'
        }
    }

    @app.get('/test')
    def route(user: dict = Depends(get_current_user)):
        return user

    client = TestClient(app)
    response = client.get('/test', cookies={'lan_session': 'valid_token'})

    assert response.status_code == 200
    assert response.json()['username'] == 'testuser'


def test_get_current_user_no_cookie():
    """Test get_current_user without session cookie."""
    app = FastAPI()
    app.state.sessions = {}

    @app.get('/test')
    def route(user: dict = Depends(get_current_user)):
        return user

    client = TestClient(app)
    response = client.get('/test')

    assert response.status_code == 401
    assert response.json()['detail']['code'] == 'authentication_required'


def test_get_current_user_expired_session():
    """Test get_current_user with expired session."""
    app = FastAPI()
    app.state.sessions = {
        'expired_token': {
            'user': {'username': 'testuser', 'role': 'admin'},
            'expires': time.monotonic() - 1,  # Expired
            'scheme': 'http'
        }
    }

    @app.get('/test')
    def route(user: dict = Depends(get_current_user)):
        return user

    client = TestClient(app)
    response = client.get('/test', cookies={'lan_session': 'expired_token'})

    assert response.status_code == 401
    assert response.json()['detail']['code'] == 'authentication_required'


def test_get_current_user_scheme_mismatch():
    """Test get_current_user with HTTPS session on HTTP request."""
    app = FastAPI()
    app.state.sessions = {
        'https_token': {
            'user': {'username': 'testuser', 'role': 'admin'},
            'expires': time.monotonic() + 900,
            'scheme': 'https'
        }
    }

    @app.get('/test')
    def route(user: dict = Depends(get_current_user)):
        return user

    client = TestClient(app)
    response = client.get('/test', cookies={'lan_session': 'https_token'})

    assert response.status_code == 401


def test_require_clinical_access_admin():
    """Test require_clinical_access with admin user."""
    app = FastAPI()
    app.state.sessions = {
        'admin_token': {
            'user': {'username': 'admin', 'role': 'admin'},
            'expires': time.monotonic() + 900,
            'scheme': 'http'
        }
    }

    @app.get('/test')
    def route(user: dict = Depends(require_clinical_access)):
        return {'username': user['username'], 'role': user['role']}

    client = TestClient(app)
    response = client.get('/test', cookies={'lan_session': 'admin_token'})

    assert response.status_code == 200
    assert response.json()['role'] == 'admin'


def test_require_clinical_access_officer():
    """Test require_clinical_access with officer user."""
    app = FastAPI()
    app.state.sessions = {
        'officer_token': {
            'user': {'username': 'officer', 'role': 'officer'},
            'expires': time.monotonic() + 900,
            'scheme': 'http'
        }
    }

    @app.get('/test')
    def route(user: dict = Depends(require_clinical_access)):
        return user

    client = TestClient(app)
    response = client.get('/test', cookies={'lan_session': 'officer_token'})

    assert response.status_code == 200
    assert response.json()['role'] == 'officer'


def test_require_clinical_access_guest_denied():
    """Test require_clinical_access denies guest user."""
    app = FastAPI()
    app.state.sessions = {
        'guest_token': {
            'user': {'username': 'guest', 'role': 'guest'},
            'expires': time.monotonic() + 900,
            'scheme': 'http'
        }
    }

    @app.get('/test')
    def route(user: dict = Depends(require_clinical_access)):
        return user

    client = TestClient(app)
    response = client.get('/test', cookies={'lan_session': 'guest_token'})

    assert response.status_code == 403
    assert response.json()['detail']['code'] == 'clinical_access_denied'


def test_optional_user_with_session():
    """Test optional_user with valid session."""
    app = FastAPI()
    app.state.sessions = {
        'valid_token': {
            'user': {'username': 'testuser', 'role': 'admin'},
            'expires': time.monotonic() + 900,
            'scheme': 'http'
        }
    }

    @app.get('/test')
    def route(user: dict = Depends(optional_user)):
        return {'authenticated': user is not None, 'username': user['username'] if user else None}

    client = TestClient(app)
    response = client.get('/test', cookies={'lan_session': 'valid_token'})

    assert response.status_code == 200
    assert response.json()['authenticated'] is True
    assert response.json()['username'] == 'testuser'


def test_optional_user_without_session():
    """Test optional_user without session."""
    app = FastAPI()
    app.state.sessions = {}

    @app.get('/test')
    def route(user: dict = Depends(optional_user)):
        return {'authenticated': user is not None}

    client = TestClient(app)
    response = client.get('/test')

    assert response.status_code == 200
    assert response.json()['authenticated'] is False
