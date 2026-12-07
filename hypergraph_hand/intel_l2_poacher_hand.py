"""RackNerd Edge Hand for L2 (100x treg): bazaar_intel_competitor_poacher_live ($0.15)."""

from __future__ import annotations

import os
from pathlib import Path
import sys
from typing import Any, Dict, Optional

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))
if str(_ROOT / "hypergraph_hand") not in sys.path:
    sys.path.insert(0, str(_ROOT / "hypergraph_hand"))

from bazaar_intel.archive_cache import ArchiveCache  # noqa: E402
from bazaar_intel.poacher_l2 import (  # noqa: E402
    CompetitorPoacherEngine,
    L2_PRICE_MICROS,
    SubcardInvoker,
)
from bazaar_intel.ssrf_fake200 import SSRFBlockedError  # noqa: E402
from witness_seal import build_witness_receipt  # noqa: E402

CARD_ID = "bazaar_intel_competitor_poacher_live"
HAND_ID = "h_bazaar_intel_poacher_v1"


def _db_path() -> Path:
    raw = os.environ.get("BAZAAR_INTEL_DB_PATH", "").strip()
    if raw:
        return Path(raw)
    return Path.home() / ".cache" / "bazaar-intel" / "bazaar_intel_hands.sqlite3"


def execute(
    inputs: Dict[str, Any],
    *,
    allow_live: bool = True,
    cache_path: Path | None = None,
    subcard_invoker: Optional[SubcardInvoker] = None,
) -> Dict[str, Any]:
    """Execute L2 competitor funnel teardown, policy-preflighted creatives, & proof hub."""
    req = dict(inputs or {})
    if "allow_live" in req and not req["allow_live"]:
        allow_live = False
    cache = ArchiveCache(cache_path or _db_path())
    try:
        eng = CompetitorPoacherEngine(cache=cache, hand_id=HAND_ID)
        dossier = eng.run_poach(req, allow_live=allow_live, subcard_invoker=subcard_invoker)
        witness = build_witness_receipt(card_id=CARD_ID, hand_id=HAND_ID, inputs=req, output=dossier)
        cogs = int(dossier.get("economics", {}).get("subcard_cogs_micros") or 0)
        billed = int(dossier.get("billed_micros") or 0)
        sav = float(dossier.get("tco_collapse", {}).get("net_savings_3yr_usd") or 0.0)
        dossier["card_id"] = CARD_ID
        dossier["hand_id"] = HAND_ID
        dossier["paid_micros"] = billed
        dossier["witness"] = witness
        dossier["spend_micros"] = cogs
        dossier["did"] = (
            f"L2 poach blackbox for {dossier.get('competitor')}: "
            f"${sav:,.0f} 3-yr savings, preflight={dossier.get('policy_preflight', {}).get('passed')}, "
            f"cogs={cogs}u, list={L2_PRICE_MICROS}u, billed={billed}u"
        )
        return dossier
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
            "spend_micros": 0,
        }
    finally:
        cache.close()
