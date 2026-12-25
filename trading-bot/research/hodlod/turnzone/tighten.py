"""oneside.py's signal kept as it is (this end 90 %+, other end at most 25 %, before 12:00); only entry, stop, exit and agreement change. 320 versions.
entry: at once, or a limit .1 / .2 / .3 sigma back toward the end that is in (fills only a tick through, waits 60 minutes) | stop .15 .2 .3 .5 sigma or beyond the end | exit 16:45, 1 sigma, stop to entry after +.3 sigma, trail .5 sigma | signals from 09:30 only or all | the other index's same end at least 70 % in or no matter
Chosen on NQ 2020 - Jun 2023 by t among versions with ES above zero there (n 150+); judged after; chosen again every year.   python tighten.py -> tighten.txt"""
import itertools; src = open("oneside.py", encoding="utf-8").read().split("S = sorted(")[0]; exec(src)
P = T[(.9, .25, 1080, "old map")]; P = P[P.m != "GOLD"].copy(); O = E[["day", "e", "sn", "m", "old map"]].copy(); O["m"] = O.m.map({"NQ": "ES", "ES": "NQ"}); P = P.merge(O.rename(columns={"old map": "oth_ix"}), on=["day", "e", "sn", "m"], how="left").sort_values("day").reset_index(drop=True)
EN_, ST_, EX_ = (0, .1, .2, .3), (.15, .2, .3, .5, 9), ("16:45", "1 sigma", "to entry", "trail .5"); GR = list(itertools.product(EN_, ST_, EX_, (0, 930), (0, .7)))
def sim(q, m, en, sts=ST_, exs=EX_, wait=60, extra=0.):
    X = world(m)["X"]; R = {(s, x): np.full(len(q), np.nan) for s in sts for x in exs}; tk = {"NQ": .25, "ES": .25}[m]
    for i, (d, e, sn, u, z, c) in enumerate(zip(q.d, q.e, q.sn, q.u, q.st, q.c)):
        g = -sn; H, L, C, O = (X["h"][d], X["l"][d], X["c"][d], X["o"][d]) if g == 1 else (-X["l"][d], -X["h"][d], -X["c"][d], -X["o"][d]); p = O[e]; j = e
        if en: lim = p - en * u; k = np.flatnonzero(L[e:e + wait] <= lim - tk);
        if en and not len(k): continue
        if en: j = e + k[0]; p = min(lim, O[j])
        h = (H[j:END] - p) / u; l = (L[j:END] - p) / u; cl = (C[END - 1] - p) / u
        if en: h[0] = min(h[0], (C[j] - p) / u)                                           # the high of the fill minute may have come before the fill
        pk = np.r_[0, np.maximum.accumulate(h)[:-1]]                                       # best price up to the minute before
        for s in sts:
            s0 = max(z - en, .05) if s == 9 else s
            for x in exs:
                lv = np.full(len(h), -s0)
                if x == "to entry": lv = np.where(pk >= .3, 0., lv)
                elif x == "trail .5": lv = np.maximum(lv, pk - .5)
                a = np.flatnonzero(l <= lv); ia = a[0] if len(a) else 9999
                if x == "1 sigma": b = np.flatnonzero(h >= 1); ib = b[0] if len(b) else 9999
                else: ib = 9999
                o_ = (O[j + ia] - p) / u if 0 < ia < 9999 else 0; v = (min(lv[ia], o_) if ia else lv[0]) if ia <= ib and ia < 9999 else 1. if ib < 9999 else cl; R[s, x][i] = v - c - extra / u
    return R
def seq(v): eq = np.cumsum(v); return (np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq]).max()
def ln(x, q):
    o = []
    for n, j in (("2016-19", 0), ("2020-23", 1), ("2023-26", 2)): k = np.isfinite(x) & (q.per == j).values; v = x[k] * q.u.values[k]; o.append(f"{n} n {k.sum()} win {(v > 0).mean():.0%} {v.mean():+.1f} (t {tt(x[k]):+.1f}) W {v[v > 0].mean():.0f} L {v[v <= 0].mean():.0f} fall {seq(v):.0f} total {v.sum():.0f}")
    return " | ".join(o)
