"""Print dated editorial follow-ups due on or before a given Eastern date."""

import argparse
import json
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo


def due_follow_ups(releases, as_of):
    by_story = {}
    for path in sorted(releases.glob("*-newsroom.json")):
        ledger = json.loads(path.read_text(encoding="utf-8"))
        if date.fromisoformat(ledger["date"]) > as_of:
            continue
        for entry in ledger["entries"]:
            key = (entry.get("section", "news"), entry["slug"])
            if key not in by_story or ledger["date"] >= by_story[key][0]:
                by_story[key] = (ledger["date"], entry)
    due = []
    for _, entry in by_story.values():
        check_from = entry.get("follow_up_check_from")
        completed_on = entry.get("follow_up_completed_on")
        if completed_on and date.fromisoformat(completed_on) <= as_of:
            continue
        if check_from and date.fromisoformat(check_from) <= as_of:
            due.append(entry)
    return sorted(due, key=lambda entry: (entry["follow_up_check_from"], entry["slug"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", type=date.fromisoformat,
                        default=datetime.now(ZoneInfo("America/New_York")).date())
    parser.add_argument("--releases", type=Path,
                        default=Path(__file__).resolve().parents[1] / "editorial" / "releases")
    args = parser.parse_args()
    entries = due_follow_ups(args.releases, args.as_of)
    print(f"{len(entries)} dated follow-ups due through {args.as_of}")
    for entry in entries:
        section = entry.get("section", "news")
        print(f"\n{entry['follow_up_check_from']} /{section}/{entry['slug']}")
        print(entry["follow_up"])
        for source in entry.get("follow_up_sources", []):
            print(source)


if __name__ == "__main__":
    main()
