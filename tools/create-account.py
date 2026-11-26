"""Interactive fresh proof account; no password in command line/history."""
import sys
from pathlib import Path
from getpass import getpass
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from app.repositories.accounts import Accounts

root = Path(__file__).resolve().parents[1]
username = input('Fresh proof username: ').strip()
role = input('Role (admin/officer/guest): ').strip()
password = getpass('Password: ')
if password != getpass('Confirm password: '):
    raise SystemExit('Passwords do not match')
Accounts(root / '.private' / 'accounts.db').create(username, password, role)
print('Fresh account created.')
