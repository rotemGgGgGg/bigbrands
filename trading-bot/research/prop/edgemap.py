"""Edge map - instead of guessing setups, measure where the win rate sits ABOVE the coin line.
Sample: every 5th minute 09:35-15:30 NY, 2023-26, long and short. Outcome: +TP before -L x TP (1m bars, stop first in a
shared bar, 120-min time exit counts as a loss if below TP), TP 10 / 20 pts, L 3 / 4 (coin 75% / 80%).
Features at the minute (all known then, signed so that + means 'stretched AGAINST the trade side', i.e. a reversion trade):
  vwap_z   (RTH VWAP - price) / RTH sigma, x side          mom30  -(30-min move) / day-range-so-far, x side
  pos      where price sits in the day's range so far (0 = at the low for a long, 1 = at the high)
  vol      range so far today / prior day's RTH range        gap    -(RTH open gap) x side / prior range
  hour     NY hour
Edge = win rate minus the same samples traded with a random side (fair even when slow sessions time out).
Cut points (quintiles) from 2023-24 only. Every single feature bin and every pair of bins with >= 100 trading days on
2023-24 is a 'cell'. Cells ranked by 2023-24 edge; the top 25 shown with their 2025-26 result.
Honesty check: of ALL cells with a positive 2023-24 edge, what share keeps a positive edge on 2025-26? ~50% = noise.
    python prop\\edgemap.py    (~5-10 min)  -> prop\\edgemap_results.txt, prop\\edgemap_cells.csv
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr"))
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
TPS, LS, HOLD, COST = (0.03, 0.06), (3, 4), 120, 0.5     # TP = share of the prior day's RTH range (NQ ~10-25 pts, ES ~2-5)
F = ["vwap_z", "mom30", "pos", "vol", "gap", "hour"]
Y0, Y_SPLIT = 2023, 2024                                      # data 2023-26 only: find on 2023-24, check on 2025-26
WIN = os.environ.get("EM_WINDOW", "rth")                      # rth 09:35-15:30 | asia 19:05-02:00 | london 02:05-09:25 (NY)
SPAN = {"rth": ((9, 30), (9, 35), (15, 30)), "asia": ((18, 0), (19, 5), (2, 0)), "london": ((2, 0), (2, 5), (9, 25))}[WIN]


def samples(S):
    rows = []
    for i in range(1, len(S)):
        s, p = S[i], S[i - 1]
        if s["d"].year < Y0: continue
        h, l, c, o, v = s["h"], s["l"], s["c"], s["o"], np.maximum(s["v"], 1); a = J(*SPAN[0])
        pr = p["h"][a:J(16, 0)].max() - p["l"][a:J(16, 0)].min(); gap = o[a] - p["c"][J(16, 0) - 1]
        tp_ = (h + l + c) / 3; cv = np.cumsum(tp_[a:] * v[a:]) / np.cumsum(v[a:]); sd = np.sqrt(np.maximum(np.cumsum(v[a:] * tp_[a:] ** 2) / np.cumsum(v[a:]) - cv ** 2, 1e-9))
        for k in range(max(J(*SPAN[1]), 31), J(*SPAN[2]), 5):
            hi, lo = h[a:k + 1].max(), l[a:k + 1].min(); rg = max(hi - lo, 1.0); e = c[k]; b = min(k + 1 + HOLD, 1380)
            res = {}
            for sdn in (1, -1):
                fav = np.maximum.accumulate((h[k + 1:b] - e) if sdn == 1 else (e - l[k + 1:b]))
                adv = np.maximum.accumulate((e - l[k + 1:b]) if sdn == 1 else (h[k + 1:b] - e)); out = {}
                for tf in TPS:
                    tp = tf * max(pr, 1.0); ht = fav >= tp; ib = np.argmax(ht) if ht.any() else 10**9
                    for L in LS:
                        hs = adv >= L * tp; ia = np.argmax(hs) if hs.any() else 10**9
                        out[f"w{tf}_{L}"] = ib < ia
                res[sdn] = out
            for sdn in (1, -1):
                rows.append(dict(d=i, y=s["d"].year, side=sdn, vwap_z=(cv[k - a] - e) / sd[k - a] * sdn, mom30=-(e - c[k - 30]) / rg * sdn,
                                 pos=((e - lo) / rg) if sdn == 1 else ((hi - e) / rg), vol=rg / max(pr, 1.0), gap=-gap / max(pr, 1.0) * sdn,
                                 hour=(k + 18 * 60) // 60 % 24, **res[sdn], **{"o" + x[1:]: v_ for x, v_ in res[-sdn].items()}))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    from dfr_zones import load, SYMBOL
    tag = f"_{SYMBOL}_{WIN}" if (SYMBOL, WIN) != ("NQ", "rth") else ""
    S = load(); D = samples(S); IS = D.y <= Y_SPLIT; L_ = [f"Edge map {SYMBOL} {WIN} - {len(D):,} samples (minute x side), {D.d.nunique()} sessions 2023-26", ""]
    B = {}
    for f in F:
        if f == "hour": B[f] = D[f].astype(int); continue
        q = np.quantile(D.loc[IS, f], [0.2, 0.4, 0.6, 0.8]); B[f] = np.searchsorted(q, D[f].values)
    for f in F: D["b_" + f] = B[f]
    cells = []
    for tp in TPS:
        for L in LS:
            col = f"w{tp}_{L}"; coin = L / (L + 1)
            groups = [(f,) for f in F] + list(itertools.combinations(F, 2))
            for g in groups:
                G = D.groupby([D.side] + ["b_" + x for x in g])
                for key, x in G:
                    xi, xo = x[x.y <= Y_SPLIT], x[x.y > Y_SPLIT]
                    if xi.d.nunique() < 100 or xo.d.nunique() < 60: continue
                    cells.append(dict(tp=tp, L=L, cell=" & ".join(f"{a}={b}" for a, b in zip(("side",) + g, key)), days_is=xi.d.nunique(),
                                      days_oos=xo.d.nunique(), wr_is=xi[col].mean(), wr_oos=xo[col].mean(), coin=coin,
                                      rnd_is=(xi[col].mean() + xi["o" + col[1:]].mean()) / 2, rnd_oos=(xo[col].mean() + xo["o" + col[1:]].mean()) / 2))
    C = pd.DataFrame(cells); C["edge_is"] = C.wr_is - C.rnd_is; C["edge_oos"] = C.wr_oos - C.rnd_oos   # vs the same minutes, random side
    C["coin_oos"] = C.wr_oos - C.coin; C.to_csv(os.path.join(H, f"edgemap_cells{tag}.csv"), index=False)
    pos = C[C.edge_is > 0]
    L_.append(f"{len(C):,} cells. With a positive 2023-24 edge: {len(pos):,}; of those, positive again on 2025-26: {(pos.edge_oos > 0).mean():.0%}  (50% = noise) [edge = win rate minus the same minutes with a random side]")
    for th in (0.02, 0.04, 0.06):
        t = C[C.edge_is > th]
        if len(t): L_.append(f"  edge 2023-24 > {th:.0%}: {len(t):4d} cells -> still > 0 on 2025-26 in {(t.edge_oos > 0).mean():.0%}, mean 2025-26 edge {t.edge_oos.mean():+.1%}")
    L_ += ["", "Top 25 cells by 2023-24 edge (side 1 = long, -1 = short; bins 0..4 = quintiles of 2023-24; hour = NY):",
           C.sort_values("edge_is", ascending=False).head(25).to_string(index=False, float_format=lambda x: f"{x:.3f}")]
    open(os.path.join(H, f"edgemap_results{tag}.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
