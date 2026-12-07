"""Comprehensive unit tests for bazaar.intel (L1 Waterfall + L2 Conversion Blackbox + MCP)."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from bazaar_intel import (
    ArchiveCache,
    AdSocialWaterfallRouter,
    CompetitorPoacherEngine,
    calculate_switching_savings,
    classify_pain_signal,
    evaluate_verified_billing,
    run_policy_preflight,
)
from bazaar_intel.mcp_server import IntelMCPHandler
from bazaar_intel.poacher_l2 import L2_PRICE_MICROS, PRESEEDED_TARGETS
from bazaar_intel.ssrf_fake200 import (
    SSRFBlockedError,
    detect_fake_200,
    scrub_pii_text,
    validate_public_url,
)
from bazaar_intel.waterfall_l1 import L1_PRICE_MICROS


class TestSSRFAndFake200(unittest.TestCase):
    def test_ssrf_blocks_private_loopback_metadata_and_dns_rebind(self) -> None:
        bad_urls = [
            "http://127.0.0.1/admin",
            "http://169.254.169.254/latest/meta-data/",
            "http://10.0.0.5/internal",
            "http://0x7f000001/",
            "file:///etc/passwd",
            "https://localhost.localdomain/secret",
            "https://internal.corp/pricing",
            "https://user:pass@example.com/",
            "https://example.com:8443/",
        ]
        for u in bad_urls:
            with self.subTest(url=u):
                with self.assertRaises(SSRFBlockedError):
                    validate_public_url(u, resolve_dns=False)

        with self.assertRaises(SSRFBlockedError):
            validate_public_url(
                "https://rebind.example.com/pricing",
                resolve_dns=True,
                dns_resolver=lambda _h, _p: ["10.2.3.4"],
            )

        ok = validate_public_url("https://www.datadoghq.com/pricing/")
        self.assertEqual(ok["hostname"], "www.datadoghq.com")

    def test_detect_fake_200_catches_tiktok_40101_cloudflare_and_shells(self) -> None:
        tiktok = detect_fake_200(
            status_code=200,
            body='{"code":40101,"msg":"no permission"}',
            content_type="application/json",
            parsed_json={"code": 40101, "msg": "no permission"},
        )
        self.assertTrue(tiktok["is_fake_200"])
        self.assertFalse(tiktok["is_valid_content"])

        cf = detect_fake_200(
            status_code=200,
            body="<html><head><title>Attention Required! | Cloudflare</title></head><body>Please enable cookies</body></html>",
            content_type="text/html",
        )
        self.assertTrue(cf["is_fake_200"])

        shell = detect_fake_200(status_code=200, body="<html><body></body></html>", content_type="text/html")
        self.assertTrue(shell["is_fake_200"])

        good = detect_fake_200(
            status_code=200,
            body="<html><head><title>Transparent Pricing</title></head><body><h1>Pricing</h1><p>Starts at $49/mo with no seat fees.</p></body></html>",
            content_type="text/html",
        )
        self.assertFalse(good["is_fake_200"])
        self.assertTrue(good["is_valid_content"])

    def test_scrub_pii_redacts_emails_and_secrets(self) -> None:
        cleaned = scrub_pii_text("Email <b>alice@acme.io</b> or bearer sk2_secretkey1234567890abcd")
        self.assertNotIn("alice@acme.io", cleaned)
        self.assertNotIn("sk2_secretkey", cleaned)
        self.assertIn("[redacted-email]", cleaned)


class TestArchiveCache(unittest.TestCase):
    def test_wal_append_only_triggers_and_repeat_10pct_economics(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "arc.sqlite3"
            cache = ArchiveCache(db)
            try:
                self.assertEqual(cache.journal_mode().lower(), "wal")
                params_a = {"competitor": "datadog", "api_key": "sk2_aaa", "tenant_id": "tenant_a", "idem_key": "k1"}
                params_b = {"competitor": "datadog", "api_key": "sk2_bbb", "tenant_id": "tenant_b", "idem_key": "k2"}

                stored = cache.store(
                    target_id="bazaar_intel_l1_waterfall",
                    params=params_a,
                    response_obj={"ok": True, "signals": [{"title": "pricing shock"}]},
                    original_price_micros=25_000,
                    tenant_id="tenant_a",
                    now_epoch=1_700_000_000.0,
                )
                self.assertIsNotNone(stored)
                hit_repeat = cache.lookup(
                    target_id="bazaar_intel_l1_waterfall",
                    params=params_a,
                    tenant_id="tenant_a",
                    now_epoch=1_700_000_050.0,
                )
                self.assertIsNotNone(hit_repeat)
                assert hit_repeat is not None
                self.assertEqual(hit_repeat["pricing_tier"], "repeat_tenant_10pct")
                self.assertEqual(hit_repeat["effective_price_micros"], 2_500)
                self.assertEqual(hit_repeat["saved_micros"], 22_500)
                self.assertEqual(hit_repeat["upstream_marginal_cogs_micros"], 0)

                hit_cross = cache.lookup(
                    target_id="bazaar_intel_l1_waterfall",
                    params=params_b,
                    tenant_id="tenant_b",
                    now_epoch=1_700_000_100.0,
                )
                self.assertIsNotNone(hit_cross)
                assert hit_cross is not None
                self.assertEqual(hit_cross["pricing_tier"], "cross_tenant_archive_100pct")
                self.assertEqual(hit_cross["effective_price_micros"], 25_000)
                self.assertEqual(hit_cross["saved_micros"], 0)
                self.assertEqual(hit_cross["upstream_marginal_cogs_micros"], 0)

                # Verify append-only triggers block UPDATE and DELETE on archive_entries
                conn = sqlite3.connect(db)
                try:
                    with self.assertRaises(sqlite3.DatabaseError):
                        conn.execute("UPDATE archive_entries SET tenant_id='tampered'")
                    with self.assertRaises(sqlite3.DatabaseError):
                        conn.execute("DELETE FROM archive_entries")
                finally:
                    conn.close()
            finally:
                cache.close()


class TestL1WaterfallRouter(unittest.TestCase):
    def test_fake_200_voids_charge_to_zero(self) -> None:
        router = AdSocialWaterfallRouter()
        res = router.run_waterfall(
            {
                "competitor": "treg",
                "upstream_response": {"status_code": 200, "body": '{"code":40101,"msg":"no permission"}', "content_type": "application/json"},
            },
            allow_live=False,
        )
        self.assertEqual(res["status"], "voided_fake_200")
        self.assertEqual(res["billed_micros"], 0)
        self.assertEqual(res["billing"]["charge_status"], "zero_charge_voided")

    def test_offline_without_preloaded_evidence_charges_zero(self) -> None:
        router = AdSocialWaterfallRouter()
        res = router.run_waterfall({"competitor": "datadog"}, allow_live=False)
        self.assertEqual(res["status"], "no_verified_evidence")
        self.assertEqual(res["billed_micros"], 0)

    def test_preloaded_waterfall_classifies_pains_and_caches_10pct(self) -> None:
        cls = classify_pain_signal(title="Datadog custom metric bill 3x spike", excerpt="Moving off because overages cost $5k", points_or_comments=140)
        self.assertEqual(cls["pain_category"], "pricing_spike")
        self.assertGreaterEqual(cls["pain_severity_score"], 70)

        with tempfile.TemporaryDirectory() as tmp:
            cache = ArchiveCache(Path(tmp) / "l1.sqlite3")
            try:
                router = AdSocialWaterfallRouter(cache=cache)
                payload = {
                    "competitor": "treg",
                    "domain": "treg.to",
                    "preloaded_signals": [
                        {
                            "source": "hackernews",
                            "title": "Burned credits on Cloudflare fake 200 empty payload",
                            "excerpt": "Need alternative with verified billing on acme-devops.io",
                            "points_or_comments": 88,
                            "author_handle": "devops_lead",
                        }
                    ],
                    "preloaded_ads": [
                        {"ad_archive_id": "ad-1", "headline": "Cut scraping friction", "ad_creative_body": "Fast API endpoints", "link_url": "https://treg.to"}
                    ],
                }
                first = router.run_waterfall(payload, allow_live=False)
                self.assertEqual(first["signals_count"], 1)
                self.assertEqual(first["ad_creatives_count"], 1)
                self.assertEqual(first["billed_micros"], L1_PRICE_MICROS)
                self.assertIn("acme-devops.io", first["extracted_prospect_domains"])

                # Verify billing helper BYOK 0% markup path
                byok = evaluate_verified_billing(operation="l1", evidence_count=2, fake_200_detected=False, byok_zero_markup=True)
                self.assertEqual(byok["billed_micros"], 0)
                self.assertEqual(byok["charge_status"], "byok_0pct_markup")
            finally:
                cache.close()


class TestL2CompetitorPoacher(unittest.TestCase):
    def test_tco_math_and_policy_preflight_and_zero_spam(self) -> None:
        self.assertGreaterEqual(len(PRESEEDED_TARGETS), 10)
        tco = calculate_switching_savings(PRESEEDED_TARGETS["datadog"], monthly_spend_usd=4000.0, team_seats=20)
        self.assertGreater(tco["net_savings_3yr_usd"], 50_000.0)
        self.assertGreater(tco["idiot_index"], 2.0)

        pf = run_policy_preflight(["You can cut YOUR bill 100% GUARANTEED!! Act now!"])
        self.assertFalse(pf["passed"])
        self.assertGreaterEqual(pf["issue_count"], 4)
        self.assertNotIn("GUARANTEED", pf["clean_texts"][0])

        eng = CompetitorPoacherEngine()
        with self.assertRaises(ValueError):
            eng.run_poach({"competitor": "datadog", "bulk_send": True}, allow_live=False)
        with self.assertRaises(ValueError):
            eng.run_poach({"competitor": "datadog", "recipients": ["a@b.io"], "opt_in_confirmed": False}, allow_live=False)

    def test_run_poach_with_subcard_composition_csvs_and_deadlock_guard(self) -> None:
        calls = []

        def mock_invoker(card_id: str, inputs: dict, max_price_micros: int, idem_key: str) -> dict:
            calls.append(card_id)
            hand_map = {
                "us_zero_ram_web_markdown_fetch_live": ("h_us_zero_ram_fetch_live_v1", 20_000),
                "barbarian_virtual_mcp_policy_auditor_live": ("h_barbarian_vmcp_audit_v1", 30_000),
            }
            hid, billed = hand_map[card_id]
            return {"ok": True, "hand_id": hid, "billed_micros": billed, "output": {"audited": True}}

        eng = CompetitorPoacherEngine()
        dossier = eng.run_poach(
            {
                "competitor": "treg",
                "our_product": "bazaar.intel",
                "our_url": "https://bazaar.fastmesh.dev",
                "preloaded_signals": [{"source": "github", "title": "Price hike on per-call scrape", "points_or_comments": 45}],
            },
            allow_live=False,
            subcard_invoker=mock_invoker,
        )
        self.assertTrue(dossier["ok"])
        self.assertEqual(dossier["billed_micros"], L2_PRICE_MICROS)
        self.assertEqual(dossier["economics"]["subcard_cogs_micros"], 50_000)
        self.assertEqual(dossier["economics"]["gross_margin_micros"], 100_000)
        self.assertEqual(calls, ["us_zero_ram_web_markdown_fetch_live", "barbarian_virtual_mcp_policy_auditor_live"])
        self.assertTrue(dossier["policy_preflight"]["passed"])

        # Parse Meta & Google RSA CSVs strictly
        meta_rows = list(csv.reader(io.StringIO(dossier["counter_creatives"]["meta_ads_csv"])))
        self.assertGreaterEqual(len(meta_rows), 3)
        rsa_rows = list(csv.reader(io.StringIO(dossier["counter_creatives"]["google_rsa_csv"])))
        self.assertEqual(len(rsa_rows), 2)
        self.assertLessEqual(len(rsa_rows[1][2]), 30)
        self.assertIn("00:00:00,000 --> 00:00:06,000", dossier["counter_creatives"]["tiktok_ugc_30s_srt"])

        # Self-deadlock prevention: identical hand_id must raise ValueError
        def bad_invoker(_cid: str, _in: dict, _mp: int, _ik: str) -> dict:
            return {"ok": True, "hand_id": eng.hand_id, "billed_micros": 10_000}

        with self.assertRaises(ValueError):
            eng.run_poach({"competitor": "datadog"}, allow_live=False, subcard_invoker=bad_invoker)


class TestMCPHandler(unittest.TestCase):
    def test_mcp_jsonrpc_lifecycle_tools_and_error_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mcp = IntelMCPHandler(db_path=Path(tmp) / "mcp.sqlite3", allow_live=False)
            try:
                st, init = mcp.handle_rpc(b'{"jsonrpc":"2.0","id":1,"method":"initialize"}')
                self.assertEqual(st, 200)
                assert init is not None
                self.assertEqual(init["result"]["serverInfo"]["name"], "bazaar-intel-predator")

                st2, tools = mcp.handle_rpc(b'{"jsonrpc":"2.0","id":2,"method":"tools/list"}')
                self.assertEqual(st2, 200)
                assert tools is not None
                self.assertEqual(len(tools["result"]["tools"]), 5)

                st3, tgt = mcp.handle_rpc(
                    b'{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"list_intel_targets","arguments":{}}}'
                )
                assert tgt is not None
                self.assertFalse(tgt["result"]["isError"])
                self.assertEqual(tgt["result"]["structuredContent"]["count"], 10)

                st4, ssrf_res = mcp.handle_rpc(
                    json.dumps(
                        {
                            "jsonrpc": "2.0",
                            "id": 4,
                            "method": "tools/call",
                            "params": {"name": "intel_waterfall_scan", "arguments": {"competitor": "acme", "target_url": "http://127.0.0.1/secret"}},
                        }
                    ).encode("utf-8")
                )
                assert ssrf_res is not None
                self.assertTrue(ssrf_res["result"]["isError"])
                self.assertEqual(ssrf_res["result"]["structuredContent"]["billed_micros"], 0)
            finally:
                mcp.close()


if __name__ == "__main__":
    unittest.main()
