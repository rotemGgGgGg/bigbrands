"""What makes the seller's sigma: 12 sessions read off his charts (7 of README + the days at the edges, about +-1.5 %). Two states: ~280 and ~510.
Search: sigma = c x statistic of the past days that share today's bucket (lookback L, bucket variable known at 18:00, q buckets or the k nearest days). A real match should be within ~2 % on all days.   python sigma_hunt.py -> sigma_hunt.txt"""
import sys, numpy as np, pandas as pd, hodlod as H
T = {"2026-09-11": 280, "2026-09-14": 280.6, "2026-09-17": 288, "2026-09-18": 274.2, "2026-09-21": 291, "2026-09-23": 272, "2026-09-24": 270.8, "2026-09-25": 279, "2026-09-29": 503, "2026-09-30": 274.8, "2026-10-01": 288.7, "2026-10-02": 520}
if __name__ == "__main__":
    MODE = sys.argv[1]; T.update({"333": {"2026-09-29": 333.2}, "none": {}}.get(MODE, {})); T = {k: v for k, v in T.items() if not (MODE == "none" and k == "2026-09-29") and not (MODE == "calm" and k in ("2026-09-29", "2026-10-02"))}; print("\n=== 29 Sep:", MODE)
    S, _ = H.sessions(H.load("NQ")); S = S[S.index >= "2025-01-01"]; S = S[S.n > 1000]; pc = S.c.shift(); F = pd.DataFrame(index=S.index); rng = (S.h - S.l) / S.o; tr = np.maximum(S.h, pc) - np.minimum(S.l, pc); tr = tr / S.o; r = np.log(S.c / S.o)
    F["prev range"] = rng.shift(); F["prev range / avg20"] = (rng / rng.rolling(20).mean()).shift(); F["prev |move|"] = r.abs().shift(); F["prev move"] = r.shift(); F["prev close place"] = ((S.c - S.l) / (S.h - S.l)).shift(); F["atr5/atr20"] = (tr.rolling(5).mean() / tr.rolling(20).mean()).shift(); F["atr14 pct"] = tr.rolling(14).mean().shift(); F["rv5 prev"] = np.sqrt(S.rv5).shift(); F["gap"] = np.log(S.o / pc); F["|gap|"] = F.gap.abs(); F["weekday"] = S.index.weekday; F["range2"] = rng.rolling(2).mean().shift(); F["range3"] = rng.rolling(3).mean().shift(); F["range5"] = rng.rolling(5).mean().shift(); F["ret5"] = np.log(S.c / S.c.shift(5)).shift(); F["ewma"] = np.sqrt(S.rv5.ewm(alpha=.06).mean()).shift()
    F["none"] = 0.; Y = {"up": (S.h - S.o) / S.o, "dn": (S.o - S.l) / S.o, "range": rng, "tr": tr, "|co|": r.abs(), "cc": np.log(S.c / pc), "rv5": np.sqrt(S.rv5), "maxex": np.maximum(S.h - S.o, S.o - S.l) / S.o}
    D = [pd.Timestamp(d) for d in T]; tgt = np.array([T[str(d.date())] / S.o[d] for d in D]); show = F.loc["2026-09-10":"2026-10-05"].copy(); show.insert(0, "SIGMA", [T.get(str(d.date()), np.nan) for d in show.index]); show["today range"] = rng; pd.set_option("display.width", 260); pd.set_option("display.max_columns", 40); MODE == "503" and print((show * np.where(show.columns.isin(["SIGMA", "weekday", "prev range / avg20", "prev close place", "atr5/atr20"]), 1, 100)).round(2).to_string())
    pos = {d: S.index.get_loc(d) for d in D}; res = []; st = {"std": lambda x: x.std(ddof=1), "rms": lambda x: np.sqrt((x ** 2).mean()), "mean": np.mean, "median": np.median, "p75": lambda x: np.percentile(x, 75), "p80": lambda x: np.percentile(x, 80), "p64": lambda x: np.percentile(x, 64)}
    for v in F.columns:
        f = F[v].values
        for L in (20, 30, 40, 50, 60, 75, 90, 100, 120, 150, 200, 250):
            for mode in [("q", 2), ("q", 3), ("q", 4), ("q", 5), ("k", 10), ("k", 16), ("k", 20), ("k", 31)] if v != "weekday" else [("eq", 1)]:
                if v == "none" and mode != ("k", 10): continue
                mode = ("all", 0) if v == "none" else mode
                sel = []
                for d in D:
                    i = pos[d]; w = np.arange(max(0, i - L), i); w = w[np.isfinite(f[w])]; x = f[w]
                    if mode[0] == "k": s = w[np.argsort(np.abs(x - f[i]))[:mode[1]]]
                    elif mode[0] == "all": s = w
                    elif mode[0] == "eq": s = w[x == f[i]]
                    else: e = np.quantile(x, np.arange(1, mode[1]) / mode[1]); s = w[np.searchsorted(e, x) == np.searchsorted(e, f[i])]
                    sel.append(s)
                if min(map(len, sel)) < 3: continue
                for yn, y in Y.items():
                    y = y.values
                    for sn, g in st.items():
                        e = np.array([g(y[s]) for s in sel]) / tgt
                        if e.min() > 0: res.append((e.std() / e.mean(), v, L, mode, yn, sn, e.mean(), [len(s) for s in sel], e / e.mean()))
    res.sort(key=lambda x: x[0]); print(f"\n{len(res)} candidates; best by spread of the ratio (1-2 % = found)"); [print(f"  {c:.1%} | {v}, last {L} days, {m}, {yn} {sn}, x{mu:.2f} | n {n} | {np.round(e, 2)}") for c, v, L, m, yn, sn, mu, n, e in res[:7]]
