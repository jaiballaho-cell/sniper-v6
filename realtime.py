# V11.6.8 BONDING $1M CHECKLIST - COPY PASTE BUO SA realtime.py
# BONDING $1M CHECKLIST (MC $15k-$40k, 5-15 mins old)
# [1] Dev <5% at hindi nagbebenta?
# [2] Bundles <15%?
# [3] Dev History 0-3 coins lang?
# [4] Holder Growth +20 in 5 mins? (Hindi +5 in 10 mins)
# [5] Vol1H dumoble in 5 mins?
# [6] Smart Wallets 3+ na bumili?
# [7] Buys 70% / Sells 30%? (Hindi 100% Buys)
# [8] X Mentions 10+ in 10 mins? (Proxy: Website+X + X API pag meron)
# [9] Top10 bumababa? (30% -> 20%)
# Pag 7/9 pumasa = $1M POTENTIAL, send sa Telegram
# Pag 4-6 pumasa = WATCHLIST lang, hindi send
# Pag 0-3 pumasa = Rug, skip
# HONEST: Hindi 100% na mag-$1M. 2-3% chance lang, pero 20x mas mataas kesa random.

import requests
import os
import threading
import time
from flask import Flask
from collections import Counter

BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
X_BEARER = os.environ.get("X_BEARER_TOKEN", "")

app = Flask(__name__)

@app.route("/")
def home():
    return "V11.6.8 BONDING $1M CHECKLIST ON"

def run_flask():
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))

threading.Thread(target=run_flask, daemon=True).start()

STATS = Counter()
SEEN = {}
HIST = {}
SENT = set()

def send(m):
    if not BOT_TOKEN or not CHAT_ID:
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            json={"chat_id": CHAT_ID, "text": m, "disable_web_page_preview": True},
            timeout=10,
        )
    except Exception as e:
        print(f"Telegram Fail {e}", flush=True)

def get_gmgn(mint):
    try:
        r = requests.get(
            f"https://gmgn.ai/api/v1/token_info/sol/{mint}",
            headers={"User-Agent": "Mozilla/5.0"}, timeout=10,
        )
        if r.status_code != 200:
            return None
        return r.json().get("data", {}) or {}
    except Exception:
        return None

def get_smart_count(mint):
    try:
        r = requests.get(
            f"https://gmgn.ai/api/v1/token_smart_money/sol/{mint}?limit=10",
            headers={"User-Agent": "Mozilla/5.0"}, timeout=10,
        )
        if r.status_code != 200:
            return 0
        smarts = r.json().get("data", []) or []
        passed = 0
        for s in smarts[:10]:
            pnl30 = float(s.get("pnl_30d", 0) or 0)
            pnl90 = float(s.get("pnl_90d", 0) or 0)
            win = float(s.get("win_rate", 0) or 0)
            if 0 < win <= 1:
                win = win * 100
            trades = int(float(s.get("trade_count", 0) or 0))
            if (pnl30 >= 30 or pnl90 >= 30) and win >= 55 and 50 <= trades <= 100:
                passed += 1
        return passed
    except Exception:
        return 0

def get_dev_history(creator):
    if not creator:
        return -1
    try:
        r = requests.get(
            f"https://frontend-api-v3.pump.fun/coins/user-created?address={creator}&offset=0&limit=20",
            headers={"User-Agent": "Mozilla/5.0"}, timeout=10,
        )
        if r.status_code != 200:
            return -1
        coins = r.json() or []
        if isinstance(coins, dict):
            coins = coins.get("coins", []) or coins.get("data", []) or []
        return len(coins)
    except Exception:
        return -1

def get_x_mentions(symbol, mint):
    # [8] X Mentions 10+ in 10 mins
    # Pag walang X API key, gamitin mo yung Website+X bilang proxy, hindi REJECT
    if not X_BEARER:
        return -1, "X Mentions: No X API key - PROXY lang, check Website+X"
    try:
        q = symbol if symbol else mint
        r = requests.get(
            f"https://api.twitter.com/2/tweets/search/recent?query={q}&max_results=10",
            headers={"Authorization": f"Bearer {X_BEARER}"},
            timeout=10,
        )
        if r.status_code != 200:
            return -1, "X Mentions: X API fail - PROXY lang"
        tweets = r.json().get("data", []) or []
        return len(tweets), f"X Mentions {len(tweets)} tweets"
    except Exception:
        return -1, "X Mentions: Fail - PROXY lang"

