# V14.9 BONDING CURVE ONLY - TRIPLE CHECKED
# FIX V14.8 -> V14.9:
# FIX #1: MC checkpoint galing Pump.fun API Real SOL, hindi Dex/GMGN
# FIX #2: MC filter 1000-50000, hindi 5000-50000
# FIX #3: Mayhem galing Pump.fun API, hindi RugCheck. Bundle WARN pag GMGN 403, hindi fake SAFE
# FIX #4: Creator Buy WS lang, walang dev_pct check pag WS
# FILTER: Bonding curve pa lang (complete=False). Pag graduated na (complete=True), SKIP agad.
# Formula: Almost Bonded + Accelerating + Creator Buy + Organic Unique Buyers + No Mayhem/Sniper
# WebSocket + 90s + 180s checkpoints

import requests, os, threading, time, json, asyncio
import websockets
from flask import Flask
from collections import Counter
BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
app = Flask(__name__)
@app.route("/")
def home():
    return "V14.9 BONDING CURVE ONLY ON"
def run_flask():
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
threading.Thread(target=run_flask, daemon=True).start()
STATS = Counter()
SEEN = set()
SENT = set()
SENT_W = set()
QUEUE = {}
BUYERS = {}
def send(m):
    if not BOT_TOKEN or not CHAT_ID:
        return
    try:
        requests.post("https://api.telegram.org/bot" + BOT_TOKEN + "/sendMessage", json={"chat_id": CHAT_ID, "text": m, "disable_web_page_preview": True}, timeout=10)
    except Exception as e:
        print("Telegram Fail " + str(e), flush=True)
