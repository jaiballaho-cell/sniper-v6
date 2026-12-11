# V7.1 PUMPPORTAL-HEAVY - Super Fast, 2 Checks Only
# 1. No Copycat Name+Symbol | 2. No Mint / No Freeze
import asyncio, websockets, json, requests, os, threading, time
from flask import Flask

BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")

app = Flask(__name__)
@app.route("/")
def home():
    return "V7.1 PUMPPORTAL HEAVY ON"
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

# ===== CHECK 1: NO COPYCAT NAME + SYMBOL =====
def check_no_copycat(name, symbol, mint):
    try:
        r = requests.get(f"https://api.dexscreener.com/latest/dex/search?q={symbol}", timeout=8).json()
        pairs = r.get("pairs", [])
        for p in pairs:
            bt = p.get("baseToken", {})
            if bt.get("address","").lower() == mint.lower():
                continue
            same_symbol = bt.get("symbol","").upper() == symbol.upper()
            same_name = bt.get("name","").upper().strip() == name.upper().strip()
            if same_symbol and same_name:
                return False, f"COPYCAT: May kapareho na {bt.get('name')} ({bt.get('symbol')})"
        return True, "ORIGINAL - Walang kapareho"
    except Exception as e:
        # Pag nag-fail yung check, PASS muna - ayaw natin ma-miss yung early kasi lang nag-error si DexScreener
        print(f"DEBUG: Copycat check fail {e} - PASS muna", flush=True)
        return True, "ORIGINAL PASS (check fail)"

# ===== CHECK 2: NO MINT / NO FREEZE LANG =====
def check_mint_freeze(mint):
    try:
        r = requests.get(f"https://api.rugcheck.xyz/v1/tokens/{mint}/report", timeout=8)
        if r.status_code != 200:
            # Wala pang RugCheck data = super early = PASS muna
            # Kasi yung bagong-bago, wala talagang data sa unang 2 sec
            return True, "SUPER EARLY - Wala pang RugCheck, PASS muna"
        d = r.json()
        if d.get("token", {}).get("mintAuthority"):
            return False, "May Mint Authority - REJECT"
        if d.get("token", {}).get("freezeAuthority"):
            return False, "May Freeze Authority - REJECT"
        return True, "No Mint / No Freeze - SAFE"
    except Exception as e:
        print(f"DEBUG: Mint check fail {e} - PASS muna", flush=True)
        return True, "PASS (check fail)"

async def listen():
    uri = "wss://pumpportal.fun/api/data"
    print("DEBUG: Connecting...", flush=True)
    async with websockets.connect(uri, ping_interval=20, ping_timeout=20) as ws:
        await ws.send(json.dumps({"method": "subscribeNewToken"}))
        print("V7.1 REAL-TIME ON...", flush=True)
        send("V7.1 PUMPPORTAL HEAVY ON! (Render)\nSuper Fast - 2 Checks Only\n1. No Copycat Name+Symbol\n2. No Mint / No Freeze\nWalang LP, Walang Vol - Ikaw pinaka-una!")
        async for msg in ws:
            try:
                data = json.loads(msg)
                mint = data.get("mint")
                if not mint:
                    continue
                name = data.get("name", "?")
                symbol = data.get("symbol", "?")
                print(f"NEW: {name} ({symbol}) - Checking...", flush=True)
                # Hintay 2 sec lang - para lang magka-RugCheck data ng konti, pero mabilis pa rin
                await asyncio.sleep(2)
                # CHECK 1 - Copycat
                ok1, reason1 = await asyncio.to_thread(check_no_copycat, name, symbol, mint)
                if not ok1:
                    print(f"REJECT {symbol}: {reason1}", flush=True)
                    continue
                # CHECK 2 - Mint / Freeze
                ok2, reason2 = await asyncio.to_thread(check_mint_freeze, mint)
                if not
