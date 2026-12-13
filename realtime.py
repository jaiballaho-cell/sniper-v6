# V9.1 SMART MONEY + KOL 150-500k
import asyncio, websockets, json, requests, os, threading, time
from flask import Flask
BOT_TOKEN=os.environ.get("BOT_TOKEN")
CHAT_ID=os.environ.get("CHAT_ID")
X_BEARER=os.environ.get("X_BEARER_TOKEN","")
app=Flask(__name__)
@app.route("/")
def home():
    return "V9.1 ON"
def run_flask():
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",10000)))
threading.Thread(target=run_flask, daemon=True).start()
def send(m):
    if not BOT_TOKEN or not CHAT_ID:
        return
    try:
        requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage", json={"chat_id":CHAT_ID,"text":m,"disable_web_page_preview":True}, timeout=10)
    except Exception as e:
        print(f"Telegram Fail {e}", flush=True)

# 1. NO COPYCAT
def check_copy(name,symbol,mint):
    try:
        d=requests.get(f"https://api.dexscreener.com/latest/dex/search?q={symbol}", timeout=8).json()
        for p in d.get("pairs",[]):
            b=p.get("baseToken",{})
            if b.get("address","").lower()==mint.lower():
                continue
            if b.get("symbol","").upper()==symbol.upper() and b.get("name","").upper().strip()==name.upper().strip():
                return False, "COPYCAT"
        return True, "ORIGINAL"
    except:
        return True, "ORIGINAL"

# 2. RUGCHECK - LP + MINT/FREEZE + TOP10 0-35% + DEV 0-5% + BUNDLES 0-15% + BOT + HUMAN 10+
def check_rug(mint):
    try:
        r=requests.get(f"https://api.rugcheck.xyz/v1/tokens/{mint}/report", timeout=10)
        if r.status_code!=200:
            return None, "No RugCheck yet"
        d=r.json()
        if d.get("token",{}).get("mintAuthority"):
            return None, "MINT"
        if d.get("token",{}).get("freezeAuthority"):
            return None, "FREEZE"
        h=d.get("topHolders",[])
        if len(h)<10:
            return None, f"Holders {len(h)} - need 10 min"
        top10=sum([x.get("pct",0) for x in h[:10]])
        if top10>35:
            return None, f"Top10 {top10:.1f}% - need 0-35%"
        dev_pct=0
        creator=d.get("creator","") or d.get("token",{}).get("creator","")
        for x in h:
            if creator and x.get("address","").lower()==creator.lower():
                dev_pct=x.get("pct",0)
                break
        if dev_pct>5:
            return None, f"DEV {dev_pct:.1f}% - need 0-5%"
        for x in h[:3]:
            if x.get("pct",0)>20:
                return None, f"BOT 1 holder {x.get('pct',0):.0f}%"
        from collections import Counter
        pcts=[round(x.get("pct",0),2) for x in h[:20]]
        c=Counter(pcts).most_common(1)[0]
        if c[1]>=5 and c[0]>0.5:
            return None, f"BOT FARM {c[1]} same {c[0]}%"
        insider=d.get("insiderNetworks",[]) or []
        bundle_pct=sum([float(n.get("pct",0) or 0) for n in insider])
        if bundle_pct>15:
            return None, f"BUNDLES {bundle_pct:.1f}% - need 0-15%"
        mkts=d.get("markets",[]) or []
        lp=0
        if mkts:
            for m in mkts:
                lp=max(lp, float(m.get("lpLockedPct",0) or 0), float(m.get("lpBurnedPct",0) or 0))
            if lp<80:
                return None, f"LP {lp:.0f}% - need 80-100%"
        else:
            return None, "No LP yet - Bonding Curve pa"
        return {"top10":top10,"lp":lp,"holders":len(h),"dev":dev_pct,"bundles":bundle_pct}, "PASS"
    except Exception as e:
        return None, str(e)

# 3. DEX - MC 1k-150k + WEBSITE + X
def check_dex(mint):
    try:
        r=requests.get(f"https://api.dexscreener.com/latest/dex/tokens/{mint}", timeout=10).json()
        pairs=r.get("pairs",[])
        if not pairs:
            return None, "Wala pa Dex"
        p=pairs[0]
        mc=float(p.get("fdv",0) or p.get("marketCap",0) or 0)
        if mc<1000 or mc>150000:
            return None, f"MC ${mc:,.0f} - need 1k-150k"
        info=p.get("info",{}) or {}
        web=info.get("website","") or ""
        x_handle=""
        for s in info.get("socials",[]) or []:
            if s.get("platform")=="twitter" or "x.com" in s.get("url",""):
                x_handle=s.get("handle","") or s.get("url","")
        if not web:
            return None, "No Website"
        if not x_handle:
            return None, "No X Page"
        return {"mc":mc,"web":web,"x":x_handle}, "PASS"
    except Exception as e:
        return None, str(e)

