import os
import time
import threading
from datetime import datetime, timezone
import requests
from flask import Flask

# ============================================================
# CONFIG (via environment variables)
# ============================================================
MADEONSOL_KEY = os.getenv("MADEONSOL_API_KEY", "")
BITQUERY_KEY = os.getenv("BITQUERY_API_KEY", "")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

MIN_PROGRESS = float(os.getenv("MIN_PROGRESS", "90"))
MIN_VELOCITY = float(os.getenv("MIN_VELOCITY", "0.5"))
ALERT_COOLDOWN_MIN = int(os.getenv("ALERT_COOLDOWN_MIN", "30"))
POLL_SECONDS = int(os.getenv("POLL_SECONDS", "45"))

# State for deduplication at acceleration tracking
_alerted = {}          # mint -> last alert timestamp
_last_velocity = {}    # mint -> previous velocity
_last_progress = {}    # mint -> previous progress

# ============================================================
# TELEGRAM
# ============================================================
def send_telegram(text: str):
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        print("[WARN] Telegram not configured, skipping alert")
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    try:
        r = requests.post(url, json=payload, timeout=15)
        if r.status_code != 200:
            print(f"[TG ERROR] {r.status_code}: {r.text[:200]}")
    except Exception as e:
        print(f"[TG EXC] {e}")


# ============================================================
# MADEONSOL: almost bonded candidates
# ============================================================
def fetch_almost_bonded():
    """
    Returns list of pre-bond pump.fun tokens near graduation,
    ranked by velocity. PRO/ULTRA keyed.
    Fields: progress_pct, velocity_pct_per_min, eta_minutes,
    stalled, market_cap_usd, liquidity_usd, deployer_tier, age_minutes.
    """
    if not MADEONSOL_KEY:
        print("[WARN] MADEONSOL_API_KEY not set")
        return []

    url = "https://madeonsol.com/api/v1/almost_bonded"
    params = {
        "min_progress": MIN_PROGRESS,
        "min_velocity_pct_per_min": MIN_VELOCITY,
        "deployer_tier": "elite",   # mas mahigpit; pwede "good" kung kulang
        "sort": "velocity_desc",
        "limit": 50,
    }
    headers = {"Authorization": f"Bearer {MADEONSOL_KEY}"}
    try:
        r = requests.get(url, params=params, headers=headers, timeout=20)
        r.raise_for_status()
        data = r.json()
        # expected: {"tokens": [...], ...}
        return data.get("tokens", data if isinstance(data, list) else [])
    except Exception as e:
        print(f"[MADEONSOL almost_bonded ERROR] {e}")
        return []


def fetch_token_flow(mint: str):
    """
    MadeOnSol token_flow: unique buyers/sellers, buy/sell SOL,
    net SOL, trades per wallet. PRO+ keyed.
    """
    if not MADEONSOL_KEY:
        return {}
    url = f"https://madeonsol.com/api/v1/tokens/{mint}/flow"
    params = {"window": "1h"}
    headers = {"Authorization": f"Bearer {MADEONSOL_KEY}"}
    try:
        r = requests.get(url, params=params, headers=headers, timeout=15)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        print(f"[MADEONSOL flow ERROR {mint[:8]}] {e}")
        return {}


# ============================================================
# BITQUERY: safety checks (Mayhem, creator buy, sniper/bundle)
# ============================================================
BITQUERY_GRAPHQL = """
query TokenSafety($mint: String!) {
  Solana {
    Transfers(
      where: {
        Transfer: {
          Currency: { MintAddress: { is: $mint } }
        }
      }
      limit: { count: 1 }
      orderBy: { descending: Block_Slot }
    ) {
      Transfer {
        Currency { MintAddress Symbol Name }
      }
    }
    Instructions(
      where: {
        Instruction: {
          Program: { Address: { is: "6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P" } }
          Accounts: { includes: { Address: { is: $mint } } }
        }
      }
      limit: { count: 1 }
    ) {
      Instruction {
        Program { Name }
        Accounts { Address }
      }
    }
  }
}
"""

def bitquery_safety(mint: str):
    """
    Bitquery GraphQL safety check.
    NOTE: The exact Mayhem/creator buy fields are embedded in the
    Pump.fun instruction data. This simplified query detects whether
    the token exists and is a Pump.fun token. For production you should
    use Bitquery's dedicated Pump.fun safety template from their docs.
    """
    if not BITQUERY_KEY:
        print("[WARN] BITQUERY_API_KEY not set, skipping safety")
        return {}

    url = "https://streaming.bitquery.io/graphql"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {BITQUERY_KEY}",
    }
    payload = {
        "query": BITQUERY_GRAPHQL,
        "variables": {"mint": mint},
    }
    try:
        r = requests.post(url, json=payload, headers=headers, timeout=20)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        print(f"[BITQUERY ERROR {mint[:8]}] {e}")
        return {}


def bitquery_safety_check(mint: str):
    """
    High-level safety check. We treat presence of a Pump.fun instruction
    as 'tracked'. For full Mayhem/sniper flags, use Bitquery's
    Pump.fun Token Sniffer template or Apify bundle checker.
    Returns dict with basic flags.
    """
    data = bitquery_safety(mint)
    result = {"is_pumpfun": False, "mayhem": None, "creator_buy": None}
    try:
        instructions = data.get("data", {}).get("Solana", {}).get("Instructions", [])
        if instructions:
            result["is_pumpfun"] = True
    except Exception:
        pass
    return result


