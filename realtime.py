# V15.0 TIGHT FREE - BONDING CURVE ONLY
# MICRO FIXES APPLIED:
# 1. Acceleration V-shape fix: (v2 > v1) and (v2 > 0) and (v1 >= 0)
# 2. Creator Buy: initialBuy/solAmount from PumpPortal WS + fallback GMGN dev_pct
# 3. [5] No Mayhem/Honeypot: WARN (no core/score) pag API fail/UNKNOWN
# 4. Exact bonding MC: (vsol / vtok) * supply_tokens * SOL_PRICE
# 5. Trade WS: timeout=0.5s, ignore SENT/SENT_W, skip if mint not in QUEUE, unsubscribe dropped
# 100% FREE: Pump.fun frontend API, PumpPortal WS, RugCheck, DexScreener, GMGN public
# Formula: Almost Bonded + Accelerating + Creator Buy + Organic Unique Buyers + No Mayhem/Sniper

import requests, os, threading, time, json, asyncio
import websockets
from flask import Flask
from collections import Counter

BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
SOL_PRICE = float(os.environ.get("SOL_PRICE", "150"))

app = Flask(__name__)
@app.route("/")
def home():
    return "V15.0 TIGHT FREE - BONDING CURVE ONLY ON"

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
        requests.post(
            "https://api.telegram.org/bot" + BOT_TOKEN + "/sendMessage",
            json={"chat_id": CHAT_ID, "text": m, "disable_web_page_preview": True},
            timeout=10,
        )
    except Exception as e:
        print("Telegram Fail " + str(e), flush=True)

# ============================================================
# BONDING CURVE (PUMP.FUN FREE API) + EXACT MC
# ============================================================
def get_bonding(mint):
    try:
        r = requests.get(
            "https://frontend-api-v3.pump.fun/coins/" + mint,
            timeout=8, headers={"User-Agent": "Mozilla/5.0"},
        )
        if r.status_code != 200:
            return None
        d = r.json() or {}
        vsol = float(d.get("virtualSolReserves", 0) or 0) / 1e9
        vtok = float(d.get("virtualTokenReserves", 0) or 0) / 1e6  # token units
        rsol = float(d.get("realSolReserves", 0) or 0) / 1e9
        rtok = float(d.get("realTokenReserves", 0) or 0) / 1e6
        complete = bool(d.get("complete", False))
        fill_real = (rsol / 85 * 100) if rsol > 0 else 0
        mayhem = bool(d.get("isMayhem", False) or d.get("mayhem", False) or d.get("is_mayhem", False))
        creator = d.get("creator", "") or ""
        supply_tokens = 2000000000 if mayhem else 1000000000
        # FIX #4 - EXACT MC
        if vsol > 0 and vtok > 0:
            mc_bonding = (vsol / vtok) * supply_tokens * SOL_PRICE
        else:
            mc_bonding = (30 + rsol) / 1073 * 1000 * SOL_PRICE
        return {
            "vsol": vsol, "vtok": vtok, "rsol": rsol, "rtok": rtok,
            "complete": complete, "fill_real": fill_real,
            "creator": creator, "mayhem": mayhem, "mc_bonding": mc_bonding,
        }
    except Exception as e:
        print("Bonding fail " + str(e), flush=True)
        return None

def get_gmgn(mint):
    try:
        r = requests.get(
            "https://gmgn.ai/api/v1/token_info/sol/" + mint,
            headers={"User-Agent": "Mozilla/5.0"}, timeout=8,
        )
        if r.status_code != 200:
            return None
        return r.json().get("data", {}) or {}
    except Exception:
        return None

def get_rugcheck(mint):
    try:
        r = requests.get(
            "https://api.rugcheck.xyz/v1/tokens/" + mint + "/report",
            timeout=8, headers={"User-Agent": "Mozilla/5.0"},
        )
        if r.status_code != 200:
            return None
        return r.json() or {}
    except Exception:
        return None

def get_dex_pair(mint):
    try:
        r = requests.get(
            "https://api.dexscreener.com/latest/dex/tokens/" + mint,
            timeout=8, headers={"User-Agent": "Mozilla/5.0"},
        )
        if r.status_code != 200:
            return None
        plist = r.json().get("pairs", []) or []
        if not plist:
            return None
        plist = sorted(
            plist,
            key=lambda x: float((x.get("liquidity", {}) or {}).get("usd", 0) or 0),
            reverse=True,
        )
        return plist[0]
    except Exception:
        return None

# ============================================================
# FILTER CHECKS
# ============================================================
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

def check_bundle(gmgn):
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

