# V12.2 COMBO FIXED - EARLY + CONFIRM, 3 SOURCES, HINDI NA RATE LIMIT
# EARLY: 5s, Pump.fun lang, hindi Dex, para hindi ma-rate limit
# CONFIRM: 60s, Pump + Dex
# FIX: Pump V3 -> Pump V2 -> Dex, pag 0 yung isa, may backup yung isa

import requests, os, threading, time, re
from flask import Flask
from collections import Counter
BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
app = Flask(__name__)
@app.route("/")
def home():
    return "V12.2 COMBO FIXED ON"
def run_flask():
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
threading.Thread(target=run_flask, daemon=True).start()
STATS = Counter()
SEEN_E = set()
SEEN_C = set()
HIST = {}
SENT_E = set()
SENT_C = set()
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
def get_wallet_age(creator):
    if not creator:
        return -1, "UNKNOWN"
    try:
        r = requests.get("https://public-api.solscan.io/account/" + creator, headers={"User-Agent": "Mozilla/5.0"}, timeout=8)
        if r.status_code == 200:
            d = r.json() or {}
            first = d.get("firstTxTime", 0) or d.get("first_tx_time", 0) or 0
            if first and float(first) > 0:
                f = float(first)
                if f > 1000000000000:
                    f = f / 1000
                return (time.time() - f) / 86400, "Solscan"
    except Exception:
        pass
    try:
        r = requests.get("https://gmgn.ai/api/v1/wallet_info/sol/" + creator, headers={"User-Agent": "Mozilla/5.0"}, timeout=8)
        if r.status_code == 200:
            d = r.json().get("data", {}) or {}
            trades = int(float(d.get("trade_count", 0) or 0))
            if trades > 20:
                return 30, "GMGN trades>20"
    except Exception:
        pass
    return -1, "UNKNOWN"
def check_narrative(name, symbol):
    trending = ["ai", "agent", "gpt", "trump", "elon", "musk", "doge", "pepe", "bonk", "wif", "popcat", "pnut", "goat", "fart", "chill", "grok", "sol", "pump", "moon", "gem", "alpha", "degen", "meme", "cat", "dog", "frog", "bull", "bear", "king", "baby", "mega", "super", "hyper", "turbo", "rocket", "diamond", "gold", "shib", "floki", "brett", "maga", "usa", "anime", "ghibli", "labubu", "jelly", "pengu"]
    text = (str(name or "") + " " + str(symbol or "")).lower()
    has_tr = any(k in text for k in trending)
    clean = re.sub(r"[^a-z]", "", text)
    is_gib = False
    if len(clean) >= 8:
        vowels = sum(1 for ch in clean if ch in "aeiou")
        if vowels == 0:
            is_gib = True
        if re.search(r"[bcdfghjklmnpqrstvwxz]{6,}", clean):
            is_gib = True
    if len(clean) > 15 and not has_tr:
        is_gib = True
    if is_gib:
        return False, "Narrative GIBBERISH " + str(name)
    if has_tr:
        return True, "Narrative OK trending " + str(name)
    if len(str(name or "").strip()) >= 3 and len(str(name or "").strip()) <= 30:
        return True, "Narrative OK readable " + str(name)
    return False, "Narrative WEAK " + str(name)
