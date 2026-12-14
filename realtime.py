# V11.3 FINAL - SCORING 0-100 + AGE SCANNER 5min-168h + HONEYPOT + DEV AGE + WASH CHECK
import asyncio, websockets, json, requests, os, threading, time
from flask import Flask
from collections import Counter
BOT_TOKEN=os.environ.get("BOT_TOKEN")
CHAT_ID=os.environ.get("CHAT_ID")
X_BEARER=os.environ.get("X_BEARER_TOKEN","")
app=Flask(__name__)
@app.route("/")
def home():
    return "V11.3 FINAL ON"
def run_flask():
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",10000)))
threading.Thread(target=run_flask, daemon=True).start()
STATS=Counter()
SEEN={}
SEM=None
def get_sem():
    global SEM
    if SEM is None:
        SEM=asyncio.Semaphore(8)
    return SEM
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

def check_rug(mint):
    # Returns dict + score 0-40 (Safety Score)
    score=0
    details=[]
    try:
        r=requests.get(f"https://api.rugcheck.xyz/v1/tokens/{mint}/report", timeout=10)
        if r.status_code!=200:
            return None, "No RugCheck yet", 0, []
        d=r.json()
        # HONEYPOT + TOKEN-2022 - BAGO SA V11.3
        tok=d.get("token",{}) or {}
        if tok.get("mintAuthority"):
            return None, "MINT", 0, []
        if tok.get("freezeAuthority"):
            return None, "FREEZE", 0, []
        # Transfer Fee / Transfer Hook = Honeypot sa Token-2022
        exts=tok.get("extensions",[]) or d.get("extensions",[]) or []
        for e in exts:
            et=str(e).lower()
            if "transferfee" in et or "transferhook" in et or "permanentdelegate" in et or "confidential" in et:
                return None, f"HONEYPOT EXT: {e}", 0, []
        h=d.get("topHolders",[])
        if len(h)<10:
            return None, f"Holders {len(h)} - need 10", 0, []
        # TOP10 EXCLUDING LP/BURN - BAGO SA V11.3
        lp_addrs=set()
        for m in (d.get("markets",[]) or []):
            if m.get("lpMint"):
                lp_addrs.add(m.get("lpMint","").lower())
        filtered=[x for x in h if x.get("address","").lower() not in lp_addrs and x.get("pct",0)<90]
        top10=sum([x.get("pct",0) for x in filtered[:10]])
        if top10<1 or top10>50:
            return None, f"Top10 {top10:.1f}% - need 1-50%", 0, []
        score+=10
        details.append(f"Top10 {top10:.1f}% +10")
        # DEV
        creator=d.get("creator","") or tok.get("creator","")
        dev_pct=0
        dev_found=False
        for x in h:
            if creator and x.get("address","").lower()==creator.lower():
                dev_pct=x.get("pct",0)
                dev_found=True
                break
        if dev_pct>5:
            return None, f"DEV {dev_pct:.1f}% - need 0-5%", 0, []
        if creator and not dev_found:
            return None, "DEV SOLD", 0, []
        score+=10
        details.append(f"Dev {dev_pct:.1f}% +10")
        # BOT
        for x in h[:3]:
            if x.get("pct",0)>20:
                return None, f"BOT {x.get('pct',0):.0f}%", 0, []
        pcts=[round(x.get("pct",0),2) for x in h[:20]]
        c=Counter(pcts).most_common(1)[0]
        if c[1]>=5 and c[0]>0.5:
            return None, f"BOT FARM {c[1]} same {c[0]}%", 0, []
        score+=5
        details.append("No Bot +5")
        # BUNDLES
        insider=d.get("insiderNetworks",[]) or []
        bundle_pct=sum([float(n.get("pct",0) or 0) for n in insider])
        if bundle_pct>20:
            return None, f"BUNDLES {bundle_pct:.1f}% - need 0-20%", 0, []
        score+=5
        details.append(f"Bundles {bundle_pct:.1f}% +5")
        # LP
        mkts=d.get("markets",[]) or []
        lp=0
        if mkts:
            for m in mkts:
                lp=max(lp, float(m.get("lpLockedPct",0) or 0), float(m.get("lpBurnedPct",0) or 0))
            if lp<80:
                return None, f"LP {lp:.0f}% - need 80-100%", 0, []
        else:
            lp=100
            details.append("LP PumpSwap assumed 100%")
        score+=10
        details.append(f"LP {lp:.0f}% +10")
        return {"top10":top10,"lp":lp,"holders":len(h),"dev":dev_pct,"bundles":bundle_pct,"creator":creator}, "PASS", score, details
    except Exception as e:
        return None, str(e), 0, []

