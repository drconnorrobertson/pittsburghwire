"""Print editorial follow-ups and search checks due by a given Eastern date."""

import argparse
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo


def due_assignments(releases, as_of, *, ledgers=None):
    if ledgers is None:
        ledgers = (json.loads(path.read_text(encoding="utf-8"))
                   for path in sorted(releases.glob("*-newsroom.json")))
    by_story = {}
    benchmarks = {}
    for ledger in sorted(ledgers, key=lambda item: item["date"]):
        if date.fromisoformat(ledger["date"]) > as_of:
            continue
        search = ledger.get("preflight", {}).get("repeatable_search_benchmarks", {})
        for benchmark in search.get("entries", []):
            key = (benchmark["slug"], benchmark["query"])
            benchmarks[key] = (benchmark, search.get("measurement"))
        for entry in ledger.get("entries", []):
            key = (entry.get("section", "news"), entry["slug"])
            if key not in by_story or ledger["date"] >= by_story[key][0]:
                by_story[key] = (ledger["date"], entry)
    due = []
    for _, entry in by_story.values():
        check_from = entry.get("follow_up_check_from")
        completed_on = entry.get("follow_up_completed_on")
        if check_from and date.fromisoformat(check_from) <= as_of and (
            not completed_on or not check_from <= completed_on <= as_of.isoformat()
        ):
            due.append(entry)
        service = entry.get("service_guide", {})
        refresh_on = service.get("refresh_after")
        refreshed_on = service.get("refreshed_on")
        if refresh_on and date.fromisoformat(refresh_on) <= as_of and (
            not refreshed_on or not refresh_on <= refreshed_on <= as_of.isoformat()
        ):
            due.append({
                "section": entry.get("section", "news"),
                "slug": entry["slug"],
                "follow_up_check_from": refresh_on,
                "follow_up": service["refresh_instruction"],
                "follow_up_sources": [service["url"]],
            })
    due.sort(key=lambda entry: (entry["follow_up_check_from"], entry["slug"]))
    search_due = [
        (benchmark, measurement)
        for benchmark, measurement in benchmarks.values()
        if benchmark.get("next_check") and date.fromisoformat(benchmark["next_check"]) <= as_of
    ]
    search_due.sort(key=lambda item: (item[0]["next_check"], item[0]["slug"], item[0]["query"]))
    deadlines = [
        (details["deadline"], entry["slug"], details, heading)
        for _, entry in by_story.values()
        for field, heading in (("speaker_signup", "Public participation"), ("application_deadline", "Application"),
                               ("public_comment_deadline", "Written comment"), ("solicitation_questions_deadline", "Solicitation questions"))
        for details in (entry.get(field) if isinstance(entry.get(field), list) else [entry.get(field)])
        if details
    ]
    deadlines = sorted(
        (when, slug, details["source"], details.get("label", ""), heading)
        for when, slug, details, heading in deadlines
        if as_of <= date.fromisoformat(when[:10]) <= as_of + timedelta(days=1)
    )
    indexing_due = []
    for _, entry in by_story.values():
        inspection = entry.get("search_console", {})
        dates = [inspection[field] for field in ("next_check", "next_request_check")
                 if inspection.get(field)]
        if dates and date.fromisoformat(min(dates)) <= as_of:
            indexing_due.append((entry, inspection, min(dates)))
    indexing_due.sort(key=lambda item: (item[2], item[0]["slug"]))
    performance_due = []
    for _, entry in by_story.values():
        performance = entry.get("search_console", {}).get("performance_baseline", {})
        check_on = performance.get("next_check")
        if check_on and date.fromisoformat(check_on) <= as_of:
            performance_due.append((entry, performance))
    performance_due.sort(key=lambda item: (item[1]["next_check"], item[0]["slug"]))
    return due, search_due, deadlines, indexing_due, performance_due


def due_follow_ups(releases, as_of):
    return due_assignments(releases, as_of)[0]