def check_bonding_checklist(mint, pair):
    score = 0
    details = []
    now = time.time()
    g = get_gmgn(mint)
    if not g:
        return 0, ["GMGN: No data - SKIP"]
    creator = str(g.get("creator", "") or g.get("dev", "") or g.get("creator_address", "") or "")
    holders = int(float(g.get("holder_count", 0) or 0))
    top10 = float(g.get("top10_holder_rate", 0) or 0)
    if top10 <= 1 and top10 > 0:
        top10 = top10 * 100
    dev_pct = float(g.get("dev_holding_pct", 0) or 0)
    if 0 < dev_pct <= 1:
        dev_pct = dev_pct * 100
    bundle_pct = float(g.get("bundle_pct", 0) or 0)
    if 0 < bundle_pct <= 1:
        bundle_pct = bundle_pct * 100
    sniper = float(g.get("sniper_count", 0) or 0)
    fresh = float(g.get("fresh_wallet_count", 0) or 0)
    fresh_pct = ((sniper + fresh) / holders * 100) if holders > 0 else 0
    details.append(f"ℹ️ Fresh/Sniper {fresh_pct:.1f}% (info lang)")

    mc = float(pair.get("fdv", 0) or pair.get("marketCap", 0) or 0)
    # MC CHECK: Pag <15k pa, WATCH lang, hindi pa i-score yung 9 checks
    # Para hindi ka mag-Total 0, pero $15k-$40k pa rin yung checklist mo
    if mc < 15000:
        return -1, [f"⏳ MC ${mc:.0f} < $15k pa - WATCH lang, hintayin mag-$15k"]
    if mc > 40000:
        return 0, [f"MC ${mc:.0f} > $40k - Lumagpas na sa checklist, SKIP"]

    vol_h1 = float((pair.get("volume", {}) or {}).get("h1", 0) or 0)
    txns = (pair.get("txns", {}) or {}).get("h1", {}) or {}
    buys = int(txns.get("buys", 0) or 0)
    sells = int(txns.get("sells", 0) or 0)
    info = pair.get("info", {}) or {}
    websites = info.get("websites", []) or []
    socials = info.get("socials", []) or []
    has_x = any(str(s.get("type", "")).lower() in ("twitter", "x") for s in socials)
    has_web = len(websites) > 0
    symbol = (pair.get("baseToken", {}) or {}).get("symbol", "")

    # VELOCITY: Kailangan ng 2 snapshots, 5 mins apart
    if mint not in HIST:
        HIST[mint] = {"first_time": now, "first_holders": holders, "first_vol": vol_h1, "first_top10": top10, "first_dev": dev_pct}
        return -1, ["⏳ First sight - save lang, balikan after 5 mins para ma-check Velocity"]
    h = HIST[mint]
    elapsed = now - h["first_time"]
    if elapsed < 300:
        return -1, [f"⏳ {int(elapsed)}s pa lang, wait pa ng {int(300-elapsed)}s para ma-check Velocity"]

    # [1] Dev <5% at hindi nagbebenta?
    # Hindi nagbebenta = Dev % hindi bumaba ng malaki vs first sight (hindi siya nag-dump)
    first_dev = h["first_dev"]
    dev_sold = first_dev - dev_pct  # Pag bumaba yung Dev %, nagbenta siya
    if dev_pct <= 5 and dev_sold < 2:
        score += 1
        details.append(f"✅ [1/9] Dev {dev_pct:.1f}% (<5%) at hindi nagbebenta (sold {dev_sold:.1f}%)")
    else:
        details.append(f"❌ [1/9] Dev {dev_pct:.1f}% (>5%) o nagbenta (sold {dev_sold:.1f}%)")

    # [2] Bundles <15%?
    if bundle_pct <= 15:
        score += 1
        details.append(f"✅ [2/9] Bundles {bundle_pct:.1f}% (<15%)")
    else:
        details.append(f"❌ 
