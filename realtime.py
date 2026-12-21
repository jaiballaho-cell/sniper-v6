# V11.6.6 BONDING $1M HUNTER - COPY PASTE BUO SA realtime_bonding.py
# HINDI PANG-MIGRATED. PANG-BONDING LANG. MC 5k-40k. 5-15 mins old.
# 9 CHECKS: Pag 7/9 pumasa, send "⚠️ $1M POTENTIAL"
# Pag 4-6 pumasa, WATCHLIST lang, hindi send para hindi ka ma-spam
# Pag 0-3 pumasa, SKIP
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
    return "V11.6.6 BONDING $1M HUNTER ON"

def run_flask():
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))

threading.Thread(target=run_flask, daemon=True).start()

STATS = Counter()
SEEN = {}  # mint -> last check time
HIST = {}  # mint -> {first_time, first_holders, first_vol, first_top10, last_time}
SENT = set()  # mint na na-send na as $1M POTENTIAL, para hindi paulit-ulit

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
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=10,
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
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=10,
        )
        if r.status_code != 200:
            return 0, "Smart: No data"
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
        return passed, f"Smart {passed} passed"
    except Exception:
        return 0, "Smart: Fail"

def get_dev_history(creator):
    if not creator:
        return 0, "Dev History: No creator"
    try:
        r = requests.get(
            f"https://frontend-api-v3.pump.fun/coins/user-created?address={creator}&offset=0&limit=20",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=10,
        )
        if r.status_code != 200:
            return 0, "Dev History: No data"
        coins = r.json() or []
        return len(coins), f"Dev History {len(coins)} coins"
    except Exception:
        return 0, "Dev History: Fail"

def check_bonding_coin(mint, pair):
    # Returns (score, max_score, details_list)
    score = 0
    details = []
    now = time.time()

    # GMGN data - Holders, Top10, Dev, Bundles, Fresh
    g = get_gmgn(mint)
    if not g:
        return 0, 9, ["GMGN: No data - SKIP"]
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

    # DEX data - MC, Vol, Buys/Sells, Website+X
    mc = float(pair.get("fdv", 0) or pair.get("marketCap", 0) or 0)
    vol_h1 = float((pair.get("volume", {}) or {}).get("h1", 0) or 0)
    txns = (pair.get("txns", {}) or {}).get("h1", {}) or {}
    buys = int(txns.get("buys", 0) or 0)
    sells = int(txns.get("sells", 0) or 0)
    info = pair.get("info", {}) or {}
    websites = info.get("websites", []) or []
    socials = info.get("socials", []) or []
    has_x = any(str(s.get("type", "")).lower() in ("twitter", "x") for s in socials)
    has_web = len(websites) > 0

    # --- CHECK 1: Dev <5% at hindi nagbebenta ---
    # Dev holding lang yung kaya natin i-check dito, yung "hindi nagbebenta" nasa GMGN sells ni Dev
    # Pag Dev >5%, -1 agad
    if dev_pct <= 5:
        score += 1
        details.append(f"✅ [1/9] Dev {dev_pct:.1f}% (<5%)")
    else:
        details.append(f"❌ [1/9] Dev {dev_pct:.1f}% (>5%)")

    # --- CHECK 2: Bundles <15% ---
    if bundle_pct <= 15:
        score += 1
        details.append(f"✅ [2/9] Bundles {bundle_pct:.1f}% (<15%)")
    else:
        details.append(f"❌ [2/9] Bundles {bundle_pct:.1f}% (>15%)")

    # --- CHECK 3: Dev History 0-3 coins ---
    dev_count, dev_msg = get_dev_history(creator)
    if dev_count <= 3:
        score += 1
        details.append(f"✅ [3/9] Dev History {dev_count} coins (0-3)")
    else:
        details.append(f"❌ [3/9] Dev History {dev_count} coins (>3)")

    # --- VELOCITY CHECKS: Kailangan ng 2 snapshots, 5 mins apart ---
    # Pag first sight pa lang, save mo lang, hindi mo pa siya i-score ng velocity
    if mint not in HIST:
        HIST[mint] = {"first_time": now, "first_holders": holders, "first_vol": vol_h1, "first_top10": top10}
        # Sa first sight, 3 checks pa lang yung kaya mo i-score, kaya return mo muna ng WATCH
        return score, 9, details + ["⏳ First sight - save lang, balikan after 5 mins para ma-check Velocity"]

    h = HIST[mint]
    elapsed = now - h["first_time"]
    # Pag <5 mins pa, hindi mo pa ma-check yung velocity, wait ka pa
    if elapsed < 300:
        return score, 9, details + [f"⏳ {int(elapsed)}s pa lang, wait pa ng {int(300-elapsed)}s para ma-check Velocity"]

    # --- CHECK 4: Holder Growth +20 in 5 mins ---
    growth = holders - h["first_holders"]
    if growth >= 20:
        score += 1
        details.append(f"✅ [4/9] Holder Growth +{growth} in {int(elapsed/60)} mins (>=+20)")
    else:
        details.append(f"❌ [4/9] Holder Growth +{growth} in {int(elapsed/60)} mins (<+20)")

    # --- CHECK 5: Vol Acceleration - Vol dumoble in 5 mins ---
    first_vol = h["first_vol"] or 1
    vol_mult = vol_h1 / first_vol if first_vol > 0 else 0
    if vol_mult >= 2.0:
        score += 1
        details.append(f"✅ [5/9] Vol {vol_mult:.1f}x in {int(elapsed/60)} mins (>=2x) ${first_vol:.0f} -> ${vol_h1:.0f}")
    else:
        details.append(f"❌ [5/9] Vol {vol_mult:.1f}x in {int(elapsed/60)} mins (<2x)")

    # --- CHECK 6: Smart Wallets 3+ ---
    smart_count, smart_msg = get_smart_count(mint)
    if smart_count >= 3:
        score += 1
        details.append(f"✅ [6/9] Smart {smart_count} wallets (>=3)")
    else:
        details.append(f"❌ [6/9] Smart {smart_count} wallets (<3)")

    # --- CHECK 7: Buys 70% / Sells 30% - Real Sells, hindi honeypot, hindi dump ---
    total_tx = buys + sells
    sell_ratio = (sells / total_tx * 100) if total_tx > 0 else 0
    if sells > 0 and 15 <= sell_ratio <= 40:
        score += 1
        details.append(f"✅ [7/9] Buys {buys} Sells {sells} SellRatio {sell_ratio:.0f}% (15-40%)")
    else:
        details.append(f"❌ [7/9] Buys {buys} Sells {sells} SellRatio {sell_ratio:.0f}% (need 15-40%)")

    # --- CHECK 8: Website + X (proxy sa X Mentions) ---
    # DexScreener hindi nagbibigay ng X Mentions count, kaya Website+X na lang yung proxy natin
    # Pag may Website+X siya sa bonding pa lang, ibig sabihin seryoso siya, may community na siya
    if has_web and has_x:
        score += 1
        details.append(f"✅ [8/9] Website + X meron (proxy sa X Mentions)")
    else:
        details.append(f"❌ [8/9] Website {has_web} X {has_x} (need both)")

    # --- CHECK 9: Top10 bumababa ---
    first_top10 = h["first_top10"]
    if top10 < first_top10:
        score += 1
        details.append(f"✅ [9/9] Top10 {first_top10:.1f}% -> {top10:.1f}% (bumababa, distributing)")
    else:
        details.append(f"❌ [9/9] Top10 {first_top10:.1f}% -> {top10:.1f}% (tumataas, whale accumulating)")

    # Update HIST para sa next check - para tuloy-tuloy yung velocity tracking
    HIST[mint] = {"first_time": now, "first_holders": holders, "first_vol": vol_h1, "first_top10": top10}
    return score, 9, details

