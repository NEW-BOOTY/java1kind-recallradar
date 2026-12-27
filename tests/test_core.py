# Copyright © 2026 Devin B. Royal. All Rights Reserved.
"""Phase 2 core-engine tests (spec §15 items 1-15 subset for this phase).

Run: PYTHONPATH=src python3 -m unittest discover -s tests -v
Fixtures are real CPSC API records retrieved 2026-10-27 (see fixtures/),
plus clearly-labelled synthetic records constructed in-test for matching.
"""
import json
import os
import unittest

from recallradar.ingest import fetch_with_retry, ingest_cpsc_payload
from recallradar.matching import MatchingEngine, WatchRule
from recallradar.models import CanonicalRecall
from recallradar.normalize import normalize_model, normalize_text
from recallradar.store import RecallStore
from recallradar.watchlist import LimitExceeded, WatchlistStore

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "cpsc_sample.json")


def load_fixture():
    with open(FIXTURE, "rb") as fh:
        return fh.read()


def make_recall(**kw) -> CanonicalRecall:
    base = dict(
        source_agency="CPSC", source_id="99999",
        title="Acme Recalls Widget Pro 2000 Due to Fire Hazard",
        product_name="Widget Pro 2000", brand="Acme Retail",
        manufacturer="Acme Manufacturing", category="Household Equipment",
        model_identifiers=["WP-2000"], upcs=["012345678905"],
        publication_date="2026-10-01", hazard="Fire hazard",
        remedy="Refund", description="The widget can overheat.",
        official_url="https://www.cpsc.gov/Recalls/example",
    )
    base.update(kw)
    return CanonicalRecall(**base)


class TestIngestion(unittest.TestCase):
    def setUp(self):
        self.store = RecallStore()

    def test_ingest_real_cpsc_fixture(self):
        rep = ingest_cpsc_payload(self.store, load_fixture())
        self.assertEqual(rep.fetched, 2)
        self.assertEqual(rep.inserted, 2)
        self.assertEqual(rep.malformed, 0)
        self.assertEqual(self.store.count(), 2)
        rec = self.store.get("CPSC:27042")
        self.assertIsNotNone(rec)
        self.assertTrue(rec["official_url"].startswith("https://www.cpsc.gov/"))
        self.assertEqual(rec["publication_date"], "2026-10-22")
        self.assertIn(rec["completeness_status"], ("complete", "partial", "sparse"))

    def test_duplicate_detection(self):
        ingest_cpsc_payload(self.store, load_fixture())
        rep2 = ingest_cpsc_payload(self.store, load_fixture())
        self.assertEqual(rep2.inserted, 0)
        self.assertEqual(rep2.duplicates, 2)
        self.assertEqual(self.store.count(), 2)

    def test_updated_recall_creates_new_version(self):
        ingest_cpsc_payload(self.store, load_fixture())
        data = json.loads(load_fixture())
        data[0]["Title"] = data[0]["Title"] + " (Updated)"
        rep = ingest_cpsc_payload(self.store, json.dumps(data))
        self.assertEqual(rep.updated, 1)
        self.assertEqual(self.store.version_count("CPSC:27042"), 2)
        self.assertEqual(self.store.count(), 2)

    def test_malformed_records_skipped(self):
        payload = json.dumps([{"Title": "no number"}, {"not": "a recall"}, 42])
        rep = ingest_cpsc_payload(self.store, payload)
        self.assertEqual(rep.malformed, 3)
        self.assertEqual(self.store.count(), 0)

    def test_invalid_payload_rejected(self):
        rep = ingest_cpsc_payload(self.store, b"this is not json")
        self.assertFalse(rep.ok)
        self.assertEqual(self.store.count(), 0)
        health = self.store.health("CPSC")
        self.assertIsNotNone(health)
        self.assertGreaterEqual(health["consecutive_failures"], 1)

    def test_retry_recovers_from_transient_failure(self):
        calls = {"n": 0}

        def flaky(url):
            calls["n"] += 1
            if calls["n"] < 3:
                raise ConnectionError("transient")
            return b"[]"

        out = fetch_with_retry(flaky, "https://example.invalid", attempts=3, backoff_s=0)
        self.assertEqual(out, b"[]")
        self.assertEqual(calls["n"], 3)

    def test_retry_exhaustion_raises(self):
        def down(url):
            raise ConnectionError("down")

        with self.assertRaises(RuntimeError):
            fetch_with_retry(down, "https://example.invalid", attempts=2, backoff_s=0)

    def test_source_health_after_success(self):
        ingest_cpsc_payload(self.store, load_fixture())
        health = self.store.health("CPSC")
        self.assertIsNotNone(health["last_success_at"])
        self.assertEqual(health["consecutive_failures"], 0)


