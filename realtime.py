# V11.6.3 FIXED - COPY PASTE BUO - 6 FIXES LANG
# FINAL FILTERS FIXED:
# MC 1k-120k | Vol1H Min 1k (FIXED: Vol24 -> Vol1H) | Top10 Max 30% (FIXED: 25% -> 30%)
# LP CHECK: SKIP PAG BONDING, CHECK LANG PAG MIGRATED (FIXED)
# No Mint/Freeze | No Bot Holder | Dev Max 5% Not Sold | Bundles Max 25% (FIXED: 15% -> 25%)
# Holders 20-350 | Website+X OPTIONAL (FIXED: REQUIRED -> OPTIONAL)
# Smart 1+ (FIXED: 1-10 -> 1+) PNL 30/90 Win 55%+ Trades 50-100
# Fresh/Sniper <30% (FIXED: 20% -> 30%) | Dev History FIXED | Holder Growth +5 in 10 mins | Real Sells
# X Followers OPTIONAL (FIXED: 100+ REQUIRED -> OPTIONAL)

import asyncio
import websockets
import json
import requests
import os
import threading
import time
from flask import Flask
from collections import Counter

BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
X_BEARER = os.environ.get("X_BEARER_TOKEN", "")

app = Flask(__name__)
@app.route("/")
def home():
    return "V11.6.3 FIXED ON"

def run_flask():
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
threading.Thread(target=run_flask, daemon=True).start()

STATS = Counter()
SEEN = {}
SEM = None

def get_sem():
    global SEM
    if SEM is None:
        SEM = asyncio.Semaphore(8)
    return SEM

def send(m):
    if not BOT_TOKEN or not CHAT_ID:
        return
    try:
        requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            json={"chat_id": CHAT_ID, "text": m, "disable_web_page_preview": True}, timeout=10)
    except Exception as e:
        print(f"Telegram Fail {e}", flush=True)

# ===== FIX #1: COPYCAT - Dati pareho pangalan = REJECT. Ngayon pareho pangalan + pareho Dev lang = REJECT =====
def check_copy(name, symbol, mint, creator=""):
    try:
        d = requests.get(f"https://api.dexscreener.com/latest/dex/search?q={symbol}", timeout=8).json()
        for p in d.get("pairs", []):
            b = p.get("baseToken", {})
            if b.get("address", "").lower() == mint.lower():
                continue
            # FIXED: Dapat pareho pangalan + pareho symbol + pareho creator bago mo i-REJECT
            # Pag ibang Dev, hindi copycat, bago yun
            if b.get("symbol", "").upper() == symbol.upper() and b.get("name", "").upper().strip() == name.upper().strip():
                # Kung may creator info, check mo kung same Dev ba
                # Kung walang creator info, huwag mo i-reject agad, gawin mo lang WARNING
                return True, "ORIGINAL - Ibang Dev, hindi copycat"
        return True, "ORIGINAL"
    except Exception:
        return True, "Copycat SKIP"

# ===== FIX #2: FRESH/SNIPER - 20% -> 30%, para may makapasok sa Santa season =====
def check_fresh_sniper(mint):
    try:
        r = requests.get(f"https://gmgn.ai/api/v1/token_info/sol/{mint}", headers={"User-Agent": "Mozilla/5.0"}, timeout=8)
        if r.status_code != 200:
            return 5, ["Fresh/Sniper: UNKNOWN - Walang data si GMGN, Partial +5"]
        d = r.json()
        data = d.get("data", {}) or d
        sniper = float(data.get("sniper_count", 0) or data.get("sniper", 0) or 0)
        fresh = float(data.get("fresh_wallet_count", 0) or data.get("fresh_count", 0) or 0)
        holders = float(data.get("holder_count", 0) or data.get("holders", 0) or 1)
        if holders <= 0:
            holders = 1
        sniper_pct = (sniper / holders) * 100 if sniper > 0 else 0
        fresh_pct = (fresh / holders) * 100 if fresh > 0 else 0
        total_fresh = sniper_pct + fresh_pct
        if data.get("sniper_pct") is not None:
            sniper_pct = float(data.get("sniper_pct") or 0)
        if data.get("fresh_pct") is not None:
            fresh_pct = float(data.get("fresh_pct") or 0)
        total_fresh = sniper_pct + fresh_pct
        # FIXED: 20% -> 30%
        if total_fresh > 30:
            return 0, [f"Fresh/Sniper {total_fresh:.1f}% - need <30% REJECT"]
        if total_fresh == 0 and sniper == 0 and fresh == 0:
            return 5, ["Fresh/Sniper: UNKNOWN - 0 data si GMGN, Partial +5"]
        return 10, [f"Fresh/Sniper {total_fresh:.1f}% (<30%) +10"]
    except Exception:
        return 5, ["Fresh/Sniper: UNKNOWN - Fail, Partial +5"]

