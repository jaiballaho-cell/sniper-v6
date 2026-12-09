# V6.2.3 - NAME+SYMBOL + MC 5k-80k + Volume + 100% LP LOCK
import asyncio, websockets, json, requests, os, threading, time
from flask import Flask
BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
print(f"DEBUG: BOT_TOKEN set? {bool(BOT_TOKEN)} CHAT_ID set? {bool(CHAT_ID)}", flush=True)
app = Flask(__name__)
@app.route("/")
def home():
    return "V6.2.3 LP LOCK 100% ON"
def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
threading.Thread(target=run_flask, daemon=True).start()
def send(msg):
    if not BOT_TOKEN or not CHAT_ID:
        print("DEBUG: No BOT_TOKEN/CHAT_ID, hindi makapag-send", flush=True)
        return
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    try:
        r = requests.post(url, json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "HTML", "disable_web_page_preview": True}, timeout=10)
        print(f"DEBUG: Telegram send status {r.status_code}", flush=True)
    except Exception as e:
        print(f"DEBUG: Telegram send fail {e}", flush=True)
def check_original(name, symbol, mint):
    try:
        r = requests.get(f"https://api.dexscreener.com/latest/dex/search?q={symbol}", timeout=8).json()
        pairs = r.get("pairs", [])
        copies = []
        for p in pairs:
            bt = p.get("baseToken", {})
            if bt.get("address","").lower() == mint.lower():
                continue
            same_symbol = bt.get("symbol","").upper() == symbol.upper()
            same_name = bt.get("name","").upper().strip() == name.upper().strip()
            if same_symbol and same_name:
                copies.append(p)
        if len(copies) >= 1:
            return False, f"COPYCAT: May {len(copies)} na same NAME+SYMBOL - SKIP"
    except Exception as e:
        print(f"DEBUG: Original check fail {e}", flush=True)
        pass
    return True, "ORIGINAL - NAME+SYMBOL PASS"
def check_volume(mint):
    try:
        r = requests.get(f"https://api.dexscreener.com/latest/dex/tokens/{mint}", timeout=8).json()
        pairs = r.get("pairs", [])
        if not pairs:
            return None, "No Dex Pair - Walang Volume"
        p = pairs[0]
        vol_h1 = float(p.get("volume", {}).get("h1", 0) or 0)
        vol_h24 = float(p.get("volume", {}).get("h24", 0) or 0)
        liq = float(p.get("liquidity", {}).get("usd", 0) or 0)
        print(f"DEBUG: Vol H1 ${vol_h1:,.0f} Vol H24 ${vol_h24:,.0f} Liq ${liq:,.0f}", flush=True)
        if vol_h1 < 1000:
            return None, f"Vol 1H ${vol_h1:,.0f} < $1k"
        if vol_h24 < 5000:
            return None, f"Vol 24H ${vol_h24:,.0f} < $5k"
        return {"vol_h1": vol_h1, "vol_h24": vol_h24, "liq": liq}, "PASS"
    except Exception as e:
        return None, f"Volume check fail {e}"
