# V11.3.2 HONEST - WALANG KASINUNGALINGAN
# ANO YUNG TOTOO DITO:
# - Totoo: Copycat, Mint/Freeze, Top10, Dev Holding, Bundles, MC, LP $, Volume, Buys, Holders, Smart (pag gumana GMGN), KOL (pag gumana X API)
# - HINDI TOTOO / HINDI GINAGAWA: Dev Wallet Age (kailangan paid API, hindi natin ginagawa)
# - PARTIAL LANG: Honeypot Token-2022 (kung may data si RugCheck, REJECT. Kung walang data, UNKNOWN - hindi 100% safe)
# - PARTIAL LANG: Age Scanner (TOP PAIRS lang ng DexScreener, hindi lahat ng coin. Kaya may MANUAL CA CHECK)
# - SCORE: Hindi ito win rate. Score lang ito ng "ilan sa free filters natin yung pumasa". 75/100 != 75% chance manalo.
# - WALANG 99% ACCURATE. WALANG 10/10. Ang best na kaya ng free filters: makaiwas sa obvious rug + makahanap ng may momentum.
import asyncio, websockets, json, requests, os, threading, time
from flask import Flask
from collections import Counter
BOT_TOKEN=os.environ.get("BOT_TOKEN")
CHAT_ID=os.environ.get("CHAT_ID")
X_BEARER=os.environ.get("X_BEARER_TOKEN","")
TELEGRAM_BOT_USERNAME=os.environ.get("TELEGRAM_BOT_USERNAME","")  # Optional, para sa manual CA
app=Flask(__name__)
@app.route("/")
def home():
    return "V11.3.2 HONEST ON - No Lies"
# MANUAL CA CHECK - HONEST NA PARAAN PARA HINDI KA MAKALIGTAAN
# Paano gamitin: Buksan mo https://<render-url-mo>/check?ca=<CA ng coin>
# Halimbawa: https://xxx.onrender.com/check?ca=5yC9BM8KUsJTPbWPLfA2N8qH1s9V8DQ3Vcw1G6Jdpump
# Ibabalik niya yung score ng coin na yun. Hindi kailangan hintayin yung scanner.
@app.route("/check")
def manual_check():
    from flask import request
    ca=request.args.get("ca","")
    if not ca:
        return "Lagay mo yung CA: /check?ca=<CA>"
    # I-queue lang, hindi i-block yung Flask
    try:
        asyncio.run_coroutine_threadsafe(check_one_coin_manual(ca), loop_ref[0])
    except:
        pass
    return f"Checking {ca} - hintayin mo yung alert sa Telegram in 2-3 mins"
def run_flask():
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",10000)))
threading.Thread(target=run_flask, daemon=True).start()
STATS=Counter()
SEEN={}
SEM=None
SCANNER_STARTED=False
loop_ref=[None]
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
    # HONEST: DexScreener search lang. Pag walang result, assume ORIGINAL. Hindi 100% accurate.
    try:
        d=requests.get(f"https://api.dexscreener.com/latest/dex/search?q={symbol}", timeout=8).json()
        for p in d.get("pairs",[]):
            b=p.get("baseToken",{})
            if b.get("address","").lower()==mint.lower():
                continue
            if b.get("symbol","").upper()==symbol.upper() and b.get("name","").upper().strip()==name.upper().strip():
                return False, "COPYCAT - May kaparehong Name + Symbol"
        return True, "ORIGINAL - Walang kapareho sa DexScreener search"
    except:
        return True, "Copycat Check SKIP - DexScreener fail"

