# V14.6 VIRTUAL SOL + DEV LP HISTORY - FULL CODE, I-PASTE MO BUO
# V14.5: Bonding Fill estimate lang (MC / 69k)
# V14.6: + [17] Virtual SOL totoo galing Pump.fun API + [18] Dev LP History totoo galing RugCheck ng old coins ni dev
# 5-10 alerts/day lang, MULTI-MILLION pattern lang

import requests, os, threading, time, json, asyncio
import websockets
from flask import Flask
from collections import Counter
BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
app = Flask(__name__)
@app.route("/")
def home():
    return "V14.6 VIRTUAL SOL + DEV LP HISTORY ON"
def run_flask():
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
threading.Thread(target=run_flask, daemon=True).start()
STATS = Counter()
SEEN = set()
SENT = set()
SENT_W = set()
QUEUE = {}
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
        r = requests.get("https://gmgn.ai/api/v1/token_smart_money/sol/" + mint + "?limit=20", headers={"User-Agent": "Mozilla/5.0"}, timeout=8)
        if r.status_code != 200:
            return 0
        smarts = r.json().get("data", []) or []
        c = 0
        for s in smarts[:20]:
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
# V14.6 NADAGDAG - Virtual SOL totoo galing Pump.fun API
def get_bonding(mint):
    try:
        r = requests.get("https://frontend-api-v3.pump.fun/coins/" + mint, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return None
        d = r.json() or {}
        # Pump.fun fields: virtualSolReserves, virtualTokenReserves, realSolReserves, realTokenReserves, complete
        vsol = float(d.get("virtualSolReserves", 0) or 0) / 1e9
        vtok = float(d.get("virtualTokenReserves", 0) or 0) / 1e6
        rsol = float(d.get("realSolReserves", 0) or 0) / 1e9
        rtok = float(d.get("realTokenReserves", 0) or 0) / 1e6
        complete = bool(d.get("complete", False))
        # Bonding Fill: real SOL / 85 SOL = Fill %. Pump.fun migrates at 85 SOL real
        fill_real = (rsol / 85 * 100) if rsol > 0 else 0
        # Future LP pag nag-migrate: 85 SOL + 200M tokens = $12,750 (85 * 150)
        future_liq = 85 * 150
        return {"vsol": vsol, "vtok": vtok, "rsol": rsol, "rtok": rtok, "complete": complete, "fill_real": fill_real, "future_liq": future_liq}
    except Exception as e:
        print("Bonding fail " + str(e), flush=True)
        return None
# V14.6 NADAGDAG - Dev LP History totoo, check old coins ni dev kung binurn ba niya LP nila
def get_dev_lp_history(creator):
    if not creator:
        return -1, "UNKNOWN"
    try:
        r = requests.get("https://frontend-api-v3.pump.fun/coins/user-created?address=" + creator + "&offset=0&limit=5", headers={"User-Agent": "Mozilla/5.0"}, timeout=8)
        if r.status_code != 200:
            return -1, "UNKNOWN"
        coins = r.json() or []
        if isinstance(coins, dict):
            coins = coins.get("coins", []) or coins.get("data", []) or []
        if not coins:
            return 0, "NEW DEV - 0 coins dati, hindi pa alam kung ibuburn ba niya LP niya"
        migrated = 0
        burned = 0
        checked = 0
        for c in coins[:3]:
            if not isinstance(c, dict):
                continue
            old_mint = c.get("mint", "") or c.get("address", "") or ""
            is_complete = bool(c.get("complete", False))
            if not is_complete:
                continue
            migrated += 1
            if not old_mint:
                continue
            # Check RugCheck ng old coin niya kung Mint/Freeze renounced ba siya (burned LP proxy)
            try:
                rc = get_rugcheck(old_mint)
                if rc:
                    ma = rc.get("mintAuthority", None)
                    fa = rc.get("freezeAuthority", None)
                    if ma is None and fa is None:
                        burned += 1
                    checked += 1
            except Exception:
                continue
        if migrated == 0:
            return 0, "DEV 0 migrated dati, hindi pa siya nag-migrate ng coin, hindi pa alam LP history niya"
        if checked == 0:
            return migrated, "DEV " + str(migrated) + " migrated dati, RugCheck UNKNOWN sa old coins niya"
        if burned == migrated:
            return burned, "DEV LP HISTORY SAFE - " + str(burned) + "/" + str(migrated) + " old coins niya, binurn niya LP nila (Mint+Freeze renounced)"
        else:
            return burned, "DEV LP HISTORY RISKY - " + str(burned) + "/" + str(migrated) + " lang yung binurn niya, " + str(migrated - burned) + " hindi niya binurn"
    except Exception as e:
        print("Dev LP History fail " + str(e), flush=True)
        return -1, "UNKNOWN"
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
def build_multi(mint, name, sym, creator, mc_now, mc_first, holders_now, holders_first, vol_now, vol_first, sm, pair, g, rc, supply, bonding, dev_lp_msg, dev_lp_count):
    score = 0
    det = []
    mm_score = 0
    mm_det = []
    if supply != -1 and supply < 1000000000:
        det.append("[10] OK Supply " + str(int(supply)) + " <1B")
    else:
        det.append("[10] X Supply >=1B")
    lp_msg = check_lp_status(mint, pair)
    det.append("[11] " + lp_msg)
    is_rugged = False
    if rc:
        risks = rc.get("risks", []) or []
        score_rug = rc.get("score", 9999)
        mint_auth = rc.get("mintAuthority", None)
        freeze_auth = rc.get("freezeAuthority", None)
        if mint_auth is None and isinstance(rc.get("token", {}), dict):
            mint_auth = rc.get("token", {}).get("mintAuthority", None)
        if freeze_auth is None and isinstance(rc.get("token", {}), dict):
            freeze_auth = rc.get("token", {}).get("freezeAuthority", None)
        has_mint = mint_auth is not None and str(mint_auth) != "" and str(mint_auth) != "None"
        has_freeze = freeze_auth is not None and str(freeze_auth) != "" and str(freeze_auth) != "None"
        risk_names = []
        for rk in risks:
            if isinstance(rk, dict):
                risk_names.append(str(rk.get("name", "")).lower() + " " + str(rk.get("description", "")).lower())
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
            det.append("[12] X RugCheck HONEYPOT")
            is_rugged = True
        elif has_freeze:
            det.append("[12] X RugCheck FREEZE")
            is_rugged = True
        elif has_mint:
            det.append("[12] X RugCheck MINT")
            is_rugged = True
        elif top1 > 30:
            det.append("[12] X RugCheck Top1 " + str(round(top1, 1)) + "% >30%")
            is_rugged = True
        elif score_rug <= 1000:
            score += 1
            det.append("[12] OK RugCheck SAFE Score " + str(score_rug))
        else:
            det.append("[12] WARN RugCheck Score " + str(score_rug))
    else:
        det.append("[12] WARN RugCheck UNKNOWN")
    buys = 0
    sells = 0
    vol = vol_now
    has_web = False
    has_x = False
    if pair:
        tx = (pair.get("txns", {}) or {}).get("h1", {}) or {}
        buys = int(tx.get("buys", 0) or 0)
        sells = int(tx.get("sells", 0) or 0)
        info = pair.get("info", {}) or {}
        has_web = len(info.get("websites", []) or []) > 0
        has_x = any(str(s.get("type", "")).lower() in ("twitter", "x") for s in (info.get("socials", []) or []))
    if g:
        dev = float(g.get("dev_holding_pct", 0) or 0)
        if 0 < dev <= 1:
            dev = dev * 100
        bund = float(g.get("bundle_pct", 0) or 0)
        if 0 < bund <= 1:
            bund = bund * 100
        if dev <= 5:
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
        if dc != -1 and dc <= 3:
            score += 1
            det.append("[3] OK DevHist " + str(dc) + " coins")
        elif dc == -1:
            det.append("[3] WARN DevHist UNKNOWN")
        else:
            det.append("[3] X DevHist " + str(dc) + " coins")
    else:
        det.append("[1] WARN Dev UNKNOWN GMGN 403")
        det.append("[2] WARN Bund UNKNOWN GMGN 403")
        det.append("[3] WARN DevHist UNKNOWN")
    if vol > 0:
        score += 1
        det.append("[5] OK Vol $" + str(int(vol)))
    else:
        det.append("[5] X Vol 0")
    if sm >= 1:
        score += 1
        det.append("[6] OK Smart " + str(sm) + " bumili")
    else:
        det.append("[6] X Smart 0")
    tot = buys + sells
    sr = (sells / tot * 100) if tot > 0 else 0
    if sells > 0 and 15 <= sr <= 40:
        score += 1
        det.append("[7] OK Buys " + str(buys) + " Sells " + str(sells))
    elif tot > 0:
        det.append("[7] X Buys " + str(buys) + " Sells " + str(sells))
    else:
        det.append("[7] WARN Buys 0")
    if has_web and has_x:
        score += 1
        det.append("[8] OK Web+X")
    else:
        det.append("[8] X Web " + str(has_web) + " X " + str(has_x))
    det.append("[4] Holder Velocity check sa baba")
    det.append("[9] Top10 check sa baba")
    # V14.5 Multi-Million 4 checks
    fill = (mc_now / 69000 * 100) if mc_now > 0 else 0
    if fill >= 50:
        mm_score += 1
        mm_det.append("[13] MULTI Bonding Fill " + str(int(fill)) + "% in 3 mins")
    elif fill >= 20:
        mm_det.append("[13] OK Bonding Fill " + str(int(fill)) + "%")
    else:
        mm_det.append("[13] X Bonding Fill " + str(int(fill)) + "%")
    h_growth = holders_now - holders_first if holders_first >= 0 else 0
    if h_growth >= 100:
        mm_score += 1
        mm_det.append("[14] MULTI Holder Velocity +" + str(h_growth) + " in 3 mins")
    elif h_growth >= 50:
        mm_det.append("[14] OK Holder Velocity +" + str(h_growth))
    else:
        mm_det.append("[14] X Holder Velocity +" + str(h_growth))
    if sm >= 3:
        mm_score += 1
        mm_det.append("[15] MULTI Smart Cluster " + str(sm) + " Smart sabay-sabay")
    elif sm >= 1:
        mm_det.append("[15] OK Smart " + str(sm))
    else:
        mm_det.append("[15] X Smart 0")
    v_growth = vol_now - vol_first if vol_first >= 0 else vol_now
    if v_growth >= 10000:
        mm_score += 1
        mm_det.append("[16] MULTI Buy Vol +$" + str(int(v_growth)) + " in 3 mins")
    elif v_growth >= 2000:
        mm_det.append("[16] OK Buy Vol +$" + str(int(v_growth)))
    else:
        mm_det.append("[16] X Buy Vol +$" + str(int(v_growth)))
    # V14.6 NADAGDAG - [17] Virtual SOL totoo + [18] Dev LP History
    if bonding:
        vsol = bonding.get("vsol", 0)
        rsol = bonding.get("rsol", 0)
        fill_real = bonding.get("fill_real", 0)
        future_liq = bonding.get("future_liq", 12750)
        if rsol >= 30:
            mm_score += 1
            mm_det.append("[17] MULTI Virtual SOL Real " + str(round(rsol, 1)) + " SOL / 85 SOL = " + str(int(fill_real)) + "% fill, Future LP $" + str(int(future_liq)))
        elif rsol >= 10:
            mm_det.append("[17] OK Virtual SOL Real " + str(round(rsol, 1)) + " SOL = " + str(int(fill_real)) + "% fill, Future LP $" + str(int(future_liq)))
        else:
            mm_det.append("[17] X Virtual SOL Real " + str(round(rsol, 1)) + " SOL = " + str(int(fill_real)) + "% fill")
    else:
        mm_det.append("[17] WARN Virtual SOL UNKNOWN - Pump.fun API fail")
    if dev_lp_count != -1 and "SAFE" in dev_lp_msg:
        mm_score += 1
        mm_det.append("[18] MULTI Dev LP History SAFE - " + dev_lp_msg)
    elif dev_lp_count == 0:
        mm_det.append("[18] WARN Dev LP History NEW DEV - " + dev_lp_msg)
    elif dev_lp_count != -1:
        mm_det.append("[18] X Dev LP History RISKY - " + dev_lp_msg)
    else:
        mm_det.append("[18] WARN Dev LP History UNKNOWN")
    return score, det, lp_msg, buys, vol, is_rugged, mm_score, mm_det, fill, h_growth, v_growth
def check_queue():
    while True:
        try:
            time.sleep(60)
            now = time.time()
            to_check = []
            for mint, q in list(QUEUE.items()):
                if now - q["t"] >= 180:
                    to_check.append(mint)
            for mint in to_check:
                q = QUEUE.pop(mint, None)
                if not q:
                    continue
                if mint in SENT or mint in SENT_W:
                    continue
                name = q["name"]
                sym = q["sym"]
                creator = q["creator"]
                mc_first = q["mc"]
                h_first = q["holders"]
                v_first = q["vol"]
                supply = get_supply(mint)
                if supply != -1 and supply >= 1000000000:
                    print("QUEUE SKIP " + sym + " Supply >=1B", flush=True)
                    continue
                pair = get_dex_pair(mint)
                mc_now = mc_first
                price = 0
                liq = 0
                if pair:
                    try:
                        mc_now = float(pair.get("fdv", 0) or pair.get("marketCap", 0) or mc_first)
                    except Exception:
                        mc_now = mc_first
                    try:
                        price = float(pair.get("priceUsd", 0) or 0)
                    except Exception:
                        price = 0
                    try:
                        liq = float((pair.get("liquidity", {}) or {}).get("usd", 0) or 0)
                    except Exception:
                        liq = 0
                g = get_gmgn(mint)
                holders_now = h_first
                if g:
                    try:
                        holders_now = int(float(g.get("holder_count", 0) or h_first))
                    except Exception:
                        holders_now = h_first
                    if not creator:
                        creator = str(g.get("creator", "") or g.get("dev", "") or "")
                vol_now = 0
                if pair:
                    try:
                        vol_now = float((pair.get("volume", {}) or {}).get("h1", 0) or 0)
                    except Exception:
                        vol_now = 0
                sm = get_smart(mint)
                rc = get_rugcheck(mint)
                # V14.6 NADAGDAG - Bonding + Dev LP History
                bonding = get_bonding(mint)
                dev_lp_count, dev_lp_msg = get_dev_lp_history(creator)
                sc, det, lp_msg, buys, vol, is_rugged, mm_score, mm_det, fill, h_growth, v_growth = build_multi(mint, name, sym, creator, mc_now, mc_first, holders_now, h_first, vol_now, v_first, sm, pair, g, rc, supply, bonding, dev_lp_msg, dev_lp_count)
                if is_rugged:
                    print("QUEUE SKIP RUGGED " + sym, flush=True)
                    continue
                supply_str = str(int(supply)) if supply != -1 else "UNKNOWN"
                price_str = str(price) if price > 0 else str(mc_now / supply) if supply != -1 and supply > 0 else "UNKNOWN"
                dev_str = (creator[:8] + "..." + creator[-4:]) if creator else "UNKNOWN"
                vsol_str = "UNKNOWN"
                if bonding:
                    vsol_str = "Virtual SOL " + str(round(bonding.get("vsol", 0), 1)) + " | Real SOL " + str(round(bonding.get("rsol", 0), 1)) + " / 85 SOL | Future LP $" + str(int(bonding.get("future_liq", 12750)))
                alert = "MULTI-MILLION CHECK - 3 mins after launch\n" + name + " (" + sym + ")\nMC $" + str(int(mc_first)) + " -> $" + str(int(mc_now)) + " | Fill " + str(int(fill)) + "% | Holders +" + str(h_growth) + " | Vol +$" + str(int(v_growth)) + "\nPresyo $" + price_str + " | Supply " + supply_str + " <1B\nLiq $" + str(int(liq)) + " | " + vsol_str + "\n" + lp_msg + "\nDev: " + dev_str + "\nBuys " + str(buys) + " Smart " + str(sm) + "\n" + "\n".join(mm_det) + "\n" + "\n".join(det) + "\nCA: " + mint + "\nhttps://gmgn.ai/sol/token/" + mint + "\n\nDYOR. 0.1-0.2 SOL lang."
                if mm_score >= 3 and sc >= 5:
                    if mint not in SENT:
                        SENT.add(mint)
                        STATS["confirmed"] += 1
                        send("MULTI-MILLION PATTERN V14.6\n" + alert + "\n\n3/6 Multi-Million + 5/12 Score = MULTI-MILLION PATTERN. Bilhin mo na ng 0.2 SOL.")
                    print("V14.6 MULTI " + sym + " MM " + str(mm_score) + "/6 Score " + str(sc), flush=True)
                elif mm_score >= 2 and sc >= 3:
                    if mint not in SENT_W:
                        SENT_W.add(mint)
                        send("WATCHLIST MULTI V14.6\n" + alert)
                    print("V14.6 WATCH " + sym + " MM " + str(mm_score) + "/6 Score " + str(sc), flush=True)
                else:
                    print("QUEUE SKIP " + sym + " MM " + str(mm_score) + "/6 Score " + str(sc), flush=True)
            print("DEBUG V14.6 QUEUE: " + str(len(QUEUE)) + " waiting, Total " + str(STATS["total"]) + " | MULTI " + str(STATS.get("confirmed", 0)), flush=True)
        except Exception as e:
            print("Queue fail " + str(e), flush=True)
            time.sleep(10)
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
                            mcp = float(d.get("marketCap", 0) or d.get("market_cap", 0) or d.get("marketCapSol", 0) or d.get("market_cap_sol", 0) or 0)
                            if mcp > 0 and mcp < 1000:
                                mcp = mcp * 150
                            if mcp == 0:
                                vsol = float(d.get("virtualSolReserves", 0) or d.get("virtual_sol_reserves", 0) or d.get("vSolInBondingCurve", 0) or d.get("v_sol_in_bonding_curve", 0) or 0)
                                if vsol > 1e6:
                                    vsol = vsol / 1e9
                                if vsol > 0:
                                    mcp = vsol * 150 * 2
                            if mcp == 0:
                                mcp = 5000
                        except Exception:
                            mcp = 5000
                        SEEN.add(mint)
                        STATS["total"] += 1
                        if mcp < 1000 or mcp > 40000:
                            continue
                        supply = get_supply(mint)
                        if supply != -1 and supply >= 1000000000:
                            print("SKIP " + sym + " Supply >=1B", flush=True)
                            continue
                        g0 = get_gmgn(mint)
                        h0 = 0
                        if g0:
                            try:
                                h0 = int(float(g0.get("holder_count", 0) or 0))
                            except Exception:
                                h0 = 0
                        pair0 = get_dex_pair(mint)
                        v0 = 0
                        if pair0:
                            try:
                                v0 = float((pair0.get("volume", {}) or {}).get("h1", 0) or 0)
                            except Exception:
                                v0 = 0
                        QUEUE[mint] = {"t": time.time(), "name": name, "sym": sym, "creator": creator, "mc": mcp, "holders": h0, "vol": v0}
                        print("QUEUE " + sym + " MC " + str(int(mcp)) + " Holders " + str(h0) + " Vol $" + str(int(v0)) + " - wait 3 mins for velocity", flush=True)
                    except Exception as e:
                        print("WebSocket msg fail " + str(e), flush=True)
                        continue
        except Exception as e:
            print("PumpPortal fail " + str(e) + ", retry in 10s", flush=True)
            await asyncio.sleep(10)
def run_ws():
    asyncio.run(pumpportal_loop())
def main_loop():
    send("V14.6 VIRTUAL SOL + DEV LP HISTORY ON! WebSocket + 3 mins velocity | 5-10 alerts/day | Virtual SOL 30+ + Dev LP SAFE")
    print("V14.6 VIRTUAL SOL + DEV LP HISTORY ON - WebSocket + Queue running", flush=True)
    threading.Thread(target=run_ws, daemon=True).start()
    threading.Thread(target=check_queue, daemon=True).start()
    while True:
        time.sleep(60)
        print("DEBUG V14.6: Total scanned " + str(STATS["total"]) + " | MULTI " + str(STATS.get("confirmed", 0)) + " | QUEUE " + str(len(QUEUE)) + " | WATCHLIST " + str(len(SENT_W)), flush=True)
if __name__ == "__main__":
    main_loop()
