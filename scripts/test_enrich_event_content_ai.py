#!/usr/bin/env python3
"""Offline regression tests for AI event enrichment selection (no API calls)."""
import unittest
from datetime import date, timedelta
from enrich_event_content_ai import CONTENT_ENRICHMENT_VERSION, needs_enrichment

TODAY = date.today()
TOMORROW = (TODAY + timedelta(days=1)).isoformat()
YESTERDAY = (TODAY - timedelta(days=1)).isoformat()

class EnrichmentSelectionTests(unittest.TestCase):
    def event(self, **overrides):
        return {"category": "music", "content_enrichment_version": CONTENT_ENRICHMENT_VERSION,
                **overrides}

    def test_locked_records_not_selected(self):
        for locked in ({"content_locked": True}, {"source_content_authoritative": True}):
            self.assertFalse(needs_enrichment(self.event(category="other", **locked)))

    def test_category_other_obeys_cooldown(self):
        for status in ("model_error", "source_text_insufficient", "insufficient"):
            with self.subTest(status=status):
                self.assertFalse(needs_enrichment(self.event(category="other",
                    content_enrichment_status=status, content_enrichment_retry_after=TOMORROW)))

    def test_retryable_non_other_obeys_cooldown(self):
        for status in ("model_error", "source_text_insufficient", "insufficient"):
            self.assertFalse(needs_enrichment(self.event(content_enrichment_status=status,
                content_enrichment_retry_after=TOMORROW)))

    def test_due_failures_are_retried(self):
        for category in ("other", "music"):
            for status in ("model_error", "source_text_insufficient", "insufficient"):
                self.assertTrue(needs_enrichment(self.event(category=category,
                    content_enrichment_status=status, content_enrichment_retry_after=YESTERDAY)))

    def test_already_reviewed_other_is_not_reasked(self):
        self.assertFalse(needs_enrichment(self.event(category="other", content_enrichment_status="ready",
            category_review_status="needs_editor_review")))

    def test_new_unclassified_and_old_versions_are_selected(self):
        self.assertTrue(needs_enrichment({"category": "other"}))
        self.assertTrue(needs_enrichment(self.event(content_enrichment_version=CONTENT_ENRICHMENT_VERSION-1)))

    def test_ready_current_content_not_repeated(self):
        self.assertFalse(needs_enrichment(self.event(content_enrichment_status="ready")))

    def test_human_editorial_is_preserved(self):
        self.assertFalse(needs_enrichment(self.event(content_origin="manual", description="Editorial",
            content_enrichment_version=CONTENT_ENRICHMENT_VERSION-1)))
        self.assertFalse(needs_enrichment(self.event(content_origin="editorial", description="Editorial",
            content_enrichment_status="model_error", content_enrichment_retry_after=YESTERDAY)))

if __name__ == "__main__":
    unittest.main()
