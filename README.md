# bazaar-intel-predator (`bazaar.intel`)

Zero-dependency Python 3.10+ dual-layer **Competitor Ad Library & Social Pain Poacher** (L1 Waterfall + L2 Conversion Blackbox + JSON-RPC 2.0 MCP Server + Base USDC `x402` Causal Bazaar hands).

Replaces fragmented raw Ad-Library / social scraping pass-through APIs with verified billing, SQLite WAL `ArchiveCache` repeat compounding, policy-checked counter-creatives, and live comparison hubs.

## Why It Outperforms Raw Ad & Social API Pass-Throughs

| Dimension | Raw Ad / Social Proxy | `bazaar-intel-predator` (L1 + L2) |
|---|---|---|
| Upstream routing | Single rigid adapter | Parallel US-direct HN / GitHub / Bluesky / StackExchange / ArcticShift + landing pixel/pricing audit + optional BYOK Apify / wholesale bridge |
| Soft-block / empty 200 billing | Charges per HTTP 200 (even on TikTok `40101` or Cloudflare shells) | Automatic `detect_fake_200` voids billing strictly to `$0` (`zero_charge_voided`) |
| Caching economics | Full retail charge on every identical query | Append-only SQLite WAL `ArchiveCache`: 100% first-tenant, **10% repeat-tenant**, `$0` marginal upstream COGS |
| Deliverable | Raw JSON blobs | Policy-preflighted Meta & Google RSA CSVs, 30s TikTok UGC SRT, 3-Year TCO math, live `/proof/<slug>` hub, zero-spam opt-in handoff |
| Runtime footprint | Heavy Chromium / Node pools | **0 third-party Python dependencies** (pure Python stdlib + SQLite WAL) |

## Quickstart

```bash
# 1. Inspect 10 pre-seeded competitive intelligence targets
PYTHONPATH=src python3 -m bazaar_intel.cli targets

# 2. Run L1 Ad-Library + Social Pain Waterfall
PYTHONPATH=src python3 -m bazaar_intel.cli scan datadog --domain datadoghq.com

# 3. Run L2 Full Poach Blackbox (3-yr TCO + Meta/Google CSVs + TikTok SRT)
PYTHONPATH=src python3 -m bazaar_intel.cli poach treg --spend 1100 --seats 6

# 4. Run Zero-Dependency MCP Server (stdio or StreamableHTTP)
PYTHONPATH=src python3 -m bazaar_intel.cli mcp-stdio
PYTHONPATH=src python3 -m bazaar_intel.cli mcp-http --port 9088
```

## Five MCP Tools (`2024-11-05`)

1. `intel_waterfall_scan`: Parallel multi-source pain waterfall + landing pixel/pricing telemetry + optional Meta/TikTok/Google Ad Library scraping with `ArchiveCache` & `$0` fake-200 voiding.
2. `poach_competitor_dossier`: 3-year TCO collapse math, Idiot Index, funnel weakness dissection, deterministic policy preflight + Meta/Google RSA CSVs, 30s TikTok SRT, live `/proof/<slug>` hub bridge, and zero-spam opt-in prospect router.
3. `preflight_ad_copy`: Audits headlines/primary copy against Meta Personal Attributes, guarantee/urgency traps, CAPS, and punctuation, emitting deterministic rewrites.
4. `list_intel_targets`: Lists 10 pre-seeded targets (`datadog`, `apollo`, `clay`, `ahrefs`, `firecrawl`, `vercel`, `stripe`, `auth0`, `twilio`, `treg`).
5. `archive_cache_stats`: Inspects SQLite WAL `ArchiveCache` hit counters and cumulative repeat savings.

## Safety & Compliance Invariants

- **Strict SSRF Guard**: Blocks loopback, RFC 1918 private ranges, CGNAT, cloud metadata (`169.254.169.254`, `fd00:ec2::/32`), `.internal`/`.local` suffixes, embedded credentials, non-HTTP(S) schemes, and DNS rebinding.
- **Anti-Fake-200 Billing Void**: Inspects JSON error envelopes (e.g. TikTok `code=40101`), Cloudflare/captcha walls, and minimal HTML shells; voids billing to `$0` whenever verified evidence is absent.
- **Zero-Spam Policy**: Hard-rejects `bulk_send`, `cold_blast`, or recipient lists lacking `opt_in_confirmed=true`, and scrubs emails/secrets before caching or output.

## Live Causal Bazaar Cards (Base USDC `x402`)

- **L1 Card**: `bazaar_intel_ad_social_waterfall_live` (`$0.025`, `h_bazaar_intel_l1_v1`)
- **L2 Card**: `bazaar_intel_competitor_poacher_live` (`$0.150`, `h_bazaar_intel_poacher_v1`)

## License

MIT — see [LICENSE](LICENSE).
