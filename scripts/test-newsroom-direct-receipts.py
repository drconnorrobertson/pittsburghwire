"""Verify direct URL receipt reconciliation for the release formats in use."""
import runpy
import unittest
from datetime import date
from pathlib import Path

missing = runpy.run_path(str(Path(__file__).with_name("newsroom-follow-ups.py")))["outstanding_brave_submissions"]


class BraveReceipts(unittest.TestCase):
    def setUp(self):
        self.url = "https://www.thepittsburghwire.com/news/visit"
        self.as_of = date(2026, 12, 27)
        self.legacy = {
            "date": "2026-11-29",
            "search_submission_receipts": {
                "indexnow": {"http_status": 200, "canonical_urls": [self.url]},
                "follow_up_batches": [{"date": "2026-12-01", "urls": [self.url], "brave_direct_confirmed": False}],
            },
        }

    def test_new_direct_receipt_clears_earlier_missing_result(self):
        page = {"canonical_url": self.url, "indexnow_http_status": 200, "brave_direct_receipt": "Success"}
        today = {"date": "2026-12-27", "pages": [page]}
        self.assertEqual(missing([today, self.legacy], self.as_of), [])
        self.assertEqual(missing([today, self.legacy], date(2026, 12, 26)), [self.url])

    def test_later_revision_still_needs_a_direct_confirmation(self):
        ledger = {"date": "2026-12-19", "pages": [
            {"canonical_url": self.url, "indexnow_http": 200, "brave_receipt": "Success"}
        ]}
        row = {"url": self.url, "indexnow": 200, "brave": "Sitemap success"}
        today = {"date": "2026-12-27", "entries": [row]}
        self.assertEqual(missing([ledger, today], self.as_of), [self.url])
        row["brave"] = "Direct URL, Submitted, Success, Thank you for your submission."
        self.assertEqual(missing([ledger, today], self.as_of), [])

    def test_nested_verification_and_old_text_fields(self):
        nested = {"url": self.url, "indexnow_http": 200, "brave": "Submitted. Success."}
        today = {"date": "2026-12-27", "entries": [{"verification": "checked"}, {"verification": nested}]}
        self.assertEqual(missing([self.legacy, today], self.as_of), [])
        nested["brave"] = "No success"
        self.assertEqual(missing([self.legacy, today], self.as_of), [self.url])

    def test_sitemap_acceptance_does_not_substitute_for_direct_submission(self):
        self.legacy["search_submission_receipts"]["brave"] = {"accepted_sitemaps": [self.url]}
        self.assertEqual(missing([self.legacy], self.as_of), [self.url])

    def test_explicit_status_in_future_batch_is_ignored_until_due(self):
        d = self.legacy['search_submission_receipts']
        d['follow_up_batches'].append(dict(date="2026-12-28", urls=[self.url], brave_direct_confirmed=True))
        self.assertEqual(missing([self.legacy], self.as_of), [self.url])
        self.assertEqual(missing([self.legacy], date(2026, 12, 28)), [])


if __name__ == "__main__":
    unittest.main()
