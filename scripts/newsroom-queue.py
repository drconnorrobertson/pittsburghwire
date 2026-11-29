#!/usr/bin/env python3
"""List newsroom follow-ups ready for review and upcoming reader deadlines."""
import argparse
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

EASTERN = ZoneInfo("America/New_York")
LEDGER = Path(__file__).resolve().parents[1] / "editorial/releases/2026-11-28-newsroom.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, default=LEDGER)
    parser.add_argument("--date", type=date.fromisoformat, default=datetime.now(EASTERN).date())
    parser.add_argument("--days", type=int, default=7, help="days ahead to show reader deadlines")
    args = parser.parse_args()
    if args.days < 0:
        parser.error("--days must be nonnegative")

    entries = json.loads(args.ledger.read_text())["entries"]
    deadlines = []
    followups = []
    for entry in entries:
        slug = entry["slug"]
        for field, label in (("speaker_signup", "speaker signup"), ("application_deadline", "application")):
            if field not in entry:
                continue
            deadline = entry[field]
            timestamp = datetime.fromisoformat(deadline["deadline"]).astimezone(EASTERN)
            if args.date <= timestamp.date() <= args.date + timedelta(days=args.days):
                deadlines.append((timestamp, slug, label, deadline["source"]))
        check_from = entry.get("follow_up_check_from")
        if check_from and date.fromisoformat(check_from) <= args.date and entry.get("follow_up"):
            followups.append((check_from, slug, entry["follow_up"]))

    print("Reader deadlines (Eastern)")
    for timestamp, slug, label, source in sorted(deadlines):
        print(f"{timestamp:%Y-%m-%d %H:%M %Z} | {label} | {slug}\n  {source}")
    print("\nFollow-ups ready for review")
    for check_from, slug, note in sorted(followups):
        print(f"{check_from} | {slug}\n  {note}")


if __name__ == "__main__":
    main()
