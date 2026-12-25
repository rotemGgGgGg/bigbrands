"""Rotem's frame: stop at most 40 NQ points (ES 10), reward at least 4 times the risk. Direction from the map: this end of the day in with a+, other end at most b. Enter at once; after a stop, again when a 5-minute close is back through the first entry price, up to 3 tries, no entry after 14:00. Out 16:45.
Stops of 20 / 30 / 40 points are never more than .2 sigma (matters only in quiet years). 360 rules, chosen on NQ 2020 - Jun 2023 with ES above zero there, judged after; chosen again every year.
python rr4.py main | placebo SEED (every signal moved to another day of the quarter, same minute and side)"""
import sys, itertools; A_ = sys.argv[1:]; from zones import *
tt = lambda x: x.mean() / x.std() * len(x) ** .5 if len(x) > 5 and x.std() > 0 else -9
SG = list(itertools.product((.85, .9), (.25, .4), ((930, 990), (930, 1080)))); STP = (20, 30, 40); TGT = (4, 5, 6, 8, 99); GR = list(itertools.product(range(len(SG)), STP, TGT, (1, 2, 3)))
def signals(m):
    E = pd.read_pickle(f"{TMP}/isin_{m}.pkl"); E = E[(E.day >= "2016") & (E.e >= 930) & (E.e < 1080)][["d", "day", "e", "sn", "u", "old map"]]; O = E[["d", "e", "sn", "old map"]].copy(); O["sn"] = -O.sn; E = E.merge(O.rename(columns={"old map": "o"}), on=["d", "e", "sn"]).sort_values(["d", "e"], kind="stable"); return [q[~q.duplicated("d")] for a, b, (h0, h1) in SG for q in [E[(E["old map"] >= a) & (E.o <= b) & (E.e >= h0) & (E.e < h1)]]]
