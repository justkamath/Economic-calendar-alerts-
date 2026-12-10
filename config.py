"""
All settings live here. main.py contains logic only.

Secrets (never commit these):
    TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
  - Local:   put them in a .env file (git-ignored)
  - Prod:    put them in .env.production (git-ignored) or, on GitHub
             Actions, in repo Settings -> Secrets and variables -> Actions

Real environment variables always win over values in .env files.
"""
import os
from datetime import timezone
from pathlib import Path
from zoneinfo import ZoneInfo

BASE_DIR = Path(__file__).resolve().parent


def _load_env_file(path):
    """Minimal .env loader (no extra dependency). Does not override real env vars."""
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


# Production file first so its values take precedence over .env
if os.environ.get("APP_ENV", "").lower() == "production":
    _load_env_file(BASE_DIR / ".env.production")
_load_env_file(BASE_DIR / ".env")


# ---------- Data source ----------
# One or more feeds, comma-separated. Each feed covers one calendar week, so
# "this week" + "next week" gives roughly two weeks of lookahead.
API_URLS = tuple(
    u.strip() for u in os.environ.get(
        "CALENDAR_API_URLS",
        "https://nfs.faireconomy.media/ff_calendar_thisweek.json,"
        "https://nfs.faireconomy.media/ff_calendar_nextweek.json",
    ).split(",") if u.strip()
)
USER_AGENT = "EconomicCalendarAlerts/1.0"
SOURCE_NAME = "Forex Factory"
FETCH_RETRIES = 3
FETCH_TIMEOUT = 30

# ---------- Telegram ----------
TELEGRAM_API_BASE = "https://api.telegram.org"
TELEGRAM_TIMEOUT = 20
SEND_DELAY_SECONDS = 0.1

# ---------- Secrets (from environment only) ----------
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")


# ---------- Runtime flags ----------
RESEND_DETECTION = os.environ.get("RESEND_DETECTION", "false").lower() == "true"

# ---------- Time ----------
UTC = timezone.utc
DISPLAY_TZ = ZoneInfo(os.environ.get("DISPLAY_TIMEZONE", "Asia/Kolkata"))
DISPLAY_TZ_LABEL = "IST"
TIME_FORMAT = "%d-%m-%Y %I:%M %p"

# ---------- Impact levels (most important first) ----------
# Rank decides sort order and the minimum-level filter.
IMPACT_RANK = {"high": 3, "medium": 2, "low": 1, "holiday": 0}
IMPACT_STYLE = {  # emoji, label shown in the alert heading
    "high": ("🔴", "HIGH"),
    "medium": ("🟠", "MEDIUM"),
    "low": ("🟡", "LOW"),
    "holiday": ("⚪", "HOLIDAY"),
}
# Lowest level to alert on: high | medium | low | holiday ("low" = all events
# except holidays, "holiday" = literally everything). Default keeps old behaviour.
_min = os.environ.get("ALERT_MIN_IMPACT", "high").strip().lower()
ALERT_MIN_IMPACT = _min if _min in IMPACT_RANK else "high"

# ---------- Alert logic ----------
HORIZON_DAYS = 31  # upper limit; the feeds themselves decide how far ahead we see
# Minutes-before-event windows (wide so late cron runs still catch them)
ONE_HOUR_WINDOW = (35, 65)    # exclusive low, inclusive high
THIRTY_MIN_WINDOW = (0, 35)

# ---------- State ----------
STATE_FILE = str(BASE_DIR / "sent_alerts.json")
KEEP_DAYS = 7

# ---------- Daily summary ----------
# One message per day listing that day's events, sent at SUMMARY_HOUR (local
# time in DISPLAY_TIMEZONE) or on the first run after it.
SUMMARY_ENABLED = os.environ.get("SUMMARY_ENABLED", "true").strip().lower() == "true"
try:
    SUMMARY_HOUR = min(23, max(0, int(os.environ.get("SUMMARY_HOUR", "0"))))
except ValueError:
    SUMMARY_HOUR = 0                 # 12 am: the summary then holds every event of the day, even 12:30 am ones



def summary_at_text():
    """The summary hour as people read it: 12 am, 8 am, 1 pm."""
    hour = SUMMARY_HOUR
    return f"{hour % 12 or 12} {'am' if hour < 12 else 'pm'}"


# Lowest level in the summary: all | holiday | low | medium | high
# ("all" also includes events that have no impact label, shown as N/A).
_smin = os.environ.get("SUMMARY_MIN_IMPACT", "all").strip().lower()
SUMMARY_MIN_IMPACT = _smin if (_smin in IMPACT_RANK or _smin == "all") else "all"
# Manual "resend summary" from the workflow: send today's summary again now,
# even if it was already sent or it is before SUMMARY_HOUR.
RESEND_SUMMARY = os.environ.get("RESEND_SUMMARY", "false").strip().lower() == "true"


# ---------- How much we STORE vs how much we ALERT ----------
def _whole(name, default, low, high):
    try:
        value = int(os.environ.get(name, "").strip() or default)
    except ValueError:
        value = default
    return max(low, min(high, value))


STORE_AHEAD_DAYS = _whole("STORE_AHEAD_DAYS", 90, 7, 365)   # fetch + save this far ahead
DB_KEEP_DAYS = _whole("DB_KEEP_DAYS", 365, 14, 730)         # keep history this long
ALERT_WEEKS = _whole("ALERT_WEEKS", 1, 1, 2)                # alert window: 1 or 2 weeks
HORIZON_DAYS = 7 * ALERT_WEEKS                              # alerts and summary only look this far


def _csv(name, default):
    return [p.strip() for p in os.environ.get(name, default).split(",") if p.strip()]


USE_DATABASE = False
DATABASE_URL = "sqlite:///" + str(BASE_DIR / "data" / "calendar.db")
CALENDAR_SOURCES = _csv("CALENDAR_SOURCES", "forex_factory")
SOURCE_PRIORITY = _csv("SOURCE_PRIORITY", "forex_factory,trading_economics,fmp,finnhub")


# ---------- How much we STORE vs how much we ALERT ----------
def _whole(name, default, low, high):
    try:
        value = int(os.environ.get(name, "").strip() or default)
    except ValueError:
        value = default
    return max(low, min(high, value))


STORE_AHEAD_DAYS = _whole("STORE_AHEAD_DAYS", 90, 7, 365)   # fetch + save this far ahead
DB_KEEP_DAYS = _whole("DB_KEEP_DAYS", 365, 14, 730)         # keep history this long
ALERT_WEEKS = _whole("ALERT_WEEKS", 1, 1, 2)                # alert window: 1 or 2 weeks
HORIZON_DAYS = 7 * ALERT_WEEKS                              # alerts and summary only look this far


# ---------- Subscribers (each person picks their own level and currencies) ----------
# Turn on by adding a SUBSCRIBERS_KEY secret (any long random text, 24+ characters).
# The list is saved ENCRYPTED in subscribers.enc, so it is safe in a public repo.
SUBSCRIBERS_KEY = os.environ.get("SUBSCRIBERS_KEY", "").strip()
SUBSCRIBERS_FILE = str(BASE_DIR / "subscribers.enc")
MAX_SUBSCRIBERS = _whole("MAX_SUBSCRIBERS", 200, 1, 5000)
SIGNUP_CODE = os.environ.get("SIGNUP_CODE", "").strip()   # optional: makes the bot invite-only
