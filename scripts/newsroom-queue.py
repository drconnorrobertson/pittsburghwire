#!/usr/bin/env python3
"""List newsroom follow-ups ready for review and upcoming reader deadlines."""
import argparse
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

EASTERN = ZoneInfo("America/New_York")
RELEASES = Path(__file__).resolve().parents[1] / "editorial/releases"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, action="append", help="Release ledger to read. Repeat to select several.")
    parser.add_argument("--date", type=date.fromisoformat, default=datetime.now(EASTERN).date())
    parser.add_argument("--days", type=int, default=7, help="days ahead to show reader deadlines")
    args = parser.parse_args()
    if args.days < 0:
        parser.error("--days must be nonnegative")

    ledgers = args.ledger or sorted(RELEASES.glob("*-newsroom.json"))
    if not ledgers:
        parser.error(f"No newsroom ledgers found in {RELEASES}")
    entries = {}
    for ledger in sorted((json.loads(path.read_text()) for path in ledgers), key=lambda item: item["date"]):
        if date.fromisoformat(ledger["date"]) > args.date:
            continue
        for entry in ledger["entries"]:
            entries[(entry.get("section", "news"), entry["slug"])] = entry
    deadlines = {}
    followups = set()
    for entry in entries.values():
        slug = entry["slug"]
        for field, label in (("speaker_signup", "speaker signup"), ("application_deadline", "application"), ("public_comment_deadline", "written comment")):
            if field not in entry:
                continue
            field_deadlines = entry[field]
            if isinstance(field_deadlines, dict):
                field_deadlines = [field_deadlines]
            for deadline in field_deadlines:
                value = deadline["deadline"]
                if len(value) == 10:
                    day = date.fromisoformat(value)
                    time_label = "time unspecified"
                else:
                    timestamp = datetime.fromisoformat(value).astimezone(EASTERN)
                    day = timestamp.date()
                    time_label = timestamp.strftime("%H:%M %Z")
                if args.date <= day <= args.date + timedelta(days=args.days):
                    key = (day, time_label, slug, label, deadline["source"])
                    deadlines[key] = deadline.get("label") or deadlines.get(key, "")
        check_from = entry.get("follow_up_check_from")
        completed_on = entry.get("follow_up_completed_on")
        if (
            check_from
            and date.fromisoformat(check_from) <= args.date
            and entry.get("follow_up")
            and (not completed_on or not check_from <= completed_on <= args.date.isoformat())
        ):
            followups.add((check_from, slug, entry["follow_up"]))

    print("Reader deadlines (Eastern)")
    for (day, time_label, slug, label, source), detail in sorted(deadlines.items()):
        description = f"{label} | {slug}"
        if detail:
            description += f" | {detail}"
        print(f"{day} {time_label} | {description}\n  {source}")
    print("\nFollow-ups ready for review")
    for check_from, slug, note in sorted(followups):
        print(f"{check_from} | {slug}\n  {note}")


if __name__ == "__main__":
    main()