def check_creator_buy(q, gmgn):
    # FIX #2: WS initialBuy / trade WS muna
    if q.get("creator_bought"):
        return True, q.get("creator_dev_pct", 0.0), "WS tracked creator bought"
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
    # FIX #1: V-shape prevention
    accel = (v2 > v1) and (v2 > 0) and (v1 >= 0)
    return accel, v1, v2

# ============================================================
# BUILD ALERT
# ============================================================
def build_alert(mint, q, snap0, snap1, snap2, bonding, gmgn, rc, pair):
    score = 0
    core = 0
    det = []

    if bonding and bonding.get("complete", False):
        return 0, 0, ["[0] X GRADUATED NA - Hindi na bonding curve, SKIP"], 0, False, False, 0, False, 0.0, 0, 0

    # [1] ALMOST BONDED
    fill = bonding.get("fill_real", 0) if bonding else 0
    if fill >= 70:
        core += 1; score += 1
        det.append("[1] OK Almost Bonded " + str(int(fill)) + "% fill (70%+ target)")
    elif fill >= 50:
        det.append("[1] WARN Bonding " + str(int(fill)) + "% fill (<70%)")
    else:
        det.append("[1] X Bonding " + str(int(fill)) + "% fill (too early)")

    # [2] ACCELERATING VELOCITY
    accel, v1, v2 = check_acceleration(snap0, snap1, snap2)
    if accel and v2 > 3000:
        core += 1; score += 1
        det.append("[2] OK ACCELERATING V1=$" + str(int(v1)) + " -> V2=$" + str(int(v2)))
    elif accel:
        det.append("[2] WARN Accelerating but slow V1=$" + str(int(v1)) + " -> V2=$" + str(int(v2)))
    else:
        det.append("[2] X Not accelerating V1=$" + str(int(v1)) + " -> V2=$" + str(int(v2)))

    # [3] CREATOR BUY
    creator_bought, dev_pct, c_src = check_creator_buy(q, gmgn)
    if creator_bought:
        if c_src.startswith("WS"):
            core += 1; score += 1
            det.append("[3] OK Creator Buy via WS (initialBuy/trade tracked)")
        elif dev_pct <= 5:
            core += 1; score += 1
            det.append("[3] OK Creator Buy " + str(round(dev_pct, 2)) + "% via GMGN")
        else:
            det.append("[3] WARN Creator Buy " + str(round(dev_pct, 2)) + "% (too much)")
    else:
        det.append("[3] X No Creator Buy")

    # [4] ORGANIC UNIQUE BUYERS
    unique = len(BUYERS.get(mint, set()))
    if unique >= 20:
        core += 1; score += 1
        det.append("[4] OK ORGANIC " + str(unique) + " unique buyers via PumpPortal")
    elif unique >= 10:
        det.append("[4] WARN " + str(unique) + " unique buyers (<20)")
    else:
        det.append("[4] X Only " + str(unique) + " unique buyers")

    # [5] NO MAYHEM + NO HONEYPOT (FIX #3: WARN if UNKNOWN)
    is_mayhem = bonding.get("mayhem", False) if bonding else False
    honeypot, h_reason = check_honeypot(rc)
    if is_mayhem:
        det.append("[5] X MAYHEM - Pump.fun Mayhem Mode, 2B supply, SKIP")
    elif honeypot:
        det.append("[5] X HONEYPOT/TAX: " + h_reason)
    elif (not bonding) or (h_reason == "UNKNOWN"):
        det.append("[5] WARN Mayhem/Honeypot UNKNOWN (API fail) - no core/score")
    else:
        core += 1; score += 1
        det.append("[5] OK No Mayhem + No Honeypot (Pump.fun Mayhem=False, RugCheck CLEAN)")

    # [6] NO BUNDLE/SNIPER
    bundle_pct, sniper_count = check_bundle(gmgn)
    if bundle_pct == -1:
        det.append("[6] WARN Bundle UNKNOWN (GMGN 403) - no core/score")
    elif bundle_pct <= 15 and sniper_count <= 3:
        core += 1; score += 1
        det.append("[6] OK No Bundle " + str(round(bundle_pct, 1)) + "% / " + str(sniper_count) + " snipers")
    else:
        det.append("[6] X Bundle " + str(round(bundle_pct, 1)) + "% / " + str(sniper_count) + " snipers")

    # [7] SUPPLY
    if bonding:
        supply_est = 2000000000 if bonding.get("mayhem", False) else 1000000000
    else:
        supply_est = -1
    if supply_est == 1000000000:
        score += 1
        det.append("[7] OK Supply 1B (bonding curve standard)")
    elif supply_est == 2000000000:
        det.append("[7] X Supply 2B Mayhem")
    else:
        det.append("[7] WARN Supply UNKNOWN")

    # [8] RUGCHECK SCORE
    if rc:
        rc_score = rc.get("score", 9999)
        if rc_score <= 1000:
            score += 1
            det.append("[8] OK RugCheck score " + str(rc_score))
        else:
            det.append("[8] WARN RugCheck score " + str(rc_score))
    else:
        det.append("[8] WARN RugCheck UNKNOWN")

    return score, core, det, fill, accel, creator_bought, unique, is_mayhem, dev_pct, v1, v2

