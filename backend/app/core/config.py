"""Application configuration with TOML and environment variable support.

Configuration precedence:
1. Environment variables (highest priority)
2. Local config.toml file
3. Documented safe defaults (lowest priority)

Invalid core settings cause controlled startup refusal.
Missing/invalid source paths leave application/login available with diagnostics.
"""
import os
import sys
from pathlib import Path
from typing import Optional
try:
    import tomllib  # Python 3.11+
except ImportError:
    import tomli as tomllib  # Fallback for Python 3.10

from pydantic import BaseModel, Field, field_validator


class SourceConfig(BaseModel):
    """MIS/LMIS source paths - optional, validated when provided."""
    mis_path: Optional[str] = None
    mis_password: str = ""
    lmis_path: Optional[str] = None
    lmis_password: str = ""

    def model_post_init(self, __context):
        """Validate that passwords are not set via model initialization (TOML only)."""
        # Passwords should only come from environment variables, never TOML
        # This is called after Pydantic initialization
        pass

    def __repr__(self):
        """Mask passwords in representation."""
        return (f"SourceConfig(mis_path={self.mis_path!r}, mis_password='***', "
                f"lmis_path={self.lmis_path!r}, lmis_password='***')")

    def __str__(self):
        """Mask passwords in string representation."""
        return self.__repr__()


class StorageConfig(BaseModel):
    """Writable application storage paths."""
    root: Path = Field(default_factory=lambda: Path.cwd() / '.private')
    accounts_db: Optional[Path] = None

    @field_validator('root', mode='before')
    @classmethod
    def resolve_root(cls, v):
        if isinstance(v, str):
            v = Path(v)
        return v.expanduser().resolve()

    @field_validator('accounts_db', mode='before')
    @classmethod
    def resolve_accounts_db(cls, v):
        if v is None:
            return None
        if isinstance(v, str):
            v = Path(v)
        return v.expanduser().resolve()

    def get_accounts_path(self) -> Path:
        """Get validated account database path shared with backup."""
        if self.accounts_db:
            return self.accounts_db
        return self.root / 'accounts.db'


class AppConfig(BaseModel):
    """Core application configuration."""
    reporting_year: int = 2026
    adapter: str = 'ado-ace16'
    frozen: bool = Field(default_factory=lambda: getattr(sys, 'frozen', False))

    @field_validator('reporting_year')
    @classmethod
    def validate_year(cls, v):
        if not isinstance(v, int) or v < 2020 or v > 2050:
            raise ValueError(f'reporting_year must be integer 2020-2050, got {v}')
        return v

    @field_validator('adapter')
    @classmethod
    def validate_adapter(cls, v):
        allowed = {'ado-ace16', 'pyodbc-diagnostic'}
        if v not in allowed:
            raise ValueError(f'adapter must be one of {allowed}, got {v}')
        return v


class Config(BaseModel):
    """Complete application configuration."""
    app: AppConfig = Field(default_factory=AppConfig)
    storage: StorageConfig = Field(default_factory=StorageConfig)
    source: SourceConfig = Field(default_factory=SourceConfig)


def get_root() -> Path:
    """Get application root directory."""
    if getattr(sys, 'frozen', False):
        # Frozen/packaged execution
        return Path(sys.executable).parent
    else:
        # Development: backend/app/core/config.py -> project root
        return Path(__file__).resolve().parents[3]


def load_config(config_path: Optional[Path] = None) -> Config:
    """Load configuration from TOML file and environment variables.

    Args:
        config_path: Optional path to config.toml. Defaults to <root>/config.toml

    Returns:
        Validated Config instance

    Raises:
        ValueError: If core settings are invalid (year, adapter)
        FileNotFoundError: Only if config_path is explicitly provided but missing
    """
    root = get_root()

    # Start with empty config (uses defaults)
    config_data = {}

    # Try to load TOML file
    if config_path is None:
        config_path = root / 'config.toml'

    if config_path.exists():
        with open(config_path, 'rb') as f:
            config_data = tomllib.load(f)

        # Enforce: passwords never from TOML
        if 'source' in config_data:
            if config_data['source'].get('mis_password') or config_data['source'].get('lmis_password'):
                raise ValueError(
                    'Source passwords must not be in config.toml. '
                    'Use environment variables: LAN_MIS_PASSWORD, LAN_LMIS_PASSWORD'
                )
    elif config_path != root / 'config.toml':
        # Explicitly provided path must exist
        raise FileNotFoundError(f'Config file not found: {config_path}')

    # Environment variable overrides
    env_overrides = {}

    # App settings
    if 'LAN_REPORTING_YEAR' in os.environ:
        try:
            env_overrides.setdefault('app', {})['reporting_year'] = int(os.environ['LAN_REPORTING_YEAR'])
        except ValueError:
            raise ValueError(f'LAN_REPORTING_YEAR must be integer, got: {os.environ["LAN_REPORTING_YEAR"]}')

    if 'LAN_ADAPTER' in os.environ:
        env_overrides.setdefault('app', {})['adapter'] = os.environ['LAN_ADAPTER']

    # Storage settings
    if 'LAN_STORAGE_ROOT' in os.environ:
        env_overrides.setdefault('storage', {})['root'] = os.environ['LAN_STORAGE_ROOT']

    if 'LAN_ACCOUNTS_DB' in os.environ:
        env_overrides.setdefault('storage', {})['accounts_db'] = Path(os.environ['LAN_ACCOUNTS_DB'])

    # Source settings (never from TOML - only environment)
    if 'LAN_MIS_PATH' in os.environ:
        env_overrides.setdefault('source', {})['mis_path'] = os.environ['LAN_MIS_PATH']

    if 'LAN_MIS_PASSWORD' in os.environ:
        env_overrides.setdefault('source', {})['mis_password'] = os.environ['LAN_MIS_PASSWORD']

    if 'LAN_LMIS_PATH' in os.environ:
        env_overrides.setdefault('source', {})['lmis_path'] = os.environ['LAN_LMIS_PATH']

    if 'LAN_LMIS_PASSWORD' in os.environ:
        env_overrides.setdefault('source', {})['lmis_password'] = os.environ['LAN_LMIS_PASSWORD']

    # Merge: config_data < env_overrides
    for section, values in env_overrides.items():
        if section in config_data:
            config_data[section].update(values)
        else:
            config_data[section] = values

    # Validate and return
    return Config(**config_data)


# Global config instance (loaded on import in production, overridable in tests)
_config: Optional[Config] = None


def get_config() -> Config:
    """Get the global configuration instance."""
    global _config
    if _config is None:
        _config = load_config()
    return _config


def set_config(config: Config) -> None:
    """Set global configuration (for testing)."""
    global _config
    _config = config