nm = lambda r: f"{'at once' if not r[0] else f'limit {r[0]} back'}, stop {'beyond the end' if r[1] == 9 else r[1]}, {r[2]}, {'from 09:30' if r[3] else 'all'}, {'other index agrees' if r[4] else 'alone'}"
if __name__ == "__main__":
    Q = {m: P[P.m == m].reset_index(drop=True) for m in ("NQ", "ES")}; RR = {m: {en: sim(Q[m], m, en) for en in EN_} for m in Q}
    def ser(m, r): q = Q[m]; x = RR[m][r[0]][r[1], r[2]].copy(); x[(q.e < r[3]).values | ((q.oth_ix < r[4]) | q.oth_ix.isna()).values & (r[4] > 0)] = np.nan; return x
    A = []; 
    for r in GR: v = {m: ser(m, r) for m in Q}; f = lambda m, j: v[m][np.isfinite(v[m]) & (Q[m].per == j).values]; A.append((tt(f("NQ", 1)), tt(f("ES", 1)), tt(f("NQ", 2)), tt(f("ES", 2)), tt(f("NQ", 0)), len(f("NQ", 1)), r))
    a = np.array([x[:5] for x in A]); print(f"{len(GR)} versions, share positive: NQ choose {np.mean(a[:, 0] > 0):.0%}, NQ judge {np.mean(a[:, 2] > 0):.0%}, NQ 2016-19 {np.mean(a[:, 4] > 0):.0%}, ES choose {np.mean(a[:, 1] > 0):.0%}, ES judge {np.mean(a[:, 3] > 0):.0%}; rank agreement NQ choose - judge {pd.Series(a[:, 0]).corr(pd.Series(a[:, 2]), method='spearman'):+.2f}")
    for i, lab in enumerate(("entry", "stop", "exit", "from", "other index")): print(f"  {lab:12}" + " | ".join(f"{v}: {np.median([x[0] for x in A if x[6][i] == v]):+.1f} / {np.median([x[2] for x in A if x[6][i] == v]):+.1f} (ES {np.median([x[1] for x in A if x[6][i] == v]):+.1f} / {np.median([x[3] for x in A if x[6][i] == v]):+.1f})" for v in dict.fromkeys(r[i] for r in GR)))
    S = sorted([x for x in A if x[1] > 0 and x[5] >= 150], key=lambda x: -x[0]); print("\nas it was: "); [print(f"  {m} {ln(ser(m, (0, 9, '16:45', 0, 0)), Q[m])}") for m in Q]
    for x in S[:5]: print("\n" + ("PICK " if x is S[0] else "") + nm(x[6])); [print(f"  {m} {ln(ser(m, x[6]), Q[m])}") for m in Q]
    q = Q["NQ"]; y = q.day.dt.year.values; M = {r: ser("NQ", r) for r in GR}; o = np.full(len(q), np.nan); pk = []
    for t in range(2019, 2027): r = max((tt(M[r][k]), i, r) for i, r in enumerate(GR) for k in [np.isfinite(M[r]) & (y < t)] if k.sum() >= 150)[2]; pk.append(nm(r)); o[y == t] = M[r][y == t]
    k = np.isfinite(o); v = o[k] * q.u.values[k]; print(f"\nchosen again every year, NQ 2019-2026: n {k.sum()} win {(v > 0).mean():.0%} {v.mean():+.1f} pts t {tt(o[k]):+.1f} deepest fall {seq(v):.0f} total {v.sum():.0f} | " + ", ".join(f"{t} {v[y[k] == t].mean():+.0f}" for t in range(2019, 2027)) + "\n  last picks: " + " ; ".join(pk[-3:]))
