"""NIGHT BOOK - what the night factory really found. Its 2,929 survivors (real 2,929 vs placebo 157 after judging) are
mostly copies: extra confirmations that leave the same trades. Here:
  1 DEDUPE   every survivor's trades are rebuilt; survivors whose daily P&L correlates > 0.6 with a better one (higher
             judge t) are folded into it -> the DISTINCT strategies, each with how many copies it had
  2 KNOWN?   each distinct strategy's daily P&L correlated with RDM and Noise Band (the legs we already trade)
  3 BOOK     the distinct strategies (correlation <= 0.6 with each other) at equal risk, judged ONLY on the 2025-26
             HOLDOUT (the factory chose on 2018-21 and confirmed on 2022-24) - Sharpe, and LucidFlex with the prop_shape
             cushion rule (its sizes chosen on 2018-24)
    python pipe\\night_book.py      (needs out\\night_survivors.csv from night_factory.py)  -> pipe\\out\\night_book.md
"""
import os, sys, re, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import night_factory as NF
import prop_shape as PS
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def parse(rule):
    head, ex = rule.split(" | exit "); parts = head.split(" + "); trig, mode = parts[0].rsplit(" ", 1)
    return NF.TRIG.index(trig), (0 if mode == "CONT" else 1), [NF.CONF.index(c) for c in parts[1:]], NF.EXN.index(ex)


def series(E, O, Bt, t, mode, cs, e, days):
    idx = np.flatnonzero(E.trig.values == t)
    if cs: idx = idx[np.logical_and.reduce(Bt[idx, mode][:, cs], axis=1)]
    return pd.Series(O[idx, mode, e], index=pd.DatetimeIndex(E.d.values[idx])).groupby(level=0).sum().reindex(days, fill_value=0.0)


def sharpe(x): x = np.asarray(x, float); return float(x.mean() / x.std(ddof=1) * np.sqrt(252)) if len(x) > 2 and x.std() > 0 else 0.0


def main():
    Sv = pd.read_csv(os.path.join(H, "out", "night_survivors.csv")).drop_duplicates("rule")
    E, O, Bt, xc = NF.build("NQ"); days = pd.DatetimeIndex(sorted(E.d.unique()))
    Sv = Sv.sort_values(["es_ok", "t_j"], ascending=False).reset_index(drop=True)
    say(f"NIGHT BOOK | {len(Sv):,} survivors from night_factory | {len(days)} days")
    ser = {r: series(E, O, Bt, *parse(r), days) for r in Sv.rule}
    reps, copies = [], {}
    for r in Sv.rule:                                                       # greedy: best first, fold the look-alikes
        s = ser[r]; home = next((q for q in reps if np.corrcoef(s, ser[q])[0, 1] > 0.6), None)
        if home is None: reps.append(r); copies[r] = 1
        else: copies[home] += 1
    say(f"\n## 1 DISTINCT STRATEGIES: {len(reps)} (daily P&L correlation <= 0.6 between them)")
    known = {}
    try:
        sys.path.insert(0, os.path.join(H, "..", "prop")); import algo5 as A5, dfr_zones
        S = dfr_zones.load(); Dz = A5.NI.prep(S); L = A5.legs(S, Dz, 1.0)
        known = {k: pd.Series(L[k]).groupby(level=0).sum().reindex(days, fill_value=0.0) for k in ("RDM-NQ", "NB-NQ")}
    except Exception as ex: say(f"   (RDM / Noise Band not available here: {type(ex).__name__})")
    ju = days.year >= 2025                                                 # the holdout
    for r in reps:
        s = ser[r]; row = Sv[Sv.rule == r].iloc[0]
        kc = " | ".join(f"corr {k} {np.corrcoef(s, v)[0, 1]:+.2f}" for k, v in known.items())
        say(f"   [{copies[r]:4d} copies] {r[:95]:95s} judge t {row.t_j:+.1f}, ES {'OK' if row.es_ok else 'no'}, holdout 25-26 Sharpe {sharpe(s[ju]):+.2f} {kc}")
    say("\n## 3 THE BOOK, judged on the 2025-26 HOLDOUT only")
    X = pd.DataFrame({r: ser[r] for r in reps}); w = 1 / X[days.year <= 2024].std().replace(0, np.nan)
    bk = (X * w).sum(axis=1) / len(reps)
    say(f"   distinct-survivor book ({len(reps)} strategies): Sharpe 2018-24 (seen) {sharpe(bk[~ju]):+.2f} | HOLDOUT 2025-26 {sharpe(bk[ju]):+.2f}")
    if known:
        for k, v in known.items(): say(f"   {k} alone: Sharpe 2025-26 {sharpe(v[ju]):+.2f} | correlation with the survivor book {np.corrcoef(bk[ju], v[ju])[0, 1]:+.2f}")
    b = bk / bk.rolling(250, min_periods=120).std().shift(1); b = b.dropna(); ch_, ju_ = b[b.index.year <= 2024].values, b[b.index.year >= 2025].values
    best = None
    for bs in (150, 250, 350, 500, 700):
        for k in (0.5, 1.0, 1.5):
            m = PS.score(ch_, bs, k, 0, 100, 1.0, R=150, seed=1)
            if best is None or PS.key(m) > PS.key(best[1]): best = ((bs, k), m)
    (bs, k), _ = best
    say(f"   LucidFlex, cushion rule chosen on 2018-24 (eval ${bs} sd, k {k}): judge reshuffled " + PS.fmt(PS.score(ju_, bs, k, 0, 100, 1.0, R=1000, seed=3)))
    say(f"                                                         judge real order " + PS.fmt(PS.real_order(ju_, bs, k, 0, 100, 1.0)))
    os.makedirs(os.path.join(H, "out"), exist_ok=True); open(os.path.join(H, "out", "night_book.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