def outstanding_brave_submissions(ledgers, as_of):
    """Match direct receipts to the latest accepted version, including historical per-page releases."""
    indexnow_accepted = set()
    brave_accepted = set()
    for ledger in sorted(ledgers, key=lambda item: item["date"]):
        if date.fromisoformat(ledger["date"]) > as_of:
            continue
        receipts = ledger.get("search_submission_receipts", {})
        indexnow = receipts.get("indexnow", {})
        for batch in (indexnow, indexnow.get("supplemental", {})):
            if batch.get("http_status") in (200, 202):
                indexnow_accepted.update(batch.get("canonical_urls", []))
        brave_accepted.update(receipts.get("brave", {}).get("directly_accepted_urls", []))
        for batch in sorted(receipts.get("follow_up_batches", []), key=lambda entry: entry["date"]):
            if date.fromisoformat(batch["date"]) > as_of:
                continue
            urls = batch.get("urls", [])
            if batch.get("indexnow_http_status") in (200, 202):
                indexnow_accepted.update(urls)
            if batch.get("brave_direct_confirmed") is True:
                brave_accepted.update(urls)
            elif batch.get("brave_direct_confirmed") is False:
                brave_accepted.difference_update(urls)
        # Story releases store a result on each page. A later revision
        # invalidates the earlier receipt, even if it reused the same URL.
        for row in [*ledger.get("pages", []), *ledger.get("entries", [])]:
            evidence = row.get("verification")
            if not isinstance(evidence, dict):
                evidence = row
            url = evidence.get("canonical_url") or evidence.get("url")
            status = evidence.get("indexnow_http_status", evidence.get("indexnow_http", evidence.get("indexnow")))
            if not url or status not in (200, 202):
                continue
            indexnow_accepted.add(url)
            receipt = (evidence.get("brave_direct_receipt") or evidence.get("brave_receipt")
                       or evidence.get("brave") or "")
            outcome = str(receipt).strip().casefold()
            if ("sitemap" not in outcome and outcome.startswith(("success", "submitted", "direct url"))
                    and "success" in outcome and not any(x in outcome for x in ("fail", "no success", "not submitted", "pending"))):
                brave_accepted.add(url)
            else:
                brave_accepted.discard(url)
    return sorted(indexnow_accepted - brave_accepted)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", type=date.fromisoformat,
                        default=datetime.now(ZoneInfo("America/New_York")).date())
    parser.add_argument("--releases", type=Path)
    parser.add_argument("--ledger-stdin", action="store_true",
                        help="read a newsroom ledger object or a list of ledgers from standard input")
    args = parser.parse_args()
    releases = args.releases or Path(__file__).resolve().parents[1] / "editorial" / "releases"
    if args.ledger_stdin:
        data = json.load(sys.stdin)
        ledgers = data if isinstance(data, list) else [data]
    else:
        ledgers = [json.loads(path.read_text(encoding="utf-8"))
                   for path in sorted(releases.glob("*-newsroom.json"))]
    for ledger in sorted(ledgers, key=lambda item: item["date"], reverse=True):
        standard = ledger.get("editorial_standard")
        if standard and date.fromisoformat(ledger["date"]) <= args.as_of:
            print("Editorial standard")
            for field in ("scope", "focus", "selection", "reader_tips"):
                if standard.get(field):
                    print(standard[field])
            print()
            break
    entries, benchmarks, deadlines, indexing_due, performance_due = due_assignments(releases, args.as_of, ledgers=ledgers)
    for heading in ("Public participation", "Application", "Written comment", "Solicitation questions"):
        upcoming = [item for item in deadlines if item[-1] == heading]
        if not upcoming:
            continue
        print(f"{heading} deadlines today and tomorrow (Eastern)")
        for when, slug, source, label, _ in upcoming:
            day = when[:10]
            time_label = "time unspecified"
            if len(when) > 10:
                eastern = datetime.fromisoformat(when).astimezone(ZoneInfo("America/New_York"))
                time_label = eastern.strftime("%I:%M %p").lstrip("0")
            print(f"{day} {time_label} /news/{slug}")
            if label:
                print(label)
            print(source)
        print()
    print(f"{len(entries)} dated follow-ups due through {args.as_of}")
    for entry in entries:
        section = entry.get("section", "news")
        label = entry.get("url") or f"/{section}/{entry['slug']}"
        if entry.get("status") == "reporting_pending":
            label = f"Unpublished lead ({entry['slug']})"
        print(f"\n{entry['follow_up_check_from']} {label}")
        print(entry["follow_up"])
        for source in entry.get("follow_up_sources", []):
            print(source)
    print(f"\n{len(indexing_due)} Google indexing checks due through {args.as_of}")
    for entry, inspection, due_on in indexing_due:
        section = entry.get("section", "news")
        path = f"/{section}/{entry['slug']}"
        canonical = entry.get("indexing_preflight", {}).get("canonical_url")
        print(f"\n{due_on} {canonical or entry.get('url') or path}")
        print(f"Last known status: {inspection.get('status', 'unknown')}")
        if inspection.get("public_query"):
            print(f"Google query: {inspection['public_query']}")
        if measurement := inspection.get("measurement") or inspection.get("next_action"):
            print(measurement)
        retry_on = inspection.get("next_request_check")
        if retry_on and retry_on <= args.as_of.isoformat():
            print(f"Manual indexing retry due since {retry_on}. Inspect the URL first and request indexing only if still needed.")
            print("Update search_console.next_request_check with the outcome or remove it when resolved.")
        next_check = inspection.get("next_check")
        if next_check and next_check <= args.as_of.isoformat():
            print("Use Google Search Console URL Inspection and update search_console.next_check.")

    print(f"\n{len(performance_due)} Google performance comparisons due through {args.as_of}")
    for entry, performance in performance_due:
        print(f"\n{performance['next_check']} {entry.get('url') or entry['slug']}")
        window = performance.get("window")
        if not window and performance.get("start") and performance.get("end"):
            window = f"{performance['start']} to {performance['end']}"
        if window:
            print(f"Baseline reporting period: {window}")
        fields = (("clicks", "clicks"), ("impressions", "impressions"),
                  ("ctr_percent", "CTR (%)"), ("average_position", "average position"))
        figures = [f"{label}: {performance[key]}" for key, label in fields
                   if performance.get(key) is not None]
        if figures:
            print("Baseline metrics: " + ", ".join(figures))
        if note := performance.get("note"):
            print(note)
        if instructions := performance.get("comparison_instruction"):
            print(instructions)
        print("Open Search Console Performance in Chrome. Use the recorded page filter and Web reporting period.")
        print("Record the measured dates and advance or clear performance_baseline.next_check.")

    print(f"\n{len(benchmarks)} search checks due through {args.as_of}")
    latest_baselines = {}
    latest_follow_ups = {}
    for ledger in sorted(ledgers, key=lambda item: item["date"]):
        if date.fromisoformat(ledger["date"]) <= args.as_of:
            for entry in ledger.get("entries", []):
                if baseline := entry.get("public_search_baseline"):
                    latest_baselines[entry["slug"], baseline["query"]] = baseline
                if observation := entry.get("public_search_follow_up"):
                    latest_follow_ups[entry["slug"], observation["query"]] = observation
    for benchmark, measurement in benchmarks:
        section = benchmark.get("section", "news")
        target = benchmark.get("canonical_url") or f"/{section}/{benchmark['slug']}"
        print(f"\n{benchmark['next_check']} {target}")
        print(f"Google query: {benchmark['query']}")
        key = (benchmark["slug"], benchmark["query"])
        baseline = latest_baselines.get(key) or benchmark.get("baseline")
        if baseline:
            position = baseline.get("wire_web_result_position", baseline.get("observed_web_result_position"))
            if position is not None:
                print(f"Recorded baseline: web position {position}")
            elif baseline.get("wire_article_on_first_page", baseline.get("first_page_visible")) is False:
                print("Recorded baseline: absent from the observed first page")
            if location := baseline.get("footer_location"):
                print(f"Baseline location: {location}")
        if observation := latest_follow_ups.get(key):
            if prior := observation.get("prior_observation"):
                print(f"Prior observation: {prior}")
            if (position := observation.get("wire_web_result_position")) is not None:
                print(f"Most recent observation: web position {position}")
            if location := observation.get("footer_location"):
                print(f"Observation location: {location}")
        if instructions := benchmark.get("capture") or measurement:
            print(instructions)
        print("After recording results, advance next_check or clear it if the check is complete.")

    brave_due = outstanding_brave_submissions(ledgers, args.as_of)
    print(f"\n{len(brave_due)} IndexNow-accepted URLs lack a direct Brave Search receipt")
    for url in brave_due:
        print(url)


if __name__ == "__main__":
    main()
