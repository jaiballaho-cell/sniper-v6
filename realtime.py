# V6.2.6 BONDING CURVE FIX - Hindi na hihintayin DexScreener
import asyncio, websockets, json, requests, os, threading, time
from flask import Flask

BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")

app = Flask(__name__)
@app.route("/")
def home():
    return "V6.2.6 BONDING CURVE ON"
def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
threading.Thread(target=run_flask, daemon=True).start()

def send(msg):
    if not BOT_TOKEN or not CHAT_ID:
        return
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    try:
        r = requests.post(url, json={"chat_id": CHAT_ID, "text": msg, "disable_web_page_preview": True}, timeout=10)
        print(f"DEBUG: Telegram send {r.status_code}", flush=True)
    except Exception as e:
        print(f"DEBUG: Telegram fail {e}", flush=True)

async def check_rug(mint):
    # Gamitin natin asyncio.to_thread para hindi mag-block
    def _check():
        try:
            r = requests.get(f"https://api.rugcheck.xyz/v1/tokens/{mint}/report", timeout=10)
            if r.status_code != 200:
                return None, "RugCheck fail - baka bagong-bago pa, wala pang data"
            d = r.json()
            if d.get("token", {}).get("mintAuthority"):
                return None, "May Mint - REJECT"
            if d.get("token", {}).get("freezeAuthority"):
                return None, "May Freeze - REJECT"
            holders = d.get("topHolders", [])
            top10 = sum([h.get("pct",0) for h in holders[:10]]) if holders else 0
            if top10 >= 50:
                return None, f"Top10 {top10:.1f}% - concentrated"
            score = d.get("score", 9999)
            if score > 3000:
                return None, f"Score {score} - mataas"
            # BONDING CURVE: Wag na i-require LP 80% dito, kasi wala pang LP!
            # Bonding curve pa lang, kaya LP check, SKIP muna
            return {"top10": top10, "score": score}, "PASS"
        except Exception as e:
            return None, str(e)
    return await asyncio.to_thread(_check)

async def listen():
    uri = "wss://pumpportal.fun/api/data"
    print("DEBUG: Connecting...", flush=True)
    async with websockets.connect(uri, ping_interval=20, ping_timeout=20) as ws:
        await ws.send(json.dumps({"method": "subscribeNewToken"}))
        print("V6 REAL-TIME ON...", flush=True)
        send("V6.2.6 BONDING CURVE FIX ON! (Render)\nHindi na hihintayin DexScreener\nMC $1k-$120k | Top10 < 50% | No Mint/Freeze\nBonding Curve pa lang, alert na!")
        async for msg in ws:
            try:
                data = json.loads(msg)
                mint = data.get("mint")
                if not mint:
                    continue
                name = data.get("name", "?")
                symbol = data.get("symbol", "?")
                mc = float(data.get("marketCap", 0) or 0)
                print(f"NEW: {name} ({symbol}) MC ${mc:,.0f}", flush=True)
                if not (1000 <= mc <= 120000):
                    print(f"SKIP {symbol}: MC ${mc:,.0f} out of range", flush=True)
                    continue
                # Hintay 5 sec lang, hindi 20 sec, at hindi blocking
                await asyncio.sleep(5)
                rc, reason = await check_rug(mint)
                if not rc:
                    print(f"REJECT {symbol}: {reason}", flush=True)
                    continue
                # PASADO!
                alert = f"V6.2.6 NEW PAIR - BONDING CURVE!\n\n{name} (${symbol})\nMC: ${mc:,.0f}\nTop10: {rc['top10']:.1f}%\nRugCheck: {rc['score']}\nNo Mint / No Freeze\nBonding Curve pa lang - MAAGA PA!\n\nTP1: 2x - Kuha PUHUNAN agad!\n$2-$5 lang! Max 30 mins!\n\n{mint}\n\nhttps://dexscreener.com/solana/{mint}\nhttps://gmgn.ai/sol/token/{mint}\nhttps://pump.fun/coin/{mint}"
                send(alert)
                print(f"PASS: {symbol} - SENT!", flush=True)
            except Exception as e:
                print(f"Error: {e}", flush=True)

if __name__ == "__main__":
    while True:
        try:
            asyncio.run(listen())
        except Exception as e:
            print(f"Reconnecting in 5s... {e}", flush=True)
            time.sleep(5)
