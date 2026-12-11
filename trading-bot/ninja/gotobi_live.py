"""Gotobi on paper: what the book's Gotobi leg did on each Gotobi day since the paper run started, from Yahoo 1-minute prices.
Rule (research/gotobi RESULTS.md, "GotobiFixALL", the version in the book): on Gotobi days (5, 10, 15, 20, 25, 30 / last day
of Feb; weekend or Japanese holiday -> the previous Japanese business day) LONG from 18:00 UTC the day before to the Tokyo
fix at 00:55 UTC, then SHORT from the fix to 01:30 UTC. USDJPY, EURJPY, GBPJPY, 1 lot (100,000 of the base) each, no stop.
Cost 1.2 bp of notional per leg (the research's 1.0-1.4 bp). Yahoo keeps 1-minute bars for about 7 days, so run it daily.
    python trading-bot/ninja/gotobi_live.py      -> appends new days to trading-bot/ninja/live/gotobi.csv
"""
import os, sys, json, csv, datetime as dt, urllib.request
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "research", "gotobi"))
import pandas as pd
from gotobi import trade_days
START = dt.date(2026, 12, 11)
PAIRS = {"USDJPY": "JPY=X", "EURJPY": "EURJPY=X", "GBPJPY": "GBPJPY=X"}
COST_BP = 1.2
OUT = os.path.join(H, "live", "gotobi.csv")


def bars(sym):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=1m&range=7d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    r = json.load(urllib.request.urlopen(req, timeout=30))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    s = pd.Series(q["open"], index=pd.to_datetime(r["timestamp"], unit="s", utc=True)).dropna()
    return s[s > 0]


def price_at(s, t):
    """open of the first bar at or after t, if it is within 3 minutes."""
    k = s.index.searchsorted(t)
    if k >= len(s) or (s.index[k] - t) > pd.Timedelta(minutes=3): return None
    return float(s.iloc[k])


if __name__ == "__main__":
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    have = set()
    if os.path.exists(OUT):
        with open(OUT) as f: have = {(r["day"], r["pair"]) for r in csv.DictReader(f)}
    today = dt.datetime.now(dt.timezone.utc)
    days = [d.date() for d in trade_days(y0=START.year, y1=today.year + 1) if START <= d.date() <= today.date()]
    S = {p: bars(y) for p, y in PAIRS.items()}
    rows = []
    for d in days:
        fix = pd.Timestamp(d, tz="UTC") + pd.Timedelta(minutes=55); t0 = fix - pd.Timedelta(hours=6, minutes=55); t1 = fix + pd.Timedelta(minutes=35)
        if t1 > today: continue
        usdjpy = price_at(S["USDJPY"], fix)
        for p, s in S.items():
            if (str(d), p) in have: continue
            a, b, c = price_at(s, t0), price_at(s, fix), price_at(s, t1)
            if None in (a, b, c) or usdjpy is None:
                print(f"{d} {p}: missing Yahoo bars (Yahoo keeps ~7 days) - skipped"); continue
            usd_notional = 100000 * (1.0 if p == "USDJPY" else b / usdjpy)            # 1 lot in dollars
            long_leg, short_leg = (b - a) / a, (b - c) / b
            net = (long_leg + short_leg - 2 * COST_BP / 1e4) * usd_notional
            rows.append(dict(day=str(d), pair=p, open_18utc=a, fix=b, exit_0130=c, long_bp=round(long_leg * 1e4, 2), short_bp=round(short_leg * 1e4, 2), usd=round(net, 2)))
    new = not os.path.exists(OUT)
    with open(OUT, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["day", "pair", "open_18utc", "fix", "exit_0130", "long_bp", "short_bp", "usd"])
        if new: w.writeheader()
        for r in rows: w.writerow(r)
    upcoming = [str(d.date()) for d in trade_days(y0=today.year, y1=today.year + 1) if d.date() > today.date()][:4]
    print(f"Gotobi days since {START}: {[str(d) for d in days]} | added {len(rows)} rows | next: {upcoming}")