def check_rug(mint):
    # HONEST: RugCheck lang yung source. Kung walang RugCheck data, hindi natin alam.
    score=0
    details=[]
    try:
        r=requests.get(f"https://api.rugcheck.xyz/v1/tokens/{mint}/report", timeout=10)
        if r.status_code!=200:
            return None, "No RugCheck data - Hindi natin alam kung safe. Hindi ito PASS, hindi rin REJECT, UNKNOWN lang.", 0, []
        d=r.json()
        tok=d.get("token",{}) or {}
        if tok.get("mintAuthority"):
            return None, "MINT AUTHORITY ON - Pwede mag-mint ng bago, REJECT", 0, []
        if tok.get("freezeAuthority"):
            return None, "FREEZE AUTHORITY ON - Pwede i-freeze wallet mo, REJECT", 0, []
        # HONEYPOT - HONEST VERSION
        # Kung si RugCheck mismo nagsabi na may risky extension, REJECT.
        # Kung walang data si RugCheck tungkol sa extensions, UNKNOWN - hindi natin sasabihin na safe.
        honeypot_found=False
        honeypot_detail="Honeypot Token-2022: UNKNOWN - Walang data si RugCheck tungkol sa extensions. Hindi ibig sabihin safe, ibig sabihin hindi natin alam."
        # RugCheck minsan naglalagay ng risks array
        for risk in (d.get("risks",[]) or []):
            rs=str(risk).lower()
            if "transfer" in rs and ("fee" in rs or "hook" in rs):
                honeypot_found=True
                honeypot_detail=f"Honeypot Risk mula kay RugCheck: {risk}"
        # Token extensions kung meron
        for e in (tok.get("extensions",[]) or []):
            es=str(e).lower()
            if "transferfee" in es or "transferhook" in es or "permanentdelegate" in es:
                honeypot_found=True
                honeypot_detail=f"Honeypot Extension: {e}"
        if honeypot_found:
            return None, honeypot_detail, 0, []
        details.append(honeypot_detail)
        h=d.get("topHolders",[])
        if len(h)<10:
            return None, f"Holders {len(h)} - need 10", 0, []
        # TOP10 - HONEST: Burn wallet lang tinatanggal natin. Yung LP wallet, hindi natin alam kung alin, kaya kasama pa rin siya sa bilang.
        # Ibig sabihin, yung Top10 natin, APPROXIMATE lang, hindi exact.
        BURN="11111111111111111111111111111111"
        filtered=[x for x in h if x.get("address","")!=BURN]
        top10=sum([x.get("pct",0) for x in filtered[:10]])
        if top10<1 or top10>50:
            return None, f"Top10 {top10:.1f}% (approx, kasama pa LP) - need 1-50%", 0, []
        score+=10
        details.append(f"Top10 {top10:.1f}% (approx) +10")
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
            return None, "DEV SOLD - Wala na si dev sa Top Holders, baka nagbenta na", 0, []
        score+=10
        details.append(f"Dev {dev_pct:.1f}% +10")
        # DEV AGE - HONEST: HINDI NATIN CHINE-CHECK. WALANG API KEY. HINDI TAYO MAGPAPANGGAP.
        details.append("Dev Age: HINDI CHINE-CHECK - Kailangan ng paid Helius/Solscan API. Hindi natin ginagawa dito. Hindi ibig sabihin matanda o bata yung dev wallet.")
        for x in h[:3]:
            if x.get("pct",0)>20:
                return None, f"POSSIBLE BOT - 1 holder {x.get('pct',0):.0f}%", 0, []
        pcts=[round(x.get("pct",0),2) for x in h[:20]]
        c=Counter(pcts).most_common(1)[0]
        if c[1]>=5 and c[0]>0.5:
            return None, f"POSSIBLE BOT FARM - {c[1]} wallets parehong {c[0]}%", 0, []
        score+=5
        details.append("No obvious Bot pattern +5")
        insider=d.get("insiderNetworks",[]) or []
        bundle_pct=sum([float(n.get("pct",0) or 0) for n in insider])
        if bundle_pct>20:
            return None, f"BUNDLES {bundle_pct:.1f}% (ayon kay RugCheck) - need 0-20%", 0, []
        score+=5
        details.append(f"Bundles {bundle_pct:.1f}% (RugCheck) +5")
        mkts=d.get("markets",[]) or []
        lp=0
        if mkts:
            for m in mkts:
                lp=max(lp, float(m.get("lpLockedPct",0) or 0), float(m.get("lpBurnedPct",0) or 0))
            if lp<80:
                return None, f"LP Locked {lp:.0f}% (RugCheck) - need 80-100%", 0, []
        else:
            # HONEST: Pag walang market data si RugCheck, hindi natin alam. Hindi 100%, hindi 0%.
            # Bigyan ng 5 points lang (hindi 10), at lagyan ng WARNING.
            lp=0
            details.append("LP Locked: UNKNOWN - Walang market data si RugCheck (baka PumpSwap). Hindi natin alam kung locked. WARNING, hindi 100%.")
            score+=5
            details.append("LP Unknown +5 (hindi +10, kasi hindi natin alam)")
            # Ibalik yung lp=85 para sa display, pero mark as unknown
            return {"top10":top10,"lp":85,"lp_unknown":True,"holders":len(h),"dev":dev_pct,"bundles":bundle_pct,"creator":creator}, "PASS", score, details
        score+=10
        details.append(f"LP {lp:.0f}% (RugCheck) +10")
        return {"top10":top10,"lp":lp,"lp_unknown":False,"holders":len(h),"dev":dev_pct,"bundles":bundle_pct,"creator":creator}, "PASS", score, details
    except Exception as e:
        return None, str(e), 0, []

