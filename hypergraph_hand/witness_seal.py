"""Deterministic SHA-256 + Merkle leaf witness seal for bazaar.intel hands."""

from __future__ import annotations

import hashlib
import hmac
import os
from typing import Any, Dict, Mapping

from bazaar_intel.ssrf_fake200 import canonical_json, utc_now_iso


def build_witness_receipt(
    *,
    card_id: str,
    hand_id: str,
    inputs: Mapping[str, Any],
    output: Mapping[str, Any],
) -> Dict[str, Any]:
    """Produce a verifiable cryptographic digest & Merkle leaf over I/O without secrets."""
    in_hash = hashlib.sha256(canonical_json(inputs).encode("utf-8")).hexdigest()
    out_hash = hashlib.sha256(canonical_json(output).encode("utf-8")).hexdigest()
    ts = utc_now_iso()
    merkle_leaf = hashlib.sha256(f"{card_id}|{hand_id}|{in_hash}|{out_hash}|{ts}".encode("utf-8")).hexdigest()
    hmac_secret = os.environ.get("BAZAAR_INTEL_WITNESS_HMAC_KEY", "").strip()
    hmac_sig = (
        hmac.new(hmac_secret.encode("utf-8"), merkle_leaf.encode("utf-8"), hashlib.sha256).hexdigest()
        if hmac_secret
        else None
    )
    return {
        "schema": "bazaar.intel.witness/v1",
        "card_id": card_id,
        "hand_id": hand_id,
        "input_sha256": in_hash,
        "output_sha256": out_hash,
        "merkle_leaf_sha256": merkle_leaf,
        "hmac_sha256": hmac_sig,
        "sealed_at_utc": ts,
        "verifier_card_hint": "notary_codex_merkle_verifier_live",
    }
