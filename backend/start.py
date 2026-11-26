"""Phase 2 application startup using configuration system.

Usage:
    python -m backend.start [--port 8454] [--certfile cert.pem] [--keyfile key.pem]

Configuration via config.toml and environment variables.
"""
import argparse
import sys

def main():
    parser = argparse.ArgumentParser(description='LAN Dashboard - Phase 2')
    parser.add_argument('--port', type=int, default=8454, help='Server port (default: 8454)')
    parser.add_argument('--certfile', help='TLS certificate file (optional)')
    parser.add_argument('--keyfile', help='TLS private key file (optional)')
    args = parser.parse_args()

    if bool(args.certfile) != bool(args.keyfile):
        parser.error('Supply both --certfile and --keyfile for HTTPS, or neither for HTTP')

    # Import here to allow config errors to surface with clear messages
    try:
        from backend.app.main_v2 import create_app
        from backend.app.core.config import get_config
    except ValueError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        return 1

    # Verify configuration loaded successfully
    config = get_config()
    print(f"Starting LAN Dashboard")
    print(f"  Reporting Year: {config.app.reporting_year}")
    print(f"  Adapter: {config.app.adapter}")
    print(f"  Storage Root: {config.storage.root}")
    print(f"  Port: {args.port}")
    print(f"  TLS: {'enabled' if args.certfile else 'disabled'}")

    import uvicorn
    app = create_app()

    uvicorn.run(
        app,
        host='127.0.0.1',
        port=args.port,
        proxy_headers=False,
        ssl_certfile=args.certfile,
        ssl_keyfile=args.keyfile
    )

if __name__ == '__main__':
    sys.exit(main() or 0)