def check_axiom(mint):
    try:
        r = requests.get(f"https://api.rugcheck.xyz/v1/tokens/{mint}/report", timeout=10)
        if r.status_code != 200: return None, "RugCheck fail"
        d = r.json()
        holders = d.get("topHolders", [])
        if not holders: return None, "No holders"
        top10 = sum([h.get("pct",0) for h in holders[:10]])
        if top10 >= 25: return None, f"Top10 {top10:.1f}%"
        if d.get("token", {}).get("mintAuthority"): return None, "May Mint"
        if d.get("token", {}).get("freezeAuthority"): return None, "May Freeze"
        score = d.get("score", 9999)
        if score > 1000: return None, f"Score {score}"
        # V6.2.3 NEW - 100% LP LOCK CHECK
        markets = d.get("markets", []) or []
        lp_status = "Bonding Curve - Wala pang LP"
        lp_locked_pct = 0
        if markets:
            # Migrated na - dapat 100% locked or burned
            total_locked = 0
            for m in markets:
                # RugCheck format: lpLockedPct o lpLocked
                lp_locked_pct = float(m.get("lpLockedPct", 0) or m.get("lpLocked", 0) or 0)
                lp_burned = float(m.get("lpBurnedPct", 0) or 0)
                # Pag may isang market na hindi 100% locked/burned, REJECT
                if lp_locked_pct < 100 and lp_burned < 100:
                    return None, f"LP Locked {lp_locked_pct:.0f}% lang - Hindi 100% - REJECT"
                total_locked = max(total_locked, lp_locked_pct, lp_burned)
            lp_status = f"100% LP LOCKED/BURNED ✅"
            lp_locked_pct = total_locked
        else:
            # Walang markets = Bonding Curve pa, wala pang LP - PASS pero markahan
            lp_status = "Bonding Curve - Wala pang LP (Pump.fun)"
            lp_locked_pct = 0
            print(f"DEBUG: {mint[:8]} - Bonding Curve, no LP yet - PASS", flush=True)
        return {"top10": top10, "score": score, "lp_status": lp_status, "lp_locked_pct": lp_locked_pct}, "PASS"
    except Exception as e:
        return None, str(e)
async def listen():
    uri = "wss://pumpportal.fun/api/data"
    print("DEBUG: Connecting to PumpPortal...", flush=True)
    async with websockets.connect(uri, ping_interval=20, ping_timeout=20) as ws:
        print("DEBUG: Connected! Subscribing...", flush=True)
        await ws.send(json.dumps({"method": "subscribeNewToken"}))
        print("V6 REAL-TIME ON - Nakikinig na...", flush=True)
        send("🟢 <b>V6.2.3 REAL-TIME ON! (Render)</b>\nNAME+SYMBOL + 100% LP LOCK ON\nMC: $5k-$80k + Volume Check ON")
        async for msg in ws:
            try:
                data = json.loads(msg)
                mint = data.get("mint")
                name = data.get("name", "?")
                symbol = data.get("symbol", "?")
                mc = float(data.get("marketCap", 0) or 0)
                if not mint: continue
                print(f"NEW: {name} ({symbol}) MC ${mc:,.0f}", flush=True)
                if not (5000 <= mc <= 80000): continue
                is_orig, reason = check_original(name, symbol, mint)
                if not is_orig:
                    print(f"REJECT {symbol}: {reason}", flush=True)
                    continue
                rc, reason2 = check_axiom(mint)
                if not rc:
                    print(f"REJECT {symbol}: {reason2}", flush=True)
                    continue
                vc, reason3 = check_volume(mint)
                if not vc:
                    print(f"REJECT {symbol}: {reason3}", flush=True)
                    continue
                liq = vc["liq"]
                if liq < 5000:
                    print(f"REJECT {symbol}: Liq ${liq:,.0f} < $5k", flush=True)
                    continue
                alert = f"⚡ <b>V6.2.3 FIRST COIN GEM!</b>\n\n<b>{name} (${symbol})</b>\n\n✅ ORIGINAL - Walang same NAME+SYMBOL\n✅ MC: ${mc:,.0f} (5k-80k)\n✅ Liq: ${liq:,.0f}\n✅ Vol 1H: ${vc['vol_h1']:,.0f}\n✅ Vol 24H: ${vc['vol_h24']:,.0f}\n✅ Top10: {rc['top10']:.1f}%\n✅ RugCheck: {rc['score']}\n✅ LP: {rc['lp_status']}\n\n🎯 <b>TP1: 2x - Kuha PUHUNAN!</b>\n⛔ <b>$2-$5 lang! Max 30 mins!</b>\n\n📋 <code>{mint}</code>\n\n🔍 https://dexscreener.com/solana/{mint}\n🔍 https://gmgn.ai/sol/token/{mint}"
                send(alert)
            except Exception as e:
                print(f"Error: {e}", flush=True)
if __name__ == "__main__":
    while True:
        try:
            asyncio.run(listen())
        except Exception as e:
            print(f"Reconnecting in 5s... Error: {e}", flush=True)
            time.sleep(5)
