import sqlite3
import sys

# Connect to accounts database
conn = sqlite3.connect('.private/accounts.db')
cursor = conn.cursor()

try:
    cursor.execute('SELECT username, role FROM users')
    users = cursor.fetchall()

    if users:
        print('Existing users in database:')
        for username, role in users:
            print(f'  Username: {username}, Role: {role}')
    else:
        print('No users found in database')

except Exception as e:
    print(f'Error reading users: {e}')
finally:
    conn.close()