# ============================================================
# FILTER LOGIC (cheat code formula)
# ============================================================
def is_accelerating(mint: str, progress: float, velocity: float) -> bool:
    """
    Acceleration = progress at or above threshold AND velocity increasing
    compared to the previous poll for the same mint.
    """
    prev_v = _last_velocity.get(mint)
    prev_p = _last_progress.get(mint)

    _last_velocity[mint] = velocity
    _last_progress[mint] = progress

    if prev_v is None:
        # first time seeing this mint: require velocity already above threshold
        return velocity >= MIN_VELOCITY

    velocity_up = velocity > prev_v
    progress_up = progress >= prev_p
    return velocity_up and progress_up and velocity >= MIN_VELOCITY


def organic_buyers(flow: dict) -> bool:
    """
    Organic = maraming unique buyers, net positive SOL, at hindi
    sobrang concentrated sa iilang trades per wallet.
    """
    if not flow:
        return False
    unique_buyers = flow.get("unique_buyers", 0)
    net_sol = flow.get("net_sol", 0)
    trades_per_wallet = flow.get("trades_per_wallet", 0)
    buy_count = flow.get("buy_count", 0)

    # Heuristics (adjust based on your risk appetite)
    if unique_buyers < 15:
        return False
    if net_sol <= 0:
        return False
    if buy_count < 20:
        return False
    # Kung sobrang dami ng trades per wallet, baka wash/bot
    if trades_per_wallet > 5:
        return False
    return True


def passes_filter(token: dict) -> tuple[bool, str]:
    """
    token = dict from MadeOnSol almost_bonded.
    Returns (passed, reason_string).
    """
    mint = token.get("mint") or token.get("address")
    if not mint:
        return False, "no mint"

    progress = float(token.get("progress_pct", 0))
    velocity = float(token.get("velocity_pct_per_min", 0))
    stalled = bool(token.get("stalled", False))
    age_min = float(token.get("age_minutes", 9999))

    # 1) almost bonded
    if progress < MIN_PROGRESS:
        return False, f"progress {progress:.1f}% < {MIN_PROGRESS}%"

    # 2) stalled = huwag
    if stalled:
        return False, "stalled"

    # 3) accelerating velocity
    if not is_accelerating(mint, progress, velocity):
        return False, f"not accelerating (v={velocity:.2f})"

    # 4) organic unique buyers
    flow = fetch_token_flow(mint)
    if not organic_buyers(flow):
        return False, (
            f"buyers not organic: unique={flow.get('unique_buyers')}, "
            f"net_sol={flow.get('net_sol')}"
        )

    # 5) safety: Mayhem / sniper / bundle (Bitquery basic check)
    safety = bitquery_safety_check(mint)
    if not safety.get("is_pumpfun"):
        return False, "not a pump.fun token or untracked"

    # For full Mayhem/sniper flags, integrate Apify bundle checker
    # or Bitquery's Pump.fun safety template here.

    # 6) creator buy (placeholder: kung may field sa almost_bonded)
    creator_buy = token.get("creator_buy", None)
    if creator_buy is False:
        return False, "no creator buy"

    return True, "PASS"


# ============================================================
# MAIN LOOP
# ============================================================
def run_filter_loop():
    print("[INFO] Filter loop started")
    while True:
        try:
            candidates = fetch_almost_bonded()
            print(f"[POLL] {len(candidates)} almost-bonded candidates")

            for token in candidates:
                mint = token.get("mint") or token.get("address", "?")
                passed, reason = passes_filter(token)

                if not passed:
                    # print(f"[SKIP] {mint[:8]} {reason}")  # uncomment for debug
                    continue

                # dedupe: huwag i-alert ang parehong mint within cooldown
                last = _alerted.get(mint)
                now = time.time()
                if last and (now - last) < ALERT_COOLDOWN_MIN * 60:
                    continue

                _alerted[mint] = now

                msg = (
                    "🚨 <b>BONDING CURVE FILTER PASS</b>\n\n"
                    f"<b>Mint:</b> <code>{mint}</code>\n"
                    f"<b>Progress:</b> {token.get('progress_pct', 0):.1f}%\n"
                    f"<b>Velocity:</b> {token.get('velocity_pct_per_min', 0):.2f}%/min\n"
                    f"<b>MC:</b> ${token.get('market_cap_usd', 0):,.0f}\n"
                    f"<b>Liquidity:</b> ${token.get('liquidity_usd', 0):,.0f}\n"
                    f"<b>Deployer tier:</b> {token.get('deployer_tier', '?')}\n"
                    f"<b>Age:</b> {token.get('age_minutes', 0):.0f} min\n"
                    f"<b>Reason:</b> {reason}\n\n"
                    f"<i>Filter lang ito—hindi guarantee ng $1M MC. DYOR.</i>"
                )
                send_telegram(msg)
                print(f"[ALERT] {mint[:8]} passed")

        except Exception as e:
            print(f"[LOOP ERROR] {e}")

        time.sleep(POLL_SECONDS)


# ============================================================
# FLASK KEEP-ALIVE (for Render Web Service)
# ============================================================
app = Flask(__name__)

@app.route("/")
def home():
    return "Solana bonding curve filter is running."


if __name__ == "__main__":
    # Start filter in background thread
    t = threading.Thread(target=run_filter_loop, daemon=True)
    t.start()
    # Flask keeps Render Web Service alive
    port = int(os.getenv("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)
