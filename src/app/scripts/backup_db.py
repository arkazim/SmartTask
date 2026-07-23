import gzip
import os
import subprocess
from datetime import datetime, timezone

from app.config.settings import settings

def run_backup() -> None:
    os.makedirs(settings.BACKUP_DIR, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"smarttask_backup_{timestamp}.sql.gz"
    filepath = os.path.join(settings.BACKUP_DIR, filename)

    try:
        dump = subprocess.run(
            ["pg_dump", settings.DATABASE_SYNC_URL],
            capture_output=True, check=True,
        )
        with gzip.open(filepath, "wb") as f:
            f.write(dump.stdout)

        print(f"[Backup] Success: {filepath}")
    except subprocess.CalledProcessError as e:
        print(f"[Backup] pg_dump failed: {e.stderr.decode('utf-8', errors='replace')}")
    except Exception as e:
        print(f"[Backup] Failed: {e}")