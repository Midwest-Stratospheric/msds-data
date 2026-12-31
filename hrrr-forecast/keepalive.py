#!/usr/bin/env python3
"""Record periodic activity on the default branch to prevent inactivity disabling."""
import datetime as dt
import json
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "hrrr-forecast" / "keepalive.json"

def git(*args, check=True):
    return subprocess.run(["git", *args], cwd=ROOT, check=check, text=True)

now = dt.datetime.now(dt.timezone.utc)
if FILE.exists():
    last = dt.datetime.fromisoformat(json.loads(FILE.read_text())["updated_utc"])
    if now - last < dt.timedelta(days=14):
        print("Default-branch keepalive is recent.")
        raise SystemExit(0)

git("config", "user.name", "github-actions[bot]")
git("config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
branch = subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip()
for attempt in range(3):
    git("fetch", "origin", branch)
    git("merge", "--ff-only", "FETCH_HEAD")
    FILE.write_text(json.dumps({
        "updated_utc": now.isoformat(),
        "purpose": "Keep scheduled Aerostratospheric HRRR forecast updates active."
    }, indent=2) + "\n")
    git("add", "hrrr-forecast/keepalive.json")
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode:
        git("commit", "-m", "chore: keep Aerostratospheric HRRR forecast schedule active")
    if git("push", "origin", f"HEAD:{branch}", check=False).returncode == 0:
        print("Recorded keepalive on", branch)
        break
    # Preserve any concurrent remote change and retry.
    git("reset", "--hard", "FETCH_HEAD")
    time.sleep(3)
else:
    raise SystemExit("Could not record keepalive.")