def sim(m, q, W):                                                                         # -> {(stop, target, tries): R net per day}, risk in points, first-trade stats
    X = W["X"]; k4 = {"NQ": 1, "ES": 4}[m]; co = CO[m]; n = len(q); out = {(s, t, k): np.zeros((n, 3)) for s in STP for t in TGT for k in (1, 2, 3)}      # points, trades, wins
    for i, (d, e, sn) in enumerate(zip(q.d, q.e, q.sn)):
        g = -sn; H, L, C, O = (X["h"][d], X["l"][d], X["c"][d], X["o"][d]) if g == 1 else (-X["l"][d], -X["h"][d], -X["c"][d], -X["o"][d]); p0 = O[e]; c5 = C[4::5]; u = W["u"][d]
        for s0 in STP:
            s = min(s0 / k4, .2 * u); path = {}
            for t in TGT:
                j = e; r = []
                while len(r) < 3:
                    if j not in path: p = O[j]; a = np.flatnonzero(L[j:END] <= p - s); path[j] = (p, j + a[0] if len(a) else 9999, np.maximum.accumulate(H[j:END] - p))
                    p, ia, f = path[j]; ib = j + int(np.searchsorted(f, t * s + .25)) if t < 99 else 9999; ib = ib if ib < END else 9999
                    if ia <= ib and ia < 9999: r.append((-s if ia == j else min(-s, O[ia] - p)) - co)
                    else: r.append((t * s if ib < 9999 else C[END - 1] - p) - co); break
                    b = np.flatnonzero(c5[ia // 5 + 0:240] > p0); b = [x for x in b[:2] + ia // 5 if x * 5 + 5 > ia + 1]
                    if not b: break
                    j = b[0] * 5 + 5
                    if j >= 1200: break
                for k in (1, 2, 3): z = r[:k]; out[s0, t, k][i] = sum(z), len(z), sum(v > 0 for v in z)
    return out
def swap(q, W, g): qt = (W["day"].year * 4 + W["day"].quarter).values; ok = np.isfinite(W["u"]) & (W["day"] >= pd.Timestamp("2015-12-01")); pool = {a: np.flatnonzero((qt == a) & ok) for a in np.unique(qt)}; r = q.copy(); r["d"] = [g.choice(pool[a]) for a in (q.day.dt.year * 4 + q.day.dt.quarter).values]; return r
def choose(B, U):
    S = []
    for r in GR:
        v = {m: B[m][r[0]][1][r[1:]][:, 0] / U[m][r[0]] for m in B}; pp = {m: B[m][r[0]][2] for m in B}; f = lambda m, j: tt(v[m][pp[m] == j])
        if (pp["NQ"] == 1).sum() >= 100: S.append((f("NQ", 1), f("ES", 1) if "ES" in B else 1, f("NQ", 2), f("ES", 2) if "ES" in B else 0, f("NQ", 0), r))
    ok = sorted([s for s in S if s[1] > 0], key=lambda s: -s[0]); o = []; pk = []
    for y in range(2019, 2027):
        b = max((tt(x), n, r) for n, r in enumerate(GR) for q, R, p in [B["NQ"][r[0]]] for x in [(R[r[1:]][:, 0] / U["NQ"][r[0]])[(q.day.dt.year < y).values]] if len(x) >= 100)[2]; q, R, p = B["NQ"][b[0]]; k = (q.day.dt.year == y).values; pk.append(b); o.append(np.c_[np.full(k.sum(), y), R[b[1:]][k], (R[b[1:]][:, 0] / U["NQ"][b[0]])[k]])
    return S, ok, np.concatenate(o), pk
def nm(r): a, b, h = SG[r[0]]; return f"this end {a:.0%}+, other at most {b:.0%}, 09:30-{int(h[1] // 60 + 18) % 24}:{h[1] % 60:02d}, stop {r[1]}, target {'16:45' if r[2] == 99 else '1:' + str(r[2])}, up to {r[3]} tries"
def fall(v): e = np.cumsum(np.r_[0, v]); return (np.maximum.accumulate(e) - e).max()
def ln(R, p, u): return " | ".join(f"{n} days {k.sum()} trades {int(R[k, 1].sum())} win {R[k, 2].sum() / R[k, 1].sum():.0%} {R[k, 0].sum() / R[k, 1].sum():+.1f} pts a trade (t by day {tt((R[:, 0] / u)[k]):+.1f}) total {R[k, 0].sum():.0f} fall {fall(R[k, 0]):.0f}" for j, n in ((0, "16-19"), (1, "20-23"), (2, "23-26")) for k in [p == j])
if __name__ == "__main__":
    ms = ("NQ", "ES") if A_[0] == "main" else ("NQ",); WW = {m: world(m) for m in ms}; Q0 = {m: signals(m) for m in ms}; g = np.random.default_rng(int(A_[1]) if len(A_) > 1 else 0)
    def run(sw):
        B, U = {}, {}
        for m in ms:
            Z = [swap(q, WW[m], g) if sw else q for q in Q0[m]]; B[m] = [(q, sim(m, z, WW[m]), np.where(q.day < C0, 0, np.where(q.day < C1, 1, 2))) for q, z in zip(Q0[m], Z)]; U[m] = [WW[m]["u"][z.d.values] for z in Z]
        return B, U, *choose(B, U)
    if A_[0] == "main":
        B, U, S, ok, o, pk = run(False); A = np.array([s[:5] for s in S]); print(f"{len(S)} rules: positive NQ 2020-23 {np.mean(A[:, 0] > 0):.0%}, judge {np.mean(A[:, 2] > 0):.0%}, 2016-19 {np.mean(A[:, 4] > 0):.0%}; ES {np.mean(A[:, 1] > 0):.0%}, judge {np.mean(A[:, 3] > 0):.0%}; rank agreement NQ {pd.Series(A[:, 0]).corr(pd.Series(A[:, 2]), method='spearman'):+.2f}")
        for n, lab in enumerate(("signal", "stop", "target", "tries")): print(f"  {lab:8}" + " | ".join(f"{SG[v] if n == 0 else v}: {np.median([s[0] for s in S if s[5][n] == v]):+.1f}/{np.median([s[2] for s in S if s[5][n] == v]):+.1f}" for v in sorted({r[n] for r in GR})))
        for s in ok[:4]: r = s[5]; print("\n" + ("PICK " if s is ok[0] else "") + nm(r)); [print(f"  {m} {ln(R[r[1:]], p, U[m][r[0]])}") for m in ms for q, R, p in [B[m][r[0]]]]
        print(f"\nchosen again every year, NQ 2019-2026: trades {int(o[:, 2].sum())} win {o[:, 3].sum() / o[:, 2].sum():.0%} {o[:, 1].sum() / o[:, 2].sum():+.1f} pts a trade, t by day {tt(o[:, 4]):+.1f}, total {o[:, 1].sum():.0f}, deepest fall {fall(o[:, 1]):.0f} | " + ", ".join(f"{y} {o[o[:, 0] == y, 1].sum():+.0f}" for y in range(2019, 2027))); print("  last picks: " + " ; ".join(nm(r) for r in pk[-3:]))
    else:
        for _ in range(int(A_[2])): B, U, S, ok, o, pk = run(True); print(f"{ok[0][0]:.2f} {ok[0][2]:.2f} {tt(o[:, 4]):.2f}", flush=True)
