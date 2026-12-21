# V11.6.8 FINAL FIXED SYNTAX - WALANG EMOJI SA LOOB NG CODE PARA HINDI MAPUTOL SA COPY PASTE
# BONDING $1M CHECKLIST MC 15k-40k, 5-15 mins old
# [1] Dev <5% at hindi nagbebenta
# [2] Bundles <15%
# [3] Dev History 0-3
# [4] Holder Growth +20 in 5 mins
# [5] Vol1H dumoble in 5 mins
# [6] Smart 3+
# [7] Buys 70% / Sells 30%
# [8] X Mentions 10+ (Proxy: Website+X)
# [9] Top10 bumababa
# 7/9 = $1M POTENTIAL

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
    return "V11.6.8 FINAL FIXED SYNTAX ON"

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
            "https://api.telegram.org/bot" + BOT_TOKEN + "/sendMessage",
            json={"chat_id": CHAT_ID, "text": m, "disable_web_page_preview": True},
            timeout=10,
        )
    except Exception as e:
        print("Telegram Fail " + str(e), flush=True)

def get_gmgn(mint):
    try:
        r = requests.get(
            "https://gmgn.ai/api/v1/token_info/sol/" + mint,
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
            "https://gmgn.ai/api/v1/token_smart_money/sol/" + mint + "?limit=10",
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
            "https://frontend-api-v3.pump.fun/coins/user-created?address=" + creator + "&offset=0&limit=20",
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
    if not X_BEARER:
        return -1, "X Mentions: No X API key - PROXY lang"
    try:
        q = symbol if symbol else mint
        r = requests.get(
            "https://api.twitter.com/2/tweets/search/recent?query=" + q + "&max_results=10",
            headers={"Authorization": "Bearer " + X_BEARER},
            timeout=10,
        )
        if r.status_code != 200:
            return -1, "X Mentions: X API fail - PROXY lang"
        tweets = r.json().get("data", []) or []
        return len(tweets), "X Mentions " + str(len(tweets)) + " tweets"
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
    details.append("INFO Fresh/Sniper " + str(round(fresh_pct, 1)) + "% (info lang)")
    mc = float(pair.get("fdv", 0) or pair.get("marketCap", 0) or 0)
    if mc < 15000:
        return -1, ["WATCH MC " + str(int(mc)) + " < 15k pa - hintayin mag-15k"]
    if mc > 40000:
        return 0, ["MC " + str(int(mc)) + " > 40k - Lumagpas na, SKIP"]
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
    if mint not in HIST:
        HIST[mint] = {"first_time": now, "first_holders": holders, "first_vol": vol_h1, "first_top10": top10, "first_dev": dev_pct}
        return -1, ["WATCH First sight - save lang, balikan after 5 mins"]
    h = HIST[mint]
    elapsed = now - h["first_time"]
    if elapsed < 300:
        return -1, ["WATCH " + str(int(elapsed)) + "s pa lang, wait pa ng " + str(int(300 - elapsed)) + "s"]
    first_dev = h["first_dev"]
    dev_sold = first_dev - dev_pct
    if dev_pct <= 5 and dev_sold < 2:
        score += 1
        details.append("[1/9] OK Dev " + str(round(dev_pct, 1)) + "% (<5%) hindi nagbebenta sold " + str(round(dev_sold, 1)) + "%")
    else:
        details.append("[1/9] X Dev " + str(round(dev_pct, 1)) + "% (>5%) o nagbenta sold " + str(round(dev_sold, 1)) + "%")
    if bundle_pct <= 15:
        score += 1
        details.append("[2/9] OK Bundles " + str(round(bundle_pct, 1)) + "% (<15%)")
    else:
        details.append("[2/9] X Bundles " + str(round(bundle_pct, 1)) + "% (>15%)")
    dev_count = get_dev_history(creator)
    if dev_count == -1:
        details.append("[3/9] WARN Dev History UNKNOWN - 0 points")
    elif dev_count <= 3:
        score += 1
        details.append("[3/9] OK Dev History " + str(dev_count) + " coins (0-3)")
    else:
        details.append("[3/9] X Dev History " + str(dev_count) + " coins (>3)")
    growth = holders - h["first_holders"]
    if growth >= 20:
        score += 1
        details.append("[4/9] OK Holder Growth +" + str(growth) + " in " + str(int(elapsed / 60)) + " mins (>=+20)")
    else:
        details.append("[4/9] X Holder Growth +" + str(growth) + " (<+20)")
    first_vol = h["first_vol"] or 1
    vol_mult = vol_h1 / first_vol if first_vol > 0 else 0
    if vol_mult >= 2.0:
        score += 1
        details.append("[5/9] OK Vol " + str(round(vol_mult, 1)) + "x (>=2x) " + str(int(first_vol)) + " -> " + str(int(vol_h1)))
    else:
        details.append("[5/9] X Vol " + str(round(vol_mult, 1)) + "x (<2x)")
    smart_count = get_smart_count(mint)
    if smart_count >= 3:
        score += 1
        details.append("[6/9] OK Smart " + str(smart_count) + " wallets (>=3)")
    else:
        details.append("[6/9] X Smart " + str(smart_count) + " wallets (<3)")
    total_tx = buys + sells
    sell_ratio = (sells / total_tx * 100) if total_tx > 0 else 0
    if sells > 0 and 15 <= sell_ratio <= 40:
        score += 1
        details.append("[7/9] OK Buys " + str(buys) + " Sells " + str(sells) + " SellRatio " + str(int(sell_ratio)) + "% (15-40%)")
    else:
        details.append("[7/9] X Buys " + str(buys) + " Sells " + str(sells) + " SellRatio " + str(int(sell_ratio)) + "%")
    mentions, mention_msg = get_x_mentions(symbol, mint)
    if mentions == -1:
        if has_web and has_x:
            score += 1
            details.append("[8/9] OK X Mentions PROXY: Website + X meron")
        else:
            details.append("[8/9] X X Mentions PROXY: Website " + str(has_web) + " X " + str(has_x))
    elif mentions >= 10:
        score += 1
        details.append("[8/9] OK X Mentions " + str(mentions) + " tweets (>=10)")
    else:
        details.append("[8/9] X X Mentions " + str(mentions) + " tweets (<10)")
    first_top10 = h["first_top10"]
    if top10 < first_top10:
        score += 1
        details.append("[9/9] OK Top10 " + str(round(first_top10, 1)) + "% -> " + str(round(top10, 1)) + "% (bumababa)")
    else:
        details.append("[9/9] X Top10 " + str(round(first_top10, 1)) + "% -> " + str(round(top10, 1)) + "% (tumataas)")
    HIST[mint] = {"first_time": now, "first_holders": holders, "first_vol": vol_h1, "first_top10": top10, "first_dev": dev_pct}
    return score, details

def scan_once():
    pairs = []
    try:
        d2 = requests.get(
            "https://frontend-api-v3.pump.fun/coins?offset=0&limit=50&sort=created_timestamp&order=DESC&includeNsfw=false",
            timeout=10, headers={"User-Agent": "Mozilla/5.0"}
        ).json()
        if isinstance(d2, dict):
            d2 = d2.get("coins", []) or d2.get("data", []) or []
        for c in d2:
            if not isinstance(c, dict):
                continue
            mint = c.get("mint", "") or c.get("mint_address", "") or ""
            if not mint:
                continue
            mc_val = float(c.get("usd_market_cap", 0) or c.get("market_cap", 0) or c.get("marketCap", 0) or c.get("usdMarketCap", 0) or 0)
            vol24 = float(c.get("volume_24h", 0) or c.get("volume", 0) or c.get("volume24h", 0) or 0)
            buys = int(c.get("num_buy", 0) or c.get("numBuys", 0) or c.get("buys", 0) or 0)
            sells = int(c.get("num_sell", 0) or c.get("numSells", 0) or c.get("sells", 0) or 0)
            web = c.get("website", "") or c.get("website_url", "") or ""
            tw = c.get("twitter", "") or c.get("x", "") or c.get("twitter_url", "") or ""
            pairs.append({
                "dexId": "pumpfun",
                "baseToken": {"address": mint, "name": c.get("name", ""), "symbol": c.get("symbol", "")},
                "fdv": mc_val,
                "volume": {"h1": vol24 / 24 if vol24 > 0 else 0},
                "txns": {"h1": {"buys": buys, "sells": sells}},
                "info": {
                    "websites": [{"url": web}] if web else [],
                    "socials": [{"type": "twitter", "url": tw}] if tw else []
                }
            })
    except Exception as e:
        print("Source Pump.fun fail " + str(e), flush=True)
    try:
        d1 = requests.get(
            "https://api.dexscreener.com/latest/dex/search?q=pump",
            timeout=10, headers={"User-Agent": "Mozilla/5.0"}
        ).json()
        pairs += d1.get("pairs", []) or []
    except Exception as e:
        print("Source DexScreener fail " + str(e), flush=True)
    print("Source: " + str(len(pairs)) + " pairs na-scan", flush=True)
    for p in pairs:
        dex = str(p.get("dexId", "")).lower()
        if dex not in ("pumpfun", "pump.fun"):
            continue
        mint = (p.get("baseToken", {}) or {}).get("address", "")
        if not mint or mint in SENT:
            continue
        mc_pre = float(p.get("fdv", 0) or p.get("marketCap", 0) or 0)
        if mc_pre < 1000 or mc_pre > 40000:
            continue
        now = time.time()
        if mint in SEEN and now - SEEN[mint] < 60:
            continue
        SEEN[mint] = now
        STATS["total"] += 1
        name = (p.get("baseToken", {}) or {}).get("name", "")
        symbol = (p.get("baseToken", {}) or {}).get("symbol", "")
        score, details = check_bonding_checklist(mint, p)
        if score == -1:
            print("BONDING WATCH " + symbol + " MC " + str(int(mc_pre)) + " - " + details[0], flush=True)
            continue
        print("BONDING CHECK " + symbol + " MC " + str(int(mc_pre)) + " Score " + str(score) + "/9", flush=True)
        if score >= 7:
            SENT.add(mint)
            STATS["confirmed"] += 1
            send("1M POTENTIAL - BONDING CHECKLIST\n\n" + name + " (" + symbol + ")\nMC " + str(int(mc_pre)) + " - Bonding pa lang! 5-15 mins old\nScore " + str(score) + "/9\n\n" + "\n".join(details) + "\n\nCA: " + mint + "\nhttps://gmgn.ai/sol/token/" + mint + "\n\n7/9 = 1M POTENTIAL, i-watchlist mo\n4/9 = Migrate lang, 69k tapos patay\n2/9 = Rug, skip mo na\n\nHINDI 100% na mag-1M. Early warning lang. DYOR, huwag all-in.")
            print("1M POTENTIAL " + symbol + " Score " + str(score) + "/9", flush=True)
        else:
            STATS["rug"] += 1
    print("DEBUG BONDING CHECKLIST: Total " + str(STATS["total"]) + " | 1M Potential " + str(STATS.get("confirmed", 0)) + " | Fail " + str(STATS.get("rug", 0)), flush=True)

def main_loop():
    send("V11.6.8 FINAL FIXED SYNTAX ON! MC 15k-40k | 7/9 = 1M POTENTIAL")
    print("V11.6.8 FINAL FIXED SYNTAX ON - Scanner running", flush=True)
    while True:
        scan_once()
        time.sleep(60)

if __name__ == "__main__":
    main_loop()
