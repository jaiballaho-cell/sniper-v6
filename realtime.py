# V11.6.2 FINAL - FULL CODE NI MASTER - COPY PASTE BUO
# FINAL FILTERS:
# MC 1k-120k | Vol24 Min 10k | Top10 Max 25% | LP $8k + Lock 80-100% | No Mint/Freeze | No Bot Holder | Dev Max 5% Not Sold | Bundles Max 15% | Holders 20-350 | Website+X REQUIRED | Smart 1-10 PNL 30/90 Win 55%+ Trades 50-100 Early In Slowly Out | Fresh/Sniper <20% PARTIAL | Dev History PARTIAL | Holder Growth +5 in 10 mins | Real Sells | X Followers 100+
# HONEST: Dev Age HINDI chine-check. Honeypot PARTIAL. Bubblemaps MANUAL. Scanner TOP PAIRS lang. Fresh/Sniper + Dev History PARTIAL pag walang data.
# Age: 5min to 168h
import asyncio
import websockets
import json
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
    return "V11.6.2 FINAL ON"
def run_flask():
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
threading.Thread(target=run_flask, daemon=True).start()
STATS = Counter()
SEEN = {}
SEM = None
SCANNER_STARTED = False
def get_sem():
    global SEM
    if SEM is None:
        SEM = asyncio.Semaphore(8)
    return SEM
def send(m):
    if not BOT_TOKEN or not CHAT_ID:
        return
    try:
        requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage", json={"chat_id": CHAT_ID, "text": m, "disable_web_page_preview": True}, timeout=10)
    except Exception as e:
        print(f"Telegram Fail {e}", flush=True)
def check_copy(name, symbol, mint):
    try:
        d = requests.get(f"https://api.dexscreener.com/latest/dex/search?q={symbol}", timeout=8).json()
        for p in d.get("pairs", []):
            b = p.get("baseToken", {})
            if b.get("address", "").lower() == mint.lower():
                continue
            if b.get("symbol", "").upper() == symbol.upper() and b.get("name", "").upper().strip() == name.upper().strip():
                return False, "COPYCAT"
        return True, "ORIGINAL"
    except Exception:
        return True, "Copycat SKIP"
def check_fresh_sniper(mint):
    try:
        r = requests.get(f"https://gmgn.ai/api/v1/token_info/sol/{mint}", headers={"User-Agent": "Mozilla/5.0"}, timeout=8)
        if r.status_code != 200:
            return 5, ["Fresh/Sniper: UNKNOWN - Walang data si GMGN, Partial +5"]
        d = r.json()
        data = d.get("data", {}) or d
        sniper = float(data.get("sniper_count", 0) or data.get("sniper", 0) or 0)
        fresh = float(data.get("fresh_wallet_count", 0) or data.get("fresh_count", 0) or 0)
        holders = float(data.get("holder_count", 0) or data.get("holders", 0) or 1)
        if holders <= 0:
            holders = 1
        sniper_pct = (sniper / holders) * 100 if sniper > 0 else 0
        fresh_pct = (fresh / holders) * 100 if fresh > 0 else 0
        total_fresh = sniper_pct + fresh_pct
        if data.get("sniper_pct") is not None:
            sniper_pct = float(data.get("sniper_pct") or 0)
        if data.get("fresh_pct") is not None:
            fresh_pct = float(data.get("fresh_pct") or 0)
            total_fresh = sniper_pct + fresh_pct
        if total_fresh > 20:
            return 0, [f"Fresh/Sniper {total_fresh:.1f}% - need <20% REJECT"]
        if total_fresh == 0 and sniper == 0 and fresh == 0:
            return 5, ["Fresh/Sniper: UNKNOWN - 0 data si GMGN, Partial +5"]
        return 10, [f"Fresh/Sniper {total_fresh:.1f}% (<20%) +10"]
    except Exception:
        return 5, ["Fresh/Sniper: UNKNOWN - Fail, Partial +5"]
