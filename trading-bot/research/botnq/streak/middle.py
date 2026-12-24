"""The simple rule with different amounts kept inside, a first payout taken at once, and range ends other than 10:05; and the one real run through the 37 months.   python middle.py -> middle.txt"""
import numpy as np, smart as Z, simple as Q; from multiprocessing import Pool
B = Z.STR[Q.N]; ALT = {"range ends 10:00": (525, 600, 120), "range ends 10:10": (525, 610, 110), "range starts 09:00": (540, 605, 115), "range starts 08:30": (510, 605, 115)}
for k, w in ALT.items(): Z.STR[k] = ((w,), B[1])
def job(a):
    n, e1, div, cap, k = a; pl = (*Q.table((e1, (5, 7, 10), 5, div, cap)), k); r = {w: Z.sm([Z.play(D, pl) for D in Z.paths(n, w, 1000, 9)]) for w in ("same", "last")}; g = np.random.default_rng(1); r["live"] = Z.sm([Q.live(D, pl, g) for D in Z.paths(n, "same", 1000, 9)]) ; r["starts"] = Z.sm([Z.play(D, pl) for D in Z.starts(n)])
    return a, r, Z.play([(7 * j + q, t) for j, x in enumerate(Z.weeks(n)[0]) for q, t in x], pl)
if __name__ == "__main__":
    J = [(Q.N, e, d, c, k) for e in ((10,) * 3, (20,) * 3) for c, k in ((4750, 0), (7500, 0), (10000, 0), (10000, 1), (15000, 0), (15000, 1), (15000, 3)) for d in (1000, 1500)] + [(n, (10,) * 3, 1000, c, k) for n in ALT for c, k in ((4750, 0), (15000, 1))]
    with Pool(12) as p:
        for (n, e, d, c, k), r, o in p.imap(job, J, 1):
            print(f"\n{n} | first account {e[0]}, 1 MNQ per ${d}, keep up to ${c}, first {k} payouts at once\n   real 37 months: accounts {o[0]}, burned {o[1]}, first payout month {o[3][0][0]/30.44 if o[3] else np.nan:.1f}, {len(o[3])} payouts, net ${sum(v for _, v in o[3])-300*o[0]:,.0f}")
            for w, x in r.items(): print(f"   {w:7s}{Z.f(x)}")
