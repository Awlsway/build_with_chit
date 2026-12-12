"""Entry point for PyInstaller bundle.

This script starts the uvicorn server when the executable is run.
"""
import sys
import uvicorn
from pathlib import Path

# Add app directory to Python path
if getattr(sys, 'frozen', False):
    # Running as PyInstaller bundle
    bundle_dir = Path(sys.executable).parent
else:
    # Running as script
    bundle_dir = Path(__file__).parent

# Import the app
from app.main_v2 import app

if __name__ == "__main__":
    # Run uvicorn server
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8000,
        log_level="info"
    )
