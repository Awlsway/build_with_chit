import requests

# Login
login_url = "http://127.0.0.1:8000/api/login"
login_data = {"username": "admin", "password": "Admin123!"}

session = requests.Session()
response = session.post(login_url, json=login_data)
print(f"Login: {response.status_code}")

# Check backup status
status_url = "http://127.0.0.1:8000/api/backup/status"
response = session.get(status_url)
print(f"\nBackup Status: {response.status_code}")
print(response.json())
