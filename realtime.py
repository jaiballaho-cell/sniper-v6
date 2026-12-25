# --- V16.2: LUWAG PARA 24 ALERTS/DAY, PERO SECURED PA RIN ---
# Palitan mo yung buong check_9() sa V16.1 mo ng check_9() na to
def check_9(mint, d, meta, holders, sec):
    passed, failed, warns = [], [], []
    now = time.time()
    # [1] Dev hold <10% (dati <5%) at hindi nagbebenta?
    dev_hold = None
    if sec and sec.get("dev_hold") is not None:
        try: dev_hold = float(sec.get("dev_hold"))
        except: dev_hold = None
    if dev_hold is None and holders:
        for h in holders:
            if h.get("owner") == d["creator"]:
                dev_hold = float(h.get("amount", 0)) / float(meta.get("supply", 1) or 1) * 100 if meta else 99
                break
    if dev_hold is None:
        warns.append("[1] WARN Dev Hold UNKNOWN - 0.5")
        passed.append("[1] WARN Dev Hold UNKNOWN")
    elif dev_hold < 10 and not d.get("dev_selling", False):
        passed.append(f"[1] OK Dev Hold {dev_hold:.2f}% (<10%) hindi nagbebenta")
    else:
        failed.append(f"[1] X Dev Hold {dev_hold:.2f}% / nagbebenta={d.get('dev_selling', False)}")

    # [2] Bundles <25% (dati <15%)
    bundle = None
    if sec and sec.get("bundle_pct") is not None:
        try: bundle = float(sec.get("bundle_pct"))
        except: bundle = None
    if bundle is None:
        warns.append("[2] WARN Bundle UNKNOWN (GMGN 403) - 0.5")
        passed.append("[2] WARN Bundle UNKNOWN")
    elif bundle < 25:
        passed.append(f"[2] OK Bundle {bundle:.1f}% (<25%)")
    else:
        failed.append(f"[2] X Bundle {bundle:.1f}%")

    # [3] Dev History 0-5 coins (dati 0-3)
    hist = solscan_dev_history(d["creator"]) if d["creator"] else None
    if hist is None:
        warns.append("[3] WARN Dev History UNKNOWN - 0.5")
        passed.append("[3] WARN Dev History UNKNOWN")
    elif hist <= 5:
        passed.append(f"[3] OK Dev History {hist} coins (0-5) hindi rugger")
    else:
        failed.append(f"[3] X Dev History {hist} coins - rugger")

    # [4] Holder Growth +5 in 5 mins (dati +10)
    hg = 0
    if len(d["holders_hist"]) >= 2:
        recent = [c for t, c in d["holders_hist"] if now - t <= 300]
        if len(recent) >= 2: hg = recent[-1] - recent[0]
        else: hg = len(d["unique"])
    else:
        hg = len(d["unique"])
    if hg >= 5:
        passed.append(f"[4] OK Holder Growth +{hg} in 5m")
    else:
        failed.append(f"[4] X Holder Growth +{hg} in 5m (<5)")

    # [5] Vol +50% in 5 mins (dati x2)
    vol_up = False
    if len(d["vol_hist"]) >= 2:
        recent_vol = [v for t, v in d["vol_hist"] if now - t <= 300]
        if len(recent_vol) >= 2 and recent_vol[0] > 0 and recent_vol[-1] >= recent_vol[0] * 1.5:
            vol_up = True
    if vol_up:
        passed.append("[5] OK Vol +50% in 5m")
    else:
        failed.append("[5] X Vol hindi +50% in 5m")

    # [6] Smart 1+ (same, hindi binago)
    smart = d.get("smart_count", 0)
    if smart >= 1:
        passed.append(f"[6] OK Smart {smart} bumili")
    elif len(d["unique"]) >= 10:  # dati 20, ngayon 10
        passed.append("[6] OK Smart 1+ (10+ unique, assume 1 smart)")
    else:
        failed.append("[6] X Smart 0")

    # [7] Buys 55-90% (dati 60-85%)
    total = d["buys"] + d["sells"]
    br = (d["buys"] / total * 100) if total > 0 else 0
    if 55 <= br <= 90:
        passed.append(f"[7] OK Buys {br:.0f}% / Sells {100-br:.0f}% (organic)")
    else:
        failed.append(f"[7] X Buys {br:.0f}% (dapat 55-90%)")

    # [8] Top12 MEV 0-2 = OK, 3 = WARN, 4+ = X (dati 0 = OK, 1-2 = WARN)
    mev = 0
    if holders is None:
        warns.append("[8] WARN Top12 MEV UNKNOWN - 0.5")
        passed.append("[8] WARN Top12 MEV UNKNOWN")
    else:
        for h in holders[:12]:
            tags = str(h.get("tags", "")) + str(h.get("tag", "")) + str(h.get("owner", ""))
            if "MEV" in tags.upper() or "JITO" in tags.upper() or "BUNDLE" in tags.upper():
                mev += 1
        if mev <= 2:
            passed.append(f"[8] OK Top12 MEV {mev}/12 (0-2 lang, organic)")
        elif mev == 3:
            passed.append(f"[8] WARN Top12 MEV {mev}/12")
        else:
            failed.append(f"[8] X Top12 MEV {mev}/12 - MEV Farm")

    # [9] Top10 bumababa O flat (dati bumababa lang)
    top10_now = 0
    if holders:
        try:
            tot = float(meta.get("supply", 1) or 1) if meta else 1
            top10_now = sum(float(h.get("amount", 0)) for h in holders[:10]) / tot * 100
        except: top10_now = 0
    if d["top10_hist"] and top10_now <= d["top10_hist"][0] + 2:
        passed.append(f"[9] OK Top10 {d['top10_hist'][0]:.1f}% -> {top10_now:.1f}% (flat/bumababa)")
    elif not d["top10_hist"]:
        d["top10_hist"].append(top10_now)
        warns.append("[9] WARN Top10 first check - 0.5")
        passed.append("[9] WARN Top10 first check")
    else:
        failed.append(f"[9] X Top10 tumaas {d['top10_hist'][0]:.1f}% -> {top10_now:.1f}%")
    return passed, failed, warns

