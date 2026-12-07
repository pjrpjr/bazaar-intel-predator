"""Zero-dependency JSON-RPC 2.0 MCP Server (stdio + StreamableHTTP) for bazaar-intel-predator."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from typing import Any, Dict, Optional, Tuple

from . import __version__
from .archive_cache import ArchiveCache
from .poacher_l2 import CompetitorPoacherEngine, PRESEEDED_TARGETS, run_policy_preflight
from .ssrf_fake200 import SSRFBlockedError

MCP_PROTOCOL_VERSION = "2024-11-05"

MCP_TOOLS = (
    {
        "name": "intel_waterfall_scan",
        "description": (
            "L1 (10x treg): Scan live competitor social pain signals (HN, GitHub, Bluesky, StackExchange, Reddit/ArcticShift) "
            "+ ad-pixel/pricing telemetry + optional Meta/TikTok/Google Ad Library scraping with ArchiveCache (100%/10%) and $0 on fake-200."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "competitor": {"type": "string", "description": "Competitor brand or slug (e.g., datadog, firecrawl, clay, treg)."},
                "domain": {"type": "string", "description": "Optional public competitor domain."},
                "target_url": {"type": "string", "description": "Optional competitor pricing/landing HTTPS URL."},
                "include_ad_library": {"type": "boolean", "description": "Set true to query live Apify Ad Library scraper via BYOK or Bazaar."},
                "limit": {"type": "integer", "minimum": 1, "maximum": 12},
            },
            "required": ["competitor"],
        },
    },
    {
        "name": "poach_competitor_dossier",
        "description": (
            "L2 (100x treg): Full competitor funnel teardown, 3-year TCO collapse math, policy-preflighted Meta/Google/TikTok counter-creatives "
            "(with RFC 4180 CSVs & SRTs), live /proof/<slug> hub bridge, and zero-spam bazaar.people handoff."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "competitor": {"type": "string"},
                "target_url": {"type": "string"},
                "monthly_spend_usd": {"type": "number", "minimum": 1},
                "team_seats": {"type": "integer", "minimum": 1},
                "our_product": {"type": "string"},
                "our_url": {"type": "string"},
                "include_ad_library": {"type": "boolean"},
                "publish_proof_hub": {"type": "boolean"},
            },
            "required": ["competitor"],
        },
    },
    {
        "name": "preflight_ad_copy",
        "description": "Audit ad headlines/primary copy against Meta/Google policy traps and emit safe deterministic rewrites.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "texts": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["texts"],
        },
    },
    {
        "name": "list_intel_targets",
        "description": "List 10 pre-seeded competitor poaching benchmarks (Datadog, Apollo, Clay, Ahrefs, Firecrawl, Vercel, Stripe, Auth0, Twilio, Treg).",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "archive_cache_stats",
        "description": "Inspect SQLite WAL ArchiveCache stats (100% first-tenant / 10% repeat-tenant savings and $0 upstream COGS hits).",
        "inputSchema": {"type": "object", "properties": {}},
    },
)


def _default_cache_path() -> Path:
    return Path.home() / ".cache" / "bazaar-intel" / "archive_cache.sqlite3"


class IntelMCPHandler:
    def __init__(self, *, db_path: Optional[str | Path] = None, allow_live: bool = True) -> None:
        self.cache = ArchiveCache(db_path or _default_cache_path())
        self.engine = CompetitorPoacherEngine(cache=self.cache)
        self.allow_live = allow_live
        self._tool_names = {t["name"] for t in MCP_TOOLS}

    def close(self) -> None:
        self.cache.close()

    def _call_tool(self, name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        try:
            if name == "intel_waterfall_scan":
                res = self.engine.l1.run_waterfall(args, allow_live=self.allow_live)
            elif name == "poach_competitor_dossier":
                res = self.engine.run_poach(args, allow_live=self.allow_live)
            elif name == "preflight_ad_copy":
                res = {"ok": True, **run_policy_preflight(args.get("texts") or [])}
            elif name == "list_intel_targets":
                res = {"ok": True, "count": len(PRESEEDED_TARGETS), "targets": list(PRESEEDED_TARGETS.values())}
            elif name == "archive_cache_stats":
                res = {"ok": True, **self.cache.stats()}
            else:
                return {"content": [{"type": "text", "text": json.dumps({"ok": False, "error": f"unknown tool: {name}"})}], "isError": True}
            return {
                "content": [{"type": "text", "text": json.dumps(res, indent=2, ensure_ascii=False)}],
                "structuredContent": res,
                "isError": False,
            }
        except (SSRFBlockedError, ValueError) as exc:
            err = {"ok": False, "error": str(exc), "billed_micros": 0}
            return {"content": [{"type": "text", "text": json.dumps(err)}], "structuredContent": err, "isError": True}

    def handle_rpc(self, raw_body: bytes) -> Tuple[int, Optional[Dict[str, Any]]]:
        try:
            req = json.loads(raw_body.decode("utf-8"))
        except Exception:
            return 200, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        if not isinstance(req, dict) or req.get("jsonrpc") != "2.0" or not isinstance(req.get("method"), str):
            return 200, {"jsonrpc": "2.0", "id": req.get("id") if isinstance(req, dict) else None, "error": {"code": -32600, "message": "Invalid Request"}}

        req_id = req.get("id")
        method = req["method"]
        params = req.get("params") if isinstance(req.get("params"), dict) else {}

        if method == "notifications/initialized":
            return (204, None) if "id" not in req else (200, {"jsonrpc": "2.0", "id": req_id, "result": {"ok": True}})
        if method == "ping":
            return 200, {"jsonrpc": "2.0", "id": req_id, "result": {}}
        if method == "initialize":
            return 200, {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": MCP_PROTOCOL_VERSION,
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "bazaar-intel-predator", "version": __version__},
                },
            }
        if method == "tools/list":
            return 200, {"jsonrpc": "2.0", "id": req_id, "result": {"tools": list(MCP_TOOLS)}}
        if method == "tools/call":
            tname = params.get("name")
            if not isinstance(tname, str) or tname not in self._tool_names:
                return 200, {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": f"Unknown tool: {tname!r}"}}
            targs = params.get("arguments") or {}
            if not isinstance(targs, dict):
                return 200, {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": "arguments must be object"}}
            return 200, {"jsonrpc": "2.0", "id": req_id, "result": self._call_tool(tname, targs)}

        return 200, {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def serve_stdio(*, db_path: Optional[str | Path] = None, allow_live: bool = True) -> int:
    handler = IntelMCPHandler(db_path=db_path, allow_live=allow_live)
    try:
        for line in sys.stdin:
            raw = line.strip()
            if not raw:
                continue
            _, resp = handler.handle_rpc(raw.encode("utf-8"))
            if resp is not None:
                sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
                sys.stdout.flush()
    finally:
        handler.close()
    return 0


def serve_http(*, host: str = "127.0.0.1", port: int = 9088, db_path: Optional[str | Path] = None, allow_live: bool = True) -> int:
    mcp = IntelMCPHandler(db_path=db_path, allow_live=allow_live)

    class _ReqHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args: Any) -> None:
            return

        def _send_json(self, code: int, data: Any) -> None:
            raw = (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            if self.path.rstrip("/") == "/health":
                self._send_json(200, {"ok": True, "service": "bazaar-intel-predator", "version": __version__, "cache": mcp.cache.stats()})
            elif self.path.rstrip("/") == "/.well-known/mcp.json":
                self._send_json(200, {"name": "bazaar-intel-predator", "version": __version__, "transport": "streamable-http", "tools": list(MCP_TOOLS)})
            else:
                self._send_json(404, {"ok": False, "error": "not_found"})

        def do_POST(self) -> None:
            if self.path.rstrip("/") != "/mcp":
                self._send_json(404, {"ok": False, "error": "not_found"})
                return
            n = int(self.headers.get("Content-Length", "0") or 0)
            body = self.rfile.read(min(1024 * 1024, max(0, n)))
            st, resp = mcp.handle_rpc(body)
            if resp is None:
                self.send_response(st)
                self.send_header("Content-Length", "0")
                self.end_headers()
            else:
                self._send_json(st, resp)

    srv = ThreadingHTTPServer((host, port), _ReqHandler)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
        mcp.close()
    return 0