def check_dex(mint):
    score=0
    details=[]
    try:
        r=requests.get(f"https://api.dexscreener.com/latest/dex/tokens/{mint}", timeout=10).json()
        pairs=r.get("pairs",[])
        if not pairs:
            return None, "Wala pa DexScreener pair", 0, []
        p=pairs[0]
        mc=float(p.get("fdv",0) or p.get("marketCap",0) or 0)
        if mc<1000 or mc>120000:
            return None, f"MC ${mc:,.0f} (FDV ayon kay DexScreener) - need 1k-120k", 0, []
        score+=10
        details.append(f"MC ${mc:,.0f} +10")
        created=p.get("pairCreatedAt",0)
        if created:
            age_min=(time.time()*1000 - created)/1000/60
            age_h=age_min/60
            if age_min<5:
                return None, f"Age {age_min:.1f}min - need 5min min", 0, []
            if age_h>168:
                return None, f"Age {age_h:.1f}h - need max 168h (1 week)", 0, []
        else:
            age_min=0
            age_h=0
        score+=5
        details.append(f"Age {age_min:.0f}min +5")
        liq=float((p.get("liquidity",{}) or {}).get("usd",0) or 0)
        if liq<8000:
            return None, f"LP ${liq:,.0f} (DexScreener) - need $8000", 0, []
        score+=5
        details.append(f"LP ${liq:,.0f} +5")
        # SLIPPAGE - HONEST: Estimate lang ito, hindi exact. Formula: (5 / liq) * 100 * 2. Approximate lang.
        impact=(5/liq)*100*2 if liq>0 else 100
        if impact>5:
            return None, f"Est. Slippage {impact:.1f}% - manipis LP, estimate lang ito", 0, []
        txns=p.get("txns",{}) or {}
        m5=txns.get("m5",{}) or {}
        h1=txns.get("h1",{}) or {}
        buys=int(m5.get("buys",0) or 0)
        sells=int(m5.get("sells",0) or 0)
        vol5=float((p.get("volume",{}) or {}).get("m5",0) or 0)
        vol_h1=float((p.get("volume",{}) or {}).get("h1",0) or 0)
        vol_ok=vol5>=1500 or vol_h1>=5000
        if not vol_ok:
            return None, f"Vol 5m ${vol5:,.0f} / 1h ${vol_h1:,.0f} - need 5m 1500 or 1h 5000", 0, []
        # WASH - HONEST: Hula lang ito. Pag buys at sells halos pareho at hindi gumalaw price, POSIBLE wash, hindi sigurado.
        if buys>0 and sells>0 and abs(buys-sells)<=2 and vol5>10000:
            pc=float((p.get("priceChange",{}) or {}).get("m5",0) or 0)
            if abs(pc)<0.5:
                return None, f"POSSIBLE WASH - Buys {buys} Sells {sells} Vol ${vol5:,.0f} pero Price {pc:.2f}% lang. Hindi sigurado, pero suspicious.", 0, []
        if buys<10:
            return None, f"Buys 5m {buys} - need 10+", 0, []
        if buys<=sells:
            return None, f"Buys {buys} <= Sells {sells} - mas marami nagbebenta", 0, []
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
            warnings.append("No Website sa DexScreener")
        if not x_handle:
            warnings.append("No X Page sa DexScreener")
        return {"mc":mc,"web":web,"x":x_handle,"liq":liq,"age_min":age_min,"age_h":age_h,"vol5":vol5,"vol_h1":vol_h1,"buys":buys,"sells":sells,"warnings":warnings,"impact":impact}, "PASS", score, details
    except Exception as e:
        return None, str(e), 0, []

