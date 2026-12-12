# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for LAN Dashboard Backend

This packages the FastAPI backend application into a standalone Windows executable
that can run without requiring Python installation on the target machine.

Build command:
    pyinstaller lan-dashboard.spec

Output:
    dist/lan-dashboard/  (directory with executable and dependencies)
    dist/lan-dashboard/lan-dashboard.exe (main executable)

Bundle size: ~50-100 MB (estimated)
"""

import sys
from pathlib import Path

# Base paths
backend_root = Path('D:/LAN2/backend')
app_path = backend_root / 'app'
resources_path = backend_root / 'resources'

block_cipher = None

# Data files to include in bundle
datas = [
    # Schema definitions (JSON schema files for validation)
    (str(app_path / 'schemas'), 'app/schemas'),

    # Resource files (target.csv for target calculations)
    (str(resources_path / 'target.csv'), 'resources'),
]

# Hidden imports that PyInstaller might not detect automatically
hiddenimports = [
    # FastAPI and ASGI server
    'uvicorn',
    'uvicorn.logging',
    'uvicorn.loops',
    'uvicorn.loops.auto',
    'uvicorn.protocols',
    'uvicorn.protocols.http',
    'uvicorn.protocols.http.auto',
    'uvicorn.protocols.websockets',
    'uvicorn.protocols.websockets.auto',
    'uvicorn.lifespan',
    'uvicorn.lifespan.on',

    # FastAPI dependencies
    'fastapi',
    'starlette',
    'starlette.applications',
    'starlette.middleware',
    'starlette.middleware.cors',
    'starlette.routing',
    'starlette.responses',
    'starlette.staticfiles',

    # Pydantic (data validation)
    'pydantic',
    'pydantic.json_schema',
    'pydantic_core',

    # Cryptography (AES-256, bcrypt, DPAPI)
    'cryptography',
    'cryptography.fernet',
    'cryptography.hazmat',
    'cryptography.hazmat.primitives',
    'cryptography.hazmat.primitives.ciphers',
    'cryptography.hazmat.primitives.ciphers.aead',
    'cryptography.hazmat.primitives.kdf',
    'cryptography.hazmat.primitives.kdf.scrypt',
    'cryptography.hazmat.backends',
    'cryptography.hazmat.backends.openssl',
    'bcrypt',

    # HTTP client
    'httpx',

    # Excel export
    'openpyxl',
    'openpyxl.writer',
    'openpyxl.styles',

    # Multipart form data
    'multipart',

    # TOML config parsing
    'tomli',  # For Python < 3.11
    'tomllib',  # For Python >= 3.11

    # SQLite (should be built-in, but explicit for safety)
    'sqlite3',

    # Windows-specific
    'ctypes',
    'ctypes.wintypes',
    'win32com',
    'win32com.client',
]

# Analysis - what to include
a = Analysis(
    ['run_server.py'],  # Entry point - runs uvicorn server
    pathex=[str(backend_root)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Exclude test frameworks and development tools
        'pytest',
        'pytest_cov',
        'coverage',
        '_pytest',

        # Exclude pyodbc (Access driver must be installed separately on target)
        # Note: pyodbc is for diagnostic queries only, not core functionality
        'pyodbc',

        # Exclude unnecessary standard library modules
        'tkinter',
        'matplotlib',
        'numpy',
        'pandas',
        'PIL',

        # Exclude documentation and tests
        'doctest',
        'pydoc',
        'unittest',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

# PYZ - Python archive
pyz = PYZ(
    a.pure,
    a.zipped_data,
    cipher=block_cipher
)

# EXE - executable configuration
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='lan-dashboard',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,  # Disable UPX compression (can cause issues with some DLLs)
    console=True,  # Keep console for diagnostics (can set False for production)
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

# COLLECT - bundle all files into directory
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='lan-dashboard'
)
