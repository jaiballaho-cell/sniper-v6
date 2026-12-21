# V11.6.7 FINAL FIXED BUO - COPY PASTE BUO SA realtime.py
# BONDING: MC 5k-40k, 7/9 = $1M POTENTIAL (Early Warning)
# MIGRATED: MC 1k-120k, LP $8k Lock 80%, Website+X = CONFIRMED (Confirmation)
# 1 Render service lang, 2 scanners sabay tumatakbo
# FIXED: Pump.fun dict handling + field fallback (usd_market_cap / market_cap)
# HONEST: Hindi 100% na mag-$1M. Bonding 2-3% chance, Migrated mas safe pero late.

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
    return "V11.6.7 FINAL FIXED ON - BONDING + MIGRATED"

def run_flask():
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))

threading.Thread(target=run_flask, daemon=True).start()

STATS_B = Counter()
STATS_M = Counter()
SEEN_B = {}
SEEN_M = {}
HIST_B = {}
SENT_B = set()
SENT_M = set()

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

# ================= BONDING - $1M HUNTER =================
def check_bonding(mint, pair):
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
    vol_h1 = float((pair.get("volume", {}) or {}).get("h1", 0) or 0)
    txns = (pair.get("txns", {}) or {}).get("h1", {}) or {}
    buys = int(txns.get("buys", 0) or 0)
    sells = int(txns.get("sells", 0) or 0)
    info = pair.get("info", {}) or {}
    websites = info.get("websites", []) or []
    socials = info.get("socials", []) or []
    has_x = any(str(s.get("type", "")).lower() in ("twitter", "x") for s in socials)
    has_web = len(websites) > 0
    if dev_pct <= 5:
        score += 1
        details.append(f"✅ [1/9] Dev {dev_pct:.1f}% (<5%)")
    else:
        details.append(f"❌ [1/9] Dev {dev_pct:.1f}% (>5%)")
    if bundle_pct <= 15:
        score += 1
        details.append(f"✅ [2/9] Bundles {bundle_pct:.1f}% (<15%)")
    else:
        details.append(f"❌ [2/9] Bundles {bundle_pct:.1f}% (>15%)")
    dev_count = get_dev_history(creator)
    if dev_count == -1:
        details.append("⚠️ [3/9] Dev History UNKNOWN - 0 points")
    elif dev_count <= 3:
        score += 1
        details.append(f"✅ [3/9] Dev History {dev_count} coins (0-3)")
    else:
        details.append(f"❌ [3/9] Dev History {dev_count} coins (>3)")
    if mint not in HIST_B:
        HIST_B[mint] = {"first_time": now, "first_holders": holders, "first_vol": vol_h1, "first_top10": top10}
        return score, details + ["⏳ First sight - save lang, balikan after 5 mins"]
    h = HIST_B[mint]
    elapsed = now - h["first_time"]
    if elapsed < 300:
        return score, details + [f"⏳ {int(elapsed)}s pa lang, wait pa ng {int(300-elapsed)}s"]
    growth = holders - h["first_holders"]
    if growth >= 20:
        score += 1
        details.append(f"✅ [4/9] Holder Growth +{growth} in {int(elapsed/60)} mins (>=+20)")
    else:
        details.append(f"❌ [4/9] Holder Growth +{growth} (<+20)")
    first_vol = h["first_vol"] or 1
    vol_mult = vol_h1 / first_vol if first_vol > 0 else 0
    if vol_mult >= 2.0:
        score += 1
        details.append(f"✅ [5/9] Vol {vol_mult:.1f}x (>=2x) ${first_vol:.0f} -> ${vol_h1:.0f}")
    else:
        details.append(f"❌ [5/9] Vol {vol_mult:.1f}x (<2x)")
    smart_count = get_smart_count(mint)
    if smart_count >= 3:
        score += 1
        details.append(f"✅ [6/9] Smart {smart_count} wallets (>=3)")
    else:
        details.append(f"❌ [6/9] Smart {smart_count} wallets (<3)")
    total_tx = buys + sells
    sell_ratio = (sells / total_tx * 100) if total_tx > 0 else 0
    if sells > 0 and 15 <= sell_ratio <= 40:
        score += 1
        details.append(f"✅ [7/9] Buys {buys} Sells {sells} SellRatio {sell_ratio:.0f}% (15-40%)")
    else:
        details.append(f"❌ [7/9] Buys {buys} Sells {sells} SellRatio {sell_ratio:.0f}%")
    if has_web and has_x:
        score += 1
        details.append("✅ [8/9] Website + X meron")
    else:
        details.append(f"❌ [8/9] Website {has_web} X {has_x}")
    first_top10 = h["first_top10"]
    if top10 < first_top10:
        score += 1
        details.append(f"✅ [9/9] Top10 {first_top10:.1f}% -> {top10:.1f}% (bumababa)")
    else:
        details.append(f"❌ [9/9] Top10 {first_top10:.1f}% -> {top10:.1f}% (tumataas)")
    HIST_B[mint] = {"first_time": now, "first_holders": holders, "first_vol": vol_h1, "first_top10": top10}
    return score, details