def check_smart(mint):
    # HONEST: GMGN free API lang. Madalas mag-403 / mag-block. Pag nag-fail, hindi ibig sabihin walang Smart, ibig sabihin hindi natin nakuha yung data.
    try:
        r=requests.get(f"https://gmgn.ai/api/v1/token_smart_money/sol/{mint}?limit=20", headers={"User-Agent":"Mozilla/5.0"}, timeout=10)
        if r.status_code!=200:
            return {"count":0,"note":"GMGN fail - HINDI NATIN ALAM kung may Smart","wallets":[]}, "SKIP", 5, ["GMGN fail - Partial +5, kasi hindi natin alam, hindi 0"]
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
            # HONEST: Yung "Smart" dito, ayon lang kay GMGN. Hindi natin na-verify kung totoo silang smart.
            if pnl30>0 and pnl90>0 and win>=55 and trades>=50:
                bought=float(w.get("bought_amount",0) or 1)
                sold=float(w.get("sold_amount",0) or 0)
                if bought>0 and (sold/bought)<0.8:
                    good.append({"addr":w.get("address","")[:6],"pnl30":pnl30,"win":win,"trades":trades})
        if len(good)<1:
            return {"count":0,"note":"No Smart ayon kay GMGN","wallets":[]}, "SKIP", 0, ["No Smart ayon kay GMGN"]
        if len(good)>10:
            good=good[:10]
        sc=20 if len(good)>=3 else 10
        return {"count":len(good),"note":f"{len(good)} Smart ayon kay GMGN","wallets":good}, "PASS", sc, [f"{len(good)} Smart (GMGN) +{sc}"]
    except Exception as e:
        return {"count":0,"note":"Smart fail","wallets":[]}, "SKIP", 5, ["Smart fail - Partial +5"]

