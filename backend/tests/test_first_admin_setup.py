"""Tests for first-admin setup."""
import tempfile
from pathlib import Path
import pytest
from unittest.mock import patch
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from setup import (
    check_already_initialized,
    validate_password,
    create_initialization_marker,
    main
)
from app.core.config import Config, StorageConfig


def test_validate_password_valid():
    """Test password validation with valid password."""
    is_valid, error = validate_password("password123")
    assert is_valid is True
    assert error == ""


def test_validate_password_too_short():
    """Test password validation with short password."""
    is_valid, error = validate_password("pass")
    assert is_valid is False
    assert "8 characters" in error


def test_validate_password_exactly_8():
    """Test password validation with exactly 8 characters."""
    is_valid, error = validate_password("12345678")
    assert is_valid is True
    assert error == ""


def test_check_not_initialized(tmp_path):
    """Test check when not initialized."""
    accounts_path = tmp_path / "accounts.db"
    storage_root = tmp_path

    is_init, reason = check_already_initialized(accounts_path, storage_root)
    assert is_init is False
    assert reason == ""


def test_check_marker_exists(tmp_path):
    """Test check when marker file exists."""
    accounts_path = tmp_path / "accounts.db"
    storage_root = tmp_path
    marker = storage_root / '.initialized'
    marker.touch()

    is_init, reason = check_already_initialized(accounts_path, storage_root)
    assert is_init is True
    assert "marker" in reason


def test_check_admin_exists(tmp_path):
    """Test check when admin exists in database."""
    from app.repositories.accounts import Accounts

    accounts_path = tmp_path / "accounts.db"
    storage_root = tmp_path

    # Create admin
    accounts = Accounts(accounts_path)
    accounts.create('admin', 'password123', 'admin')

    is_init, reason = check_already_initialized(accounts_path, storage_root)
    assert is_init is True
    assert "admin account" in reason


def test_create_initialization_marker(tmp_path):
    """Test marker file creation."""
    create_initialization_marker(tmp_path)

    marker = tmp_path / '.initialized'
    assert marker.exists()
    assert marker.is_file()


def test_main_already_initialized_marker(tmp_path, monkeypatch, capsys):
    """Test main when marker exists."""
    # Setup
    marker = tmp_path / '.initialized'
    marker.touch()

    # Mock config
    config = Config(storage=StorageConfig(root=tmp_path))
    monkeypatch.setattr('setup.get_config', lambda: config)

    # Mock input (should not be called)
    monkeypatch.setattr('builtins.input', lambda _: pytest.fail("Should not prompt"))

    # Run
    exit_code = main()

    assert exit_code == 1
    captured = capsys.readouterr()
    assert "already completed" in captured.err
    assert "marker" in captured.err.lower()  # Case insensitive


def test_main_already_initialized_admin(tmp_path, monkeypatch, capsys):
    """Test main when admin exists."""
    from app.repositories.accounts import Accounts

    # Setup
    accounts_path = tmp_path / "accounts.db"
    accounts = Accounts(accounts_path)
    accounts.create('existing_admin', 'password123', 'admin')

    # Mock config
    config = Config(storage=StorageConfig(root=tmp_path))
    monkeypatch.setattr('setup.get_config', lambda: config)

    # Run
    exit_code = main()

    assert exit_code == 1
    captured = capsys.readouterr()
    assert "already completed" in captured.err
    assert "admin account(s) exist" in captured.err


def test_main_password_too_short(tmp_path, monkeypatch, capsys):
    """Test main with password too short."""
    # Mock config
    config = Config(storage=StorageConfig(root=tmp_path))
    monkeypatch.setattr('setup.get_config', lambda: config)

    # Mock inputs
    inputs = iter(['testuser', 'short', 'short'])
    monkeypatch.setattr('builtins.input', lambda _: next(inputs))
    monkeypatch.setattr('getpass.getpass', lambda _: next(inputs))

    # Run
    exit_code = main()

    assert exit_code == 1
    captured = capsys.readouterr()
    assert "8 characters" in captured.err


def test_main_passwords_dont_match(tmp_path, monkeypatch, capsys):
    """Test main with mismatched passwords."""
    # Mock config
    config = Config(storage=StorageConfig(root=tmp_path))
    monkeypatch.setattr('setup.get_config', lambda: config)

    # Mock inputs
    inputs = iter(['testuser', 'password123', 'different123'])
    monkeypatch.setattr('builtins.input', lambda _: next(inputs))
    monkeypatch.setattr('getpass.getpass', lambda _: next(inputs))

    # Run
    exit_code = main()

    assert exit_code == 1
    captured = capsys.readouterr()
    assert "do not match" in captured.err


def test_main_success(tmp_path, monkeypatch, capsys):
    """Test successful first-admin setup."""
    # Mock config
    config = Config(storage=StorageConfig(root=tmp_path))
    monkeypatch.setattr('setup.get_config', lambda: config)

    # Mock inputs
    inputs = iter(['testadmin', 'password123', 'password123'])
    monkeypatch.setattr('builtins.input', lambda _: next(inputs))
    monkeypatch.setattr('getpass.getpass', lambda _: next(inputs))

    # Run
    exit_code = main()

    assert exit_code == 0
    captured = capsys.readouterr()
    assert "SUCCESS" in captured.out
    assert "testadmin" in captured.out

    # Verify admin created
    from app.repositories.accounts import Accounts
    accounts = Accounts(tmp_path / "accounts.db")
    user = accounts.verify('testadmin', 'password123')
    assert user is not None
    assert user['username'] == 'testadmin'
    assert user['role'] == 'admin'

    # Verify marker created
    marker = tmp_path / '.initialized'
    assert marker.exists()


def test_main_cannot_run_twice(tmp_path, monkeypatch, capsys):
    """Test that setup cannot be run twice."""
    # Mock config
    config = Config(storage=StorageConfig(root=tmp_path))
    monkeypatch.setattr('setup.get_config', lambda: config)

    # Mock inputs
    def get_inputs():
        return iter(['admin1', 'password123', 'password123'])

    # First run
    inputs = get_inputs()
    monkeypatch.setattr('builtins.input', lambda _: next(inputs))
    monkeypatch.setattr('getpass.getpass', lambda _: next(inputs))
    exit_code1 = main()
    assert exit_code1 == 0

    # Second run should fail
    inputs = get_inputs()
    monkeypatch.setattr('builtins.input', lambda _: next(inputs))
    monkeypatch.setattr('getpass.getpass', lambda _: next(inputs))
    exit_code2 = main()
    assert exit_code2 == 1

    captured = capsys.readouterr()
    assert "already completed" in captured.err