def scan_bonding():
    pairs = []
    # SOURCE 1: Pump.fun API - FINAL FIXED: dict handling + field fallback
    try:
        d2 = requests.get(
            "https://frontend-api-v3.pump.fun/coins?offset=0&limit=50&sort=created_timestamp&order=DESC&includeNsfw=false",
            timeout=10, headers={"User-Agent": "Mozilla/5.0"}
        ).json()
        # FINAL FIX: Pag dict yung binalik, kunin yung coins sa loob
        if isinstance(d2, dict):
            d2 = d2.get("coins", []) or d2.get("data", []) or []
        for c in d2:
            if not isinstance(c, dict):
                continue
            mint = c.get("mint", "") or c.get("mint_address", "") or ""
            if not mint:
                continue
            # FINAL FIX: Field fallback - kahit anong pangalan ng field, makukuha niya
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
        print(f"Bonding Source Pump.fun fail {e}", flush=True)
    # SOURCE 2: DexScreener - backup lang
    try:
        d1 = requests.get(
            "https://api.dexscreener.com/latest/dex/search?q=pump",
            timeout=10, headers={"User-Agent": "Mozilla/5.0"}
        ).json()
        pairs += d1.get("pairs", []) or []
    except Exception as e:
        print(f"Bonding Source DexScreener fail {e}", flush=True)
    for p in pairs:
        dex = str(p.get("dexId", "")).lower()
        if dex not in ("pumpfun", "pump.fun"):
            continue
        mint = (p.get("baseToken", {}) or {}).get("address", "")
        if not mint or mint in SENT_B:
            continue
        mc_pre = float(p.get("fdv", 0) or p.get("marketCap", 0) or 0)
        if mc_pre < 5000 or mc_pre > 40000:
            continue
        now = time.time()
        if mint in SEEN_B and now - SEEN_B[mint] < 60:
            continue
        SEEN_B[mint] = now
        STATS_B["total"] += 1
        name = (p.get("baseToken", {}) or {}).get("name", "")
        symbol = (p.get("baseToken", {}) or {}).get("symbol", "")
        score, details = check_bonding(mint, p)
        if any("First sight" in x or "wait pa" in x for x in details):
            print(f"BONDING WATCH {symbol} MC {mc_pre:.0f} Score {score}/9", flush=True)
            continue
        print(f"BONDING CHECK {symbol} MC {mc_pre:.0f} Score {score}/9", flush=True)
        if score >= 7:
            SENT_B.add(mint)
            STATS_B["confirmed"] += 1
            send(f"⚠️ $1M POTENTIAL - BONDING\n\n{name} (${symbol})\nMC ${mc_pre:.0f} - Bonding pa lang!\nScore {score}/9\n\n" + "\n".join(details) + f"\n\nCA: {mint}\nhttps://gmgn.ai/sol/token/{mint}\n\n⚠️ HINDI 100% na mag-$1M. Early warning lang. DYOR.")
        else:
            STATS_B["rug"] += 1
    print(f"DEBUG BONDING: Total {STATS_B['total']} | $1M Potential {STATS_B.get('confirmed', 0)} | Fail {STATS_B.get('rug', 0)}", flush=True)