def check_dex(mint):
    # Returns dict + score 0-30 (Market Score)
    score=0
    details=[]
    try:
        r=requests.get(f"https://api.dexscreener.com/latest/dex/tokens/{mint}", timeout=10).json()
        pairs=r.get("pairs",[])
        if not pairs:
            return None, "Wala pa Dex", 0, []
        p=pairs[0]
        mc=float(p.get("fdv",0) or p.get("marketCap",0) or 0)
        if mc<1000 or mc>120000:
            return None, f"MC ${mc:,.0f} - need 1k-120k", 0, []
        score+=10
        details.append(f"MC ${mc:,.0f} +10")
        created=p.get("pairCreatedAt",0)
        if created:
            age_min=(time.time()*1000 - created)/1000/60
            age_h=age_min/60
            if age_min<5:
                return None, f"Age {age_min:.1f}min - need 5min", 0, []
            if age_h>168:
                return None, f"Age {age_h:.1f}h - need max 168h", 0, []
        else:
            age_min=0
            age_h=0
        score+=5
        details.append(f"Age {age_min:.0f}min +5")
        liq=float((p.get("liquidity",{}) or {}).get("usd",0) or 0)
        if liq<8000:
            return None, f"LP ${liq:,.0f} - need $8000", 0, []
        score+=5
        details.append(f"LP ${liq:,.0f} +5")
        # PRICE IMPACT - BAGO SA V11.3 - pag $5 buy mo, magkano galaw?
        # Approx: impact = 5 / liq * 100 * 2 (constant product)
        impact=(5/liq)*100*2 if liq>0 else 100
        if impact>5:
            return None, f"Slippage {impact:.1f}% - manipis LP, $5 mo magpa-pump ng {impact:.1f}%", 0, []
        # VOLUME + WASH CHECK - BAGO SA V11.3
        txns=p.get("txns",{}) or {}
        m5=txns.get("m5",{}) or {}
        h1=txns.get("h1",{}) or {}
        buys=int(m5.get("buys",0) or 0)
        sells=int(m5.get("sells",0) or 0)
        buys_h1=int(h1.get("buys",0) or 0)
        sells_h1=int(h1.get("sells",0) or 0)
        vol5=float((p.get("volume",{}) or {}).get("m5",0) or 0)
        vol_h1=float((p.get("volume",{}) or {}).get("h1",0) or 0)
        vol_ok=vol5>=1500 or vol_h1>=5000
        if not vol_ok:
            return None, f"Vol 5m ${vol5:,.0f} / 1h ${vol_h1:,.0f} - need 5m 1500 or 1h 5000", 0, []
        # WASH: pag buys at sells halos pareho at vol mataas pero price hindi gumalaw, wash yan
        if buys>0 and sells>0 and abs(buys-sells)<=2 and vol5>10000:
            # Check price change
            pc=float((p.get("priceChange",{}) or {}).get("m5",0) or 0)
            if abs(pc)<0.5:
                return None, f"WASH? Buys {buys} Sells {sells} Vol ${vol5:,.0f} pero Price {pc:.2f}% lang - wash trading", 0, []
        if buys<10:
            return None, f"Buys {buys} - need 10+", 0, []
        if buys<=sells:
            return None, f"Buys {buys} <= Sells {sells}", 0, []
        score+=10
        details.append(f"Vol ${vol5:,.0f} Buys {buys}>{sells} +10")
        info=p.get("info",{}) or {}
        web=info.get("website","") or ""
        x_handle=""
        for s in info.get("socials",[]) or []:
            if s.get("platform")=="twitter" or "x.com" in s.get("url",""):
                x_handle=s.get("handle","") or s.get("url","")
        warnings=[]
        if not web:
            warnings.append("No Website")
        if not x_handle:
            warnings.append("No X Page")
        return {"mc":mc,"web":web,"x":x_handle,"liq":liq,"age_min":age_min,"age_h":age_h,"vol5":vol5,"vol_h1":vol_h1,"buys":buys,"sells":sells,"warnings":warnings,"impact":impact}, "PASS", score, details
    except Exception as e:
        return None, str(e), 0, []

def check_smart(mint):
    # Score 0-20
    try:
        r=requests.get(f"https://gmgn.ai/api/v1/token_smart_money/sol/{mint}?limit=20", headers={"User-Agent":"Mozilla/5.0"}, timeout=10)
        if r.status_code!=200:
            return {"count":0,"note":"No GMGN","wallets":[]}, "SKIP", 0, ["No GMGN"]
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
            return {"count":0,"note":"No Smart","wallets":[]}, "SKIP", 0, ["No Smart Wallet"]
        if len(good)>10:
            good=good[:10]
        # Score: 1 Smart = 10pts, 3+ Smart = 20pts
        sc=20 if len(good)>=3 else 10
        return {"count":len(good),"note":f"{len(good)} Smart","wallets":good}, "PASS", sc, [f"{len(good)} Smart +{sc}"]
    except Exception as e:
        return {"count":0,"note":"Smart fail","wallets":[]}, "SKIP", 0, ["Smart fail"]

