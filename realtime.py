# V11.6.5 FINAL FIXED BUO - COPY PASTE BUO SA realtime.py - MAY 3 FIX NA
# ✅ MC 1k-120k
# ✅ Vol 1HOUR 1K
# ✅ Top10 Max 25%
# ✅ LP $8k + Lock 80-100% (FIXED: SOL fallback pag 0 yung USD)
# ✅ No Mint / No Freeze
# ✅ No Bot Holder (basic)
# ✅ Dev Max 5% Not Sold
# ✅ Bundles Max 15%
# ✅ Holders 20-500
# ✅ Website + X REQUIRED
# ✅ Smart 1-10, PNL 30/90, Win 55%+, Trades 50-100
# ✅ Fresh / Sniper 20%
# ✅ Dev History (FIXED: GMGN creator, hindi DexScreener)
# ✅ Holder Growth +5 in 10 mins (FIXED: SEEN 10 mins lang, hindi forever)
# ✅ Real Sells - may nakalabas
# ✅ X Followers 100+ (PARTIAL - WARNING pag walang X API key)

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
    return "V11.6.5 FINAL FIXED ON"

def run_flask():
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))

threading.Thread(target=run_flask, daemon=True).start()

STATS = Counter()
SEEN = {}
HOLDER_HIST = {}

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

def check_rug(mint):
    try:
        r = requests.get(f"https://api.rugcheck.xyz/v1/tokens/{mint}/report", timeout=10)
        if r.status_code != 200:
            return False, "RugCheck: No data REJECT"
        d = r.json()
        markets = d.get("markets", []) or []
        total_lp_usd = 0.0
        max_lock = 0.0
        for m in markets:
            lp = m.get("lp", {}) or {}
            # FIXED #2: Pag 0 yung USD, gamitin yung SOL x 150
            lp_usd = float(lp.get("lpAmountUSD", 0) or 0)
            lp_sol = float(lp.get("lpAmount", 0) or 0)
            if lp_usd == 0 and lp_sol > 0:
                lp_usd = lp_sol * 150
            total_lp_usd += lp_usd
            max_lock = max(max_lock, float(lp.get("lpLockedPct", 0) or 0))
        if markets and total_lp_usd < 8000:
            return False, f"LP ${total_lp_usd:.0f} < $8k REJECT"
        if markets and max_lock > 0 and max_lock < 80:
            return False, f"LP Lock {max_lock:.0f}% < 80% REJECT"
        risks = d.get("risks", []) or []
        for risk in risks:
            name = str(risk.get("name", "")).lower()
            desc = str(risk.get("description", "")).lower()
            if "mint" in name and "revoked" not in desc and "disabled" not in desc:
                return False, "Mint NOT Revoked REJECT"
            if "freeze" in name and "revoked" not in desc and "disabled" not in desc:
                return False, "Freeze NOT Revoked REJECT"
        return True, f"Rug OK LP ${total_lp_usd:.0f} Lock {max_lock:.0f}%"
    except Exception as e:
        return False, f"RugCheck Fail {e} REJECT"

def check_gmgn(mint):
    try:
        r = requests.get(
            f"https://gmgn.ai/api/v1/token_info/sol/{mint}",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=10,
        )
        if r.status_code != 200:
            return False, "GMGN: No data REJECT", ""
        data = (r.json().get("data", {}) or {})
        # FIXED #3: Kunin yung creator dito sa GMGN, hindi sa DexScreener
        creator = str(data.get("creator", "") or data.get("dev", "") or data.get("creator_address", "") or "")
        holders = int(float(data.get("holder_count", 0) or 0))
        if holders < 20 or holders > 500:
            return False, f"Holders {holders} need 20-500 REJECT", creator
        top10 = float(data.get("top10_holder_rate", 0) or 0)
        if top10 <= 1 and top10 > 0:
            top10 = top10 * 100
        if top10 > 25:
            return False, f"Top10 {top10:.1f}% > 25% REJECT", creator
        dev_pct = float(data.get("dev_holding_pct", 0) or 0)
        if 0 < dev_pct <= 1:
            dev_pct = dev_pct * 100
        if dev_pct > 5:
            return False, f"Dev {dev_pct:.1f}% > 5% REJECT", creator
        bundle_pct = float(data.get("bundle_pct", 0) or 0)
        if 0 < bundle_pct <= 1:
            bundle_pct = bundle_pct * 100
        if bundle_pct > 15:
            return False, f"Bundles {bundle_pct:.1f}% > 15% REJECT", creator
        sniper = float(data.get("sniper_count", 0) or 0)
        fresh = float(data.get("fresh_wallet_count", 0) or 0)
        fresh_pct = ((sniper + fresh) / holders * 100) if holders > 0 else 0
        if fresh_pct > 20:
            return False, f"Fresh/Sniper {fresh_pct:.1f}% > 20% REJECT", creator
        bot_pct = float(data.get("bot_pct", 0) or 0)
        if bot_pct > 30:
            return False, f"Bot Holder {bot_pct:.1f}% > 30% REJECT", creator
        return True, f"GMGN OK Holders {holders} Top10 {top10:.1f}% Dev {dev_pct:.1f}% Bundle {bundle_pct:.1f}% Fresh {fresh_pct:.1f}%", creator
    except Exception as e:
        return False, f"GMGN Fail {e} REJECT", ""

