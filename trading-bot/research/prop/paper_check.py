"""PAPER vs MODEL - checks paper trades against what the backtest engine would have done on the same days.
1. Update the data first (botnq/fetch_recent.py or your usual Databento update) so the paper days are in NQ.npz.
2. Log every paper trade in prop/paper_log.csv (created with a header on the first run):
     date,leg,side,entry_time,entry,exit_time,exit
     2026-12-08,NB,BUY,10:00,21450.25,11:30,21480.00        (leg = NB or RDM; times New York; side BUY / SELL)
3. python prop\\paper_check.py            -> per day: the model's trades vs yours, slippage in points, missed / extra trades
   python prop\\paper_check.py 2026-12-08 -> only that day (also works for days you did not trade: shows the model)
Running totals: paper points vs model points per leg. Large gaps = execution or rule-reading problems, not the edge.
"""
import os, sys, csv, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
sys.path.insert(0, os.path.join(H, "..", "lab"))
LOG = os.path.join(H, "paper_log.csv")
COLS = ["date", "leg", "side", "entry_time", "entry", "exit_time", "exit"]


def hm(m):                                                            # session minute -> "HH:MM" New York
    t = (m + 18 * 60) % 1440; return f"{t // 60:02d}:{t % 60:02d}"


def nb_trades(d, p, cost=0.5):
    """the noise band rule (noise_improve.day) as a list of trades with times / prices"""
    import noise_improve as NI
    J, O930, FLAT = NI.J, NI.O930, NI.FLAT
    o, c, vw = d["o"], d["c"], d["vw"]; up = d["ub"] * (1 + p["k"] * d["sig"]); lo = d["lb_"] * (1 - p["k"] * d["sig"])
    pos = 0; out = []; cur = None
    for mk in range(J(10, 0), J(15, 31), 30):
        t = mk - O930 - 1; px, nxt = c[t], o[t + 1]
        if pos:
            stp = up[t] if pos == 1 else lo[t]
            if (px < stp) if pos == 1 else (px > stp):
                cur.update(exit_time=hm(mk), exit=nxt, pts=(nxt - cur["entry"]) * pos - cost); out.append(cur); pos = 0
        if pos == 0:
            sd = 1 if px > up[t] and px > vw[t] else -1 if px < lo[t] and px < vw[t] else 0
            if sd: pos = sd; cur = dict(leg="NB", side="BUY" if sd == 1 else "SELL", entry_time=hm(mk), entry=nxt)
    if pos:
        x = c[FLAT - O930 - 1]; cur.update(exit_time="15:55", exit=x, pts=(x - cur["entry"]) * pos - cost); out.append(cur)
    return out


def rdm_trade(S, i, cost=1.0):
    import algo_build as AB
    for j, d in AB.signals(S[i - 1:i + 1]):
        e, x, pts, stp = AB.trade(S[i], d)
        return [dict(leg="RDM", side="BUY" if d > 0 else "SELL", entry_time="09:45", entry=e, exit_time="stop" if stp else "15:45", exit=x, pts=pts + AB.COST - cost)]
    return []


if __name__ == "__main__":
    if not os.path.exists(LOG):
        open(LOG, "w", newline="").write(",".join(COLS) + "\n"); print(f"created {LOG} - log your paper trades there.")
    P = pd.read_csv(LOG, dtype=str)
    import avp_engine2 as E2, noise_improve as NI, portfolio as PF
    S = E2.load("NQ"); D = {d["d"].strftime("%Y-%m-%d"): d for d in NI.prep(S)}; I = {s["d"].strftime("%Y-%m-%d"): i for i, s in enumerate(S)}
    days = [sys.argv[1]] if len(sys.argv) > 1 else sorted(set(P.date))
    if not days: days = [max(I)]; print("no paper trades yet - showing the model for the last day in the data")
    tot = {"NB": [0.0, 0.0], "RDM": [0.0, 0.0]}
    for day in days:
        if day not in I: print(f"\n{day}: not in the data yet - update NQ.npz first"); continue
        model = (nb_trades(D[day], PF.NB_FINAL) if day in D else []) + rdm_trade(S, I[day])
        mine = P[P.date == day].to_dict("records")
        print(f"\n=== {day}")
        for m in model:
            print(f"  MODEL {m['leg']:3} {m['side']:4} {m['entry_time']} @ {m['entry']:.2f} -> {m['exit_time']} @ {m['exit']:.2f}  {m['pts']:+.2f} pts")
            tot[m["leg"]][0] += m["pts"]
        for y in mine:
            sd = 1 if y["side"].upper() == "BUY" else -1; pts = (float(y["exit"]) - float(y["entry"])) * sd
            tot.setdefault(y["leg"].upper(), [0.0, 0.0])[1] += pts
            match = [m for m in model if m["leg"] == y["leg"].upper() and m["side"] == y["side"].upper() and m["entry_time"] == y["entry_time"]]
            if match:
                m = match[0]; print(f"  PAPER {y['leg']:3} {y['side']:4} {y['entry_time']} @ {float(y['entry']):.2f} -> {y['exit_time']} @ {float(y['exit']):.2f}  {pts:+.2f} pts"
                                    f" | entry slip {(float(y['entry']) - m['entry']) * sd:+.2f}, exit slip {(m['exit'] - float(y['exit'])) * sd:+.2f}")
            else:
                print(f"  PAPER {y['leg']:3} {y['side']:4} {y['entry_time']} {pts:+.2f} pts  <- NOT a model trade (extra / wrong time / wrong side)")
        for m in model:
            if not any(y["leg"].upper() == m["leg"] and y["side"].upper() == m["side"] and y["entry_time"] == m["entry_time"] for y in mine) and mine:
                print(f"  MISSED {m['leg']} {m['side']} {m['entry_time']}")
    print("\nTOTAL points (model incl. costs | paper before costs):")
    for k, (a, b) in tot.items(): print(f"  {k:4} model {a:+.1f} | paper {b:+.1f}")