# ================= MIGRATED =================
def check_migrated(mint, pair):
    try:
        r = requests.get(f"https://api.rugcheck.xyz/v1/tokens/{mint}/report", timeout=10)
        if r.status_code != 200:
            return False, "RugCheck: No data"
        d = r.json()
        markets = d.get("markets", []) or []
        total_lp = 0.0
        max_lock = 0.0
        for m in markets:
            lp = m.get("lp", {}) or {}
            lp_usd = float(lp.get("lpAmountUSD", 0) or 0)
            lp_sol = float(lp.get("lpAmount", 0) or 0)
            if lp_usd == 0 and lp_sol > 0:
                lp_usd = lp_sol * 150
            total_lp += lp_usd
            max_lock = max(max_lock, float(lp.get("lpLockedPct", 0) or 0))
        if markets and total_lp < 8000:
            return False, f"LP ${total_lp:.0f} < $8k"
        if markets and max_lock > 0 and max_lock < 80:
            return False, f"LP Lock {max_lock:.0f}% < 80%"
        risks = d.get("risks", []) or []
        for risk in risks:
            name = str(risk.get("name", "")).lower()
            desc = str(risk.get("description", "")).lower()
            if "mint" in name and "revoked" not in desc and "disabled" not in desc:
                return False, "Mint NOT Revoked"
            if "freeze" in name and "revoked" not in desc and "disabled" not in desc:
                return False, "Freeze NOT Revoked"
        g = get_gmgn(mint)
        if not g:
            return False, "GMGN: No data"
        holders = int(float(g.get("holder_count", 0) or 0))
        if holders < 20 or holders > 500:
            return False, f"Holders {holders} need 20-500"
        top10 = float(g.get("top10_holder_rate", 0) or 0)
        if top10 <= 1 and top10 > 0:
            top10 = top10 * 100
        if top10 > 25:
            return False, f"Top10 {top10:.1f}% > 25%"
        dev_pct = float(g.get("dev_holding_pct", 0) or 0)
        if 0 < dev_pct <= 1:
            dev_pct = dev_pct * 100
        if dev_pct > 5:
            return False, f"Dev {dev_pct:.1f}% > 5%"
        bundle_pct = float(g.get("bundle_pct", 0) or 0)
        if 0 < bundle_pct <= 1:
            bundle_pct = bundle_pct * 100
        if bundle_pct > 15:
            return False, f"Bundles {bundle_pct:.1f}% > 15%"
        mc = float(pair.get("fdv", 0) or pair.get("marketCap", 0) or 0)
        if mc < 1000 or mc > 120000:
            return False, f"MC ${mc:.0f} need 1k-120k"
        vol_h1 = float((pair.get("volume", {}) or {}).get("h1", 0) or 0)
        if vol_h1 < 1000:
            return False, f"Vol1H ${vol_h1:.0f} < 1k"
        txns = (pair.get("txns", {}) or {}).get("h1", {}) or {}
        sells = int(txns.get("sells", 0) or 0)
        if sells == 0:
            return False, "Real Sells 0"
        info = pair.get("info", {}) or {}
        websites = info.get("websites", []) or []
        socials = info.get("socials", []) or []
        has_x = any(str(s.get("type", "")).lower() in ("twitter", "x") for s in socials)
        if not websites:
            return False, "No Website"
        if not has_x:
            return False, "No X"
        return True, f"MIGRATED OK MC ${mc:.0f} LP ${total_lp:.0f} Lock {max_lock:.0f}% Holders {holders} Top10 {top10:.1f}% Dev {dev_pct:.1f}% Bundle {bundle_pct:.1f}% Vol1H ${vol_h1:.0f} Sells {sells}"
    except Exception as e:
        return False, f"Migrated Fail {e}"

def scan_migrated():
    try:
        d = requests.get("https://api.dexscreener.com/latest/dex/search?q=pump", timeout=10, headers={"User-Agent": "Mozilla/5.0"}).json()
        pairs = d.get("pairs", []) or []
        for p in pairs:
            dex = str(p.get("dexId", "")).lower()
            if "pumpswap" not in dex:
                continue
            mint = (p.get("baseToken", {}) or {}).get("address", "")
            if not mint or mint in SENT_M:
                continue
            mc_pre = float(p.get("fdv", 0) or p.get("marketCap", 0) or 0)
            if mc_pre < 1000 or mc_pre > 120000:
                continue
            now = time.time()
            if mint in SEEN_M and now - SEEN_M[mint] < 600:
                continue
            SEEN_M[mint] = now
            STATS_M["total"] += 1
            name = (p.get("baseToken", {}) or {}).get("name", "")
            symbol = (p.get("baseToken", {}) or {}).get("symbol", "")
            ok, msg = check_migrated(mint, p)
            if not ok:
                STATS_M["rug"] += 1
                continue
            SENT_M.add(mint)
            STATS_M["confirmed"] += 1
            send(f"✅ MIGRATED CONFIRMED\n\n{name} (${symbol})\n{msg}\n\nCA: {mint}\nhttps://gmgn.ai/sol/token/{mint}")
            print(f"MIGRATED CONFIRMED {symbol} MC {mc_pre:.0f}", flush=True)
        print(f"DEBUG MIGRATED: Total {STATS_M['total']} | Confirmed {STATS_M.get('confirmed', 0)} | Rug {STATS_M.get('rug', 0)}", flush=True)
    except Exception as e:
        print(f"Scan Migrated fail {e}", flush=True)

def main_loop():
    send("V11.6.7 FINAL FIXED ON! BONDING $1M HUNTER + MIGRATED CONFIRMED - 1 Service, 2 Scanners")
    print("V11.6.7 FINAL FIXED ON - Scanner running", flush=True)
    while True:
        scan_bonding()
        scan_migrated()
        time.sleep(60)

if __name__ == "__main__":
    main_loop()
