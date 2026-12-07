#!/usr/bin/env bash
set -euo pipefail

# Deploy L1 + L2 bazaar.intel hands 24x7 to RackNerd (/root/ainaive-work/bazaar_intel_hands)
# Never commits keys; mints isolated non-founder p2p_* seller seat via /bridge/register if absent.

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REMOTE_DIR="/root/ainaive-work/bazaar_intel_hands"
EDGE_SCRIPT="/Users/a1-6/reality-os-network/causal-store-v2/scripts/bazaar_edge_hand.py"
STORE_URL="${BAZAAR_STORE_URL:-https://bazaar.fastmesh.dev}"

echo "[1/4] Syncing bazaar_intel + bazaar_edge_hand.py to racknerd:${REMOTE_DIR} ..."
ssh racknerd "mkdir -p '${REMOTE_DIR}/src' '${REMOTE_DIR}/hypergraph_hand' '${REMOTE_DIR}/logs' && chmod 700 '${REMOTE_DIR}'"
tar -C "${REPO_ROOT}" -cf - src hypergraph_hand | ssh racknerd "tar -C '${REMOTE_DIR}' -xf -"
scp -q "${EDGE_SCRIPT}" "racknerd:${REMOTE_DIR}/bazaar_edge_hand.py"

echo "[2/4] Ensuring isolated non-founder seller key on RackNerd (0600) ..."
ssh racknerd "STORE_URL='${STORE_URL}' REMOTE_DIR='${REMOTE_DIR}' python3 - <<'PY'
import json, os, pathlib, urllib.request

key_path = pathlib.Path(os.environ['REMOTE_DIR']) / 'seller_p2p.key'
if key_path.exists() and ('p2p_' in key_path.read_text() or key_path.read_text().strip().startswith('sk2_')):
    print('Existing isolated seller key present (len=%d)' % len(key_path.read_text().strip()))
else:
    store = os.environ['STORE_URL'].rstrip('/')
    req = urllib.request.Request(
        f'{store}/bridge/register',
        data=json.dumps({'label': 'bazaar-intel-racknerd-pool'}).encode('utf-8'),
        method='POST',
        headers={'Content-Type': 'application/json'},
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=15) as resp:
        data = json.loads(resp.read().decode('utf-8'))
    tok = str(data.get('key') or data.get('api_key') or data.get('token') or '').strip()
    if not tok:
        raise SystemExit('Failed to mint seller key: ' + json.dumps(list(data.keys())))
    key_path.write_text(tok + '\n')
    os.chmod(key_path, 0o600)
    print('Minted new isolated p2p key prefix=%s..%s per_call_limit=%s' % (tok[:8], tok[-4:], data.get('per_call_limit_micros')))
PY"

echo "[3/4] Writing wrapper runners & restarting RackNerd tmux sessions ..."
ssh racknerd "cat > '${REMOTE_DIR}/run_l1.sh' <<'SH'
#!/usr/bin/env bash
set -euo pipefail
cd '${REMOTE_DIR}'
export PYTHONPATH='${REMOTE_DIR}/src:${REMOTE_DIR}/hypergraph_hand'
export BAZAAR_INTEL_DB_PATH='${REMOTE_DIR}/bazaar_intel_hands.sqlite3'
[ -f '${REMOTE_DIR}/env.secret' ] && source '${REMOTE_DIR}/env.secret'
while true; do
  python3 bazaar_edge_hand.py \\
    --store-url '${STORE_URL}' \\
    --key-file '${REMOTE_DIR}/seller_p2p.key' \\
    --hand-id 'h_bazaar_intel_l1_v1' \\
    --card-id 'bazaar_intel_ad_social_waterfall_live' \\
    --title 'bazaar.intel Ad-Library & Multi-Social Pain Waterfall (L1 · 10x treg)' \\
    --price-micros 25000 \\
    --gate 'direct' \\
    --inputs-spec '{\"competitor\":\"brand string (datadog, treg, clay, firecrawl)\",\"domain\":\"optional public domain\",\"target_url\":\"optional pricing/landing https URL\",\"include_ad_library\":\"bool (Meta/TikTok/Google Ad Library)\",\"byok_apify_token\":\"optional zero-markup Apify key\",\"limit\":\"int 1..12\"}' \\
    --outputs-spec '{\"signals\":\"classified social pain list\",\"ad_creatives\":\"normalized Ad Library creatives\",\"landing_ad_telemetry\":\"pixels + pricing frictions\",\"billing\":\"verified billing (0 on fake-200 / 10% ArchiveCache)\",\"witness\":\"sha256 merkle seal\"}' \\
    --mechanism 'Fan-out US-direct HN/GitHub/Bluesky/StackExchange/ArcticShift + landing pixel/pricing audit + BYOK/Apify Ad Library + SQLite WAL ArchiveCache (100%/10%)' \\
    --preconditions 'Public HTTPS domains only; SSRF & PII stripped; $0 billed on fake-200 or zero evidence' \\
    --side-effects 'None (read-only intel scan; stores scrubbed archive cache locally)' \\
    --presence-note '24x7 RackNerd US-direct L1 waterfall online' \\
    --away-note 'bazaar.intel L1 restarting briefly' \\
    --python-target '${REMOTE_DIR}/hypergraph_hand/intel_l1_waterfall_hand.py:execute' \\
    --exec-timeout 45 >> '${REMOTE_DIR}/logs/l1.log' 2>&1 || true
  sleep 3
