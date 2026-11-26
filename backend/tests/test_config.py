"""Tests for configuration system."""
import os
import tempfile
from pathlib import Path
import pytest

from backend.app.core.config import (
    Config, AppConfig, StorageConfig, SourceConfig,
    load_config, get_config, set_config
)


def test_default_config():
    """Test default configuration values."""
    config = Config()

    assert config.app.reporting_year == 2026
    assert config.app.adapter == 'ado-ace16'
    assert config.storage.root == Path.cwd() / '.private'
    assert config.source.mis_path is None
    assert config.source.mis_password == ""


def test_reporting_year_validation():
    """Test reporting year validation."""
    # Valid years
    AppConfig(reporting_year=2026)
    AppConfig(reporting_year=2020)
    AppConfig(reporting_year=2050)

    # Invalid years
    with pytest.raises(ValueError, match='reporting_year must be integer'):
        AppConfig(reporting_year=2019)

    with pytest.raises(ValueError, match='reporting_year must be integer'):
        AppConfig(reporting_year=2051)

    with pytest.raises(ValueError, match='reporting_year must be integer'):
        AppConfig(reporting_year='2026')


def test_adapter_validation():
    """Test adapter validation."""
    # Valid adapters
    AppConfig(adapter='ado-ace16')
    AppConfig(adapter='pyodbc-diagnostic')

    # Invalid adapter
    with pytest.raises(ValueError, match='adapter must be one of'):
        AppConfig(adapter='unknown-adapter')


def test_storage_root_expansion():
    """Test storage root path expansion."""
    config = StorageConfig(root='~/.lan_test')
    assert config.root.is_absolute()
    assert '.lan_test' in str(config.root)


def test_accounts_path():
    """Test accounts database path resolution."""
    # Default path
    config = StorageConfig(root=Path('/tmp/test'))
    assert config.get_accounts_path() == Path('/tmp/test/accounts.db')
    assert config.get_accounts_path().is_absolute()

    # Custom path - should be resolved to absolute
    config = StorageConfig(accounts_db=Path('custom/accounts.db'))
    assert config.get_accounts_path().is_absolute()

    # Custom absolute path
    config = StorageConfig(accounts_db=Path('/absolute/path/accounts.db'))
    assert config.get_accounts_path() == Path('/absolute/path/accounts.db')


def test_load_config_from_toml(tmp_path):
    """Test loading configuration from TOML file."""
    config_file = tmp_path / 'config.toml'
    config_file.write_text('''
[app]
reporting_year = 2027
adapter = "pyodbc-diagnostic"

[storage]
root = "/tmp/lan_storage"
''')

    config = load_config(config_file)
    assert config.app.reporting_year == 2027
    assert config.app.adapter == 'pyodbc-diagnostic'
    assert config.storage.root == Path('/tmp/lan_storage')


def test_load_config_missing_optional_file():
    """Test loading config when default config.toml doesn't exist."""
    # Should succeed with defaults (no error)
    config = load_config(Path('/nonexistent/config.toml').parent / 'config.toml')
    assert config.app.reporting_year == 2026


def test_load_config_explicit_missing_file():
    """Test error when explicitly provided config file is missing."""
    with pytest.raises(FileNotFoundError, match='Config file not found'):
        load_config(Path('/nonexistent/explicit_config.toml'))


def test_env_override_reporting_year(monkeypatch):
    """Test environment variable override for reporting year."""
    monkeypatch.setenv('LAN_REPORTING_YEAR', '2028')

    config = load_config()
    assert config.app.reporting_year == 2028


def test_env_override_invalid_year(monkeypatch):
    """Test invalid reporting year from environment."""
    monkeypatch.setenv('LAN_REPORTING_YEAR', 'invalid')

    with pytest.raises(ValueError, match='LAN_REPORTING_YEAR must be integer'):
        load_config()


def test_env_override_adapter(monkeypatch):
    """Test environment variable override for adapter."""
    monkeypatch.setenv('LAN_ADAPTER', 'pyodbc-diagnostic')

    config = load_config()
    assert config.app.adapter == 'pyodbc-diagnostic'


def test_env_override_storage_root(monkeypatch):
    """Test environment variable override for storage root."""
    monkeypatch.setenv('LAN_STORAGE_ROOT', '/custom/storage')

    config = load_config()
    assert config.storage.root == Path('/custom/storage')


def test_env_override_source_paths(monkeypatch):
    """Test environment variable override for source paths."""
    monkeypatch.setenv('LAN_MIS_PATH', '/data/mis.mdb')
    monkeypatch.setenv('LAN_MIS_PASSWORD', 'secret123')
    monkeypatch.setenv('LAN_LMIS_PATH', '/data/lmis.mdb')
    monkeypatch.setenv('LAN_LMIS_PASSWORD', 'secret456')

    config = load_config()
    assert config.source.mis_path == '/data/mis.mdb'
    assert config.source.mis_password == 'secret123'
    assert config.source.lmis_path == '/data/lmis.mdb'
    assert config.source.lmis_password == 'secret456'


def test_env_precedence_over_toml(tmp_path, monkeypatch):
    """Test that environment variables take precedence over TOML."""
    config_file = tmp_path / 'config.toml'
    config_file.write_text('''
[app]
reporting_year = 2027
''')

    monkeypatch.setenv('LAN_REPORTING_YEAR', '2029')

    config = load_config(config_file)
    assert config.app.reporting_year == 2029  # Env wins


def test_global_config_singleton():
    """Test global config singleton behavior."""
    # Reset global
    set_config(None)

    # First call loads config
    config1 = get_config()
    assert config1 is not None

    # Second call returns same instance
    config2 = get_config()
    assert config1 is config2

    # Can override for testing
    custom = Config(app=AppConfig(reporting_year=2099))
    set_config(custom)
    assert get_config().app.reporting_year == 2099

    # Cleanup
    set_config(None)


def test_toml_passwords_rejected(tmp_path):
    """Test that passwords in TOML file are rejected."""
    config_file = tmp_path / 'config.toml'
    config_file.write_text('''
[source]
mis_path = "/data/mis.mdb"
mis_password = "should_not_be_in_toml"
''')

    with pytest.raises(ValueError, match='passwords must not be in config.toml'):
        load_config(config_file)


def test_source_config_masks_passwords():
    """Test that passwords are masked in string representation."""
    config = SourceConfig(mis_password='secret123', lmis_password='secret456')

    # Check __repr__
    repr_str = repr(config)
    assert 'secret123' not in repr_str
    assert 'secret456' not in repr_str
    assert '***' in repr_str

    # Check __str__
    str_repr = str(config)
    assert 'secret123' not in str_repr
    assert 'secret456' not in str_repr
    assert '***' in str_repr
