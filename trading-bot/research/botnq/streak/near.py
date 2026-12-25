"""The same money simulation, only for range ends near 10:05 (10:02 - 10:08, without 10:05).   python near.py -> near.txt"""
import numpy as np, smart as Z, oldmoney as O; from multiprocessing import Pool
E = (602, 603, 604, 606, 607, 608)
if __name__ == "__main__":
    P = [((1, 1), (e,) * 3, c, 1000) for e in (4, 5, 8, 10) for c in (4750, 15000)] + [((.5, 1), (8,) * 3, 15000, 1000), ((0, 1), (8,) * 3, 15000, 1000)]
    with Pool(12) as p: R = dict(p.imap_unordered(O.job, [(b, *q) for q in P for b in E + (605,)], 2))
    g = lambda s: f"1st payout mo {s['first'] if s['first']<99 else np.nan:4.1f}, by 9/12: {s['p9']:3.0%} {s['p12']:3.0%}, ever {s['any']:3.0%}, burned 1+ {s['burn1']:3.0%} both {s['burn2']:3.0%}, mean ${s['n24']:,.0f} median ${s['m24']:,.0f}, yr2 ${s['y2']:,.0f}/mo"
    for q in P:
        print(f"\nfresh {q[0][0]} old {q[0][1]}, first account {q[1][0]}, keep ${q[2]}\n   near ends, all weeks: {g(Z.sm(sum((R[(b, *q)][0] for b in E), [])))}\n   near ends, last year: {g(Z.sm(sum((R[(b, *q)][1] for b in E), [])))}\n   10:05, all weeks:     {g(Z.sm(R[(605, *q)][0]))}\n   by end, both burned / ever paid: " + ", ".join(f"10:{b-600:02d} {Z.sm(R[(b, *q)][0])['burn2']:.0%}/{Z.sm(R[(b, *q)][0])['any']:.0%}" for b in E))
