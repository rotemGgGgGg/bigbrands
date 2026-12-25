"""Other hours for the faster version B (target 10, stop 250, one add at 20): range start, range end, last entry. Is the 09:00-10:05 range special, and does a choice on the first 26 months hold in the last year?   python hours.py"""
import numpy as np, pandas as pd, more as M; from multiprocessing import Pool
C = (10, 250, 1, 20); G = [(a, b, u - b) for a in (480, 510, 525, 540, 555, 570) for b in (585, 595, 600, 605, 610, 615, 630) for u in (690, 720, 750, 780, 810, 840, 870, 930) if b > a + 14]
def job(w): return w, M.st("raw", M.join(M.window("raw", w, cfg=C)))
if __name__ == "__main__":
    with Pool(12) as p: Q = p.map(job, G, 2)
    h = lambda x: f"{x//60:02d}:{x%60:02d}"; f = lambda w, s: f"  {h(w[0])}-{h(w[1])} until {h(w[1]+w[2])}: {s['n']} trades ({s['pm']:.1f}/mo), losers {s['los']}, longest {s['long']}, mean {s['mean']:+.2f} | to Dec25 {s['a'][0]}/{s['a'][1]} {s['a'][2]:+.1f} | last year {s['b'][0]}/{s['b'][1]} {s['b'][2]:+.1f}"
    pa = np.array([s["a"][1] * s["a"][2] for _, s in Q]); pb = np.array([s["b"][1] * s["b"][2] for _, s in Q]); print("rank correlation of points, first 26 months vs last year:", round(float(pd.Series(pa).corr(pd.Series(pb), method="spearman")), 2)); print("most points to Dec 2025"); [print(f(*Q[i])) for i in np.argsort(-pa)[:8]]; print("09:00-10:05, other last entries"); [print(f(w, s)) for w, s in Q if w[:2] == (540, 605)]
    print("other ends of the range, until 13:00"); [print(f(w, s)) for w, s in Q if w[0] == 540 and sum(w[1:]) == 780]