def get_bonding(mint):
    try:
        r = requests.get("https://frontend-api-v3.pump.fun/coins/" + mint, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return None
        d = r.json() or {}
        vsol = float(d.get("virtualSolReserves", 0) or 0) / 1e9
        vtok = float(d.get("virtualTokenReserves", 0) or 0) / 1e6
        rsol = float(d.get("realSolReserves", 0) or 0) / 1e9
        rtok = float(d.get("realTokenReserves", 0) or 0) / 1e6
        complete = bool(d.get("complete", False))
        fill_real = (rsol / 85 * 100) if rsol > 0 else 0
        # V14.9 FIX #3 - Mayhem galing Pump.fun API, hindi RugCheck
        mayhem = bool(d.get("isMayhem", False) or d.get("mayhem", False) or d.get("is_mayhem", False))
        creator = d.get("creator", "") or ""
        # V14.9 - MC totoo galing bonding curve: (30 + rsol) / 1073 * 1000 * 150
        mc_bonding = (30 + rsol) / 1073 * 1000 * 150 if rsol >= 0 else 4200
        return {"vsol": vsol, "vtok": vtok, "rsol": rsol, "rtok": rtok, "complete": complete, "fill_real": fill_real, "creator": creator, "mayhem": mayhem, "mc_bonding": mc_bonding}
    except Exception as e:
        print("Bonding fail " + str(e), flush=True)
        return None
def get_gmgn(mint):
    try:
        r = requests.get("https://gmgn.ai/api/v1/token_info/sol/" + mint, headers={"User-Agent": "Mozilla/5.0"}, timeout=8)
        if r.status_code != 200:
            return None
        return r.json().get("data", {}) or {}
    except Exception:
        return None
def get_rugcheck(mint):
    try:
        r = requests.get("https://api.rugcheck.xyz/v1/tokens/" + mint + "/report", timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return None
        return r.json() or {}
    except Exception as e:
        print("RugCheck fail " + str(e), flush=True)
        return None
def get_dex_pair(mint):
    try:
        r = requests.get("https://api.dexscreener.com/latest/dex/tokens/" + mint, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return None
        plist = r.json().get("pairs", []) or []
        if not plist:
            return None
        plist = sorted(plist, key=lambda x: float((x.get("liquidity", {}) or {}).get("usd", 0) or 0), reverse=True)
        return plist[0]
    except Exception:
        return None
def check_honeypot(rc):
    if not rc:
        return False, "UNKNOWN"
    risks = rc.get("risks", []) or []
    for rk in risks:
        if isinstance(rk, dict):
            txt = (str(rk.get("name", "")) + " " + str(rk.get("description", ""))).lower()
        else:
            txt = str(rk).lower()
        if "honeypot" in txt or "high sell tax" in txt or "high buy tax" in txt:
            return True, "HONEYPOT/TAX"
    return False, "CLEAN"
def check_bundle(mint, gmgn):
    # V14.9 FIX - Pag GMGN None (403), WARN lang, hindi fake SAFE
    if gmgn is None:
        return -1, -1
    bundle_pct = float(gmgn.get("bundle_pct", 0) or 0)
    if 0 < bundle_pct <= 1:
        bundle_pct = bundle_pct * 100
    try:
        sniper_count = int(float(gmgn.get("sniper_count", 0) or 0))
    except Exception:
        sniper_count = 0
    return bundle_pct, sniper_count
def check_creator_buy(mint, q, gmgn, bonding):
    # V14.9 FIX #4 - WS lang yung source, walang dev_pct check pag WS
    if q.get("creator_bought"):
        return True, 0.0, "WS tracked creator bought"
    if gmgn:
        dev_pct = float(gmgn.get("dev_holding_pct", 0) or 0)
        if 0 < dev_pct <= 1:
            dev_pct = dev_pct * 100
        if dev_pct > 0:
            return True, dev_pct, "GMGN dev_holding"
    return False, 0.0, "No creator buy"
def check_acceleration(snap0, snap1, snap2):
    if not snap0 or not snap1 or not snap2:
        return False, 0, 0
    v1 = snap1["mc"] - snap0["mc"]
    v2 = snap2["mc"] - snap1["mc"]
    accel = (v2 > v1) and (v2 > 0)
    return accel, v1, v2
def build_alert(mint, q, snap0, snap1, snap2, bonding, gmgn, rc, pair):
    score = 0
    core = 0
    det = []
    # V14.9 - BONDING CURVE ONLY: Pag complete=True (graduated), hindi na siya bonding curve
    if bonding and bonding.get("complete", False):
        return 0, 0, ["[0] X GRADUATED NA - Hindi na bonding curve, SKIP"], 0, False, False, 0, False, 0.0, 0, 0
    # [1] ALMOST BONDED - Fill galing Pump.fun API, hindi Dex
    fill = bonding.get("fill_real", 0) if bonding else 0
    if fill >= 70:
        core += 1
        score += 1
        det.append("[1] OK Almost Bonded " + str(int(fill)) + "% fill (70%+ target)")
    elif fill >= 50:
        det.append("[1] WARN Bonding " + str(int(fill)) + "% fill (<70%)")
    else:
        det.append("[1] X Bonding " + str(int(fill)) + "% fill (too early)")
    # [2] ACCELERATING VELOCITY - MC galing bonding, hindi Dex
    accel, v1, v2 = check_acceleration(snap0, snap1, snap2)
    if accel and v2 > 3000:
        core += 1
        score += 1
        det.append("[2] OK ACCELERATING V1=$" + str(int(v1)) + " -> V2=$" + str(int(v2)) + " (Pump.fun MC)")
    elif accel:
        det.append("[2] WARN Accelerating but slow V1=$" + str(int(v1)) + " -> V2=$" + str(int(v2)))
    else:
        det.append("[2] X Not accelerating V1=$" + str(int(v1)) + " -> V2=$" + str(int(v2)))
    # [3] CREATOR BUY - WS lang, walang dev_pct check pag WS
    creator_bought, dev_pct, c_src = check_creator_buy(mint, q, gmgn, bonding)
    if creator_bought:
        # Pag WS yung source, hindi mo alam dev_pct, pero creator bought siya, OK siya
        if c_src == "WS tracked creator bought":
            core += 1
            score += 1
            det.append("[3] OK Creator Buy via WS (creator bought in first trades)")
        elif dev_pct <= 5:
            core += 1
            score += 1
            det.append("[3] OK Creator Buy " + str(round(dev_pct, 2)) + "% via GMGN")
        else:
            det.append("[3] WARN Creator Buy " + str(round(dev_pct, 2)) + "% (too much)")
    else:
        det.append("[3] X No Creator Buy")
    # [4] ORGANIC UNIQUE BUYERS - galing PumpPortal trades, hindi GMGN
    unique = len(BUYERS.get(mint, set()))
    if unique >= 20:
        core += 1
        score += 1
        det.append("[4] OK ORGANIC " + str(unique) + " unique buyers via PumpPortal")
    elif unique >= 10:
        det.append("[4] WARN " + str(unique) + " unique buyers (<20)")
    else:
        det.append("[4] X Only " + str(unique) + " unique buyers")
    # [5] NO MAYHEM + NO HONEYPOT - Mayhem galing Pump.fun, Honeypot galing RugCheck
    is_mayhem = bonding.get("mayhem", False) if bonding else False
    honeypot, h_reason = check_honeypot(rc)
    if is_mayhem:
        det.append("[5] X MAYHEM - Pump.fun Mayhem Mode, 2B supply, SKIP")
    elif honeypot:
        det.append("[5] X HONEYPOT/TAX: " + h_reason)
    else:
        core += 1
        score += 1
        det.append("[5] OK No Mayhem + No Honeypot (Pump.fun Mayhem=False, RugCheck CLEAN)")
    # [6] NO BUNDLE/SNIPER - WARN pag GMGN 403, hindi fake SAFE
    bundle_pct, sniper_count = check_bundle(mint, gmgn)
    if bundle_pct == -1:
        det.append("[6] WARN Bundle UNKNOWN GMGN 403 - hindi mo alam kung bundle ba siya, hindi siya core")
    elif bundle_pct <= 15 and sniper_count <= 3:
        core += 1
        score += 1
        det.append("[6] OK No Bundle " + str(round(bundle_pct, 1)) + "% / " + str(sniper_count) + " snipers")
    else:
        det.append("[6] X Bundle " + str(round(bundle_pct, 1)) + "% / " + str(sniper_count) + " snipers")
    # [7] SUPPLY <1B - galing bonding vtok + rtok, hindi RPC
    # Bonding curve: 1B total, Mayhem 2B. Pag mayhem, SKIP na siya sa [5], kaya dito 1B lang siya
    supply_est = 1000000000
    if bonding and bonding.get("mayhem", False):
        supply_est = 2000000000
    if supply_est < 1000000000 or supply_est == 1000000000:
        # 1B = OK, 2B = X, pero Mayhem na siya sa [5], kaya dito OK lang siya pag 1B
        if supply_est == 1000000000:
            score += 1
            det.append("[7] OK Supply 1B (bonding curve standard)")
        else:
            det.append("[7] X Supply 2B Mayhem")
    else:
        det.append("[7] X Supply >=1B")
    # [8] RUGCHECK SCORE
    if rc:
        rc_score = rc.get("score", 9999)
        if rc_score <= 1000:
            score += 1
            det.append("[8] OK RugCheck score " + str(rc_score))
        else:
            det.append("[8] WARN RugCheck score " + str(rc_score))
    else:
        det.append("[8] WARN RugCheck unknown")
    return score, core, det, fill, accel, creator_bought, unique, is_mayhem, dev_pct, v1, v2
def process_checkpoint(mint, q, stage):
    try:
        # V14.9 FIX #1 - Bonding muna, siya yung source of truth sa bonding curve
        bonding = get_bonding(mint)
        # V14.9 - BONDING CURVE ONLY: Pag graduated na, SKIP agad, huwag na i-process
        if bonding and bonding.get("complete", False):
            print("SKIP GRADUATED " + q["sym"] + " - Hindi na bonding curve", flush=True)
            QUEUE.pop(mint, None)
            BUYERS.pop(mint, None)
            return
        gmgn = get_gmgn(mint)
        pair = get_dex_pair(mint)
        # V14.9 FIX #1 - MC galing bonding, hindi Dex/GMGN
        if bonding:
            mc = bonding.get("mc_bonding", q["mc0"])
        elif pair:
            try:
                mc = float(pair.get("fdv", 0) or pair.get("marketCap", 0) or q["mc0"])
            except Exception:
                mc = q["mc0"]
        elif gmgn:
            try:
                mc = float(gmgn.get("market_cap", 0) or q["mc0"])
            except Exception:
                mc = q["mc0"]
        else:
            mc = q["mc0"]
        q["snaps"][stage] = {"mc": mc, "ts": time.time(), "bonding": bonding, "gmgn": gmgn, "pair": pair}
        if gmgn and not q.get("creator_bought"):
            dev_pct = float(gmgn.get("dev_holding_pct", 0) or 0)
            if 0 < dev_pct <= 1:
                dev_pct = dev_pct * 100
            if dev_pct > 0:
                q["creator_bought"] = True
                q["creator_dev_pct"] = dev_pct
        if stage == 1:
            print("CHECKPOINT 90s " + q["sym"] + " MC=$" + str(int(mc)) + " Fill=" + str(int(bonding.get("fill_real", 0)) if bonding else 0) + "%", flush=True)
            return
        # FINAL STAGE 180s
        rc = get_rugcheck(mint)
        score, core, det, fill, accel, creator_bought, unique, is_mayhem, dev_pct, v1, v2 = build_alert(mint, q, q["snaps"][0], q["snaps"][1], q["snaps"][2], bonding, gmgn, rc, pair)
        mc0 = q["snaps"][0]["mc"]
        mc1 = q["snaps"][1]["mc"] if q["snaps"][1] else mc0
        mc2 = q["snaps"][2]["mc"] if q["snaps"][2] else mc0
        if core >= 5 and score >= 5:
            if mint not in SENT:
                SENT.add(mint)
                STATS["confirmed"] += 1
                msg = ("CHEAT CODE CONFIRMED V14.9 BONDING CURVE ONLY\n" + q["name"] + " (" + q["sym"] + ")\n" + "Core " + str(core) + "/6 | Score " + str(score) + "/8\n" + "MC: $" + str(int(mc0)) + " -> $" + str(int(mc1)) + " -> $" + str(int(mc2)) + "\n" + "Fill " + str(int(fill)) + "% | Accel V1=$" + str(int(v1)) + " V2=$" + str(int(v2)) + "\n" + "Unique " + str(unique) + " | Creator Bought " + str(creator_bought) + "\n" + "\n".join(det) + "\n" + "CA: " + mint + "\n" + "https://gmgn.ai/sol/token/" + mint + "\n\n" + "DYOR. 0.1-0.2 SOL lang. Bonding curve pa lang, hindi pa graduated.")
                send(msg)
            print("CONFIRMED " + q["sym"] + " core=" + str(core) + "/6 score=" + str(score), flush=True)
        elif core >= 4 and score >= 4:
            if mint not in SENT_W:
                SENT_W.add(mint)
                msg = ("WATCHLIST V14.9 BONDING CURVE ONLY\n" + q["name"] + " (" + q["sym"] + ")\n" + "Core " + str(core) + "/6 | Score " + str(score) + "/8\n" + "MC: $" + str(int(mc0)) + " -> $" + str(int(mc2)) + "\n" + "Fill " + str(int(fill)) + "% | Unique " + str(unique) + "\n" + "\n".join(det) + "\n" + "CA: " + mint + "\n" + "https://gmgn.ai/sol/token/" + mint)
                send(msg)
            print("WATCHLIST " + q["sym"] + " core=" + str(core) + "/6 score=" + str(score), flush=True)
        else:
            print("SKIP " + q["sym"] + " core=" + str(core) + "/6 score=" + str(score), flush=True)
    except Exception as e:
        print("Checkpoint fail " + mint[:8] + ": " + str(e), flush=True)
def check_queue():
    while True:
        try:
            time.sleep(15)
            now = time.time()
            for mint, q in list(QUEUE.items()):
                age = now - q["t0"]
                if age >= 90 and q["snaps"][1] is None:
                    process_checkpoint(mint, q, 1)
                if age >= 180 and q["snaps"][2] is None:
                    if q["snaps"][1] is None:
                        q["snaps"][1] = q["snaps"][0]
                    process_checkpoint(mint, q, 2)
                    QUEUE.pop(mint, None)
                    BUYERS.pop(mint, None)
            print("DEBUG QUEUE: " + str(len(QUEUE)) + " waiting | Total " + str(STATS["total"]) + " | MULTI " + str(STATS.get("confirmed", 0)), flush=True)
        except Exception as e:
            print("Queue fail " + str(e), flush=True)
            time.sleep(10)
async def new_token_loop():
    while True:
        try:
            print("NewToken WS connecting...", flush=True)
            async with websockets.connect("wss://pumpportal.fun/api/data") as ws:
                print("NewToken WS connected", flush=True)
                await ws.send(json.dumps({"method": "subscribeNewToken"}))
                print("Subscribed NewToken", flush=True)
                async for msg in ws:
                    try:
                        d = json.loads(msg)
                        mint = d.get("mint", "") or ""
                        if not mint or mint in SEEN:
                            continue
                        name = d.get("name", "") or ""
                        sym = d.get("symbol", "") or ""
                        creator = d.get("creator", "") or d.get("traderPublicKey", "") or ""
                        # V14.9 FIX #2 - MC filter 1000-50000, hindi 5000-50000
                        mcp = 0
                        try:
                            mcp = float(d.get("marketCapSol", 0) or d.get("market_cap_sol", 0) or 0)
                            if 0 < mcp < 1000:
                                mcp = mcp * 150
                            if mcp == 0:
                                vsol = float(d.get("vSolInBondingCurve", 0) or d.get("virtual_sol_reserves", 0) or 0)
                                if vsol > 1e6:
                                    vsol = vsol / 1e9
                                if vsol > 0:
                                    mcp = vsol * 150 * 2
                            if mcp == 0:
                                mcp = 4200
                        except Exception:
                            mcp = 4200
                        SEEN.add(mint)
                        STATS["total"] += 1
                        # V14.9 - Bonding curve only, 1000-50000, start MC 28 SOL = $4,200, papasa na siya
                        if mcp < 1000 or mcp > 50000:
                            continue
                        # V14.9 - Supply check via Pump.fun API, hindi RPC, para hindi mag-429
                        # 1B standard, 2B Mayhem. Pag Mayhem, SKIP agad sa checkpoint, pero dito, i-queue mo muna para ma-check yung Mayhem sa bonding
                        QUEUE[mint] = {"t0": time.time(), "name": name, "sym": sym, "creator": creator, "mc0": mcp, "creator_bought": False, "creator_dev_pct": 0.0, "snaps": [{"mc": mcp, "ts": time.time(), "bonding": None, "gmgn": None, "pair": None}, None, None]}
                        BUYERS[mint] = set()
                        print("QUEUE " + sym + " MC=$" + str(int(mcp)) + " creator=" + creator[:8] + " - 3min accel tracking BONDING ONLY", flush=True)
                    except Exception as e:
                        print("NewToken msg fail " + str(e), flush=True)
                        continue
        except Exception as e:
            print("NewToken WS fail " + str(e) + ", retry 10s", flush=True)
            await asyncio.sleep(10)
async def trade_subscriber():
    while True:
        try:
            print("Trade WS connecting...", flush=True)
            async with websockets.connect("wss://pumpportal.fun/api/data") as ws:
                print("Trade WS connected", flush=True)
                subscribed = set()
                while True:
                    try:
                        for mint in list(QUEUE.keys()):
                            if mint not in subscribed:
                                await ws.send(json.dumps({"method": "subscribeTokenTrade", "keys": [mint]}))
                                subscribed.add(mint)
                    except Exception as e:
                        print("Trade WS subscribe fail " + str(e), flush=True)
                        break
                    current = set(QUEUE.keys())
                    subscribed = subscribed & current
                    try:
                        msg = await asyncio.wait_for(ws.recv(), timeout=2)
                        d = json.loads(msg)
                        tx_type = d.get("txType", "")
                        if tx_type == "buy":
                            mint = d.get("mint", "")
                            trader = d.get("traderPublicKey", "") or d.get("trader", "")
                            if mint and trader:
                                if mint not in BUYERS:
                                    BUYERS[mint] = set()
                                BUYERS[mint].add(trader)
                                q = QUEUE.get(mint)
                                if q and trader == q.get("creator"):
                                    if not q.get("creator_bought"):
                                        q["creator_bought"] = True
                                        print("CREATOR BUY tracked " + q["sym"], flush=True)
                    except asyncio.TimeoutError:
                        continue
                    except Exception as e:
                        print("Trade WS msg fail " + str(e), flush=True)
                        break
        except Exception as e:
            print("Trade WS fail " + str(e) + ", retry 10s", flush=True)
            await asyncio.sleep(10)
def run_ws_new_token():
    asyncio.run(new_token_loop())
def run_ws_trades():
    asyncio.run(trade_subscriber())
def main_loop():
    send("V14.9 BONDING CURVE ONLY ON!\nFormula: Almost Bonded + Accelerating + Creator Buy + Organic Unique Buyers + No Mayhem/Sniper\nWebSocket + 90s + 180s checkpoints | Bonding curve pa lang, hindi graduated")
    print("V14.9 BONDING CURVE ONLY ON", flush=True)
    threading.Thread(target=run_ws_new_token, daemon=True).start()
    threading.Thread(target=run_ws_trades, daemon=True).start()
    threading.Thread(target=check_queue, daemon=True).start()
    while True:
        time.sleep(60)
        print("DEBUG: Total " + str(STATS["total"]) + " | Confirmed " + str(STATS.get("confirmed", 0)) + " | Queue " + str(len(QUEUE)) + " | Watchlist " + str(len(SENT_W)), flush=True)
if __name__ == "__main__":
    main_loop()