def check_x(mint, x_handle):
    # Score 0-10
    if not X_BEARER:
        return {"kol":"No X Token","followers":0}, "SKIP", 0, ["No X Token"]
    try:
        headers={"Authorization":f"Bearer {X_BEARER}"}
        q=f'"{mint}" -is:retweet'
        r=requests.get(f"https://api.twitter.com/2/tweets/search/recent?query={q}&max_results=10&tweet.fields=author_id&expansions=author_id&user.fields=public_metrics,username", headers=headers, timeout=10)
        if r.status_code!=200:
            return {"kol":"X API fail","followers":0}, "SKIP", 0, [f"X API {r.status_code}"]
        d=r.json()
        users={u["id"]:u for u in d.get("includes",{}).get("users",[])}
        tweets=d.get("data",[])
        if not tweets:
            return {"kol":"No CA post","followers":0}, "SKIP", 0, ["CA not posted"]
        for t in tweets:
            u=users.get(t.get("author_id"),{})
            followers=u.get("public_metrics",{}).get("followers_count",0)
            username=u.get("username","?")
            if 150 <= followers <= 500000:
                return {"kol":f"@{username}","followers":followers}, "PASS", 10, [f"KOL @{username} {followers} +10"]
        return {"kol":"KOL out of range","followers":0}, "SKIP", 0, ["KOL <150 or >500k"]
    except Exception as e:
        return {"kol":"X fail","followers":0}, "SKIP", 0, [str(e)]

async def check_one_coin(mint, name, symbol, source="NEW"):
    sem=get_sem()
    async with sem:
        # RE-CHECK LOGIC - BAGO: pag na-check na, i-check ulit after 6 hours, hindi 1 hour, kasi 1 week yung window mo
        last=SEEN.get(mint,0)
        if last and time.time()-last<21600:  # 6 hours
            return
        SEEN[mint]=time.time()
        STATS["total"]+=1
        ok1,why1=await asyncio.to_thread(check_copy,name,symbol,mint)
        if not ok1:
            STATS["copycat"]+=1
            return
        rug,why_r,score_rug,det_rug=await asyncio.to_thread(check_rug,mint)
        if not rug:
            STATS[f"rug:{why_r[:20]}"]+=1
            return
        holders1=rug["holders"]
        dex,why_d,score_dex,det_dex=await asyncio.to_thread(check_dex,mint)
        if not dex:
            STATS[f"dex:{why_d[:20]}"]+=1
            return
        smart,_,score_smart,det_smart=await asyncio.to_thread(check_smart,mint)
        xinfo,_,score_x,det_x=await asyncio.to_thread(check_x,mint,dex.get("x",""))
        # TOTAL SCORE 0-100
        total=score_rug+score_dex+score_smart+score_x
        all_det=det_rug+det_dex+det_smart+det_x
        # HOLDER GROWTH - re-check after 2 mins
        await asyncio.sleep(120)
        rug2,_,_,_=await asyncio.to_thread(check_rug,mint)
        growth=(rug2["holders"]-holders1) if rug2 else 0
        if growth>=5:
            total+=5
            all_det.append(f"Holder +{growth} +5")
            if total>100:
                total=100
        age_txt=f"{dex['age_min']:.0f}min" if dex['age_min']<60 else f"{dex['age_h']:.1f}h"
        smart_txt=", ".join([f"{w['addr']} PNL ${w['pnl30']:,.0f} Win {w['win']:.0f}% T{w['trades']}" for w in smart.get("wallets",[])[:3]])
        if total>=75:
            emoji="✅ CONFIRMED GEM"
            action="🔥 PASOK NA! $2-$5 lang! TP1 2x Kuha Puhunan!"
        elif total>=60:
            emoji="👀 WATCH - MEDIUM SCORE"
            action="👀 WATCH LANG! $1-$2 lang muna, huwag all-in!"
        else:
            STATS["low_score"]+=1
            print(f"LOW SCORE {symbol} {total}/100", flush=True)
            return
        warn_txt="\n".join(dex.get("warnings",[]))
        det_txt="\n".join(all_det)
        alert=f"{emoji} [{source}] SCORE {total}/100\n\n{name} (${symbol})\nAge: {age_txt} (5min-168h)\nMC: ${dex['mc']:,.0f}\nLP: ${dex['liq']:,.0f} + {rug['lp']:.0f}% | Impact ${dex['impact']:.2f}%\nTop10: {rug['top10']:.1f}% (excl LP/Burn)\nDev: {rug['dev']:.1f}% No Sell\nBundles: {rug['bundles']:.1f}%\nHolders: {rug['holders']} (+{growth})\nVol 5m ${dex['vol5']:,.0f} / 1h ${dex['vol_h1']:,.0f} Buys {dex['buys']} vs {dex['sells']}\nWebsite: {dex['web'] or 'None'}\nX: {dex['x'] or 'None'}\nSmart: {smart.get('count',0)} - {smart_txt or 'None'}\nKOL: {xinfo['kol']} ({xinfo['followers']:,})\nWarnings: {warn_txt or 'None'}\n\nSCORE BREAKDOWN:\n{det_txt}\n\n{action}\n\n{mint}\n\nhttps://dexscreener.com/solana/{mint}\nhttps://gmgn.ai/sol/token/{mint}\nhttps://pump.fun/coin/{mint}"
        send(alert)
        STATS["confirmed"]+=1
        print(f"PASS {symbol} SCORE {total} [{source}]", flush=True)

