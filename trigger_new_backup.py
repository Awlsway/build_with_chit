import requests
import time

# Login
session = requests.Session()
response = session.post("http://127.0.0.1:8000/api/login", json={"username": "admin", "password": "Admin123!"})
print(f"Login: {response.status_code}")

# Trigger new backup
response = session.post("http://127.0.0.1:8000/api/backup/trigger")
print(f"\nTrigger Backup: {response.status_code}")
print(response.json())

# Check status
time.sleep(2)
response = session.get("http://127.0.0.1:8000/api/backup/status")
print(f"\nStatus: {response.status_code}")
print(response.json())
