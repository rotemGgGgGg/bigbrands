"""MEGA BOOK - what night_mega really found on NQ (39,574 survivors, 17x the placebo; holdout 65 % positive).
Three questions the night run could not answer:
  1 DEDUPE    survivors are mostly copies. Ranked by choose + confirm t (NOT by the holdout), each survivor's daily P&L is
              rebuilt; one whose correlation with a better one is > 0.6 is folded into it -> the DISTINCT strategies.
  2 DRIFT?    NQ rose in 2025-26, so "positive in the holdout" can be just being long. Every distinct strategy gets a twin:
              the SAME trades (same day, minute, exit) but always LONG. A rule is only worth something if it beats its
              long twin on the holdout. Also its long share, and its correlation with RDM and Noise Band.
  3 BOOK      the distinct strategies at equal risk, judged only on 2025-26; then with RDM + NB added; LucidFlex with the
              prop_shape cushion rule (sizes chosen on 2018-24).
    python pipe\\mega_book.py [NQ]      (needs out\\night_mega_survivors.csv)  -> pipe\\out\\mega_book_<mk>.md"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import night_mega as NM
import prop_shape as PS
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
def sharpe(x): x = np.asarray(x, float); return float(x.mean() / x.std(ddof=1) * np.sqrt(252)) if len(x) > 2 and x.std() > 0 else 0.0
MAXREP = int(os.environ.get("MB_MAXREP", 400))


def main(mk):
    Sv = pd.read_csv(os.path.join(H, "out", "night_mega_survivors.csv"))
    Sv = Sv[Sv.market == mk].drop_duplicates("rule").copy()
    Sv["rank"] = Sv.t_c + Sv.t_f; Sv = Sv.sort_values("rank", ascending=False).reset_index(drop=True)
    E, O, Bt, xc = NM.build(mk); days = pd.DatetimeIndex(sorted(E.d.unique())); ju = days.year >= 2025; seen = ~ju
    di = pd.Index(days).get_indexer(pd.DatetimeIndex(E.d.values)); trig = E.trig.values; side = E.side.values
    say(f"MEGA BOOK {mk} | {len(Sv):,} survivors of night_mega | {len(days)} days | ranked by choose + confirm t, never by the holdout")

    def pick(r):
        idx = np.flatnonzero(trig == int(r.t)); cs = [int(q) for q in str(r.conf).split()] if str(r.conf) not in ("", "nan") else []
        if cs: idx = idx[np.logical_and.reduce(Bt[idx, int(r.mode)][:, cs], axis=1)]
        return idx

    def daily(idx, val): return np.bincount(di[idx], weights=val, minlength=len(days))

    reps, Z, copies, info = [], [], [], []
    for r in Sv.itertuples():
        idx = pick(r); s = daily(idx, O[idx, int(r.mode), int(r.e)])
        sd = s.std()
        if sd <= 0 or (s[seen] != 0).sum() < 30: continue                  # too few trades in 2018-24 to size it
        z = (s - s.mean()) / sd
        if Z:
            c = np.asarray(Z) @ z / len(z)
            j = int(np.argmax(c))
            if c[j] > 0.6: copies[j] += 1; continue
        if len(reps) >= MAXREP: continue                                  # still fold later rules, but stop adding new ones
        reps.append(r); Z.append(z); copies.append(1)
        # trade direction: mode 0 goes with 'side', mode 1 against; the long twin takes the long outcome of every trade
        d_trade = side[idx] * (1 if int(r.mode) == 0 else -1)
        lng = np.where(d_trade > 0, O[idx, int(r.mode), int(r.e)], O[idx, 1 - int(r.mode), int(r.e)])
        hold = E.year.values[idx] >= 2025
        info.append(dict(s=s, tw=daily(idx, lng), long=float((d_trade > 0).mean()), nh=int(hold.sum())))
    say(f"\n## 1 DISTINCT STRATEGIES: {len(reps)}" + (f" (capped at {MAXREP}; the rest folded or skipped)" if len(reps) >= MAXREP else "") +
        f" | copies folded {sum(copies) - len(reps):,}")

    known = {}
    try:
        sys.path.insert(0, os.path.join(H, "..", "prop")); import algo5 as A5, dfr_zones
        S = dfr_zones.load(); Dz = A5.NI.prep(S); L = A5.legs(S, Dz, 1.0)
        known = {k: pd.Series(L[k]).groupby(level=0).sum().reindex(days, fill_value=0.0).values for k in ("RDM-NQ", "NB-NQ")}
    except Exception as ex: say(f"   (RDM / Noise Band not available here: {type(ex).__name__})")

    hs = np.array([sharpe(i["s"][ju]) for i in info]); ht = np.array([sharpe(i["tw"][ju]) for i in info])
    say(f"\n## 2 DRIFT CHECK on the 2025-26 holdout ({len(reps)} distinct strategies)")
    say(f"   positive Sharpe: {np.mean(hs > 0):.0%} | mean Sharpe {hs.mean():+.2f}")
    say(f"   their ALWAYS-LONG twins (same trades, long only): positive {np.mean(ht > 0):.0%} | mean Sharpe {ht.mean():+.2f}")
    say(f"   strategy beats its long twin: {np.mean(hs > ht):.0%} of them | mean long share of trades {np.mean([i['long'] for i in info]):.0%}")
    say("   (if the twins do as well, the 'holdout success' is NQ going up, not the rules)")
    say("\n   top 30 distinct (by choose + confirm t): copies | holdout trades | Sharpe rule vs long twin | long share | corr RDM / NB")
    for k, (r, i) in enumerate(zip(reps, info)):
        if k >= 30: break
        kc = " / ".join(f"{np.corrcoef(i['s'], v)[0, 1]:+.2f}" for v in known.values()) if known else "-"
        say(f"   [{copies[k]:5d}] {r.rule[:92]:92s} | n {i['nh']:4d} | {hs[k]:+5.2f} vs {ht[k]:+5.2f} | long {i['long']:.0%} | {kc}")

    say("\n## 3 THE BOOK, judged on 2025-26 only")
    X = np.stack([i["s"] for i in info], 1); w = 1 / np.maximum(X[seen].std(0), 1e-9); bk = (X * w).sum(1) / X.shape[1]
    T = np.stack([i["tw"] for i in info], 1); tw = (T * (1 / np.maximum(T[seen].std(0), 1e-9))).sum(1) / T.shape[1]
    say(f"   book of {X.shape[1]}: Sharpe 2018-24 (seen) {sharpe(bk[seen]):+.2f} | HOLDOUT {sharpe(bk[ju]):+.2f}   | its long-twin book: holdout {sharpe(tw[ju]):+.2f}")
    beat = bk - tw * (bk[seen].std() / max(tw[seen].std(), 1e-9)) * np.corrcoef(bk[seen], tw[seen])[0, 1]
    say(f"   book with the long-twin part taken out (beta from 2018-24): holdout Sharpe {sharpe(beat[ju]):+.2f}  <- the part that is not drift")
    legs = {"MEGA": bk}
    for k, v in known.items():
        say(f"   {k} alone: holdout {sharpe(v[ju]):+.2f} | correlation with the book {np.corrcoef(bk[ju], v[ju])[0, 1]:+.2f}"); legs[k] = v
    def lucid(name, ser):
        b = pd.Series(ser, index=days); b = b / b.rolling(250, min_periods=120).std().shift(1); b = b.dropna()
        ch_, ju_ = b[b.index.year <= 2024].values, b[b.index.year >= 2025].values; best = None
        for bs in (150, 250, 350, 500, 700):
            for kk in (0.5, 1.0, 1.5):
                m = PS.score(ch_, bs, kk, 0, 100, 1.0, R=150, seed=1)
                if best is None or PS.key(m) > PS.key(best[1]): best = ((bs, kk), m)
        (bs, kk), _ = best
        say(f"   LucidFlex {name:16s} (eval ${bs} sd, k {kk}): reshuffled " + PS.fmt(PS.score(ju_, bs, kk, 0, 100, 1.0, R=1000, seed=3)))
        say(f"   {'':27s}                    real order " + PS.fmt(PS.real_order(ju_, bs, kk, 0, 100, 1.0)))
    lucid("mega book", bk)
    if known:
        z = lambda v: v / max(v[seen].std(), 1e-9)
        allb = sum(z(v) for v in legs.values()); say(f"   MEGA + RDM + NB at equal risk: seen {sharpe(allb[seen]):+.2f} | HOLDOUT {sharpe(allb[ju]):+.2f}")
        lucid("mega + RDM + NB", allb)
        rn = z(known["RDM-NQ"]) + z(known["NB-NQ"]); say(f"   RDM + NB only (for comparison): HOLDOUT {sharpe(rn[ju]):+.2f}"); lucid("RDM + NB", rn)
    os.makedirs(os.path.join(H, "out"), exist_ok=True); open(os.path.join(H, "out", f"mega_book_{mk}.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main((sys.argv[1] if len(sys.argv) > 1 else "NQ").upper())
