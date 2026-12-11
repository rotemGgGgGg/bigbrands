"""The paper run's journal for Edge Lab (The Algo -> "On paper"): NinjaTrader's fills for the NQ legs + the Gotobi days.
Inputs:  trading-bot/ninja/live/ninja_journal.csv  - a copy of Documents\\NinjaTrader 8\\algobook_journal.csv (AlgoBook.cs)
         trading-bot/ninja/live/gotobi.csv         - ninja/gotobi_live.py
Output:  trading-bot/edge-lab/public/data/live.json
A NinjaTrader trade = the fills of one leg from flat back to flat. MNQ = $2 a point; Sim101 charges no commission, so
$0.62 a contract a side is taken off (a typical micro rate) to keep the numbers honest.
    python trading-bot/ninja/live_build.py
"""
import os, csv, json, datetime as dt
from collections import defaultdict
H = os.path.dirname(os.path.abspath(__file__))
NJ, GT = os.path.join(H, "live", "ninja_journal.csv"), os.path.join(H, "live", "gotobi.csv")
OUT = os.path.join(H, "..", "edge-lab", "public", "data", "live.json")
START = "2026-12-11"; PT = 2.0; COMM = 0.62
LEG = {"RDM": "RDM-NQ", "NB": "NB-NQ", "ASIAVXN": "ASIA-VXN", "R31": "R31", "R40": "R40", "R54": "R54", "R58": "R58"}


def ninja():
    if not os.path.exists(NJ): return []
    fills = defaultdict(list)
    with open(NJ, newline="") as f:
        for r in csv.DictReader(f):
            if r["time_ny"][:10] < START: continue
            fills[r["leg"]].append(r)
    out = []
    for leg, fs in fills.items():
        fs.sort(key=lambda r: r["time_ny"]); pos = 0; cash = 0.0; n = 0; first = None; side = 0; qty = 0
        for r in fs:
            q = int(float(r["contracts"])); px = float(r["price"]); sg = 1 if r["side"] == "Long" else -1
            if pos == 0: first = r; side = sg; cash = 0.0; n = 0; qty = q
            pos += sg * q; cash -= sg * q * px; n += q
            if pos == 0:
                out.append(dict(leg=LEG.get(leg, leg), src="NinjaTrader", side="long" if side > 0 else "short", qty=qty,
                                t_in=first["time_ny"], t_out=r["time_ny"], p_in=float(first["price"]), p_out=px,
                                usd=round(cash * PT - COMM * n, 2)))
    return out


def gotobi():
    if not os.path.exists(GT): return []
    with open(GT, newline="") as f:
        return [dict(leg="GOTOBI", src="Yahoo, calculated", side="long, then short", qty=1, pair=r["pair"], t_in=r["day"] + " 18:00 UTC-1d",
                     t_out=r["day"] + " 01:30 UTC", p_in=float(r["open_18utc"]), p_out=float(r["exit_0130"]), usd=float(r["usd"]))
                for r in csv.DictReader(f) if r["day"] >= START]


if __name__ == "__main__":
    T = sorted(ninja() + gotobi(), key=lambda t: t["t_out"])
    legs = defaultdict(lambda: dict(trades=0, usd=0.0, wins=0))
    daily = defaultdict(float)
    for t in T:
        L = legs[t["leg"]]; L["trades"] += 1; L["usd"] += t["usd"]; L["wins"] += t["usd"] > 0
        daily[t["t_out"][:10]] += t["usd"]
    eq, run = [], 0.0
    for d in sorted(daily): run += daily[d]; eq.append(dict(d=d, usd=round(daily[d], 2), total=round(run, 2)))
    J = dict(started=START, updated=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), account="NinjaTrader Sim101, 1 MNQ a leg; Gotobi 1 lot a pair",
             total=round(run, 2), trades=len(T), legs={k: dict(v, usd=round(v["usd"], 2)) for k, v in legs.items()}, days=eq, list=T[-60:][::-1])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(J, open(OUT, "w"), indent=1)
    print(f"live.json: {len(T)} trades, total ${run:,.2f}, legs {dict((k, v['trades']) for k, v in legs.items())}")