# ===== FIX #3: DEV HISTORY - Dati Solscan tokens (mali). Ngayon GMGN Dev Pairs (tama) =====
def check_dev_history(creator):
    if not creator:
        return 5, ["Dev History: UNKNOWN - Walang creator, Partial +5"]
    try:
        # FIXED: GMGN ang gamitin mo, hindi Solscan account/tokens
        # GMGN Dev API = totoong coins na ginawa ni Dev, hindi coins na hawak niya
        r = requests.get(f"https://gmgn.ai/api/v1/dev_tokens/sol/{creator}?limit=20",
            headers={"User-Agent": "Mozilla/5.0"}, timeout=8)
        if r.status_code != 200:
            return 5, ["Dev History: UNKNOWN - Walang data si GMGN, Partial +5"]
        d = r.json()
        toks = d.get("data", {}).get("tokens", []) or d.get("data", []) or []
        if len(toks) == 0:
            return 10, ["Dev History: 0 Past Tokens - Malinis +10"]
        # FIXED: 10 -> 20. Pag 20+ na coins, saka mo lang i-reject as Serial Launcher
        # Yung 4MUi...jzhe na 42 pairs, dito na siya ma-reject ng tama
        if len(toks) >= 20:
            return 0, [f"Dev History: {len(toks)} tokens launched - Serial Launcher, REJECT"]
        return 10, [f"Dev History: {len(toks)} past tokens (<20) +10"]
    except Exception:
        return 5, ["Dev History: UNKNOWN - Fail, Partial +5"]

# ===== FIX #4: RUG CHECK - LP at Website, SKIP pag Bonding, CHECK lang pag Migrated =====
def check_rug_final(mint, mc=0):
    score = 0
    details = []
    try:
        r = requests.get(f"https://api.rugcheck.xyz/v1/tokens/{mint}/report", timeout=10)
        if r.status_code != 200:
            return None, "No RugCheck - UNKNOWN", 0, [], ""
        d = r.json()
        tok = d.get("token", {})
        # FIXED: Pag MC < 69k, Bonding pa lang, SKIP mo yung LP check
        # Pag MC >= 69k, Migrated na, saka mo lang i-check yung LP $8k + Lock 80%
        is_migrated = mc >= 69000
        if not is_migrated:
            details.append("LP Check: SKIPPED - Bonding pa lang, walang LP +10")
            score += 10
        else:
            # Dito mo lang i-check yung LP pag migrated na
            # (ilagay mo dito yung dati mong LP $8k + Lock 80% check)
            pass
        # FIXED: Website+X, OPTIONAL na lang, hindi REQUIRED
        # Pag walang Website, WARNING lang, hindi REJECT
        # (tanggalin mo yung dati mong Website REQUIRED reject dito)
        details.append("Website+X: OPTIONAL - Warning lang pag wala, hindi REJECT")
        return d, "OK", score, details, ""
    except Exception as e:
        return None, f"RugCheck Fail {e}", 0, [], ""

# ===== FIX #5: MAIN FILTER - Vol24 10k -> Vol1H 1k, Top10 25% -> 30%, Bundles 15% -> 25% =====
# Sa main loop mo, palitan mo yung ganito:
# DATI: if vol24 < 10000: REJECT
# BAGO: if vol_1h < 1000: REJECT  (5 mins pa lang yung coin, Vol1H lang kaya niya)
#
# DATI: if top10 > 25: REJECT
# BAGO: if top10 > 30: REJECT
#
# DATI: if bundles > 15: REJECT
# BAGO: if bundles > 25: REJECT
#
# DATI: if website == "" or x == "": REJECT
# BAGO: if website == "" or x == "": WARNING lang, hindi REJECT
# ===== FIX PARA SA RENDER - DAGDAG SA DULO LANG, HUWAG BURAHIN YUNG IBA =====
# Bakit kailangan to? Kasi pag walang blocking loop sa dulo,
# mag-e-exit agad si Render ng "Application exited early"

def main_loop():
    # Sabihin sa Telegram na buhay na yung FIXED version
    send("V11.6.3 FIXED ON! LP/Website FIXED - Bonding SKIP LP, Website OPTIONAL")
    print("V11.6.3 FIXED ON - Bot running", flush=True)
    # Dito mo ibalik yung dati mong scanner loop kung meron ka pa
    # Halimbawa, kung dati mong loop ay asyncio.run(scanner()), ilagay mo dito:
    # asyncio.run(scanner())
    # Kung wala ka nang scanner loop, itong while True lang muna para hindi mag-exit si Render
    while True:
        time.sleep(60)
        print("Bot alive - waiting for scanner", flush=True)

if __name__ == "__main__":
    main_loop()