class TestMatching(unittest.TestCase):
    def setUp(self):
        self.engine = MatchingEngine()
        self.recall = make_recall()

    def test_model_match_is_confirmed_identifier(self):
        rules = [WatchRule("r1", "u1", "model", "wp2000")]  # separator/case variant
        out = self.engine.match(self.recall, rules)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0].classification, "confirmed_identifier")
        self.assertEqual(out[0].confidence, 1.0)
        self.assertIn("WP2000".lower(), out[0].explanation.lower().replace("-", ""))

    def test_upc_match_is_confirmed(self):
        rules = [WatchRule("r1", "u1", "upc", "012345678905")]
        out = self.engine.match(self.recall, rules)
        self.assertEqual(out[0].classification, "confirmed_identifier")

    def test_keyword_match_is_possible_not_proof(self):
        rules = [WatchRule("r1", "u1", "keyword", "Widget")]
        out = self.engine.match(self.recall, rules)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0].classification, "possible")
        self.assertIn("not", out[0].explanation.lower())

    def test_brand_and_category_matching(self):
        rules = [WatchRule("r1", "u1", "brand", "ACME MANUFACTURING"),
                 WatchRule("r2", "u1", "category", "household equipment")]
        out = self.engine.match(self.recall, rules)
        self.assertEqual(len(out), 2)
        self.assertTrue(all(m.classification == "possible" for m in out))

    def test_no_false_positive(self):
        rules = [WatchRule("r1", "u1", "keyword", "chainsaw"),
                 WatchRule("r2", "u1", "model", "ZZ-999"),
                 WatchRule("r3", "u1", "brand", "OtherCorp")]
        self.assertEqual(self.engine.match(self.recall, rules), [])

    def test_inactive_rule_ignored(self):
        rules = [WatchRule("r1", "u1", "keyword", "widget", active=False)]
        self.assertEqual(self.engine.match(self.recall, rules), [])

    def test_punctuation_and_case_normalization(self):
        self.assertEqual(normalize_text("Acme® Widget-Pro, 2000!"), "acme widget pro 2000")
        self.assertEqual(normalize_model("WP-2000"), normalize_model("wp 2000"))

    def test_synonym_expansion(self):
        engine = MatchingEngine(synonyms={"heater": ["space heater"]})
        recall = make_recall(title="Brand Recalls Space Heater", product_name="Space Heater",
                             description="")
        out = engine.match(recall, [WatchRule("r1", "u1", "keyword", "heater")])
        self.assertEqual(len(out), 1)

    def test_match_deduplication(self):
        m = self.engine.match(self.recall, [WatchRule("r1", "u1", "keyword", "widget")])
        deduped = MatchingEngine.deduplicate(m + m)
        self.assertEqual(len(deduped), 1)


class TestWatchlist(unittest.TestCase):
    def setUp(self):
        self.ws = WatchlistStore()

    def test_create_and_list_rules(self):
        self.ws.add_rule(WatchRule("r1", "alice", "brand", "Acme"))
        self.assertEqual(len(self.ws.list_rules("alice")), 1)

    def test_tenant_isolation(self):
        self.ws.add_rule(WatchRule("r1", "alice", "brand", "Acme"))
        self.assertEqual(self.ws.list_rules("bob"), [])
        # Bob cannot delete Alice's rule:
        self.assertFalse(self.ws.remove_rule("bob", "r1"))
        self.assertEqual(len(self.ws.list_rules("alice")), 1)

    def test_remove_own_rule(self):
        self.ws.add_rule(WatchRule("r1", "alice", "brand", "Acme"))
        self.assertTrue(self.ws.remove_rule("alice", "r1"))
        self.assertEqual(self.ws.list_rules("alice"), [])

    def test_plan_limit_enforced(self):
        for i in range(25):
            self.ws.add_rule(WatchRule(f"r{i}", "alice", "keyword", f"k{i}"), plan="seller")
        with self.assertRaises(LimitExceeded):
            self.ws.add_rule(WatchRule("r25", "alice", "keyword", "overflow"), plan="seller")

    def test_alert_dedup_and_tenant_scope(self):
        engine = MatchingEngine()
        matches = engine.match(make_recall(), [WatchRule("r1", "alice", "keyword", "widget")])
        self.assertEqual(self.ws.queue_alerts(matches), 1)
        self.assertEqual(self.ws.queue_alerts(matches), 0)  # duplicate suppressed
        self.assertEqual(len(self.ws.list_alerts("alice")), 1)
        self.assertEqual(self.ws.list_alerts("bob"), [])


if __name__ == "__main__":
    unittest.main()
# Copyright © 2026 Devin B. Royal. All Rights Reserved.
