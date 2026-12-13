# V11 PRO - VOLUME + HOLDER GROWTH + DEV SOLD + 2-STAGE
import asyncio, websockets, json, requests, os, threading, time
from flask import Flask
BOT_TOKEN=os.environ.get("BOT_TOKEN")
CHAT_ID=os.environ.get("CHAT_ID")
X_BEARER=os.environ.get("X_BEARER_TOKEN","")
app=Flask(__name__)
@app.route("/")
def home():
    return "V11 PRO ON"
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

def check_rug(mint, check_dev_sold=True):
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
        if top10<1 or top10>50:
            return None, f"Top10 {top10:.1f}% - need 1-50%"
        dev_pct=0
        creator=d.get("creator","") or d.get("token",{}).get("creator","")
        dev_found=False
        for x in h:
            if creator and x.get("address","").lower()==creator.lower():
                dev_pct=x.get("pct",0)
                dev_found=True
                break
        if dev_pct>5:
            return None, f"DEV {dev_pct:.1f}% - need 0-5%"
        # DEV SOLD CHECK - BAGO SA V11 PRO
        if check_dev_sold and creator and not dev_found:
            # Dev wala na sa top holders = nagbenta na lahat = EXIT NA
            return None, "DEV SOLD - Nag-exit na dev"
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
        if bundle_pct>20:
            return None, f"BUNDLES {bundle_pct:.1f}% - need 0-20%"
        mkts=d.get("markets",[]) or []
        lp=0
        if mkts:
            for m in mkts:
                lp=max(lp, float(m.get("lpLockedPct",0) or 0), float(m.get("lpBurnedPct",0) or 0))
            if lp<80:
                return None, f"LP {lp:.0f}% - need 80-100%"
        else:
            return None, "No LP yet - Bonding Curve pa"
        return {"top10":top10,"lp":lp,"holders":len(h),"dev":dev_pct,"bundles":bundle_pct,"creator":creator}, "PASS"
    except Exception as e:
        return None, str(e)

# DEX - AGE + MC + LP $ + VOLUME VELOCITY + WEBSITE + X
def check_dex(mint, allow_early=False):
    try:
        r=requests.get(f"https://api.dexscreener.com/latest/dex/tokens/{mint}", timeout=10).json()
        pairs=r.get("pairs",[])
        if not pairs:
            return None, "Wala pa Dex"
        p=pairs[0]
        mc=float(p.get("fdv",0) or p.get("marketCap",0) or 0)
        if mc<1000 or mc>120000:
            return None, f"MC ${mc:,.0f} - need 1k-120k"
        created=p.get("pairCreatedAt",0)
        if created:
            age_min=(time.time()*1000 - created)/1000/60
            age_h=age_min/60
            if not allow_early and age_min<5:
                return None, f"Age {age_min:.1f}min - need 5min min"
            if age_h>168:
                return None, f"Age {age_h:.1f}h - need max 168h"
        else:
            age_min=0
            age_h=0
        liq=float((p.get("liquidity",{}) or {}).get("usd",0) or 0)
        if liq<8000:
            return None, f"LP ${liq:,.0f} - need $8000 min"
        # VOLUME VELOCITY - BAGO SA V11 PRO
        txns=p.get("txns",{}) or {}
        m5=txns.get("m5",{}) or {}
        buys=int(m5.get("buys",0) or 0)
        sells=int(m5.get("sells",0) or 0)
        vol5=float((p.get("volume",{}) or {}).get("m5",0) or 0)
        if not allow_early:
            if vol5<3000 or vol5>50000:
                return None, f"Vol 5m ${vol5:,.0f} - need 3k-50k"
            if buys<20:
                return None, f"Buys 5m {buys} - need 20+"
            if buys<=sells:
                return None, f"Buys {buys} <= Sells {sells} - walang buy pressure"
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
        return {"mc":mc,"web":web,"x":x_handle,"liq":liq,"age_min":age_min,"age_h":age_h,"vol5":vol5,"buys":buys,"sells":sells}, "PASS"
    except Exception as e:
        return None, str(e)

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
            trades=int(w.get("total_trades",0) or w.get("trades",0) or w.get("trade_count",0) or w.get("tx_count",0) or 0)
            if trades==0:
                trades=int(w.get("trades_30d",0) or 0) + int(w.get("trades_90d",0) or 0)
            if pnl30>0 and pnl90>0 and win>=55 and trades>=50:
                bought=float(w.get("bought_amount",0) or 1)
                sold=float(w.get("sold_amount",0) or 0)
                if bought>0 and (sold/bought)<0.8:
                    good.append({"addr":w.get("address","")[:6],"pnl30":pnl30,"win":win,"trades":trades})
        if len(good)<1:
            return None, "Smart 0 - need 1+ with 50+ trades"
        if len(good)>10:
            good=good[:10]
        return {"count":len(good),"note":f"{len(good)} Smart","wallets":good}, "PASS"
    except Exception as e:
        return {"count":0,"note":"Smart fail - PASS muna","wallets":[]}, "SKIP"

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
            if 150 <= followers <= 500000:
                return {"kol":f"@{username}","followers":followers}, "PASS"
        return None, "Nag-post pero <150 or >500k - hindi pasok"
    except Exception as e:
        return None, str(e)