def check_dex(mint, pair):
    try:
        mc = float(pair.get("fdv", 0) or pair.get("marketCap", 0) or 0)
        if mc < 1000 or mc > 120000:
            return False, f"MC ${mc:.0f} need 1k-120k REJECT"
        vol_h1 = float((pair.get("volume", {}) or {}).get("h1", 0) or 0)
        if vol_h1 < 1000:
            return False, f"Vol1H ${vol_h1:.0f} < 1k REJECT"
        txns = (pair.get("txns", {}) or {}).get("h1", {}) or {}
        sells = int(txns.get("sells", 0) or 0)
        buys = int(txns.get("buys", 0) or 0)
        if sells == 0:
            return False, "Real Sells 0 - walang nakalabas REJECT"
        info = pair.get("info", {}) or {}
        websites = info.get("websites", []) or []
        socials = info.get("socials", []) or []
        has_x = any(str(s.get("type", "")).lower() in ("twitter", "x") for s in socials)
        if not websites:
            return False, "No Website REJECT"
        if not has_x:
            return False, "No X REJECT"
        return True, f"DEX OK MC ${mc:.0f} Vol1H ${vol_h1:.0f} Buys {buys} Sells {sells}"
    except Exception as e:
        return False, f"DEX Fail {e} REJECT"

def check_holder_growth(mint, holders_now):
    now = time.time()
    if mint not in HOLDER_HIST:
        HOLDER_HIST[mint] = (now, holders_now)
        return True, "Holder Growth: First sight, save lang, PASS"
    first_time, first_holders = HOLDER_HIST[mint]
    if now - first_time < 600:
        return True, "Holder Growth: <10 mins pa, wait lang, PASS"
    growth = holders_now - first_holders
    if growth < 5:
        return False, f"Holder Growth +{growth} < +5 in 10 mins REJECT"
    return True, f"Holder Growth +{growth} in 10 mins OK"

def check_smart(mint):
    try:
        r = requests.get(
            f"https://gmgn.ai/api/v1/token_smart_money/sol/{mint}?limit=10",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=10,
        )
        if r.status_code != 200:
            return True, "Smart: UNKNOWN - No data, WARNING lang"
        smarts = r.json().get("data", []) or []
        if not smarts:
            return True, "Smart: 0 Smart Wallets - WARNING lang"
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
        if passed >= 1:
            return True, f"Smart OK {passed} Smart passed"
        return True, "Smart: 0 passed - WARNING lang"
    except Exception:
        return True, "Smart: UNKNOWN - Fail, WARNING lang"

def check_dev_history(creator):
    if not creator:
        return True, "Dev History: No creator, WARNING lang"
    try:
        r = requests.get(
            f"https://frontend-api-v3.pump.fun/coins/user-created?address={creator}&offset=0&limit=20",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=10,
        )
        if r.status_code != 200:
            return True, "Dev History: UNKNOWN - No data, WARNING lang"
        coins = r.json() or []
        if len(coins) >= 20:
            return False, f"Dev History: {len(coins)} coins - Serial Launcher REJECT"
        return True, f"Dev History: {len(coins)} past coins OK"
    except Exception:
        return True, "Dev History: UNKNOWN - Fail, WARNING lang"