def check_x(mint, x_handle):
    # HONEST: X API lang. Pag walang Bearer token o na-rate limit, hindi natin alam kung may KOL.
    if not X_BEARER:
        return {"kol":"No X Token - HINDI NATIN CHINE-CHECK","followers":0}, "SKIP", 0, ["No X Token - hindi chine-check"]
    try:
        headers={"Authorization":f"Bearer {X_BEARER}"}
        q=f'"{mint}" -is:retweet'
        r=requests.get(f"https://api.twitter.com/2/tweets/search/recent?query={q}&max_results=10&tweet.fields=author_id&expansions=author_id&user.fields=public_metrics,username", headers=headers, timeout=10)
        if r.status_code!=200:
            return {"kol":"X API fail","followers":0}, "SKIP", 0, [f"X API {r.status_code} - hindi natin alam"]
        d=r.json()
        users={u["id"]:u for u in d.get("includes",{}).get("users",[])}
        tweets=d.get("data",[])
        if not tweets:
            return {"kol":"No CA post sa X (last 7 days)","followers":0}, "SKIP", 0, ["CA hindi nakita sa X recent search"]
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
    if len(SEEN)>5000:
        now=time.time()
        for k in list(SEEN.keys()):
            if now-SEEN[k]>21600:
                del SEEN[k]
    last=SEEN.get(mint,0)
    if last and time.time()-last<21600:
        return
    SEEN[mint]=time.time()
    STATS["total"]+=1
    sem=get_sem()
    async with sem:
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
        total=score_rug+score_dex+score_smart+score_x
        all_det=det_rug+det_dex+det_smart+det_x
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
        emoji="✅ CONFIRMED - PUMASA SA FREE FILTERS"
        action="🔥 PUMASA SA FILTERS NATIN. Pero hindi ibig sabihin sigurado manalo. $2-$5 lang! TP1 2x kuha puhunan! Max 30 mins!"
    elif total>=60:
        emoji="👀 WATCH - MEDIUM SCORE"
        action="👀 WATCH LANG! $1-$2 lang muna. Hindi ito buy signal, watch lang."
    else:
        STATS["low_score"]+=1
        print(f"LOW SCORE {symbol} {total}/100", flush=True)
        return
    warn_txt="\n".join(dex.get("warnings",[]))
    det_txt="\n".join(all_det)
    # HONEST DISCLAIMER SA BAWAT ALERT
    alert=f"{emoji} [{source}] SCORE {total}/100\n\n{name} (${symbol})\nAge: {age_txt} (5min-168h)\nMC: ${dex['mc']:,.0f} (DexScreener FDV)\nLP: ${dex['liq']:,.0f} + {rug['lp']:.0f}% {'(UNKNOWN - PumpSwap, hindi verified)' if rug.get('lp_unknown') else '(RugCheck)'}\nTop10: {rug['top10']:.1f}% (approx, kasama pa LP)\nDev: {rug['dev']:.1f}% - Wala sa Top Holders = baka nagbenta, pero hindi sigurado\nBundles: {rug['bundles']:.1f}% (RugCheck)\nHolders: {rug['holders']} (+{growth} in 2mins)\nVol 5m ${dex['vol5']:,.0f} / 1h ${dex['vol_h1']:,.0f} Buys {dex['buys']} vs {dex['sells']}\nEst. Slippage $5: {dex['impact']:.2f}% (estimate lang)\nWebsite: {dex['web'] or 'None sa DexScreener'}\nX: {dex['x'] or 'None sa DexScreener'}\nSmart: {smart.get('count',0)} - {smart_txt or 'None / Unknown'}\nKOL: {xinfo['kol']} ({xinfo['followers']:,})\nWarnings: {warn_txt or 'None'}\n\nSCORE BREAKDOWN (Hindi ito win rate):\n{det_txt}\n\nHONEST REMINDER:\n- Score = ilan sa free filters natin yung pumasa. Hindi ito 75% chance manalo.\n- Dev Age: HINDI chine-check. Honeypot: PARTIAL lang, hindi 100% safe.\n- Scanner: TOP PAIRS lang. Hindi lahat ng coin nakikita.\n\n{action}\n\n{mint}\n\nhttps://dexscreener.com/solana/{mint}\nhttps://gmgn.ai/sol/token/{mint}\nhttps://pump.fun/coin/{mint}"
    send(alert)
    STATS["confirmed"]+=1
    print(f"PASS {symbol} SCORE {total} [{source}]", flush=True)

async def check_one_coin_manual(ca):
    # Para sa MANUAL CA CHECK - kunin yung name/symbol mula sa DexScreener
    try:
        r=requests.get(f"https://api.dexscreener.com/latest/dex/tokens/{ca}", timeout=10).json()
        pairs=r.get("pairs",[])
        if not pairs:
            send(f"Manual Check {ca}: Wala sa DexScreener")
            return
        p=pairs[0]
        name=(p.get("baseToken",{}) or {}).get("name","?")
        symbol=(p.get("baseToken",{}) or {}).get("symbol","?")
        # Tanggalin sa SEEN para ma-check ulit kahit kaka-check lang
        if ca in SEEN:
            del SEEN[ca]
        await check_one_coin(ca, name, symbol, source="MANUAL")
    except Exception as e:
        send(f"Manual Check {ca} fail: {e}")

async def age_scanner():
    # HONEST: TOP PAIRS LANG. HINDI LAHAT NG COIN.
    while True:
        try:
            print("Age Scanner (TOP PAIRS LANG, hindi lahat)...", flush=True)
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