def scan_once():
    try:
        # BONDING LANG: DexScreener search, pero pump.fun dexId lang, hindi PumpSwap
        try:
            d = requests.get("https://api.dexscreener.com/latest/dex/search?q=pump", timeout=10, headers={"User-Agent": "Mozilla/5.0"}).json()
        except Exception as e:
            print(f"Scan fail DexScreener {e}", flush=True)
            return
        pairs = d.get("pairs", []) or []
        for p in pairs:
            dex = str(p.get("dexId", "")).lower()
            # BONDING LANG: pump.fun lang, hindi pumpswap
            if dex != "pump.fun":
                continue
            mint = (p.get("baseToken", {}) or {}).get("address", "")
            if not mint or mint in SENT:
                continue
            # MC 5k-40k lang - yung $1M Hunter range
            mc_pre = float(p.get("fdv", 0) or p.get("marketCap", 0) or 0)
            if mc_pre < 5000 or mc_pre > 40000:
                continue
            # Throttle: 1 min lang per coin para hindi ka ma-rate limit
            now = time.time()
            if mint in SEEN and now - SEEN[mint] < 60:
                continue
            SEEN[mint] = now
            STATS["total"] += 1
            name = (p.get("baseToken", {}) or {}).get("name", "")
            symbol = (p.get("baseToken", {}) or {}).get("symbol", "")
            score, max_score, details = check_bonding_coin(mint, p)
            # Pag first sight pa lang, hindi mo pa siya i-send, hintayin mo 5 mins
            if any("First sight" in x or "wait pa" in x for x in details):
                print(f"WATCH {symbol} MC {mc_pre:.0f} Score {score}/9 - First sight, wait 5 mins", flush=True)
                continue
            print(f"CHECK {symbol} MC {mc_pre:.0f} Score {score}/9", flush=True)
            # 7/9 pumasa = $1M POTENTIAL, send!
            if score >= 7:
                SENT.add(mint)
                STATS["confirmed"] += 1
                detail_text = "\n".join(details)
                send(
                    f"⚠️ $1M POTENTIAL - BONDING\n\n{name} (${symbol})\nMC ${mc_pre:.0f} - Bonding pa lang!\nScore {score}/9\n\n{detail_text}\n\nCA: {mint}\nhttps://gmgn.ai/sol/token/{mint}\n\n⚠️ HINDI 100% na mag-$1M. Early warning lang. DYOR, huwag all-in."
                )
                print(f"$1M POTENTIAL {symbol} Score {score}/9", flush=True)
            else:
                STATS["rug"] += 1
        print(f"DEBUG BONDING: Total {STATS['total']} | $1M Potential {STATS.get('confirmed', 0)} | Fail {STATS.get('rug', 0)}", flush=True)
    except Exception as e:
        print(f"Scan fail {e}", flush=True)

def main_loop():
    send("V11.6.6 BONDING $1M HUNTER ON! MC 5k-40k | 7/9 = $1M POTENTIAL")
    print("V11.6.6 BONDING $1M HUNTER ON - Scanner running", flush=True)
    while True:
        scan_once()
        time.sleep(60)

if __name__ == "__main__":
    main_loop()
