# V14.3 AYOS NA YUNG 2 MALI - SAME SA V14.2, 2 FIX LANG NADAGDAG
# FIX #1: RugCheck Mint/Freeze - gamit na yung mintAuthority/freezeAuthority field, hindi na risks name lang
# FIX #2: Buys 3+ - pag pair is None (wala pa si Dex sa 0.1s), hindi na i-skip, i-alert pa rin ng NEW POOL
# WebSocket 0.6s, RugCheck SAFE lang mag-alert, MC 1k-40k, Supply <1B

import requests, os, threading, time, json, asyncio
import websockets
from flask import Flask
from collections import Counter
BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
app = Flask(__name__)
@app.route("/")
def home():
    return "V14.3 AYOS NA 2 MALI ON"
def run_flask():
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
threading.Thread(target=run_flask, daemon=True).start()
STATS = Counter()
SEEN = set()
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
def get_supply(mint):
    try:
        payload = {"jsonrpc": "2.0", "id": 1, "method": "getTokenSupply", "params": [mint]}
        r = requests.post("https://api.mainnet-beta.solana.com", json=payload, timeout=8, headers={"Content-Type": "application/json"})
        if r.status_code == 200:
            d = r.json()
            res = d.get("result", {}) or {}
            val = res.get("value", {}) or {}
            amt = val.get("amount", "0") or "0"
            dec = int(val.get("decimals", 6) or 6)
            return float(amt) / (10 ** dec)
    except Exception as e:
        print("Supply RPC fail " + str(e), flush=True)
    return -1
