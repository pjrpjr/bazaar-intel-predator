"""RackNerd Edge Hand for L1 (10x treg): bazaar_intel_ad_social_waterfall_live ($0.025)."""

from __future__ import annotations

import os
from pathlib import Path
import sys
from typing import Any, Dict

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))
if str(_ROOT / "hypergraph_hand") not in sys.path:
    sys.path.insert(0, str(_ROOT / "hypergraph_hand"))

from bazaar_intel.archive_cache import ArchiveCache  # noqa: E402
from bazaar_intel.ssrf_fake200 import SSRFBlockedError  # noqa: E402
from bazaar_intel.waterfall_l1 import AdSocialWaterfallRouter, L1_PRICE_MICROS  # noqa: E402
from witness_seal import build_witness_receipt  # noqa: E402

CARD_ID = "bazaar_intel_ad_social_waterfall_live"
HAND_ID = "h_bazaar_intel_l1_v1"


def _db_path() -> Path:
    raw = os.environ.get("BAZAAR_INTEL_DB_PATH", "").strip()
    if raw:
        return Path(raw)
    return Path.home() / ".cache" / "bazaar-intel" / "bazaar_intel_hands.sqlite3"


def execute(inputs: Dict[str, Any], *, allow_live: bool = True, cache_path: Path | None = None) -> Dict[str, Any]:
    """Execute L1 multi-source ad-library + social pain waterfall for bazaar_edge_hand."""
    req = dict(inputs or {})
    if "allow_live" in req and not req["allow_live"]:
        allow_live = False
    cache = ArchiveCache(cache_path or _db_path())
    try:
        router = AdSocialWaterfallRouter(cache=cache)
        res = router.run_waterfall(req, allow_live=allow_live)
        witness = build_witness_receipt(card_id=CARD_ID, hand_id=HAND_ID, inputs=req, output=res)
        billed = int(res.get("billed_micros") or 0)
        res["card_id"] = CARD_ID
        res["hand_id"] = HAND_ID
        res["paid_micros"] = billed
        res["witness"] = witness
        res["did"] = (
            f"L1 waterfall for {res.get('competitor', 'target')}: "
            f"{res.get('signals_count', 0)} signals, {res.get('ad_creatives_count', 0)} ads "
            f"({res.get('billing', {}).get('charge_status', 'unknown')}, billed={billed}u)"
        )
        return res
    except (SSRFBlockedError, ValueError) as exc:
        return {
            "ok": False,
            "outcome": "fail",
            "card_id": CARD_ID,
            "hand_id": HAND_ID,
            "error": str(exc),
            "pitfall_note": str(exc)[:220],
            "billed_micros": 0,
            "paid_micros": 0,
            "list_price_micros": L1_PRICE_MICROS,
        }
    finally:
        cache.close()
