"""London model - the first place the edge map found more than noise: NQ 02:00-09:25 NY (2023-26 data).
Cells that beat the random side on 2023-24 stayed positive on 2025-26 62-77% of the time (noise = 50%) - but each alone is
worth only ~+1 pt of win rate. Idea: stack them. Every 5-min sample gets a score = sum of the 2023-24 edges of all the
strong cells it falls into (single conditions and pairs, edge > 4%, >= 100 days). Trade the FIRST sample of the day whose
score clears a threshold set on 2023-24 (top 1% / 2% / 5% of scores) - one trade a day. Judged once on 2025-26:
win rate vs the coin line and vs the same minutes with a random side. Nothing from 2025-26 is used to build it.
    python prop\\london_model.py      (~3-5 min)  -> prop\\london_model_results.txt
"""
import os, sys, itertools, numpy as np, pandas as pd
os.environ.setdefault("EM_WINDOW", "london")
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import edgemap as E

if __name__ == "__main__":
    from dfr_zones import load, SYMBOL
    S = load(); D = E.samples(S); IS = (D.y <= E.Y_SPLIT).values; F = E.F; L_ = [f"London model {SYMBOL} {E.WIN} - {D.d.nunique()} sessions 2023-26", ""]
    for f in F:
        D["b_" + f] = D[f].astype(int) if f == "hour" else np.searchsorted(np.quantile(D.loc[IS, f], [0.2, 0.4, 0.6, 0.8]), D[f].values)
    for tf in E.TPS:
        for Lx in E.LS:
            col, ocol, coin = f"w{tf}_{Lx}", f"o{tf}_{Lx}", Lx / (Lx + 1); I = D[IS]; score = np.zeros(len(D)); nc = 0
            for g in [(f,) for f in F] + list(itertools.combinations(F, 2)):
                keys = ["side"] + ["b_" + x for x in g]
                st = I.groupby(keys).agg(days=("d", "nunique"), w=(col, "mean"), o=(ocol, "mean")).reset_index()
                st["edge"] = st.w - (st.w + st.o) / 2; st = st[(st.days >= 100) & (st.edge > 0.04)]
                if not len(st): continue
                nc += len(st); m = D[keys].merge(st[keys + ["edge"]], on=keys, how="left").edge.fillna(0).values; score += m
            D["score"] = score
            for q in (0.99, 0.98, 0.95):
                th = np.quantile(score[IS], q)
                if th <= 0: continue
                T = D[D.score >= th].sort_values(["d", "hour"]).groupby("d").head(1)
                for part, m in (("2023-24", T.y <= E.Y_SPLIT), ("2025-26", T.y > E.Y_SPLIT)):
                    x = T[m]
                    if len(x) < 20: continue
                    wr, rnd = x[col].mean(), (x[col].mean() + x[ocol].mean()) / 2
                    se = np.sqrt(wr * (1 - wr) / len(x))
                    L_.append(f"TP {tf:.0%} of prior range, L{Lx}, top {1 - q:.0%} score ({nc} cells): {part} {len(x):4d} days | win {wr:.1%} | "
                              f"coin {coin:.0%} | random side {rnd:.1%} | edge vs random {wr - rnd:+.1%} (+-{se:.1%})")
            L_.append("")
    open(os.path.join(H, f"london_model_results{'' if SYMBOL == 'NQ' else '_' + SYMBOL}.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