def check_dev_history(creator):
    if not creator:
        return 5, ["Dev History: UNKNOWN - Walang creator, Partial +5"]
    try:
        r = requests.get(f"https://public-api.solscan.io/account/tokens?account={creator}&limit=20", headers={"User-Agent": "Mozilla/5.0"}, timeout=8)
        if r.status_code != 200:
            return 5, ["Dev History: UNKNOWN - Walang data si Solscan, Partial +5"]
        d = r.json()
        toks = d if isinstance(d, list) else d.get("data", []) or []
        if len(toks) == 0:
            return 10, ["Dev History: 0 Past Tokens - Malinis +10"]
        if len(toks) >= 10:
            return 0, [f"Dev History: {len(toks)} tokens launched - Serial Launcher, REJECT"]
        return 10, [f"Dev History: {len(toks)} past tokens (<10) +10"]
    except Exception:
        return 5, ["Dev History: UNKNOWN - Fail, Partial +5"]
def check_rug_final(mint):
    score = 0
    details = []
    try:
        r = requests.get(f"https://api.rugcheck.xyz/v1/tokens/{mint}/report", timeout=10)
        if r.status_code != 200:
            return None, "No RugCheck - UNKNOWN", 0, [], ""
        d = r.json()
        tok = d.get("token", {}) or {}
        if tok.get("mintAuthority"):
            return None, "MINT ON - REJECT", 0, [], ""
        if tok.get("freezeAuthority"):
            return None, "FREEZE ON - REJECT", 0, [], ""
        honeypot_found = False
        honeypot_detail = "Honeypot: UNKNOWN - Walang data si RugCheck. Hindi ibig sabihin safe."
        for risk in (d.get("risks", []) or []):
            rs = str(risk).lower()
            if "transfer" in rs and ("fee" in rs or "hook" in rs):
                honeypot_found = True
                honeypot_detail = f"Honeypot Risk: {risk}"
        for e in (tok.get("extensions", []) or []):
            es = str(e).lower()
            if "transferfee" in es or "transferhook" in es or "permanentdelegate" in es:
                honeypot_found = True
                honeypot_detail = f"Honeypot Extension: {e}"
        if honeypot_found:
            return None, honeypot_detail, 0, [], ""
        details.append(honeypot_detail)
        h = d.get("topHolders", [])
        total_holders = len(h)
        if total_holders < 20:
            return None, f"Human Holders {total_holders} - need Min 20", 0, [], ""
        if total_holders > 350:
            return None, f"Human Holders {total_holders} - need Max 350", 0, [], ""
        score += 10
        details.append(f"Human Holders {total_holders} (20-350) +10")
        BURN = "11111111111111111111111111111111"
        filtered = [x for x in h if x.get("address", "") != BURN]
        top10 = sum([x.get("pct", 0) for x in filtered[:10]])
        if top10 < 1 or top10 > 25:
            return None, f"Top10 {top10:.1f}% - need Max 25%", 0, [], ""
        score += 10
        details.append(f"Top10 {top10:.1f}% (Max 25%) +10")
        creator = d.get("creator", "") or tok.get("creator", "")
        dev_pct = 0
        dev_found = False
        for x in h:
            if creator and x.get("address", "").lower() == creator.lower():
                dev_pct = x.get("pct", 0)
                dev_found = True
                break
        if dev_pct > 5:
            return None, f"DEV {dev_pct:.1f}% - need Max 5%", 0, [], ""
        if creator and not dev_found:
            return None, "DEV SOLD - Wala na si Dev", 0, [], ""
        score += 10
        details.append(f"Dev {dev_pct:.1f}% Not Sold +10")
        details.append("Dev Age: HINDI CHINE-CHECK")
        for x in h[:3]:
            if x.get("pct", 0) > 20:
                return None, f"BOT HOLDER {x.get('pct', 0):.0f}%", 0, [], ""
        pcts = [round(x.get("pct", 0), 2) for x in h[:20]]
        c = Counter(pcts).most_common(1)[0]
        if c[1] >= 5 and c[0] > 0.5:
            return None, f"BOT FARM {c[1]} same {c[0]}%", 0, [], ""
        score += 5
        details.append("No Bot Holder +5")
        insider = d.get("insiderNetworks", []) or []
        bundle_pct = sum([float(n.get("pct", 0) or 0) for n in insider])
        if bundle_pct > 15:
            return None, f"BUNDLES {bundle_pct:.1f}% - need Max 15%", 0, [], ""
        score += 5
        details.append(f"Bundles {bundle_pct:.1f}% (0-15%) +5")
        mkts = d.get("markets", []) or []
        lp = 0
        if mkts:
            for m in mkts:
                lp = max(lp, float(m.get("lpLockedPct", 0) or 0), float(m.get("lpBurnedPct", 0) or 0))
            if lp < 80 or lp > 100:
                return None, f"LP Lock {lp:.0f}% - need 80-100%", 0, [], ""
            score += 10
            details.append(f"LP Lock {lp:.0f}% (80-100%) +10")
        else:
            return None, "LP Lock UNKNOWN - REJECT kasi required 80-100%", 0, [], ""
        sc_fresh, det_fresh = check_fresh_sniper(mint)
        if sc_fresh == 0:
            return None, det_fresh[0], 0, [], ""
        score += sc_fresh
        details.extend(det_fresh)
        sc_dev, det_dev = check_dev_history(creator)
        if sc_dev == 0:
            return None, det_dev[0], 0, [], ""
        score += sc_dev
        details.extend(det_dev)
        return {"top10": top10, "lp": lp, "holders": total_holders, "dev": dev_pct, "bundles": bundle_pct, "creator": creator}, "PASS", score, details, creator
    except Exception as e:
        return None, str(e), 0, [], ""
