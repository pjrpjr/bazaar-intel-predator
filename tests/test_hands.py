"""Unit tests for L1 & L2 Causal Hand wrappers and witness receipts."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT / "hypergraph_hand") not in sys.path:
    sys.path.insert(0, str(_ROOT / "hypergraph_hand"))

import intel_l1_waterfall_hand as l1_hand  # noqa: E402
import intel_l2_poacher_hand as l2_hand  # noqa: E402


class TestHypergraphHands(unittest.TestCase):
    def test_l1_hand_execute_and_witness_seal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "hands.sqlite3"
            out = l1_hand.execute(
                {
                    "competitor": "datadog",
                    "domain": "datadoghq.com",
                    "preloaded_signals": [
                        {
                            "source": "hackernews",
                            "title": "Datadog custom metrics invoice shock on acme.io",
                            "excerpt": "Moving off because 3x pricing overage",
                            "points_or_comments": 110,
                        }
                    ],
                },
                allow_live=False,
                cache_path=db,
            )
            self.assertTrue(out["ok"])
            self.assertEqual(out["card_id"], l1_hand.CARD_ID)
            self.assertEqual(out["hand_id"], l1_hand.HAND_ID)
            self.assertEqual(out["paid_micros"], 25000)
            self.assertEqual(len(out["witness"]["merkle_leaf_sha256"]), 64)
            self.assertIn("L1 waterfall", out["did"])

            bad = l1_hand.execute({"competitor": "bad", "target_url": "http://169.254.169.254/latest"}, allow_live=False, cache_path=db)
            self.assertFalse(bad["ok"])
            self.assertEqual(bad["outcome"], "fail")
            self.assertEqual(bad["billed_micros"], 0)

    def test_l2_hand_execute_subcard_cogs_and_witness_seal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "hands_l2.sqlite3"

            def mock_subcard(card_id: str, inputs: dict, max_price_micros: int, idem_key: str) -> dict:
                if card_id == "us_zero_ram_web_markdown_fetch_live":
                    return {"ok": True, "hand_id": "h_us_zero_ram_fetch_live_v1", "billed_micros": 20_000}
                return {"ok": True, "hand_id": "h_barbarian_vmcp_audit_v1", "billed_micros": 30_000}

            out = l2_hand.execute(
                {
                    "competitor": "treg",
                    "monthly_spend_usd": 1500,
                    "team_seats": 10,
                    "preloaded_signals": [{"source": "reddit", "title": "Pricing spike & fake 200", "points_or_comments": 55}],
                },
                allow_live=False,
                cache_path=db,
                subcard_invoker=mock_subcard,
            )
            self.assertTrue(out["ok"])
            self.assertEqual(out["card_id"], l2_hand.CARD_ID)
            self.assertEqual(out["hand_id"], l2_hand.HAND_ID)
            self.assertEqual(out["spend_micros"], 50_000)
            self.assertEqual(out["billed_micros"], 150_000)
            self.assertEqual(len(out["witness"]["merkle_leaf_sha256"]), 64)

            spam = l2_hand.execute({"competitor": "treg", "bulk_send": True}, allow_live=False, cache_path=db)
            self.assertFalse(spam["ok"])
            self.assertEqual(spam["outcome"], "fail")


if __name__ == "__main__":
    unittest.main()
