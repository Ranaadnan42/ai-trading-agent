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


def _web_search(q, max_tokens, timeout=60):
    """Ask an AI that can search the web: Gemini with Google Search first, then Groq compound. '' if none works."""
    key = os.getenv("GEMINI_API_KEY")
    for model in ("gemini-3.5-flash", "gemini-flash-lite-latest") if key else ():
        try:
            r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                              headers={"x-goog-api-key": key}, timeout=timeout,
                              json={"contents": [{"role": "user", "parts": [{"text": q}]}],
                                    "tools": [{"google_search": {}}]})
            if r.status_code >= 400:
                raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
            c = r.json()["candidates"][0]
            txt = "".join(p.get("text", "") for p in c["content"]["parts"]).strip()
            # without real search results the model would be making "today's news" up
            if txt and (c.get("groundingMetadata") or {}).get("groundingChunks"):
                print("web research ok:", model)
                return txt
            print("research: no search results from", model)
        except Exception as e:
            print("research failed", model, str(e)[:250])
    key = os.getenv("GROQ_API_KEY")
    for model in ("groq/compound", "groq/compound-mini") if key else ():
        try:
            r = requests.post("https://api.groq.com/openai/v1/chat/completions", timeout=timeout,
                              headers={"Authorization": f"Bearer {key}"},
                              json={"model": model, "temperature": 0.2, "max_tokens": max_tokens,
                                    "messages": [{"role": "user", "content": q}]})
            if r.status_code >= 400:
                raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
            txt = (r.json()["choices"][0]["message"].get("content") or "").strip()
            if txt:
                print("web research ok:", model)
                return txt
        except Exception as e:
            print("research failed", model, str(e)[:250])
    return ""


RESEARCH_FILE = os.path.join(config.DATA_DIR, "research.json")


def market_research(max_age_h=3):
    """Deep search: live web research on what drives gold today (Groq compound = web search). Cached ~3h."""
    try:
        old = json.load(open(RESEARCH_FILE))
        if datetime.now(timezone.utc) - datetime.fromisoformat(old["at"]) < timedelta(hours=max_age_h):
            return old["text"]
    except Exception:
        pass
    q = ("Search the web now. For gold (XAUUSD) give in max 120 words: current price area, today's main drivers "
         "(USD/DXY, US yields, Fed expectations, geopolitics, central bank buying), key support/resistance levels "
         "analysts watch, and the overall bias (bullish/bearish/neutral) with the date of the info. Facts only.")
    txt = _web_search(q, 700)
    if txt:
        with open(RESEARCH_FILE, "w", encoding="utf-8") as f:
            json.dump({"at": datetime.now(timezone.utc).isoformat(), "text": txt[:1200]}, f)
        return txt[:1200]
    return "not available"


WEB_STRATS = os.path.join(config.DATA_DIR, "web_strategies.md")


def strategy_research():
    """Nightly: learn gold strategies from the web (Google-style search via Groq compound) -> data/web_strategies.md."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    q = (f"Today is {today}. Search the web (trading education sites, prop-firm blogs, TradingView ideas, YouTube "
         "summaries, research) for gold XAUUSD intraday and swing strategies that traders say work in the CURRENT "
         "market. Give 5 concrete, rule-based strategies, each: name | market condition it needs (trend/range/news) | "
         "exact entry trigger (timeframe, candle/indicator/level) | stop-loss rule | take-profit rule | when it fails. "
         "Skip hype, signals selling and martingale/grid. Max 350 words.")
    txt = _web_search(q, 1200, timeout=90)
    if txt:
        with open(WEB_STRATS, "w", encoding="utf-8") as f:
            f.write(f"# Strategies learned from the web ({today})\n\n{txt[:3000]}\n")
        return txt[:3000]
    return ""


def web_strategies():
    try:
        return open(WEB_STRATS, encoding="utf-8").read()[:2500]
    except Exception:
        return "none yet"