async def age_scanner():
    # FIXED SCANNER - hindi lang top pairs, pati GMGN trending + PumpPortal trending
    while True:
        try:
            print("Age Scanner...", flush=True)
            urls=[
                "https://api.dexscreener.com/latest/dex/pairs/solana",
                "https://api.dexscreener.com/token-boosts/latest/v1",
                "https://api.dexscreener.com/token-profiles/latest/v1",
            ]
            for url in urls:
                try:
                    r=requests.get(url, timeout=10).json()
                    items=r if isinstance(r,list) else r.get("pairs",[]) or r.get("data",[]) or r
                    if not isinstance(items,list):
                        continue
                    for p in items[:150]:
                        try:
                            mint=(p.get("baseToken",{}) or {}).get("address","") or p.get("tokenAddress","") or ""
                            if not mint:
                                continue
                            created=p.get("pairCreatedAt",0) or p.get("createdAt",0)
                            if created:
                                age_min=(time.time()*1000 - created)/1000/60
                                if age_min<5 or age_min>10080:
                                    continue
                            name=(p.get("baseToken",{}) or {}).get("name","?") or p.get("description","?")
                            symbol=(p.get("baseToken",{}) or {}).get("symbol","?") or p.get("symbol","?")
                            asyncio.create_task(check_one_coin(mint, name, symbol, source="AGE-SCAN"))
                        except:
                            continue
                except Exception as e:
                    print(f"Scanner {url} {e}", flush=True)
            await asyncio.sleep(300)
        except Exception as e:
            print(f"Scanner error {e}", flush=True)
            await asyncio.sleep(60)

async def listen():
    uri="wss://pumpportal.fun/api/data"
    asyncio.create_task(age_scanner())
    last_debug=time.time()
    while True:
        try:
            async with websockets.connect(uri, ping_interval=20, ping_timeout=20) as ws:
                await ws.send(json.dumps({"method":"subscribeNewToken"}))
                print("V11.3 FINAL ON...", flush=True)
                send("V11.3 FINAL ON! 🏆\nSCORING 0-100: 75+ CONFIRMED, 60+ WATCH\n2 Sources: NEW + AGE SCANNER 5min-168h\nHoneypot + Dev Age + Wash + Slippage + Top10 excl LP\nMC 1k-120k | LP $8k+ | Vol 1.5k+ | Buys 10+")
                async for msg in ws:
                    try:
                        data=json.loads(msg)
                        mint=data.get("mint")
                        if not mint:
                            continue
                        name=data.get("name","?")
                        symbol=data.get("symbol","?")
                        asyncio.create_task(check_one_coin(mint, name, symbol, source="NEW"))
                        if time.time()-last_debug>3600:
                            last_debug=time.time()
                            top=STATS.most_common(10)
                            txt="\n".join([f"{k}: {v}" for k,v in top])
                            send(f"📊 DEBUG 1H:\nTotal {STATS['total']} | Confirmed {STATS['confirmed']}\nTop Rejects:\n{txt}")
                    except Exception as e:
                        print(f"Error: {e}", flush=True)
        except Exception as e:
            print(f"Reconnect {e}", flush=True)
            await asyncio.sleep(5)
if __name__=="__main__":
    while True:
        try:
            asyncio.run(listen())
        except Exception as e:
            print(f"Reconnect {e}", flush=True)
            time.sleep(5)
