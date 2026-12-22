# V13.1 FULL - S-TIER FILTER, GMGN 403 FIXED, HINDI NA 0/9
# MC 1k-40k, 5-1440 mins old
# Pag GMGN 200: 9 checks, 7/9 = 1M POTENTIAL, 5/9 = WATCHLIST
# Pag GMGN 403: Dex only 3 checks (Vol, Buys, WebX), 3/3 = WATCHLIST DEX ONLY
# 60s loop lang para hindi ma-429 kay Dex

import requests, os, threading, time
from flask import Flask
from collections import Counter
BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
app = Flask(__name__)
@app.route("/")
def home():
    return "V13.1 S-TIER FILTER ON"
def run_flask():
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
threading.Thread(target=run_flask, daemon=True).start()
STATS = Counter()
SEEN = {}
HIST = {}
SENT = set()
SENT_W = set()
def send(m):
    if not BOT_TOKEN or not CHAT_ID:
        return
    try:
        requests.post("https://api.telegram.org/bot" + BOT_TOKEN + "/sendMessage", json={"chat_id": CHAT_ID, "text": m, "disable_web_page_preview": True}, timeout=10)
    except Exception as e:
        print("Telegram Fail " + str(e), flush=True)
def get_gmgn(mint):
    try:
        r = requests.get("https://gmgn.ai/api/v1/token_info/sol/" + mint, headers={"User-Agent": "Mozilla/5.0"}, timeout=8)
        if r.status_code != 200:
            return None
        return r.json().get("data", {}) or {}
    except Exception:
        return None
def get_smart(mint):
    try:
        r = requests.get("https://gmgn.ai/api/v1/token_smart_money/sol/" + mint + "?limit=10", headers={"User-Agent": "Mozilla/5.0"}, timeout=8)
        if r.status_code != 200:
            return 0
        smarts = r.json().get("data", []) or []
        c = 0
        for s in smarts[:10]:
            p30 = float(s.get("pnl_30d", 0) or 0)
            p90 = float(s.get("pnl_90d", 0) or 0)
            w = float(s.get("win_rate", 0) or 0)
            if 0 < w <= 1:
                w = w * 100
            t = int(float(s.get("trade_count", 0) or 0))
            if (p30 >= 30 or p90 >= 30) and w >= 55 and 20 <= t <= 200:
                c += 1
        return c
    except Exception:
        return 0
def get_dev_hist(creator):
    if not creator:
        return -1
    try:
        r = requests.get("https://frontend-api-v3.pump.fun/coins/user-created?address=" + creator + "&offset=0&limit=20", headers={"User-Agent": "Mozilla/5.0"}, timeout=8)
        if r.status_code != 200:
            return -1
        coins = r.json() or []
        if isinstance(coins, dict):
            coins = coins.get("coins", []) or coins.get("data", []) or []
        return len(coins)
    except Exception:
        return -1