def get_pairs(use_dex=False):
    pairs = []
    try:
        r = requests.get("https://frontend-api-v3.pump.fun/coins?offset=0&limit=50&sort=created_timestamp&order=DESC&includeNsfw=false", timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        print("Pump V3 status " + str(r.status_code) + " len " + str(len(r.text)), flush=True)
        if r.status_code == 200 and len(r.text) > 10:
            d2 = r.json()
            if isinstance(d2, dict):
                d2 = d2.get("coins", []) or d2.get("data", []) or []
            print("Pump V3 coins count " + str(len(d2)), flush=True)
            for c in d2:
                if not isinstance(c, dict):
                    continue
                mint = c.get("mint", "") or ""
                if not mint:
                    continue
                mcv = 0
                for k in ["usd_market_cap", "market_cap", "usdMarketCap", "marketCap"]:
                    v = c.get(k, 0) or 0
                    try:
                        if float(v) > 0:
                            mcv = float(v)
                            break
                    except Exception:
                        continue
                if mcv == 0:
                    try:
                        vsol = float(c.get("virtual_sol_reserves", 0) or 0) / 1e9
                        if vsol > 0:
                            mcv = vsol * 150 * 2
                    except Exception:
                        mcv = 0
                v24 = 0
                try:
                    v24 = float(c.get("volume_24h", 0) or c.get("volume", 0) or 0)
                except Exception:
                    v24 = 0
                pairs.append({"dexId": "pumpfun", "baseToken": {"address": mint, "name": c.get("name", ""), "symbol": c.get("symbol", "")}, "fdv": mcv, "volume": {"h1": v24 / 24 if v24 > 0 else 0}, "txns": {"h1": {"buys": int(c.get("num_buy", 0) or 0), "sells": int(c.get("num_sell", 0) or 0)}}, "info": {"websites": [{"url": c.get("website", "")}] if c.get("website") else [], "socials": [{"type": "twitter", "url": c.get("twitter", "")}] if c.get("twitter") else []}})
            if len(pairs) > 0:
                print("Source pairs total " + str(len(pairs)) + " from Pump V3", flush=True)
                return pairs
    except Exception as e:
        print("Pump V3 fail " + str(e), flush=True)
    if len(pairs) == 0:
        try:
            r = requests.get("https://frontend-api.pump.fun/coins?offset=0&limit=50&sort=created_timestamp&order=DESC&includeNsfw=false", timeout=8, headers={"User-Agent": "Mozilla/5.0"})
            print("Pump V2 status " + str(r.status_code), flush=True)
            if r.status_code == 200:
                d2 = r.json()
                if isinstance(d2, dict):
                    d2 = d2.get("coins", []) or d2.get("data", []) or []
                print("Pump V2 coins count " + str(len(d2)), flush=True)
                for c in d2:
                    if not isinstance(c, dict):
                        continue
                    mint = c.get("mint", "") or ""
                    if not mint:
                        continue
                    mcv = 0
                    try:
                        mcv = float(c.get("usd_market_cap", 0) or c.get("market_cap", 0) or 0)
                    except Exception:
                        mcv = 0
                    pairs.append({"dexId": "pumpfun", "baseToken": {"address": mint, "name": c.get("name", ""), "symbol": c.get("symbol", "")}, "fdv": mcv, "volume": {"h1": 0}, "txns": {"h1": {"buys": 0, "sells": 0}}, "info": {"websites": [], "socials": []}})
                if len(pairs) > 0:
                    print("Source pairs total " + str(len(pairs)) + " from Pump V2", flush=True)
                    return pairs
        except Exception as e:
            print("Pump V2 fail " + str(e), flush=True)
    if len(pairs) == 0 and use_dex:
        try:
            r = requests.get("https://api.dexscreener.com/latest/dex/search?q=solana", timeout=8, headers={"User-Agent": "Mozilla/5.0"})
            print("Dex status " + str(r.status_code) + " len " + str(len(r.text)), flush=True)
            if r.status_code == 200 and r.text.strip().startswith("{"):
                d1 = r.json()
                pairs += d1.get("pairs", []) or []
                print("Source pairs total " + str(len(pairs)) + " from Dex", flush=True)
            else:
                print("Dex blocked, HTML returned, skip", flush=True)
        except Exception as e:
            print("Dex fail " + str(e), flush=True)
    print("Source pairs total " + str(len(pairs)), flush=True)
    return pairs
def scan_early():
    pairs = get_pairs(use_dex=False)
    for p in pairs:
        if str(p.get("dexId", "")).lower() not in ("pumpfun", "pump.fun"):
            continue
        mint = (p.get("baseToken", {}) or {}).get("address", "")
        if not mint or mint in SENT_E or mint in SEEN_E:
            continue
        mcp = float(p.get("fdv", 0) or p.get("marketCap", 0) or 0)
        if mcp < 1000 or mcp > 10000:
            continue
        SEEN_E.add(mint)
        STATS["early_total"] += 1
        name = (p.get("baseToken", {}) or {}).get("name", "")
        sym = (p.get("baseToken", {}) or {}).get("symbol", "")
        g = get_gmgn(mint)
        if not g:
            continue
        creator = str(g.get("creator", "") or g.get("dev", "") or "")
        dev = float(g.get("dev_holding_pct", 0) or 0)
        if 0 < dev <= 1:
            dev = dev * 100
        bund = float(g.get("bundle_pct", 0) or 0)
        if 0 < bund <= 1:
            bund = bund * 100
        if dev > 5 or bund > 15:
            continue
        dc = get_dev_hist(creator)
        if dc == -1 or dc > 3:
            continue
        SENT_E.add(mint)
        STATS["early_alert"] += 1
        is_tr = any(k in (str(name) + " " + str(sym)).lower() for k in ["trump", "maga", "elon", "doge", "pepe", "bonk", "ai", "agent", "meme", "cat", "dog"])
        tag = "VIP TRENDING" if is_tr else "EARLY"
        send(tag + " ALERT - " + name + " (" + sym + ")\nMC " + str(int(mcp)) + " - 5 seconds pa lang!\n3/3 pumasa: Dev " + str(round(dev, 1)) + "% Bund " + str(round(bund, 1)) + "% DevHist " + str(dc) + "\nCA: " + mint + "\nhttps://gmgn.ai/sol/token/" + mint + "\n\nI-watchlist mo, hintayin mag-15k para sa CONFIRM.")
        print("EARLY " + sym + " MC " + str(int(mcp)) + " 3/3", flush=True)
    print("DEBUG EARLY: Total " + str(STATS["early_total"]) + " | Alert " + str(STATS.get("early_alert", 0)), flush=True)
def check_confirm(mint, pair):
    score = 0
    det = []
    now = time.time()
    g = get_gmgn(mint)
    if not g:
        return 0, ["GMGN No data"]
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
    if mc < 5000:
        return -1, ["WATCH MC " + str(int(mc)) + " < 5k"]
    if mc > 40000:
        return 0, ["MC > 40k SKIP"]
    vol = float((pair.get("volume", {}) or {}).get("h1", 0) or 0)
    tx = (pair.get("txns", {}) or {}).get("h1", {}) or {}
    buys = int(tx.get("buys", 0) or 0)
    sells = int(tx.get("sells", 0) or 0)
    info = pair.get("info", {}) or {}
    has_web = len(info.get("websites", []) or []) > 0
    has_x = any(str(s.get("type", "")).lower() in ("twitter", "x") for s in (info.get("socials", []) or []))
    name = (pair.get("baseToken", {}) or {}).get("name", "")
    symbol = (pair.get("baseToken", {}) or {}).get("symbol", "")
    if mint not in HIST:
        HIST[mint] = {"t": now, "h": holders, "v": vol, "top": top10, "dev": dev}
        return -1, ["WATCH First sight, wait 5 mins"]
    h = HIST[mint]
    el = now - h["t"]
    if el < 300:
        return -1, ["WATCH " + str(int(el)) + "s pa lang"]
    if dev <= 5 and (h["dev"] - dev) < 2:
        score += 1
        det.append("[1] OK Dev " + str(round(dev, 1)) + "%")
    else:
        det.append("[1] X Dev " + str(round(dev, 1)) + "%")
    if bund <= 15:
        score += 1
        det.append("[2] OK Bund " + str(round(bund, 1)) + "%")
    else:
        det.append("[2] X Bund " + str(round(bund, 1)) + "%")
    dc = get_dev_hist(creator)
    if dc == -1:
        det.append("[3] WARN DevHist UNKNOWN")
    elif dc <= 3:
        score += 1
        det.append("[3] OK DevHist " + str(dc))
    else:
        det.append("[3] X DevHist " + str(dc))
    gr = holders - h["h"]
    if gr >= 10:
        score += 1
        det.append("[4] OK Growth +" + str(gr))
    else:
        det.append("[4] X Growth +" + str(gr))
    vm = vol / (h["v"] or 1) if h["v"] > 0 else 0
    if vm >= 1.5:
        score += 1
        det.append("[5] OK Vol " + str(round(vm, 1)) + "x")
    else:
        det.append("[5] X Vol " + str(round(vm, 1)) + "x")
    sm = get_smart(mint)
    if sm >= 1:
        score += 1
        det.append("[6] OK Smart " + str(sm))
    else:
        det.append("[6] X Smart 0")
    tot = buys + sells
    sr = (sells / tot * 100) if tot > 0 else 0
    if sells > 0 and 15 <= sr <= 40:
        score += 1
        det.append("[7] OK Buys " + str(buys) + " Sells " + str(sells))
    else:
        det.append("[7] X Buys " + str(buys) + " Sells " + str(sells))
    if has_web and has_x:
        score += 1
        det.append("[8] OK Web+X")
    else:
        det.append("[8] X Web " + str(has_web) + " X " + str(has_x))
    if top10 < h["top"]:
        score += 1
        det.append("[9] OK Top10 " + str(round(h["top"], 1)) + " -> " + str(round(top10, 1)))
    else:
        det.append("[9] X Top10 " + str(round(h["top"], 1)) + " -> " + str(round(top10, 1)))
    age_days, age_src = get_wallet_age(creator)
    if age_days == -1:
        det.append("[10] WARN Wallet Age UNKNOWN")
    elif age_days >= 7:
        score += 1
        det.append("[10] OK Wallet Age " + str(int(age_days)) + " days")
    else:
        det.append("[10] X Wallet Age " + str(round(age_days, 1)) + " days")
    nar_ok, nar_msg = check_narrative(name, symbol)
    if nar_ok:
        score += 1
        det.append("[11] OK " + nar_msg)
    else:
        det.append("[11] X " + nar_msg)
    HIST[mint] = {"t": now, "h": holders, "v": vol, "top": top10, "dev": dev}
    return score, det
def scan_confirm():
    pairs = get_pairs(use_dex=True)
    for p in pairs:
        if str(p.get("dexId", "")).lower() not in ("pumpfun", "pump.fun"):
            continue
        mint = (p.get("baseToken", {}) or {}).get("address", "")
        if not mint or mint in SENT_C:
            continue
        mcp = float(p.get("fdv", 0) or p.get("marketCap", 0) or 0)
        if mcp < 1000 or mcp > 40000:
            continue
        now = time.time()
        if mint in SEEN_C and now - SEEN_C[mint] < 60:
            continue
        SEEN_C[mint] = now
        STATS["confirm_total"] += 1
        name = (p.get("baseToken", {}) or {}).get("name", "")
        sym = (p.get("baseToken", {}) or {}).get("symbol", "")
        sc, det = check_confirm(mint, p)
        if sc == -1:
            continue
        print("CONFIRM CHECK " + sym + " MC " + str(int(mcp)) + " Score " + str(sc) + "/11", flush=True)
        if sc >= 8:
            SENT_C.add(mint)
            STATS["confirm_alert"] += 1
            send("CONFIRM 8/11 - 1M POTENTIAL\n" + name + " (" + sym + ")\nMC " + str(int(mcp)) + " Score " + str(sc) + "/11\n" + "\n".join(det) + "\nCA: " + mint + "\nhttps://gmgn.ai/sol/token/" + mint + "\n\n8/11 = Pwede ka na bumili, 0.1-0.2 SOL lang. DYOR.")
        elif sc >= 6 and mint not in SENT_W:
            SENT_W.add(mint)
            send("WATCHLIST 6/11\n" + name + " (" + sym + ")\nMC " + str(int(mcp)) + " Score " + str(sc) + "/11\n" + "\n".join(det) + "\nCA: " + mint + "\nhttps://gmgn.ai/sol/token/" + mint)
    print("DEBUG CONFIRM: Total " + str(STATS["confirm_total"]) + " | 1M " + str(STATS.get("confirm_alert", 0)), flush=True)
def loop_early():
    while True:
        try:
            scan_early()
        except Exception as e:
            print("Early loop fail " + str(e), flush=True)
        time.sleep(5)
def loop_confirm():
    while True:
        try:
            scan_confirm()
        except Exception as e:
            print("Confirm loop fail " + str(e), flush=True)
        time.sleep(60)
def main_loop():
    send("V12.2 COMBO FIXED ON! EARLY 5s + CONFIRM 60s 3 sources")
    print("V12.2 COMBO FIXED ON - 2 scanners running", flush=True)
    threading.Thread(target=loop_early, daemon=True).start()
    threading.Thread(target=loop_confirm, daemon=True).start()
    while True:
        time.sleep(60)
if __name__ == "__main__":
    main_loop()
