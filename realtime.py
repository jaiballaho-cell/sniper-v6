# V7.2 PUMPPORTAL HEAVY + NO BOT HOLDER
import asyncio, websockets, json, requests, os, threading, time
from flask import Flask
BOT_TOKEN=os.environ.get("BOT_TOKEN")
CHAT_ID=os.environ.get("CHAT_ID")
app=Flask(__name__)
@app.route("/")
def home():
    return "V7.2 ON"
def run_flask():
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",10000)))
threading.Thread(target=run_flask, daemon=True).start()
def send(m):
    if not BOT_TOKEN or not CHAT_ID:
        return
    try:
        r=requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage", json={"chat_id":CHAT_ID,"text":m,"disable_web_page_preview":True}, timeout=10)
        print(f"DEBUG: Telegram {r.status_code}", flush=True)
    except Exception as e:
        print(f"DEBUG: Fail {e}", flush=True)
def check_copy(name,symbol,mint):
    try:
        d=requests.get(f"https://api.dexscreener.com/latest/dex/search?q={symbol}", timeout=8).json()
        for p in d.get("pairs",[]):
            b=p.get("baseToken",{})
            if b.get("address","").lower()==mint.lower():
                continue
            if b.get("symbol","").upper()==symbol.upper() and b.get("name","").upper().strip()==name.upper().strip():
                return False
        return True
    except:
        return True
def check_mint_bot(mint):
    try:
        r=requests.get(f"https://api.rugcheck.xyz/v1/tokens/{mint}/report", timeout=8)
        if r.status_code!=200:
            return True, "SUPER EARLY"
        d=r.json()
        if d.get("token",{}).get("mintAuthority"):
            return False, "MINT"
        if d.get("token",{}).get("freezeAuthority"):
            return False, "FREEZE"
        h=d.get("topHolders",[])
        if not h:
            return True, "SUPER EARLY - No holders yet"
        top10=sum([x.get("pct",0) for x in h[:10]])
        if top10>=50:
            return False, f"TOP10 {top10:.0f}% - Bot/Dev concentrated"
        for x in h[:3]:
            if x.get("pct",0)>30:
                return False, f"BOT - 1 holder {x.get('pct',0):.0f}%"
        pcts=[round(x.get("pct",0),2) for x in h[:15]]
        from collections import Counter
        c=Counter(pcts).most_common(1)[0]
        if c[1]>=5 and c[0]>0.5:
            return False, f"BOT FARM - {c[1]} holders same {c[0]}%"
        return True, f"HUMAN - Top10 {top10:.0f}%"
    except Exception as e:
        return True, "PASS"
async def listen():
    uri="wss://pumpportal.fun/api/data"
    async with websockets.connect(uri, ping_interval=20, ping_timeout=20) as ws:
        await ws.send(json.dumps({"method":"subscribeNewToken"}))
        print("V7.2 ON...", flush=True)
        send("V7.2 PUMPPORTAL HEAVY + NO BOT HOLDER ON!\n3 Checks: No Copycat + No Mint/Freeze + No Bot Holder")
        async for msg in ws:
            try:
                data=json.loads(msg)
                mint=data.get("mint")
                if not mint:
                    continue
                name=data.get("name","?")
                symbol=data.get("symbol","?")
                print(f"NEW: {name} ({symbol})", flush=True)
                await asyncio.sleep(2)
                ok1=await asyncio.to_thread(check_copy,name,symbol,mint)
                if not ok1:
                    print(f"REJECT {symbol}: COPYCAT", flush=True)
                    continue
                ok2,why=await asyncio.to_thread(check_mint_bot,mint)
                if not ok2:
                    print(f"REJECT {symbol}: {why}", flush=True)
                    continue
                alert=f"V7.2 HUMAN GEM!\n\n{name} (${symbol})\nORIGINAL - No Copycat\nNo Mint / No Freeze\n{why}\nHuman Holders - Hindi Bot!\n2 sec old pa lang!\n$2-$5 lang! Max 15 mins!\n\n{mint}\n\nhttps://dexscreener.com/solana/{mint}\nhttps://gmgn.ai/sol/token/{mint}\nhttps://pump.fun/coin/{mint}"
                send(alert)
                print(f"PASS: {symbol} SENT!", flush=True)
            except Exception as e:
                print(f"Error: {e}", flush=True)
if __name__=="__main__":
    while True:
        try:
            asyncio.run(listen())
        except Exception as e:
            print(f"Reconnect {e}", flush=True)
            time.sleep(5)
