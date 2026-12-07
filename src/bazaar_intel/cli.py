"""CLI entrypoint (`bazaar-intel`) for Ad Library + Social Pain Poacher."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Optional, Sequence

from .archive_cache import ArchiveCache
from .mcp_server import serve_http, serve_stdio
from .poacher_l2 import CompetitorPoacherEngine, PRESEEDED_TARGETS


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="bazaar-intel", description="bazaar.intel Competitor Ad Library & Social Pain Poacher")
    ap.add_argument("--db-path", default="", help="Optional ArchiveCache SQLite WAL path")
    ap.add_argument("--offline", action="store_true", help="Disable outbound live network")
    sub = ap.add_subparsers(dest="cmd")

    p_scan = sub.add_parser("scan", help="Run L1 ad-library & multi-social pain waterfall")
    p_scan.add_argument("competitor")
    p_scan.add_argument("--domain", default="")
    p_scan.add_argument("--ads", action="store_true")
    p_scan.add_argument("--limit", type=int, default=6)

    p_poach = sub.add_parser("poach", help="Run L2 full funnel teardown + counter-creative matrix")
    p_poach.add_argument("competitor")
    p_poach.add_argument("--spend", type=float, default=None)
    p_poach.add_argument("--seats", type=int, default=None)
    p_poach.add_argument("--our-product", default="Causal Bazaar Outcome Mesh")
    p_poach.add_argument("--publish", action="store_true")

    sub.add_parser("targets", help="List preseeded benchmark targets")
    sub.add_parser("mcp-stdio", help="Run stdio JSON-RPC 2.0 MCP server")

    p_http = sub.add_parser("mcp-http", help="Run HTTP JSON-RPC 2.0 MCP server")
    p_http.add_argument("--host", default="127.0.0.1")
    p_http.add_argument("--port", type=int, default=9088)

    args = ap.parse_args(argv)
    allow_live = not bool(args.offline)

    if args.cmd == "mcp-stdio":
        return serve_stdio(db_path=args.db_path or None, allow_live=allow_live)
    if args.cmd == "mcp-http":
        return serve_http(host=args.host, port=args.port, db_path=args.db_path or None, allow_live=allow_live)
    if args.cmd == "targets":
        print(json.dumps({"ok": True, "targets": list(PRESEEDED_TARGETS.values())}, indent=2))
        return 0

    cache = ArchiveCache(args.db_path or "/tmp/bazaar_intel_cli.sqlite3")
    eng = CompetitorPoacherEngine(cache=cache)
    try:
        if args.cmd == "scan":
            res = eng.l1.run_waterfall(
                {"competitor": args.competitor, "domain": args.domain, "include_ad_library": bool(args.ads), "limit": args.limit},
                allow_live=allow_live,
            )
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return 0
        if args.cmd == "poach":
            res = eng.run_poach(
                {
                    "competitor": args.competitor,
                    "monthly_spend_usd": args.spend,
                    "team_seats": args.seats,
                    "our_product": args.our_product,
                    "publish_proof_hub": bool(args.publish),
                },
                allow_live=allow_live,
            )
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return 0
    finally:
        cache.close()

    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
