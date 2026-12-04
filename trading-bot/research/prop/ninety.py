"""90% strategies - every setup we have, its exit stretched until it wins ~90% of the time, and next to it the price:
how many wins ONE loss erases (after 0.5 pt cost a side). 2023-26 data; target and stop chosen on 2023-24 (smallest stop
that reached 88%), shown on 2025-26 next to the coin rate for that stop and the same minutes with a random side.
    python prop\\ninety.py     (~5-10 min)  -> prop\\ninety_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from hunt import setups, bias_1h
from hunt2 import more_setups, paths, trade, COST
from rework import rdm
TPS, LS = (5, 8, 12, 20), (3, 4, 5, 6, 8, 10, 12)

if __name__ == "__main__":
    from dfr_zones import load, SYMBOL
    S = load(); yr = np.array([s["d"].year for s in S]); B = bias_1h(S); E = {"rdm": rdm(S)}; E.update(setups(S, B)); E.update(more_setups(S))
    out = []
    for name, ev in E.items():
        ev = [e for e in ev if yr[e[0]] >= 2023]
        if len(ev) < 80: continue
        P = paths(S, ev); y = yr[[e[0] for e in ev]]; best = None
        for tp in TPS:
            for L in LS:
                r = np.array([trade(P[j][0], tp, L * tp)[0] if P[j][0] is not None else np.nan for j in range(len(ev))])
                rr = np.array([trade(P[j][1], tp, L * tp)[0] if P[j][1] is not None else np.nan for j in range(len(ev))])
                i, o = (y <= 2024) & ~np.isnan(r), (y >= 2025) & ~np.isnan(r)
                if i.sum() < 40 or o.sum() < 40: continue
                wi = (r[i] > 0).mean()
                if wi >= 0.88 and (best is None or L * tp / tp < best["L"] or (L == best["L"] and r[i].mean() > best["avg_is"])):
                    best = dict(setup=name, tp=tp, L=L, n=int(o.sum()), win_is=wi, win=(r[o] > 0).mean(), rand=((r[o] > 0).mean() + (rr[o] > 0).mean()) / 2,
                                coin=L / (L + 1), loss_erases=(L * tp + COST) / (tp - COST), avg_is=r[i].mean(), avg=r[o].mean())
        if best: out.append(best)
    D = pd.DataFrame(out).sort_values("loss_erases")
    L_ = [f"90% strategies - {SYMBOL}, chosen on 2023-24, shown on 2025-26 (pts per trade after cost)", "",
          f"{'setup':15} {'target':>6} {'stop':>5} {'win 25-26':>9} {'1 loss = wins':>13} {'coin':>5} {'random':>6} {'avg pts':>8}  trades"]
    for r in D.itertuples():
        L_.append(f"{r.setup:15} {r.tp:5d}p {r.L * r.tp:4d}p {r.win:9.1%} {r.loss_erases:13.1f} {r.coin:5.0%} {r.rand:6.1%} {r.avg:+8.2f}  {r.n}")
    L_ += ["", "Read: 'win' above 'coin' and 'random' = a real edge; at or under = the 90% comes from the far stop alone."]
    open(os.path.join(H, "ninety_results.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
