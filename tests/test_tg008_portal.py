"""TG-008 Portal & Secret Hygiene Compliance Tests."""

from __future__ import annotations

from pathlib import Path
import re
import unittest

_REPO_ROOT = Path(__file__).resolve().parents[1]
_PORTAL = _REPO_ROOT / "docs" / "index.html"

_EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001F5FF"
    "\U0001F600-\U0001F64F"
    "\U0001F680-\U0001F6FF"
    "\U0001F900-\U0001F9FF"
    "\U00002600-\U000027BF"
    "]",
    flags=re.UNICODE,
)
_EXTERNAL_CDN_RE = re.compile(r"https?://(?:cdn\.|fonts\.googleapis\.com|unpkg\.com|cdnjs\.|jsdelivr\.net|stackpath\.)", re.I)
_SECRET_LEAK_RE = re.compile(r"(?:sk2_[A-Za-z0-9_-]{12,}|apify_api_[A-Za-z0-9]{12,}|ghp_[A-Za-z0-9]{12,}|p2p_[A-Za-z0-9]{12,})")


class TestTG008PortalAndHygiene(unittest.TestCase):
    def test_portal_tg008_compliance(self) -> None:
        raw = _PORTAL.read_bytes()
        text = raw.decode("utf-8")
        self.assertLess(len(raw), 50 * 1024, "Portal HTML must remain strictly under 50 KB")
        self.assertIn("#FBFBF8", text)
        self.assertIn("#118453", text)
        self.assertIn("#10110F", text)
        self.assertEqual(_EMOJI_RE.findall(text), [], "TG-008 forbids UI emojis")
        self.assertEqual(_EXTERNAL_CDN_RE.findall(text), [], "TG-008 forbids external CDN requests")

    def test_repo_has_zero_leaked_secrets(self) -> None:
        for p in _REPO_ROOT.rglob("*"):
            if not p.is_file() or any(part in {".git", "__pycache__"} for part in p.parts):
                continue
            if p.suffix in {".png", ".sqlite3"}:
                continue
            txt = p.read_text(encoding="utf-8", errors="ignore")
            hits = [m for m in _SECRET_LEAK_RE.findall(txt) if "sk2_aaa" not in m and "sk2_bbb" not in m and "sk2_secretkey" not in m]
            self.assertEqual(hits, [], f"Potential credential leaked in {p}: {hits}")


if __name__ == "__main__":
    unittest.main()