# 4. SMART WALLET - 1-10 Smart, PNL 30/90d >0, Win Rate >=55%, Early In Slowly Out
def check_smart(mint):
    try:
        r=requests.get(f"https://gmgn.ai/api/v1/token_smart_money/sol/{mint}?limit=20", headers={"User-Agent":"Mozilla/5.0"}, timeout=10)
        if r.status_code!=200:
            return {"count":0,"note":"No GMGN data - PASS muna","wallets":[]}, "SKIP"
        d=r.json()
        wallets=d.get("data",[]) or d.get("smart_money",[]) or []
        good=[]
        for w in wallets[:20]:
            pnl30=float(w.get("pnl_30d",0) or w.get("pnl30d",0) or 0)
            pnl90=float(w.get("pnl_90d",0) or w.get("pnl90d",0) or 0)
            win=float(w.get("win_rate",0) or w.get("winRate",0) or 0)
            if win<=1 and win>0:
                win=win*100
            if pnl30>0 and pnl90>0 and win>=55:
                bought=float(w.get("bought_amount",0) or 1)
                sold=float(w.get("sold_amount",0) or 0)
                if bought>0 and (sold/bought)<0.8:
                    good.append({"addr":w.get("address","")[:6],"pnl30":pnl30,"win":win})
        if len(good)<1:
            return None, "Smart Wallets 0 - need 1-10"
        if len(good)>10:
            good=good[:10]
        return {"count":len(good),"note":f"{len(good)} Smart","wallets":good}, "PASS"
    except Exception as e:
        return {"count":0,"note":"Smart fail - PASS muna","wallets":[]}, "SKIP"

# 5. X - CA POSTED + 150 - 500k FOLLOWERS (BINAGO NA)
def check_x(mint, x_handle):
    if not X_BEARER:
        return {"kol":"No X Token - SKIP","followers":0}, "SKIP"
    try:
        headers={"Authorization":f"Bearer {X_BEARER}"}
        q=f'"{mint}" -is:retweet'
        r=requests.get(f"https://api.twitter.com/2/tweets/search/recent?query={q}&max_results=10&tweet.fields=author_id&expansions=author_id&user.fields=public_metrics,username", headers=headers, timeout=10)
        if r.status_code!=200:
            return None, f"X API {r.status_code}"
        d=r.json()
        users={u["id"]:u for u in d.get("includes",{}).get("users",[])}
        tweets=d.get("data",[])
        if not tweets:
            return None, "CA hindi pa na-post sa X"
        for t in tweets:
            u=users.get(t.get("author_id"),{})
            followers=u.get("public_metrics",{}).get("followers_count",0)
            username=u.get("username","?")
            # BINAGO: 150 - 500k na, hindi na 150k
            if 150 <= followers <= 500000:
                return {"kol":f"@{username}","followers":followers}, "PASS"
        return None, "Nag-post pero <150 or >500k - hindi pasok"
    except Exception as e:
        return None, str(e)

async def listen():
    uri="wss://pumpportal.fun/api/data"
    async with websockets.connect(uri, ping_interval=20, ping_timeout=20) as ws:
        await ws.send(json.dumps({"method":"subscribeNewToken"}))
        print("V9.1 ON...", flush=True)
        send("V9.1 SMART MONEY ON!\nMC 1k-150k | Top10 0-35% | LP 80-100%\nDev 0-5% | Bundles 0-15% | Human 10+\nSmart 1-10 | KOL 150-500k")
        async for msg in ws:
            try:
                data=json.loads(msg)
                mint=data.get("mint")
                if not mint:
                    continue
                name=data.get("name","?")
                symbol=data.get("symbol","?")
                print(f"NEW: {name} ({symbol})", flush=True)
                ok1,why1=await asyncio.to_thread(check_copy,name,symbol,mint)
                if not ok1:
                    print(f"REJECT {symbol}: {why1}", flush=True)
                    continue
                await asyncio.sleep(15)
                rug,why2=await asyncio.to_thread(check_rug,mint)
                if not rug:
                    print(f"REJECT {symbol}: {why2}", flush=True)
                    continue
                dex,why3=await asyncio.to_thread(check_dex,mint)
                if not dex:
                    print(f"REJECT {symbol}: {why3}", flush=True)
                    continue
                smart,why4=await asyncio.to_thread(check_smart,mint)
                if not smart:
                    print(f"REJECT {symbol}: {why4}", flush=True)
                    continue
                xinfo,why5=await asyncio.to_thread(check_x,mint,dex["x"])
                if not xinfo:
                    print(f"REJECT {symbol}: {why5}", flush=True)
                    continue
                smart_txt=", ".join([f"{w['addr']} PNL30 ${w['pnl30']:,.0f} Win {w['win']:.0f}%" for w in smart.get("wallets",[])[:3]])
                if not smart_txt:
                    smart_txt=smart.get("note","")
                alert=f"V9.1 SMART MONEY GEM!\n\n{name} (${symbol})\nMC: ${dex['mc']:,.0f} (1k-150k)\nTop10: {rug['top10']:.1f}% (0-35%)\nLP: {rug['lp']:.0f}% LOCKED\nDev: {rug['dev']:.1f}% (0-5%)\nBundles: {rug['bundles']:.1f}% (0-15%)\nHolders: {rug['holders']}+ Human\nNo Mint / No Freeze\nNo Copycat\nWebsite: {dex['web']}\nX: {dex['x']}\nSmart: {smart.get('count',0)} - {smart_txt}\nKOL Posted: {xinfo['kol']} ({xinfo['followers']:,} followers)\n\n$2-$5 lang! Max 30 mins! TP1 2x Kuha Puhunan!\n\n{mint}\n\nhttps://dexscreener.com/solana/{mint}\nhttps://gmgn.ai/sol/token/{mint}\nhttps://pump.fun/coin/{mint}"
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
