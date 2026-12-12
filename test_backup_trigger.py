"""Test backup trigger with detailed error reporting."""
import sys
import requests
import json
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / 'backend'))

BASE_URL = "http://127.0.0.1:8000"

def test_backup_trigger():
    """Test manual backup trigger with detailed error output."""

    # Step 1: Login
    print("Step 1: Logging in as admin...")
    login_response = requests.post(
        f"{BASE_URL}/api/login",
        json={"username": "admin", "password": "Admin123!"}
    )

    if login_response.status_code != 200:
        print(f"[FAIL] Login failed: {login_response.status_code}")
        print(f"Response: {login_response.text}")
        return

    print(f"[OK] Login successful")
    session_cookie = login_response.cookies

    # Step 2: Check backup status first
    print("\nStep 2: Checking backup status...")
    status_response = requests.get(
        f"{BASE_URL}/api/backup/status",
        cookies=session_cookie
    )

    print(f"Status response: {status_response.status_code}")
    print(f"Status body: {json.dumps(status_response.json(), indent=2)}")

    if status_response.status_code != 200:
        print(f"[FAIL] Status check failed")
        return

    # Step 3: Trigger backup
    print("\nStep 3: Triggering manual backup...")
    trigger_response = requests.post(
        f"{BASE_URL}/api/backup/trigger",
        cookies=session_cookie
    )

    print(f"Trigger response: {trigger_response.status_code}")
    print(f"Trigger body: {json.dumps(trigger_response.json(), indent=2)}")

    if trigger_response.status_code == 200:
        print(f"[OK] Backup triggered successfully")
        backup_data = trigger_response.json()
        print(f"Backup ID: {backup_data.get('backup_id')}")
    else:
        print(f"[FAIL] Backup trigger failed")

if __name__ == "__main__":
    test_backup_trigger()