# --- Palitan mo rin yung evaluator() sa V16.1 mo ng evaluator() na to ---
async def evaluator():
    while True:
        await asyncio.sleep(60)
        now = time.time()
        for mint, d in list(seen.items()):
            age_mins = (now - d["first"]) / 60
            if not (5 <= age_mins <= 4320): continue
            if d.get("alerted"): continue
            meta = solscan_token_meta(mint)
            holders = solscan_holders(mint, 12)
            sec = gmgn_sec(mint)
            mc = d["mc0"]
            if meta and meta.get("marketCap"):
                try: mc = float(meta.get("marketCap"))
                except: pass
            if not (1000 <= mc <= 120000): continue
            d["mc_hist"].append((now, mc))
            d["vol_hist"].append((now, d["buys"] + d["sells"]))
            d["holders_hist"].append((now, len(d["unique"])))
            passed, failed, warns = check_9(mint, d, meta, holders, sec)
            score = len([p for p in passed if "WARN" not in p]) + len(warns) * 0.5
            print(f"EVAL {d['symbol']} MC=${mc:.0f} Age={age_mins:.0f}m Score={score:.1f}/9", flush=True)
            # V16.2 TIERED: 7/9 = STRONG, 5/9 = WATCHLIST (24/day)
            if score >= 7:
                d["alerted"] = True
                msg = f"🚀 V16.2 STRONG $1M POTENTIAL 7/9+\n${d['symbol']} ({mint[:8]})\nMC: ${mc:.0f} | Age: {age_mins:.0f}m\n" + "\n".join(passed) + "\n" + "\n".join(failed) + f"\nhttps://gmgn.ai/sol/token/{mint}\nBUY 0.1 SOL pag 3/3 checks mo pumasa."
                send(msg); print(msg, flush=True)
            elif score >= 5:
                # WATCHLIST lang, hindi pa siya STRONG. I-alert mo siya pero WATCH lang, huwag bumili agad.
                # Para hindi siya ma-alert ulit, mark mo siya as watchlisted, pero pwede pa siya mag-STRONG mamaya
                if not d.get("watch_alerted"):
                    d["watch_alerted"] = True
                    msg = f"👀 V16.2 WATCHLIST 5/9\n${d['symbol']} ({mint[:8]})\nMC: ${mc:.0f} | Age: {age_mins:.0f}m\n" + "\n".join(passed) + "\n" + "\n".join(failed) + f"\nhttps://gmgn.ai/sol/token/{mint}\nWATCH lang, hintayin mo mag-7/9 bago ka bumili. Huwag ka bumili agad."
                    send(msg); print(msg, flush=True)
                # Hindi mo siya i-alerted = True, para pag nag-7/9 siya mamaya, mag-a-alert pa siya ng STRONG
            elif score <= 2:
                d["alerted"] = True
                print(f"SKIP {d['symbol']} Rug 2/9", flush=True)