def check_dex_final(mint):
    score = 0
    details = []
    try:
        r = requests.get(f"https://api.dexscreener.com/latest/dex/tokens/{mint}", timeout=10).json()
        pairs = r.get("pairs", [])
        if not pairs:
            return None, "Wala pa Dex", 0, []
        p = pairs[0]
        mc = float(p.get("fdv", 0) or p.get("marketCap", 0) or 0)
        if mc < 1000 or mc > 120000:
            return None, f"MC ${mc:,.0f} - need 1k-120k", 0, []
        score += 10
        details.append(f"MC ${mc:,.0f} (1k-120k) +10")
        created = p.get("pairCreatedAt", 0)
        age_min = 0
        age_h = 0
        if created:
            age_min = (time.time() * 1000 - created) / 1000 / 60
            age_h = age_min / 60
            if age_min < 5:
                return None, f"Age {age_min:.1f}min - need Min 5min", 0, []
            if age_h > 168:
                return None, f"Age {age_h:.1f}h - need Max 168h", 0, []
        score += 5
        details.append(f"Age {age_min:.0f}min (5min-168h) +5")
        liq = float((p.get("liquidity", {}) or {}).get("usd", 0) or 0)
        if liq < 8000:
            return None, f"LP ${liq:,.0f} - need Min $8000", 0, []
        score += 5
        details.append(f"LP ${liq:,.0f} (Min $8k) +5")
        impact = (5 / liq) * 100 * 2 if liq > 0 else 100
        if impact > 5:
            return None, f"Slippage {impact:.1f}% - manipis LP", 0, []
        vol24 = float((p.get("volume", {}) or {}).get("h24", 0) or 0)
        vol5 = float((p.get("volume", {}) or {}).get("m5", 0) or 0)
        vol_h1 = float((p.get("volume", {}) or {}).get("h1", 0) or 0)
        if vol24 < 10000:
            return None, f"Vol 24h ${vol24:,.0f} - need Min $10,000", 0, []
        score += 10
        details.append(f"Vol 24h ${vol24:,.0f} (Min 10k) +10")
        txns = p.get("txns", {}) or {}
        m5 = txns.get("m5", {}) or {}
        buys = int(m5.get("buys", 0) or 0)
        sells = int(m5.get("sells", 0) or 0)
        if buys < 10:
            return None, f"Buys 5m {buys} - need 10+", 0, []
        if buys <= sells:
            return None, f"Buys {buys} <= Sells {sells}", 0, []
        if sells == 0:
            return None, "0 Sells in 5m - Baka Honeypot, walang makalabas", 0, []
        details.append(f"Real Sells {sells} - May nakalabas +5")
        score += 5
        info = p.get("info", {}) or {}
        web = info.get("website", "") or ""
        x_handle = ""
        for s in info.get("socials", []) or []:
            if s.get("platform") == "twitter" or "x.com" in s.get("url", ""):
                x_handle = s.get("handle", "") or s.get("url", "")
        if not web:
            return None, "No Website - REJECT", 0, []
        if not x_handle:
            return None, "No X Page - REJECT", 0, []
        details.append(f"Website + X PASS +5")
        score += 5
        return {"mc": mc, "web": web, "x": x_handle, "liq": liq, "age_min": age_min, "age_h": age_h, "vol24": vol24, "vol5": vol5, "vol_h1": vol_h1, "buys": buys, "sells": sells, "impact": impact}, "PASS", score, details
    except Exception as e:
        return None, str(e), 0, []