async def check_one_coin(mint, name, symbol):
    # STAGE 1 - 15 SEC - EARLY WATCH
    ok1,why1=await asyncio.to_thread(check_copy,name,symbol,mint)
    if not ok1:
        print(f"REJECT {symbol}: {why1}", flush=True)
        return
    await asyncio.sleep(15)
    rug1,why_r1=await asyncio.to_thread(check_rug,mint, False)
    if not rug1:
        print(f"REJECT STAGE1 {symbol}: {why_r1}", flush=True)
        return
    dex1,why_d1=await asyncio.to_thread(check_dex,mint, True)
    if not dex1:
        print(f"REJECT STAGE1 {symbol}: {why_d1}", flush=True)
        return
    smart1,why_s1=await asyncio.to_thread(check_smart,mint)
    if not smart1:
        print(f"REJECT STAGE1 {symbol}: {why_s1}", flush=True)
        return
    xinfo,why_x=await asyncio.to_thread(check_x,mint,dex1["x"])
    if not xinfo:
        print(f"REJECT STAGE1 {symbol}: {why_x}", flush=True)
        return
    smart_txt=", ".join([f"{w['addr']} PNL30 ${w['pnl30']:,.0f} Win {w['win']:.0f}% Trades {w['trades']}" for w in smart1.get("wallets",[])[:3]])
    if not smart_txt:
        smart_txt=smart1.get("note","")
    holders_stage1=rug1["holders"]
    # SEND EARLY WATCH
    early=f"⚡ V11 PRO EARLY WATCH!\n\n{name} (${symbol})\nAge: {dex1['age_min']:.1f}min - MAAGA PA!\nMC: ${dex1['mc']:,.0f}\nLP: ${dex1['liq']:,.0f} + {rug1['lp']:.0f}% LOCKED\nTop10: {rug1['top10']:.1f}%\nDev: {rug1['dev']:.1f}% - Hindi pa nagbenta\nBundles: {rug1['bundles']:.1f}%\nHolders: {holders_stage1}\nSmart: {smart1.get('count',0)} - {smart_txt}\nKOL: {xinfo['kol']} ({xinfo['followers']:,} followers)\n\n👀 WATCH LANG MUNA! Hintayin mo yung CONFIRMED in 5 mins!\nHuwag muna mag-all in!\n\n{mint}\n\nhttps://dexscreener.com/solana/{mint}\nhttps://gmgn.ai/sol/token/{mint}"
    send(early)
    print(f"STAGE1 PASS: {symbol} - Early Watch Sent", flush=True)
    # STAGE 2 - AFTER 5 MINS - CONFIRMED
    await asyncio.sleep(285) # total 5 mins from start
    rug2,why_r2=await asyncio.to_thread(check_rug,mint, True)
    if not rug2:
        print(f"REJECT STAGE2 {symbol}: {why_r2}", flush=True)
        send(f"❌ {name} (${symbol}) - FAILED CONFIRM: {why_r2}\nHuwag nang pasukin!")
        return
    dex2,why_d2=await asyncio.to_thread(check_dex,mint, False)
    if not dex2:
        print(f"REJECT STAGE2 {symbol}: {why_d2}", flush=True)
        send(f"❌ {name} (${symbol}) - FAILED CONFIRM: {why_d2}")
        return
    # HOLDER GROWTH CHECK
    growth=rug2["holders"] - holders_stage1
    if growth<5:
        print(f"REJECT STAGE2 {symbol}: Holder Growth {growth} - need +5", flush=True)
        send(f"❌ {name} (${symbol}) - FAILED CONFIRM: Holder Growth +{growth} lang, need +5\nWalang bagong bumibili!")
        return
    smart2,why_s2=await asyncio.to_thread(check_smart,mint)
    if not smart2:
        print(f"REJECT STAGE2 {symbol}: {why_s2}", flush=True)
        return
    smart_txt2=", ".join([f"{w['addr']} PNL30 ${w['pnl30']:,.0f} Win {w['win']:.0f}% Trades {w['trades']}" for w in smart2.get("wallets",[])[:3]])
    if not smart_txt2:
        smart_txt2=smart2.get("note","")
    age_txt=f"{dex2['age_min']:.0f}min" if dex2['age_min']<60 else f"{dex2['age_h']:.1f}h"
    alert=f"✅ V11 PRO CONFIRMED GEM!\n\n{name} (${symbol})\nAge: {age_txt}\nMC: ${dex2['mc']:,.0f} (1k-120k)\nLP: ${dex2['liq']:,.0f} + {rug2['lp']:.0f}% LOCKED\nTop10: {rug2['top10']:.1f}% (1-50%)\nDev: {rug2['dev']:.1f}% - HINDI PA NAGBENTA ✅\nBundles: {rug2['bundles']:.1f}% (0-20%)\nHolders: {rug2['holders']} (+{growth} in 5mins) 🔥\nVolume 5m: ${dex2['vol5']:,.0f} | Buys {dex2['buys']} vs Sells {dex2['sells']} ✅\nNo Mint / No Freeze\nNo Copycat\nWebsite: {dex2['web']}\nX: {dex2['x']}\nSmart: {smart2.get('count',0)} - {smart_txt2}\nKOL: {xinfo['kol']} ({xinfo['followers']:,} followers)\n\n🔥 PASOK NA! $2-$5 lang! Max 30 mins! TP1 2x Kuha Puhunan!\n\n{mint}\n\nhttps://dexscreener.com/solana/{mint}\nhttps://gmgn.ai/sol/token/{mint}\nhttps://pump.fun/coin/{mint}"
    send(alert)
    print(f"STAGE2 PASS: {symbol} CONFIRMED SENT!", flush=True)

async def listen():
    uri="wss://pumpportal.fun/api/data"
    async with websockets.connect(uri, ping_interval=20, ping_timeout=20) as ws:
        await ws.send(json.dumps({"method":"subscribeNewToken"}))
        print("V11 PRO ON...", flush=True)
        send("V11 PRO ON! 🚀\n2-STAGE: Early Watch 15s + Confirmed 5min\nAge 5min-168h | MC 1k-120k | LP $8k+ 80-100%\nVol 5m 3k-50k | Buys 20+ | Holder +5\nDev 0-5% No Sell | Bundles 0-20%\nSmart 1-10 | 50+ Trades | KOL 150-500k")
        async for msg in ws:
            try:
                data=json.loads(msg)
                mint=data.get("mint")
                if not mint:
                    continue
                name=data.get("name","?")
                symbol=data.get("symbol","?")
                print(f"NEW: {name} ({symbol})", flush=True)
                asyncio.create_task(check_one_coin(mint, name, symbol))
            except Exception as e:
                print(f"Error: {e}", flush=True)
if __name__=="__main__":
    while True:
        try:
            asyncio.run(listen())
        except Exception as e:
            print(f"Reconnect {e}", flush=True)
            time.sleep(5)
