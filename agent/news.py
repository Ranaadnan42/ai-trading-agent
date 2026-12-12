"""High-impact USD news filter (NFP, CPI, FOMC...). Free weekly calendar feed."""
import json
import os
from datetime import datetime, timedelta, timezone

import requests

from . import config

FEED = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"


def upcoming_events():
    try:
        data = requests.get(FEED, timeout=20, headers={"User-Agent": "Mozilla/5.0"}).json()
    except Exception as e:
        print("news feed unavailable:", e)
        return None
    out = []
    for ev in data:
        if ev.get("country") != "USD" or ev.get("impact") != "High":
            continue
        try:
            t = datetime.fromisoformat(ev["date"]).astimezone(timezone.utc)
        except Exception:
            continue
        out.append({"title": ev.get("title"), "time": t})
    return out


def news_status(now=None):
    """Returns (blocked: bool, text for the AI)."""
    now = now or datetime.now(timezone.utc)
    evs = upcoming_events()
    if evs is None:
        return False, "News calendar unavailable - be extra careful."
    win = timedelta(minutes=config.NEWS_BLOCK_MINUTES)
    blocking = [e for e in evs if abs(e["time"] - now) <= win]
    soon = [e for e in evs if timedelta(0) < e["time"] - now <= timedelta(hours=24)]
    txt = "; ".join(f"{e['title']} at {e['time']:%a %H:%M} UTC" for e in soon) or "No high-impact USD news in next 24h."
    if blocking:
        return True, "BLOCKED by news: " + ", ".join(e["title"] for e in blocking)
    return False, txt


RESEARCH_FILE = os.path.join(config.DATA_DIR, "research.json")


def market_research(max_age_h=3):
    """Deep search: live web research on what drives gold today (Groq compound = web search). Cached ~3h."""
    try:
        old = json.load(open(RESEARCH_FILE))
        if datetime.now(timezone.utc) - datetime.fromisoformat(old["at"]) < timedelta(hours=max_age_h):
            return old["text"]
    except Exception:
        pass
    key = os.getenv("GROQ_API_KEY")
    if not key:
        return "not available"
    q = ("Search the web now. For gold (XAUUSD) give in max 120 words: current price area, today's main drivers "
         "(USD/DXY, US yields, Fed expectations, geopolitics, central bank buying), key support/resistance levels "
         "analysts watch, and the overall bias (bullish/bearish/neutral) with the date of the info. Facts only.")
    for model in ("groq/compound", "groq/compound-mini"):
        try:
            r = requests.post("https://api.groq.com/openai/v1/chat/completions", timeout=60,
                              headers={"Authorization": f"Bearer {key}"},
                              json={"model": model, "temperature": 0.2, "max_tokens": 700,
                                    "messages": [{"role": "user", "content": q}]})
            txt = (r.json()["choices"][0]["message"].get("content") or "").strip()
            if txt:
                json.dump({"at": datetime.now(timezone.utc).isoformat(), "text": txt[:1500]}, open(RESEARCH_FILE, "w"))
                return txt[:1500]
        except Exception as e:
            print("research failed", model, e)
    return "not available"