def get_pairs():
    pairs = []
    try:
        r = requests.get("https://api.dexscreener.com/token-profiles/latest/v1", timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        print("Dex Profiles status " + str(r.status_code), flush=True)
        if r.status_code == 429:
            print("Dex 429, wait next loop", flush=True)
            return []
        if r.status_code == 200 and r.text.strip().startswith("["):
            profs = r.json()
            print("Dex Profiles count " + str(len(profs)), flush=True)
            for pr in profs[:30]:
                if not isinstance(pr, dict):
                    continue
                if str(pr.get("chainId", "")) != "solana":
                    continue
                mint = pr.get("tokenAddress", "") or ""
                if not mint:
                    continue
                try:
                    r2 = requests.get("https://api.dexscreener.com/latest/dex/tokens/" + mint, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
                    if r2.status_code != 200:
                        continue
                    d2 = r2.json()
                    plist = d2.get("pairs", []) or []
                    if not plist:
                        continue
                    plist = sorted(plist, key=lambda x: float(x.get("liquidity", {}).get("usd", 0) or 0), reverse=True)
                    pairs.append(plist[0])
                except Exception:
                    continue
            print("Source pairs total " + str(len(pairs)) + " from Dex Profiles", flush=True)
            return pairs
    except Exception as e:
        print("Dex Profiles fail " + str(e), flush=True)
    print("Source pairs total " + str(len(pairs)), flush=True)
    return pairs
def check(mint, pair):
    score = 0
    det = []
    now = time.time()
    g = get_gmgn(mint)
    if not g:
        mc = float(pair.get("fdv", 0) or pair.get("marketCap", 0) or 0)
        if mc < 1000 or mc > 40000:
            return 0, ["MC out of range"]
        vol = float((pair.get("volume", {}) or {}).get("h1", 0) or 0)
        tx = (pair.get("txns", {}) or {}).get("h1", {}) or {}
        buys = int(tx.get("buys", 0) or 0)
        sells = int(tx.get("sells", 0) or 0)
        info = pair.get("info", {}) or {}
        has_web = len(info.get("websites", []) or []) > 0
        has_x = any(str(s.get("type", "")).lower() in ("twitter", "x") for s in (info.get("socials", []) or []))
        if mint not in HIST:
            HIST[mint] = {"t": now, "h": 0, "v": vol, "top": 999, "dev": 0}
            return -1, ["WATCH First sight Dex only, wait 5 mins"]
        h = HIST[mint]
        el = now - h["t"]
        if el < 300:
            return -1, ["WATCH " + str(int(el)) + "s pa lang Dex only"]
        det.append("[1] WARN Dev UNKNOWN GMGN 403")
        det.append("[2] WARN Bund UNKNOWN GMGN 403")
        det.append("[3] WARN DevHist UNKNOWN GMGN 403")
        det.append("[4] WARN Growth UNKNOWN Dex no holders")
        vm = vol / (h["v"] or 1) if h["v"] > 0 else 0
        if vm >= 2:
            score += 1
            det.append("[5] OK Vol " + str(round(vm, 1)) + "x dumoble (Dex)")
        else:
            det.append("[5] X Vol " + str(round(vm, 1)) + "x")
        det.append("[6] WARN Smart UNKNOWN GMGN 403")
        tot = buys + sells
        sr = (sells / tot * 100) if tot > 0 else 0
        if sells > 0 and 15 <= sr <= 40:
            score += 1
            det.append("[7] OK Buys " + str(buys) + " Sells " + str(sells) + " (Dex)")
        else:
            det.append("[7] X Buys " + str(buys) + " Sells " + str(sells))
        if has_web and has_x:
            score += 1
            det.append("[8] OK Web+X (Dex)")
        else:
            det.append("[8] X Web " + str(has_web) + " X " + str(has_x))
        det.append("[9] WARN Top10 UNKNOWN Dex no holders")
        HIST[mint] = {"t": now, "h": 0, "v": vol, "top": 999, "dev": 0}
        return score, det
    creator = str(g.get("creator", "") or g.get("dev", "") or "")
    holders = int(float(g.get("holder_count", 0) or 0))
    top10 = float(g.get("top10_holder_rate", 0) or 0)
    if 0 < top10 <= 1:
        top10 = top10 * 100
    dev = float(g.get("dev_holding_pct", 0) or 0)
    if 0 < dev <= 1:
        dev = dev * 100
    bund = float(g.get("bundle_pct", 0) or 0)
    if 0 < bund <= 1:
        bund = bund * 100
    mc = float(pair.get("fdv", 0) or pair.get("marketCap", 0) or 0)
    if mc < 1000:
        return -1, ["WATCH MC " + str(int(mc)) + " < 1k pa"]
    if mc > 40000:
        return 0, ["MC > 40k SKIP"]
    vol = float((pair.get("volume", {}) or {}).get("h1", 0) or 0)
    tx = (pair.get("txns", {}) or {}).get("h1", {}) or {}
    buys = int(tx.get("buys", 0) or 0)
    sells = int(tx.get("sells", 0) or 0)
    info = pair.get("info", {}) or {}
    has_web = len(info.get("websites", []) or []) > 0
    has_x = any(str(s.get("type", "")).lower() in ("twitter", "x") for s in (info.get("socials", []) or []))
    pair_created = pair.get("pairCreatedAt", 0) or 0
    if pair_created > 0:
        age_mins = (now - (pair_created / 1000)) / 60
    else:
        age_mins = 999
    if age_mins < 5:
        return -1, ["WATCH Age " + str(int(age_mins)) + " mins pa lang, wait 5 mins"]
    if age_mins > 1440:
        return 0, ["Age > 1440 mins SKIP, 24h na"]
    if mint not in HIST:
        HIST[mint] = {"t": now, "h": holders, "v": vol, "top": top10, "dev": dev}
        return -1, ["WATCH First sight, wait 5 mins"]
    h = HIST[mint]
    el = now - h["t"]
    if el < 300:
        return -1, ["WATCH " + str(int(el)) + "s pa lang, wait " + str(int(300 - el)) + "s"]
    if dev <= 5 and (h["dev"] - dev) < 2:
        score += 1
        det.append("[1] OK Dev " + str(round(dev, 1)) + "% hindi nagbebenta")
    else:
        det.append("[1] X Dev " + str(round(dev, 1)) + "%")
    if bund <= 15:
        score += 1
        det.append("[2] OK Bund " + str(round(bund, 1)) + "%")
    else:
        det.append("[2] X Bund " + str(round(bund, 1)) + "%")
    dc = get_dev_hist(creator)
    if dc == -1:
        det.append("[3] WARN DevHist UNKNOWN - 0 points")
    elif dc <= 3:
        score += 1
        det.append("[3] OK DevHist " + str(dc) + " coins")
    else:
        det.append("[3] X DevHist " + str(dc) + " coins")
    gr = holders - h["h"]
    if gr >= 5:
        score += 1
        det.append("[4] OK Growth +" + str(gr) + " in 5 mins")
    else:
        det.append("[4] X Growth +" + str(gr) + " (<+5)")
    vm = vol / (h["v"] or 1) if h["v"] > 0 else 0
    if vm >= 2:
        score += 1
        det.append("[5] OK Vol " + str(round(vm, 1)) + "x dumoble")
    else:
        det.append("[5] X Vol " + str(round(vm, 1)) + "x (<2x)")
    sm = get_smart(mint)
    if sm >= 1:
        score += 1
        det.append("[6] OK Smart " + str(sm) + " bumili")
    else:
        det.append("[6] X Smart 0")
    tot = buys + sells
    sr = (sells / tot * 100) if tot > 0 else 0
    if sells > 0 and 15 <= sr <= 40:
        score += 1
        det.append("[7] OK Buys " + str(buys) + " Sells " + str(sells) + " " + str(int(sr)) + "%")
    else:
        det.append("[7] X Buys " + str(buys) + " Sells " + str(sells) + " (100% Buys o 0 Sells)")
    if has_web and has_x:
        score += 1
        det.append("[8] OK Web+X (proxy X Mentions 1+)")
    else:
        det.append("[8] X Web " + str(has_web) + " X " + str(has_x))
    if top10 < h["top"]:
        score += 1
        det.append("[9] OK Top10 " + str(round(h["top"], 1)) + " -> " + str(round(top10, 1)) + " bumababa")
    else:
        det.append("[9] X Top10 " + str(round(h["top"], 1)) + " -> " + str(round(top10, 1)))
    HIST[mint] = {"t": now, "h": holders, "v": vol, "top": top10, "dev": dev}
    return score, det
def scan():
    pairs = get_pairs()
    for p in pairs:
        mint = (p.get("baseToken", {}) or {}).get("address", "")
        if not mint or mint in SENT:
            continue
        mcp = float(p.get("fdv", 0) or p.get("marketCap", 0) or 0)
        if mcp < 1000 or mcp > 40000:
            continue
        now = time.time()
        if mint in SEEN and now - SEEN[mint] < 60:
            continue
        SEEN[mint] = now
        STATS["total"] += 1
        name = (p.get("baseToken", {}) or {}).get("name", "")
        sym = (p.get("baseToken", {}) or {}).get("symbol", "")
        sc, det = check(mint, p)
        if sc == -1:
            print("WATCH " + sym + " MC " + str(int(mcp)) + " " + det[0], flush=True)
            continue
        print("CHECK " + sym + " MC " + str(int(mcp)) + " Score " + str(sc) + "/9", flush=True)
        if sc >= 7:
            SENT.add(mint)
            STATS["confirmed"] += 1
            send("1M POTENTIAL S-TIER\n" + name + " (" + sym + ")\nMC " + str(int(mcp)) + " Score " + str(sc) + "/9\n" + "\n".join(det) + "\nCA: " + mint + "\nhttps://gmgn.ai/sol/token/" + mint + "\n\n7/9 = 1M POTENTIAL\nHINDI 100% na mag-1M. DYOR. 0.1-0.2 SOL lang.")
        elif sc >= 5 and mint not in SENT_W:
            SENT_W.add(mint)
            send("WATCHLIST S-TIER 5/9\n" + name + " (" + sym + ")\nMC " + str(int(mcp)) + " Score " + str(sc) + "/9\n" + "\n".join(det) + "\nCA: " + mint + "\nhttps://gmgn.ai/sol/token/" + mint + "\n\n5/9 = WATCHLIST, tignan mo manually")
        elif sc == 3 and any("Dex" in d for d in det) and mint not in SENT_W:
            SENT_W.add(mint)
            send("WATCHLIST DEX ONLY 3/3 (GMGN 403)\n" + name + " (" + sym + ")\nMC " + str(int(mcp)) + " Score 3/3 Dex checks\n" + "\n".join(det) + "\nCA: " + mint + "\nhttps://gmgn.ai/sol/token/" + mint + "\n\nGMGN 403, hindi ma-check Dev/Bund. Tignan mo manually sa GMGN website mo. DYOR.")
        else:
            STATS["rug"] += 1
    print("DEBUG S-TIER: Total " + str(STATS["total"]) + " | 1M " + str(STATS.get("confirmed", 0)) + " | Fail " + str(STATS.get("rug", 0)), flush=True)
def main_loop():
    send("V13.1 S-TIER FILTER ON! MC 1k-40k | 5-1440 mins | 7/9 = 1M | 3/3 Dex = WATCHLIST")
    print("V13.1 S-TIER FILTER ON - Scanner running", flush=True)
    while True:
        try:
            scan()
        except Exception as e:
            print("Scan fail " + str(e), flush=True)
        time.sleep(60)
if __name__ == "__main__":
    main_loop()