# ============================================================
# CHECKPOINT PROCESSOR (BONDING CURVE ONLY)
# ============================================================
def process_checkpoint(mint, q, stage):
    try:
        bonding = get_bonding(mint)

        if bonding and bonding.get("complete", False):
            print("SKIP GRADUATED " + q["sym"], flush=True)
            QUEUE.pop(mint, None)
            BUYERS.pop(mint, None)
            return

        if bonding and bonding.get("mayhem", False):
            print("SKIP MAYHEM " + q["sym"], flush=True)
            QUEUE.pop(mint, None)
            BUYERS.pop(mint, None)
            return

        gmgn = get_gmgn(mint)
        pair = get_dex_pair(mint)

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
            fill_dbg = int(bonding.get("fill_real", 0)) if bonding else 0
            print("CHECKPOINT 90s " + q["sym"] + " MC=$" + str(int(mc)) + " Fill=" + str(fill_dbg) + "%", flush=True)
            return

        rc = get_rugcheck(mint)
        score, core, det, fill, accel, creator_bought, unique, is_mayhem, dev_pct, v1, v2 = build_alert(
            mint, q, q["snaps"][0], q["snaps"][1], q["snaps"][2], bonding, gmgn, rc, pair
        )

        mc0 = q["snaps"][0]["mc"]
        mc1 = q["snaps"][1]["mc"] if q["snaps"][1] else mc0
        mc2 = q["snaps"][2]["mc"] if q["snaps"][2] else mc0

        if core >= 5 and score >= 5:
            if mint not in SENT:
                SENT.add(mint)
                STATS["confirmed"] += 1
                msg = (
                    "CHEAT CODE CONFIRMED V15.0 BONDING ONLY\n"
                    + q["name"] + " (" + q["sym"] + ")\n"
                    + "Core " + str(core) + "/6 | Score " + str(score) + "/8\n"
                    + "MC: $" + str(int(mc0)) + " -> $" + str(int(mc1)) + " -> $" + str(int(mc2)) + "\n"
                    + "Fill " + str(int(fill)) + "% | Accel V1=$" + str(int(v1)) + " V2=$" + str(int(v2)) + "\n"
                    + "Unique " + str(unique) + " | Creator Bought " + str(creator_bought) + "\n"
                    + "\n".join(det) + "\n"
                    + "CA: " + mint + "\n"
                    + "https://gmgn.ai/sol/token/" + mint + "\n\n"
                    + "DYOR. 0.1-0.2 SOL lang. Bonding curve pa lang."
                )
                send(msg)
            print("CONFIRMED " + q["sym"] + " core=" + str(core) + "/6 score=" + str(score), flush=True)

        elif core >= 4 and score >= 4:
            if mint not in SENT_W:
                SENT_W.add(mint)
                msg = (
                    "WATCHLIST V15.0 BONDING ONLY\n"
                    + q["name"] + " (" + q["sym"] + ")\n"
                    + "Core " + str(core) + "/6 | Score " + str(score) + "/8\n"
                    + "MC: $" + str(int(mc0)) + " -> $" + str(int(mc2)) + "\n"
                    + "Fill " + str(int(fill)) + "% | Unique " + str(unique) + "\n"
                    + "\n".join(det) + "\n"
                    + "CA: " + mint + "\n"
                    + "https://gmgn.ai/sol/token/" + mint
                )
                send(msg)
            print("WATCHLIST " + q["sym"] + " core=" + str(core) + "/6 score=" + str(score), flush=True)

        else:
            print("SKIP " + q["sym"] + " core=" + str(core) + "/6 score=" + str(score), flush=True)

    except Exception as e:
        print("Checkpoint fail " + mint[:8] + ": " + str(e), flush=True)

# ============================================================
# QUEUE LOOP
# ============================================================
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
            print(
                "DEBUG QUEUE: " + str(len(QUEUE)) + " waiting | Total "
                + str(STATS["total"]) + " | MULTI " + str(STATS.get("confirmed", 0)),
                flush=True,
            )
        except Exception as e:
            print("Queue fail " + str(e), flush=True)
            time.sleep(10)