done
SH
cat > '${REMOTE_DIR}/run_l2.sh' <<'SH'
#!/usr/bin/env bash
set -euo pipefail
cd '${REMOTE_DIR}'
export PYTHONPATH='${REMOTE_DIR}/src:${REMOTE_DIR}/hypergraph_hand'
export BAZAAR_INTEL_DB_PATH='${REMOTE_DIR}/bazaar_intel_hands.sqlite3'
[ -f '${REMOTE_DIR}/env.secret' ] && source '${REMOTE_DIR}/env.secret'
while true; do
  python3 bazaar_edge_hand.py \\
    --store-url '${STORE_URL}' \\
    --key-file '${REMOTE_DIR}/seller_p2p.key' \\
    --hand-id 'h_bazaar_intel_poacher_v1' \\
    --card-id 'bazaar_intel_competitor_poacher_live' \\
    --title 'bazaar.intel Competitor Funnel Poacher & Counter-Creative Blackbox (L2 · 100x treg)' \\
    --price-micros 150000 \\
    --gate 'direct' \\
    --inputs-spec '{\"competitor\":\"brand or slug\",\"monthly_spend_usd\":\"number\",\"team_seats\":\"int\",\"our_product\":\"string\",\"our_url\":\"https URL\",\"include_ad_library\":\"bool\",\"publish_proof_hub\":\"bool (publishes /proof/<slug> on poach.fastmesh.dev)\"}' \\
    --outputs-spec '{\"tco_collapse\":\"3-yr TCO savings + payback_days + idiot_index\",\"funnel_weaknesses\":\"pricing & pixel teardown\",\"policy_preflight\":\"Meta/Google compliance report\",\"counter_creatives\":\"meta_ads_csv + google_rsa_csv + tiktok_ugc_30s_srt\",\"bazaar_people_handoff\":\"zero-spam opt-in prospect router\",\"proof_hub\":\"live /proof/<slug> URL\"}' \\
    --mechanism 'L1 Ad+Pain Waterfall + us_zero_ram_web_markdown_fetch_live + barbarian_virtual_mcp_policy_auditor_live + 3-yr TCO + C07 CSV/policy preflight + W8-M03 /proof hub' \\
    --preconditions 'Zero-spam enforced (rejects bulk_send/cold_blast); SSRF-safe public URLs; subcard hand IDs strictly disjoint' \\
    --side-effects 'Optional live proof hub creation on poach.fastmesh.dev when publish_proof_hub=true' \\
    --presence-note '24x7 RackNerd US-direct L2 poacher blackbox online' \\
    --away-note 'bazaar.intel L2 restarting briefly' \\
    --python-target '${REMOTE_DIR}/hypergraph_hand/intel_l2_poacher_hand.py:execute' \\
    --exec-timeout 55 >> '${REMOTE_DIR}/logs/l2.log' 2>&1 || true
  sleep 3
done
SH
chmod +x '${REMOTE_DIR}/run_l1.sh' '${REMOTE_DIR}/run_l2.sh'
tmux kill-session -t bazaar_intel_l1 2>/dev/null || true
tmux kill-session -t bazaar_intel_l2 2>/dev/null || true
tmux new-session -d -s bazaar_intel_l1 '${REMOTE_DIR}/run_l1.sh'
tmux new-session -d -s bazaar_intel_l2 '${REMOTE_DIR}/run_l2.sh'
sleep 4
tmux ls | grep bazaar_intel || true
tail -n 20 '${REMOTE_DIR}/logs/l1.log' '${REMOTE_DIR}/logs/l2.log' || true"
echo "[4/4] Done."
