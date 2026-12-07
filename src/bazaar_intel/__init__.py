"""bazaar.intel — Competitor Ad Library & Social Pain Poacher (L1 Waterfall + L2 Conversion Blackbox)."""

from __future__ import annotations

__version__ = "1.0.0"

from .archive_cache import ArchiveCache
from .poacher_l2 import CompetitorPoacherEngine, calculate_switching_savings, run_policy_preflight
from .waterfall_l1 import AdSocialWaterfallRouter, classify_pain_signal, evaluate_verified_billing

__all__ = [
    "__version__",
    "ArchiveCache",
    "AdSocialWaterfallRouter",
    "CompetitorPoacherEngine",
    "calculate_switching_savings",
    "classify_pain_signal",
    "evaluate_verified_billing",
    "run_policy_preflight",
]