# ============================================================
# WEBSOCKET: NEW TOKEN
# ============================================================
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

                        # FIX #2: creator initial buy from WS
                        initial_buy = float(d.get("initialBuy", 0) or 0)
                        sol_amount = float(d.get("solAmount", 0) or 0)
                        creator_bought = (initial_buy > 0) or (sol_amount > 0)

                        # Accurate initial MC from WS
                        mcp = 0.0
                        try:
                            mcap_sol = float(d.get("marketCapSol", 0) or d.get("market_cap_sol", 0) or 0)
                            vsol = float(d.get("vSolInBondingCurve", 0) or d.get("virtual_sol_reserves", 0) or 0)
                            if vsol > 1e6:
                                vsol = vsol / 1e9
                            vtok = float(d.get("vTokensInBondingCurve", 0) or d.get("virtual_token_reserves", 0) or 0)
                            if vtok > 1e12:
                                vtok = vtok / 1e6
                            elif 0 < vtok < 1e6:
                                vtok = vtok * 1e6

                            if mcap_sol > 0:
                                mcp = mcap_sol * SOL_PRICE
                            elif vsol > 0 and vtok > 0:
                                mcp = (vsol / vtok) * 1000000000 * SOL_PRICE
                            else:
                                mcp = 4200.0
                        except Exception:
                            mcp = 4200.0

                        SEEN.add(mint)
                        STATS["total"] += 1

                        # FIX: bonding curve range only
                        if mcp < 1000 or mcp > 50000:
                            continue

                        # Creator dev_pct estimate from initialBuy
                        creator_dev_pct = 0.0
                        if initial_buy > 0:
                            creator_dev_pct = (initial_buy / 1000000000) * 100

                        QUEUE[mint] = {
                            "t0": time.time(),
                            "name": name, "sym": sym, "creator": creator,
                            "mc0": mcp,
                            "creator_bought": creator_bought,
                            "creator_dev_pct": creator_dev_pct,
                            "snaps": [
                                {"mc": mcp, "ts": time.time(), "bonding": None, "gmgn": None, "pair": None},
                                None, None,
                            ],
                        }
                        BUYERS[mint] = set()
                        print(
                            "QUEUE " + sym + " MC=$" + str(int(mcp))
                            + " creator=" + creator[:8]
                            + " creatorBought=" + str(creator_bought)
                            + " - 3min accel tracking BONDING ONLY",
                            flush=True,
                        )

                    except Exception as e:
                        print("NewToken msg fail " + str(e), flush=True)
                        continue

        except Exception as e:
            print("NewToken WS fail " + str(e) + ", retry 10s", flush=True)
            await asyncio.sleep(10)

# ============================================================
# WEBSOCKET: TRADE SUBSCRIBER
# ============================================================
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
                    dropped = subscribed - current
                    for dm in dropped:
                        try:
                            await ws.send(json.dumps({"method": "unsubscribeTokenTrade", "keys": [dm]}))
                        except Exception:
                            pass
                    subscribed = subscribed & current

                    try:
                        # FIX #5: timeout 0.5s
                        msg = await asyncio.wait_for(ws.recv(), timeout=0.5)
                        d = json.loads(msg)
                        tx_type = d.get("txType", "")
                        if tx_type == "buy":
                            mint = d.get("mint", "")
                            trader = d.get("traderPublicKey", "") or d.get("trader", "")
                            if mint and trader:
                                # FIX #5: ignore SENT/SENT_W at skip if mint not in QUEUE
                                if mint in SENT or mint in SENT_W:
                                    continue
                                if mint not in QUEUE:
                                    continue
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

# ============================================================
# THREAD WRAPPERS
# ============================================================
def run_ws_new_token():
    asyncio.run(new_token_loop())

def run_ws_trades():
    asyncio.run(trade_subscriber())

# ============================================================
# MAIN
# ============================================================
def main_loop():
    send(
        "V15.0 TIGHT FREE ON!\n"
        "Formula: Almost Bonded + Accelerating + Creator Buy + Organic Unique Buyers + No Mayhem/Sniper\n"
        "All free APIs | Bonding curve only | 90s + 180s checkpoints"
    )
    print("V15.0 TIGHT FREE ON", flush=True)

    threading.Thread(target=run_ws_new_token, daemon=True).start()
    threading.Thread(target=run_ws_trades, daemon=True).start()
    threading.Thread(target=check_queue, daemon=True).start()

    while True:
        time.sleep(60)
        print(
            "DEBUG: Total " + str(STATS["total"])
            + " | Confirmed " + str(STATS.get("confirmed", 0))
            + " | Queue " + str(len(QUEUE))
            + " | Watchlist " + str(len(SENT_W)),
            flush=True,
        )

if __name__ == "__main__":
    main_loop()
