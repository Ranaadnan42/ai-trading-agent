"""Locked settings. The agent can learn lessons, but it can NEVER change these."""
import os


def _f(name, default):
    try:
        return float(os.getenv(name, default))
    except ValueError:
        return float(default)


# paper = virtual money on real prices | mt5 = Exness MT5 directly | metaapi = via MetaApi
MODE = os.getenv("MODE", "paper").strip().lower()
SYMBOL = os.getenv("SYMBOL", "XAUUSD")          # Exness standard demo may need "XAUUSDm"
PAPER_DATA_TICKER = os.getenv("PAPER_DATA_TICKER", "GC=F")  # Yahoo gold futures for paper mode
CONTRACT_SIZE = _f("CONTRACT_SIZE", 100)          # 1 lot gold = 100 oz -> $100 per $1 move

# ---- Risk rules (hard-locked) ----
RISK_PCT = min(_f("RISK_PCT", 1.0), 2.0)          # % of balance risked per trade, never above 2
# Smallest lot (0.01 gold = $1 per $1 move) can exceed RISK_PCT on a small account; allow it up to this cap.
MIN_LOT_MAX_RISK_PCT = min(_f("MIN_LOT_MAX_RISK_PCT", 3.0), 3.0)   # was 5%: one trade lost ~$49 (3x the others)
MAX_DAILY_LOSS_PCT = 3.0                          # stop trading for the day after -3%
MAX_TRADES_PER_DAY = 3
DAILY_TRADE_TARGET = 2                            # owner: aim for 2 trades a day (learn mode)
MAX_OPEN_POSITIONS = 1
MIN_RR = 1.5                                      # take-profit must be >= 1.5x stop distance
MIN_SL_ATR, MAX_SL_ATR = 1.0, 3.0                 # was 0.6: stops sat inside normal gold noise and got hit within hours
MIN_CONFIDENCE = 60
MIN_AGREE = 2                                     # at least 2 AIs must agree on direction
# LEARN MODE (demo only!): trade more often to learn faster - 1 AI is enough if no AI says the opposite,
# and a PROVEN playbook strategy is not required. Trend filter, stop rules and risk caps still apply.
# Before real money: set GitHub repo variable LEARN_MODE=0.
LEARN_MODE = _f("LEARN_MODE", 1) > 0
if LEARN_MODE:
    MAX_TRADES_PER_DAY = DAILY_TRADE_TARGET       # exactly the owner's 2 a day, no more
    MAX_DAILY_LOSS_PCT = 6.5                      # one 3% loss must not end the day before the 2nd trade
TREND_FILTER = _f("TREND_FILTER", 1) > 0          # code-level: never trade against the 4H+Daily trend (EMA50)
MAX_SPREAD = _f("MAX_SPREAD", 0.6)                # skip if gold spread is wider (in $)
PLAYBOOK_GATE = _f("PLAYBOOK_GATE", 1) > 0           # trade only when a PROVEN backtested strategy confirms
BREAKEVEN_AT_R = 1.0                              # move SL to entry after +1R
NEWS_BLOCK_MINUTES = 45                           # no new trades +-45 min of high-impact USD news
COOLDOWN_AFTER_SL_H = 4                           # no same-direction re-entry for 4h after a stop: those were 0 wins / 5
AI_DEADLINE_SEC = 60                              # all AIs are asked at once; decide with whoever answered by then
ENTRY_WAIT_SEC = 240                              # price ran away while AIs were thinking -> wait this long for a fair entry
BLOCK_MIN_TRADES, BLOCK_TOTAL_R, BLOCK_WINDOW_DAYS = 5, -2.0, 60   # a strategy losing live is blocked (auto re-test later)
DRY_RUN = _f("DRY_RUN", 0) > 0                    # test only: think for real, never send an order or save memory
PAPER_START_BALANCE = 10_000.0
PAPER_SPREAD = 0.30

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