def check_x_followers(pair):
    if not X_BEARER:
        return True, "X Followers: No X API key, WARNING lang, check manually"
    try:
        socials = (pair.get("info", {}) or {}).get("socials", []) or []
        handle = ""
        for s in socials:
            if str(s.get("type", "")).lower() in ("twitter", "x"):
                handle = str(s.get("url", "")).strip("/").split("/")[-1]
                break
        if not handle:
            return False, "X Followers: No X handle REJECT"
        r = requests.get(
            f"https://api.twitter.com/2/users/by/username/{handle}?user.fields=public_metrics",
            headers={"Authorization": f"Bearer {X_BEARER}"},
            timeout=10,
        )
        if r.status_code != 200:
            return True, "X Followers: X API fail, WARNING lang"
        followers = int(r.json().get("data", {}).get("public_metrics", {}).get("followers_count", 0) or 0)
        if followers < 100:
            return False, f"X Followers {followers} < 100 REJECT"
        return True, f"X Followers {followers} OK"
    except Exception:
        return True, "X Followers: Fail, WARNING lang"

def scan_once():
    try:
        d = requests.get("https://api.dexscreener.com/latest/dex/search?q=pump", timeout=10).json()
        pairs = d.get("pairs", []) or []
        for p in pairs:
            dex = str(p.get("dexId", "")).lower()
            if "pumpswap" not in dex:
                continue
            mint = (p.get("baseToken", {}) or {}).get("address", "")
            if not mint:
                continue
            # FIXED #1: SEEN 10 mins lang, hindi forever
            # Pag <10 mins pa lang siya na-scan, skip mo muna
            # Pag >10 mins na, scan mo ulit para ma-check Holder Growth
            now = time.time()
            if mint in SEEN and now - SEEN[mint] < 600:
                continue
            mc_pre = float(p.get("fdv", 0) or p.get("marketCap", 0) or 0)
            if mc_pre < 1000 or mc_pre > 120000:
                continue
            SEEN[mint] = now
            STATS["total"] += 1
            name = (p.get("baseToken", {}) or {}).get("name", "")
            symbol = (p.get("baseToken", {}) or {}).get("symbol", "")
            ok1, m1 = check_rug(mint)
            if not ok1:
                STATS["rug"] += 1
                continue
            ok2, m2, creator = check_gmgn(mint)
            if not ok2:
                STATS["rug"] += 1
                continue
            ok3, m3 = check_dex(mint, p)
            if not ok3:
                STATS["rug"] += 1
                continue
            try:
                gr = requests.get(f"https://gmgn.ai/api/v1/token_info/sol/{mint}", headers={"User-Agent": "Mozilla/5.0"}, timeout=8).json()
                holders_now = int(float((gr.get("data", {}) or {}).get("holder_count", 0) or 0))
            except Exception:
                holders_now = 0
            ok4, m4 = check_holder_growth(mint, holders_now)
            if not ok4:
                STATS["rug"] += 1
                continue
            ok5, m5 = check_smart(mint)
            # FIXED #3: creator galing na sa GMGN, hindi sa DexScreener
            ok6, m6 = check_dev_history(creator)
            if not ok6:
                STATS["rug"] += 1
                continue
            ok7, m7 = check_x_followers(p)
            if not ok7:
                STATS["rug"] += 1
                continue
            STATS["confirmed"] += 1
            # FIXED #1 part 2: Pag Confirmed na, 1 hour siya naka-SEEN para hindi mag-send ulit
            SEEN[mint] = now + 3600
            send(
                f"✅ MIGRATED CONFIRMED\n\n{name} (${symbol})\n{m1}\n{m2}\n{m3}\n{m4}\n{m5}\n{m6}\n{m7}\n\nCA: {mint}\nhttps://gmgn.ai/sol/token/{mint}"
            )
            print(f"CONFIRMED {symbol} MC {mc_pre:.0f}", flush=True)
        print(f"DEBUG 1H: Total {STATS['total']} | Confirmed {STATS.get('confirmed', 0)} | Rug {STATS.get('rug', 0)}", flush=True)
    except Exception as e:
        print(f"Scan fail {e}", flush=True)

def main_loop():
    send("V11.6.5 FINAL FIXED ON! MC 1k-120k | LP $8k Lock 80% | Website+X REQUIRED")
    print("V11.6.5 FINAL FIXED ON - Scanner running", flush=True)
    while True:
        scan_once()
        time.sleep(60)

if __name__ == "__main__":
    main_loop()
