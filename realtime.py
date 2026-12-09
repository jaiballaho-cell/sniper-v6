# V6.1 FIXED
import asyncio, websockets, json, requests, os, threading, time
from flask import Flask
BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
print(f"DEBUG: BOT_TOKEN set? {bool(BOT_TOKEN)} CHAT_ID set? {bool(CHAT_ID)}", flush=True)
app = Flask(__name__)
@app.route("/")
def home():
    return "V6.1 REAL-TIME ON"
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
def check_original(symbol):
    try:
        r = requests.get(f"https://api.dexscreener.com/latest/dex/search?q={symbol}", timeout=8).json()
        pairs = r.get("pairs", [])
        same = [p for p in pairs if p.get("baseToken", {}).get("symbol","").upper() == symbol.upper()]
        if len(same) >= 3:
            return False, f"COPYCAT: {len(same)} kapangalan"
    except: pass
    return True, "ORIGINAL"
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
        try:
            ds = requests.get(f"https://api.dexscreener.com/latest/dex/tokens/{mint}", timeout=8).json()
            pairs = ds.get("pairs", [])
            liq = float(pairs[0].get("liquidity", {}).get("usd", 0)) if pairs else 0
        except: liq = 0
        if liq < 5000: return None, f"Liq ${liq:,.0f} < $5k"
        return {"liq": liq, "top10": top10, "score": score}, "PASS"
    except Exception as e:
        return None, str(e)
async def listen():
    uri = "wss://pumpportal.fun/api/data"
    print("DEBUG: Connecting to PumpPortal...", flush=True)
    async with websockets.connect(uri, ping_interval=20, ping_timeout=20) as ws:
        print("DEBUG: Connected! Subscribing...", flush=True)
        await ws.send(json.dumps({"method": "subscribeNewToken"}))
        print("V6 REAL-TIME ON - Nakikinig na...", flush=True)
        send("🟢 <b>V6.1 REAL-TIME ON! (Render)</b>\nNakikinig na ako sa Pump.fun via WebSocket.")
        async for msg in ws:
            try:
                data = json.loads(msg)
                mint = data.get("mint")
                name = data.get("name", "?")
                symbol = data.get("symbol", "?")
                mc = float(data.get("marketCap", 0) or 0)
                if not mint: continue
                print(f"NEW: {symbol} MC ${mc:,.0f}", flush=True)
                if not (20000 <= mc <= 80000): continue
                is_orig, reason = check_original(symbol)
                if not is_orig: continue
                rc, reason2 = check_axiom(mint)
                if not rc: continue
                alert = f"⚡ <b>V6 REAL-TIME GEM!</b>\n\n<b>{name} (${symbol})</b>\n\n✅ MC: ${mc:,.0f}\n✅ Liq: ${rc['liq']:,.0f}\n✅ Top10: {rc['top10']:.1f}%\n\n📋 <code>{mint}</code>"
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
