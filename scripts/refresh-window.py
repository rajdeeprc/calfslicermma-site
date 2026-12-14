"""Print the requested work for this half-hour slot, in US Central time."""
import json
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

now = datetime.now(ZoneInfo("America/Chicago"))
start = datetime.fromisoformat(json.loads(Path("scripts/featured.json").read_text())["start"])
until = start - now
if timedelta(0) <= until <= timedelta(hours=6):
    print("refresh: pre-card odds")
elif now.hour % 6 == 0 and now.minute < 30:
    print("refresh: regular news, odds, events and results")
elif abs(until) <= timedelta(hours=48) and now.hour % 3 == 0 and now.minute < 30:
    print("refresh: fight-week card and results")
else:
    print("skip")