def check_smart_final(mint):
    try:
        r = requests.get(f"https://gmgn.ai/api/v1/token_smart_money/sol/{mint}?limit=30", headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        if r.status_code != 200:
            return {"count": 0, "vetted": 0, "note": "GMGN fail - UNKNOWN", "vetted_wallets": []}, "SKIP", 5, ["GMGN fail - UNKNOWN Partial +5"]
        d = r.json()
        wallets = d.get("data", []) or d.get("smart_money", []) or []
        vetted = []
        rejected = 0
        for w in wallets[:30]:
            addr = w.get("address", "") or w.get("wallet", "") or ""
            if not addr:
                continue
            pnl30 = float(w.get("pnl_30d", 0) or w.get("pnl30d", 0) or 0)
            pnl90 = float(w.get("pnl_90d", 0) or w.get("pnl90d", 0) or 0)
            win = float(w.get("win_rate", 0) or w.get("winRate", 0) or 0)
            if win <= 1 and win > 0:
                win = win * 100
            trades = int(w.get("total_trades", 0) or w.get("trades", 0) or w.get("trade_count", 0) or w.get("tx_count", 0) or 0)
            if trades == 0:
                trades = int(w.get("trades_30d", 0) or 0) + int(w.get("trades_90d", 0) or 0)
            hold_sec = w.get("avg_hold_time", None)
            if hold_sec is None:
                hold_sec = w.get("hold_time", None)
            hold_txt = "UNKNOWN"
            is_bot = False
            if hold_sec is not None:
                try:
                    hold_f = float(hold_sec)
                    hold_txt = f"{hold_f:.0f}s"
                    if hold_f < 60:
                        is_bot = True
                except Exception:
                    hold_txt = "UNKNOWN"
            if is_bot:
                rejected += 1
                continue
            if pnl30 <= 0 or pnl90 <= 0:
                rejected += 1
                continue
            if win < 55:
                rejected += 1
                continue
            if trades < 50 or trades > 100:
                rejected += 1
                continue
            bought = float(w.get("bought_amount", 0) or 1)
            sold = float(w.get("sold_amount", 0) or 0)
            if bought > 0 and (sold / bought) >= 0.8:
                rejected += 1
                continue
            vetted.append({"addr": addr[:6], "pnl30": pnl30, "pnl90": pnl90, "win": win, "trades": trades, "hold": hold_txt})
            if len(vetted) >= 10:
                break
        if len(vetted) >= 1 and len(vetted) <= 10:
            sc = 20 if len(vetted) >= 3 else 15
            det = [f"Vetted Smart {len(vetted)} (1-10) +{sc}", f"Rejected {rejected}"]
            return {"count": len(wallets), "vetted": len(vetted), "note": f"{len(vetted)} Vetted Smart", "vetted_wallets": vetted}, "PASS", sc, det
        else:
            return {"count": len(wallets), "vetted": 0, "note": "No Vetted Smart", "vetted_wallets": []}, "SKIP", 0, [f"Vetted 0 - Rejected {rejected}"]
    except Exception as e:
        return {"count": 0, "vetted": 0, "note": "Smart fail", "vetted_wallets": []}, "SKIP", 5, ["Smart fail Partial +5"]
def check_x_final(mint, x_handle):
    if not X_BEARER:
        return {"kol": "No X Token - UNKNOWN", "followers": 0}, "SKIP", 5, ["X Token Wala - Social Velocity UNKNOWN Partial +5"]
    try:
        headers = {"Authorization": f"Bearer {X_BEARER}"}
        q = f'"{mint}" -is:retweet'
        r = requests.get(f"https://api.twitter.com/2/tweets/search/recent?query={q}&max_results=10&tweet.fields=author_id&expansions=author_id&user.fields=public_metrics,username", headers=headers, timeout=10)
        if r.status_code != 200:
            return {"kol": "X API fail", "followers": 0}, "SKIP", 5, [f"X API {r.status_code} Partial +5"]
        d = r.json()
        users = {u["id"]: u for u in d.get("includes", {}).get("users", [])}
        tweets = d.get("data", [])
        if not tweets:
            return {"kol": "No CA post", "followers": 0}, "SKIP", 0, ["CA not posted - No Social Velocity"]
        for t in tweets:
            u = users.get(t.get("author_id"), {})
            followers = u.get("public_metrics", {}).get("followers_count", 0)
            username = u.get("username", "?")
            if followers >= 100 and followers <= 500000:
                return {"kol": f"@{username}", "followers": followers}, "PASS", 10, [f"KOL @{username} {followers} Followers (100+) +10"]
        return {"kol": "KOL <100 followers", "followers": 0}, "SKIP", 0, ["KOL <100 - No Social Velocity"]
    except Exception as e:
        return {"kol": "X fail", "followers": 0}, "SKIP", 5, [str(e) + " Partial +5"]
async def check_one_coin(mint, name, symbol, source="NEW"):
    if len(SEEN) > 5000:
        now = time.time()
        for k in list(SEEN.keys()):
            if now - SEEN[k] > 21600:
                del SEEN[k]
    last = SEEN.get(mint, 0)
    if last and time.time() - last < 21600:
        return
    SEEN[mint] = time.time()
    STATS["total"] += 1
    sem = get_sem()
    async with sem:
        ok1, why1 = await asyncio.to_thread(check_copy, name, symbol, mint)
        if not ok1:
            STATS["copycat"] += 1
            return
        rug, why_r, score_rug, det_rug, creator = await asyncio.to_thread(check_rug_final, mint)
        if not rug:
            STATS["rug"] += 1
            return
        holders1 = rug["holders"]
        dex, why_d, score_dex, det_dex = await asyncio.to_thread(check_dex_final, mint)
        if not dex:
            STATS["dex"] += 1
            return
        smart, smart_status, score_smart, det_smart = await asyncio.to_thread(check_smart_final, mint)
        xinfo, _, score_x, det_x = await asyncio.to_thread(check_x_final, mint, dex.get("x", ""))
        total = score_rug + score_dex + score_smart + score_x
        all_det = det_rug + det_dex + det_smart + det_x
    await asyncio.sleep(600)
    rug2, _, _, _, _ = await asyncio.to_thread(check_rug_final, mint)
    growth = (rug2["holders"] - holders1) if rug2 else 0
    if growth >= 5:
        total += 10
        all_det.append(f"Holder Growth +{growth} in 10 mins +10")
        if total > 100:
            total = 100
    else:
        STATS["no_growth"] += 1
        print(f"NO GROWTH {symbol} Holders {holders1} -> {rug2['holders'] if rug2 else 0}", flush=True)
        return
    age_txt = f"{dex['age_min']:.0f}min" if dex['age_min'] < 60 else f"{dex['age_h']:.1f}h"
    vetted_txt = ", ".join([f"{w['addr']} PnL30 ${w['pnl30']:,.0f} PnL90 ${w['pnl90']:,.0f} Win {w['win']:.0f}% T{w['trades']} Hold {w['hold']}" for w in smart.get("vetted_wallets", [])[:3]])
    vetted_count = smart.get("vetted", 0)
    if total >= 80 and vetted_count >= 1:
        emoji = "✅ CONFIRMED - V11.6.2 FINAL"
        action = "PUMASA SA LAHAT NG FINAL FILTERS MO! $2-$5 lang! TP1 2x! Max 30 mins! I-check pa rin sa Bubblemaps!"
    elif total >= 65:
        emoji = "👀 WATCH - V11.6.2 MEDIUM"
        action = "WATCH LANG! $1-$2 lang muna."
    else:
        STATS["low_score"] += 1
        return
    det_txt = "\n".join(all_det)
    alert = f"{emoji} [{source}] SCORE {total}/100\n\n{name} (${symbol})\nAge: {age_txt} (5min-168h)\nMC: ${dex['mc']:,.0f} (1k-120k)\nVol 24h: ${dex['vol24']:,.0f} (Min 10k)\nLP: ${dex['liq']:,.0f} (Min 8k) + Lock {rug['lp']:.0f}% (80-100%)\nTop10: {rug['top10']:.1f}% (Max 25%)\nDev: {rug['dev']:.1f}% (Max 5% Not Sold) Creator: {creator[:8] if creator else '?'}\nBundles: {rug['bundles']:.1f}% (Max 15%)\nHuman Holders: {rug['holders']} (20-350) (+{growth} in 10 mins)\nFresh/Sniper: <20% PASS (PARTIAL)\nDev History: PASS (PARTIAL)\nSlippage $5: {dex['impact']:.2f}%\nWebsite: {dex['web']} (REQUIRED)\nX: {dex['x']} (REQUIRED)\nSmart Vetted: {vetted_count} (1-10) - {vetted_txt or 'None'}\nSmart: Early In Slowly Out Trades 50-100\nKOL: {xinfo['kol']} ({xinfo['followers']:,})\nReal Sells: {dex['sells']} in 5m - May nakalabas\n\nSCORE (Hindi win rate):\n{det_txt}\n\nHONEST: Dev Age HINDI chine-check. Honeypot PARTIAL. Bubblemaps MANUAL. Scanner TOP PAIRS lang.\n\n{action}\n\n{mint}\n\nhttps://dexscreener.com/solana/{mint}\nhttps://gmgn.ai/sol/token/{mint}\nhttps://pump.fun/coin/{mint}"
    send(alert)
    STATS["confirmed"] += 1
    print(f"PASS {symbol} SCORE {total} VETTED {vetted_count} GROWTH +{growth} [{source}]", flush=True)
async def age_scanner():
    while True:
        try:
            print("Age Scanner TOP PAIRS LANG...", flush=True)
            urls = ["https://api.dexscreener.com/latest/dex/pairs/solana", "https://api.dexscreener.com/token-boosts/latest/v1", "https://api.dexscreener.com/token-profiles/latest/v1"]
            for url in urls:
                try:
                    r = requests.get(url, timeout=10).json()
                    items = r if isinstance(r, list) else r.get("pairs", []) or r.get("data", []) or r
                    if not isinstance(items, list):
                        continue
                    for p in items[:150]:
                        try:
                            mint = (p.get("baseToken", {}) or {}).get("address", "") or p.get("tokenAddress", "") or ""
                            if not mint:
                                continue
                            created = p.get("pairCreatedAt", 0) or p.get("createdAt", 0)
                            if created:
                                age_min = (time.time() * 1000 - created) / 1000 / 60
                                if age_min < 5 or age_min > 10080:
                                    continue
                            name = (p.get("baseToken", {}) or {}).get("name", "?") or p.get("description", "?")
                            symbol = (p.get("baseToken", {}) or {}).get("symbol", "?") or p.get("symbol", "?")
                            asyncio.create_task(check_one_coin(mint, name, symbol, source="AGE-SCAN"))
                        except Exception:
                            continue
                except Exception as e:
                    print(f"Scanner {url} {e}", flush=True)
            await asyncio.sleep(300)
        except Exception as e:
            print(f"Scanner error {e}", flush=True)
            await asyncio.sleep(60)
async def listen():
    global SCANNER_STARTED
    uri = "wss://pumpportal.fun/api/data"
    if not SCANNER_STARTED:
        SCANNER_STARTED = True
        asyncio.create_task(age_scanner())
    last_debug = time.time()
    while True:
        try:
            async with websockets.connect(uri, ping_interval=20, ping_timeout=20) as ws:
                await ws.send(json.dumps({"method": "subscribeNewToken"}))
                print("V11.6.2 FINAL ON...", flush=True)
                send("V11.6.2 FINAL ON!\nFINAL FILTERS MO:\nMC 1k-120k | Vol24 10k | Top10 Max 25% | LP $8k Lock 80-100% | No Mint/Freeze | Dev 5% Not Sold | Bundles 15% | Holders 20-350 | Website+X REQUIRED | Smart 1-10 PNL 30/90 Win 55%+ Trades 50-100 Early In Slowly Out | Fresh/Sniper <20% | Dev History | Holder Growth +5 in 10 mins | Real Sells | X Followers 100+")
                async for msg in ws:
                    try:
                        data = json.loads(msg)
                        mint = data.get("mint")
                        if not mint:
                            continue
                        name = data.get("name", "?")
                        symbol = data.get("symbol", "?")
                        asyncio.create_task(check_one_coin(mint, name, symbol, source="NEW"))
                        if time.time() - last_debug > 3600:
                            last_debug = time.time()
                            top = STATS.most_common(10)
                            txt = "\n".join([f"{k}: {v}" for k, v in top])
                            send(f"DEBUG 1H:\nTotal {STATS['total']} | Confirmed {STATS['confirmed']}\nTop Rejects:\n{txt}")
                    except Exception as e:
                        print(f"Error: {e}", flush=True)
        except Exception as e:
            print(f"Reconnect {e}", flush=True)
            await asyncio.sleep(5)
if __name__ == "__main__":
    while True:
        try:
            asyncio.run(listen())
        except Exception as e:
            print(f"Reconnect {e}", flush=True)
            time.sleep(5)
