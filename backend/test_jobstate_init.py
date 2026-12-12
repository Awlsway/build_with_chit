import sys
sys.path.insert(0, 'D:/LAN2/backend')

from pathlib import Path
from app.services.backup.job_state import JobState

print("Creating JobState...")
job_state = JobState(db_path=str(Path('.private/backup-jobs.db')))

print("Calling initialize()...")
try:
    job_state.initialize()
    print("[SUCCESS] Initialize completed")

    # Check if tables exist
    with job_state.connect() as db:
        tables = db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        print(f"Tables created: {tables}")

except Exception as e:
    print(f"[FAILED] Initialize error: {e}")
    import traceback
    traceback.print_exc()