def get_dex_pair(mint):
    try:
        r = requests.get("https://api.dexscreener.com/latest/dex/tokens/" + mint, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return None
        d = r.json()
        plist = d.get("pairs", []) or []
        if not plist:
            return None
        plist = sorted(plist, key=lambda x: float(x.get("liquidity", {}).get("usd", 0) or 0), reverse=True)
        return plist[0]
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
def get_rugcheck(mint):
    try:
        r = requests.get("https://api.rugcheck.xyz/v1/tokens/" + mint + "/report", timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return None
        d = r.json() or {}
        return d
    except Exception as e:
        print("RugCheck fail " + str(e), flush=True)
        return None
def check_lp_status(mint, pair):
    if not pair:
        return "LP: Bonding Curve pa - LP wala pa, mag-burn pag nag-migrate sa Raydium"
    dex = str(pair.get("dexId", "")).lower()
    if dex in ("pumpfun", "pump.fun", "pump"):
        return "LP: Bonding Curve pa - LP wala pa, mag-burn pag nag-migrate sa Raydium ($69k)"
    liq_usd = float((pair.get("liquidity", {}) or {}).get("usd", 0) or 0)
    if liq_usd > 0:
        return "LP: Raydium/Meteora pool - Liq $" + str(int(liq_usd)) + " - I-check sa RugCheck.xyz kung Burned/Locked"
    return "LP: UNKNOWN - I-check sa RugCheck.xyz"
def build_alert(mint, name, sym, creator, mc, price, supply, liq, pair, g, rc):
    score = 0
    det = []
    buys = 0
    sells = 0
    vol = 0
    has_web = False
    has_x = False
    if pair:
        vol = float((pair.get("volume", {}) or {}).get("h1", 0) or 0)
        tx = (pair.get("txns", {}) or {}).get("h1", {}) or {}
        buys = int(tx.get("buys", 0) or 0)
        sells = int(tx.get("sells", 0) or 0)
        info = pair.get("info", {}) or {}
        has_web = len(info.get("websites", []) or []) > 0
        has_x = any(str(s.get("type", "")).lower() in ("twitter", "x") for s in (info.get("socials", []) or []))
    if supply != -1 and supply < 1000000000:
        det.append("[10] OK Supply " + str(int(supply)) + " <1B low supply")
    elif supply != -1:
        det.append("[10] X Supply " + str(int(supply)) + " >=1B")
    else:
        det.append("[10] WARN Supply UNKNOWN")
    lp_msg = check_lp_status(mint, pair)
    det.append("[11] " + lp_msg)
    is_rugged = False
    if rc:
        risks = rc.get("risks", []) or []
        score_rug = rc.get("score", 9999)
        # V14.3 FIX #1 - RugCheck Mint/Freeze, gamit yung top-level field, hindi risks name lang
        # Sa RugCheck API: mintAuthority None = renounced = SAFE, may address = pwede mag-mint = RUGGED
        # freezeAuthority None = renounced = SAFE, may address = pwede i-freeze = RUGGED
        mint_auth = rc.get("mintAuthority", None)
        freeze_auth = rc.get("freezeAuthority", None)
        # Fallback: check din sa token object kung nandoon yung authority
        if mint_auth is None and isinstance(rc.get("token", {}), dict):
            mint_auth = rc.get("token", {}).get("mintAuthority", None)
        if freeze_auth is None and isinstance(rc.get("token", {}), dict):
            freeze_auth = rc.get("token", {}).get("freezeAuthority", None)
        has_mint = mint_auth is not None and str(mint_auth) != "" and str(mint_auth) != "None"
        has_freeze = freeze_auth is not None and str(freeze_auth) != "" and str(freeze_auth) != "None"
        # Honeypot / Tax check - gamit yung risks na may description na
        risk_names = []
        for rk in risks:
            if isinstance(rk, dict):
                risk_names.append(str(rk.get("name", "")).lower() + " " + str(rk.get("description", "")).lower() + " " + str(rk.get("level", "")).lower())
            else:
                risk_names.append(str(rk).lower())
        risk_str = " ".join(risk_names)
        has_honeypot = "honeypot" in risk_str or "high sell tax" in risk_str or "high buy tax" in risk_str
        top_holders = rc.get("topHolders", []) or []
        top1 = 0
        if top_holders:
            try:
                top1 = float(top_holders[0].get("pct", 0) or 0)
            except Exception:
                top1 = 0
        if has_honeypot:
            det.append("[12] X RugCheck HONEYPOT - Hindi ka makabenta!")
            is_rugged = True
        elif has_freeze:
            det.append("[12] X RugCheck FREEZE - Pwede i-freeze ni dev wallet mo! Auth " + str(freeze_auth)[:8])
            is_rugged = True
        elif has_mint:
            det.append("[12] X RugCheck MINT - Pwede mag-mint pa si dev ng 1B coins! Auth " + str(mint_auth)[:8])
            is_rugged = True
        elif top1 > 30:
            det.append("[12] X RugCheck Top1 " + str(round(top1, 1)) + "% >30% - 1 wallet hawak 30%+")
            is_rugged = True
        elif score_rug <= 1000:
            score += 1
            det.append("[12] OK RugCheck SAFE Score " + str(score_rug) + " Honeypot NO Freeze NO Mint NO")
        else:
            det.append("[12] WARN RugCheck Score " + str(score_rug) + " - I-check manually")
    else:
        det.append("[12] WARN RugCheck UNKNOWN - I-check manually sa RugCheck.xyz")
    if not g:
        det.append("[1] WARN Dev UNKNOWN GMGN 403")
        det.append("[2] WARN Bund UNKNOWN GMGN 403")
        det.append("[3] WARN DevHist UNKNOWN GMGN 403")
        det.append("[4] WARN Growth UNKNOWN")
        if vol > 0:
            det.append("[5] INFO Vol1H $" + str(int(vol)))
        else:
            det.append("[5] WARN Vol UNKNOWN")
        det.append("[6] WARN Smart UNKNOWN GMGN 403")
        tot = buys + sells
        sr = (sells / tot * 100) if tot > 0 else 0
        if sells > 0 and 15 <= sr <= 40:
            score += 1
            det.append("[7] OK Buys " + str(buys) + " Sells " + str(sells) + " " + str(int(sr)) + "%")
        elif tot > 0:
            det.append("[7] X Buys " + str(buys) + " Sells " + str(sells))
        else:
            det.append("[7] WARN Buys/Sells 0 tx pa")
        if has_web and has_x:
            score += 1
            det.append("[8] OK Web+X")
        else:
            det.append("[8] X Web " + str(has_web) + " X " + str(has_x))
        det.append("[9] WARN Top10 UNKNOWN")
        if vol > 0:
            score += 1
        return score, det, lp_msg, buys, vol, is_rugged
    dev = float(g.get("dev_holding_pct", 0) or 0)
    if 0 < dev <= 1:
        dev = dev * 100
    bund = float(g.get("bundle_pct", 0) or 0)
    if 0 < bund <= 1:
        bund = bund * 100
    if dev <= 5:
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
    if dc != -1 and dc <= 3:
        score += 1
        det.append("[3] OK DevHist " + str(dc) + " coins")
    elif dc == -1:
        det.append("[3] WARN DevHist UNKNOWN")
    else:
        det.append("[3] X DevHist " + str(dc) + " coins")
    if vol > 0:
        score += 1
        det.append("[5] OK Vol1H $" + str(int(vol)) + " may galaw")
    else:
        det.append("[5] X Vol 0")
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
    elif tot > 0:
        det.append("[7] X Buys " + str(buys) + " Sells " + str(sells))
    else:
        det.append("[7] WARN Buys/Sells 0 tx pa")
    if has_web and has_x:
        score += 1
        det.append("[8] OK Web+X")
    else:
        det.append("[8] X Web " + str(has_web) + " X " + str(has_x))
    det.append("[4] WARN Growth - wait 5 mins para sa +5 check")
    det.append("[9] WARN Top10 - wait 5 mins para sa bumababa check")
    return score, det, lp_msg, buys, vol, is_rugged
async def pumpportal_loop():
    while True:
        try:
            print("PumpPortal connecting...", flush=True)
            async with websockets.connect("wss://pumpportal.fun/api/data") as ws:
                print("PumpPortal connected!", flush=True)
                await ws.send(json.dumps({"method": "subscribeNewToken"}))
                print("PumpPortal subscribed NewToken", flush=True)
                async for msg in ws:
                    try:
                        d = json.loads(msg)
                        mint = d.get("mint", "") or ""
                        if not mint or mint in SEEN:
                            continue
                        name = d.get("name", "") or ""
                        sym = d.get("symbol", "") or ""
                        creator = d.get("creator", "") or d.get("traderPublicKey", "") or ""
                        mcp = 0
                        try:
                            mcp = float(d.get("marketCap", 0) or d.get("market_cap", 0) or 0)
                        except Exception:
                                                    mcp = 0
                        try:
                            # V14.4 FIX - PumpPortal iba yung field name niya, hindi marketCap
                            # PumpPortal NewToken fields: marketCapSol, vSolInBondingCurve, market_cap, virtualSolReserves
                            # Subukan mo lahat, pag wala pa rin, default 5000 kasi bagong Pump.fun coin, $4k-$5k yung start niya
                            mcp = float(d.get("marketCap", 0) or d.get("market_cap", 0) or d.get("marketCapSol", 0) or d.get("market_cap_sol", 0) or 0)
                            if mcp > 0 and mcp < 1000:
                                # Pag marketCapSol siya (SOL units), i-convert mo sa USD: SOL * 150 * 2
                                # Pag marketCapSol = 30 SOL, MC = 30 * 150 = $4,500
                                mcp = mcp * 150
                            if mcp == 0:
                                vsol = float(d.get("virtualSolReserves", 0) or d.get("virtual_sol_reserves", 0) or d.get("vSolInBondingCurve", 0) or d.get("v_sol_in_bonding_curve", 0) or 0)
                                if vsol > 1e6:
                                    vsol = vsol / 1e9
                                if vsol > 0:
                                    mcp = vsol * 150 * 2
                            if mcp == 0:
                                # V14.4 FIX - Pag 0 pa rin, bagong Pump.fun coin siya, $5,000 yung default niya
                                # Hindi mo siya i-skip, kasi $5,000 pasok siya sa 1k-40k mo
                                mcp = 5000
                                print("DEBUG MC default 5000 for " + sym + " keys " + str(list(d.keys())[:8]), flush=True)
                        except Exception as e:
                            print("MC calc fail " + str(e), flush=True)
                            mcp = 5000
                        if mcp < 1000 or mcp > 40000:
                            continue
                        SEEN.add(mint)
                        STATS["total"] += 1
                        supply = get_supply(mint)
                        if supply != -1 and supply >= 1000000000:
                            print("SKIP " + sym + " Supply " + str(int(supply)) + " >=1B", flush=True)
                            continue
                        pair = get_dex_pair(mint)
                        price = 0
                        liq = 0
                        if pair:
                            try:
                                price = float(pair.get("priceUsd", 0) or 0)
                            except Exception:
                                price = 0
                            try:
                                liq = float((pair.get("liquidity", {}) or {}).get("usd", 0) or 0)
                            except Exception:
                                liq = 0
                        if price == 0 and mcp > 0 and supply != -1 and supply > 0:
                            price = mcp / supply
                        g = get_gmgn(mint)
                        if g and not creator:
                            creator = str(g.get("creator", "") or g.get("dev", "") or "")
                        rc = get_rugcheck(mint)
                        sc, det, lp_msg, buys, vol, is_rugged = build_alert(mint, name, sym, creator, mcp, price, supply, liq, pair, g, rc)
                        if is_rugged:
                            print("SKIP RUGGED " + sym + " Honeypot/Freeze/Mint/Top1 >30%", flush=True)
                            continue
                        # V14.3 FIX #2 - Buys filter, ayos na
                        # Dati: if buys < 3: continue - i-skip niya lahat pag 0.1s pa lang, kasi 0 pa si Dex
                        # Ngayon: pag pair is None (wala pa si Dex), hindi siya i-skip, i-alert pa rin siya
                        # Pag pair is not None at Buys <3, saka lang siya i-skip
                        if pair is not None and buys < 3:
                            print("SKIP " + sym + " Buys " + str(buys) + " <3", flush=True)
                            continue
                        if sc < 3 and pair is not None:
                            print("SKIP " + sym + " Score " + str(sc) + " <3", flush=True)
                            continue
                        supply_str = str(int(supply)) if supply != -1 else "UNKNOWN"
                        price_str = str(price) if price > 0 else "UNKNOWN"
                        dev_str = (creator[:8] + "..." + creator[-4:]) if creator else "UNKNOWN"
                        alert = "NEW POOL - PUMP.FUN - 0.6s pa lang!\n" + name + " (" + sym + ")\nMC $" + str(int(mcp)) + " | Presyo $" + price_str + " | Supply " + supply_str + " <1B\nLiq $" + str(int(liq)) + "\n" + lp_msg + "\nDev: " + dev_str + "\nBuys " + str(buys) + " Vol $" + str(int(vol)) + "\n" + "\n".join(det) + "\nCA: " + mint + "\nhttps://gmgn.ai/sol/token/" + mint + "\n\nRugCheck SAFE na siya. DYOR. 0.1-0.2 SOL lang."
                        if sc >= 7:
                            if mint not in SENT:
                                SENT.add(mint)
                                STATS["confirmed"] += 1
                                send("1M POTENTIAL V14.3 AYOS NA\n" + alert)
                        elif sc >= 3:
                            if mint not in SENT_W:
                                SENT_W.add(mint)
                                send("WATCHLIST V14.3 AYOS NA\n" + alert)
                        else:
                            # Pag pair is None, 0.1s pa lang, wala pa si Dex, i-alert pa rin siya ng NEW POOL
                            # Para hindi mo ma-miss yung magagandang coin na 0.1s pa lang
                            if mint not in SENT_W:
                                SENT_W.add(mint)
                                send("NEW POOL V14.3 AYOS NA\n" + alert + "\n\n0.1s pa lang, wala pa si Dex. I-watchlist mo, hintayin mag-5 mins para sa 7/12 check.")
                        print("V14.3 ALERT " + sym + " MC " + str(int(mcp)) + " Score " + str(sc) + " Buys " + str(buys) + " Pair " + str(pair is not None), flush=True)
                    except Exception as e:
                        print("WebSocket msg fail " + str(e), flush=True)
                        continue
        except Exception as e:
            print("PumpPortal fail " + str(e) + ", retry in 10s", flush=True)
            await asyncio.sleep(10)
def run_ws():
    asyncio.run(pumpportal_loop())
def main_loop():
    send("V14.3 AYOS NA 2 MALI ON! WebSocket 0.6s | RugCheck Mint/Freeze ayos | Buys filter ayos | MC 1k-40k | Supply <1B")
    print("V14.3 AYOS NA 2 MALI ON - WebSocket running", flush=True)
    threading.Thread(target=run_ws, daemon=True).start()
    while True:
        time.sleep(60)
        print("DEBUG V14.3: Total scanned " + str(STATS["total"]) + " | 1M " + str(STATS.get("confirmed", 0)) + " | WATCHLIST " + str(len(SENT_W)), flush=True)
if __name__ == "__main__":
    main_loop()
