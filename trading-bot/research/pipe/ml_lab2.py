"""ML LAB 2 - riding the small find. ml_lab.py showed the model KNOWS something out of sample (NQ AUC 0.535, z +10.7; gold
0.523, z +9.0) but 30-minute moves are too small for the costs. Here, all fixed before the run:
1) HORIZONS 30 / 60 / 120 minutes (the same knowledge on a bigger move, the same cost a trade). NQ: no hold past 15:59.
2) ONLY THE MOST CONFIDENT signals: the top 10 % and top 5 % of |P(up) - 0.5|, the cut-off taken from the model's own
   predictions on its last 6 months of TRAINING data (no look at the quarter it trades).
3) WHERE THE KNOWLEDGE COMES FROM: the walk-forward is repeated with one feature group left out at a time -
   micro (5 / 15-min returns - bid/ask bounce lives here), momentum (30 min to since the opens), levels (distances to the
   value area, highs / lows, VWAP, round numbers), regime (volatility, volume, scenario flags), calendar (time, weekday,
   month-end, RDM). The AUC lost when a group is out = what that group carries. If only 'micro' matters, the knowledge
   is probably bid/ask noise that cannot be traded.
Same rules as ml_lab: entry at the decision minute's close + slippage, one position at a time, costs; an EDGE needs
Sharpe above the random-side 95 %, Sharpe > 0, >= 300 trades and AUC z >= 3. Checked on random-walk data first.
    python pipe\\ml_lab2.py [NQ|GOLD]      (~20-60 min) -> pipe\\out\\ml_lab2_<market>.md
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import hm, MK
from prop import simulate, meets_bar, meets_bar_no_time
import ml_lab
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
HZ = (30, 60, 120); TOPS = (0.10, 0.05); OOS0, CY0 = pd.Timestamp("2022-01-01"), pd.Timestamp("2025-12-12")
GROUPS = dict(micro=["r5", "r15"], momentum=["r30", "r60", "r120", "since18", "since930", "yday", "gap", "y2"],
              levels=["d_vah", "d_val", "d_poc", "d_pdh", "d_pdl", "d_pdc", "d_onh", "d_onl", "pos_day", "d_vwap", "d_round"],
              regime=["day_rng", "vol30", "vol_reg", "volu", "above_va", "below_va", "swept_hi", "swept_lo"],
              calendar=["tod", "wd", "dom", "mend", "rdm"])
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
sharpe = ml_lab.sharpe


def walk(D, feats, ycol, keep_train_preds=False):
    """quarterly walk-forward -> (OOS P(up) Series, per-quarter confidence cut-offs dict(top -> Series))."""
    P = pd.Series(np.nan, index=D.index); cut = {t: pd.Series(np.nan, index=D.index) for t in TOPS}
    for q0 in pd.date_range(OOS0, D.d.max(), freq="QS"):
        q1 = q0 + pd.offsets.QuarterBegin(1, startingMonth=1); tr = (D.d < (q0 - pd.Timedelta(days=1))) & D[ycol].notna(); te = (D.d >= q0) & (D.d < q1) & D[ycol].notna()
        if te.sum() == 0 or tr.sum() < 2000: continue
        mdl = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=200, min_samples_leaf=200, l2_regularization=1.0, random_state=0)
        mdl.fit(D.loc[tr, feats], (D.loc[tr, ycol] > 0).astype(int)); P[te] = mdl.predict_proba(D.loc[te, feats])[:, 1]
        recent = tr & (D.d >= q0 - pd.DateOffset(months=6))
        conf = np.abs(mdl.predict_proba(D.loc[recent, feats])[:, 1] - 0.5)
        for t in TOPS: cut[t][te] = np.quantile(conf, 1 - t)
    return P, cut


def trade_book(D, P, cut, ycol, hz, mk, top, days, rng):
    m_ = MK[mk]; O = D[P.notna()].copy(); O["p"] = P[P.notna()]; O["cut"] = cut[top][P.notna()]
    O = O[np.abs(O.p - 0.5) >= O.cut]; O["sd"] = np.where(O.p > 0.5, 1, -1); O = O.sort_values(["d", "m"])
    keep, last = [], {}
    for idx, row in O.iterrows():
        if row.m >= last.get(row.d, -1): keep.append(idx); last[row.d] = row.m + hz
    T = O.loc[keep]; f = T[ycol]
    T["usd_long"] = (f - m_["slip"]) * m_["pv"] - m_["comm"]; T["usd_short"] = (-f - m_["slip"]) * m_["pv"] - m_["comm"]
    T["usd"] = np.where(T.sd == 1, T.usd_long, T.usd_short)
    daily = T.groupby("d").usd.sum().reindex(days, fill_value=0.0)
    nulls = [sharpe(pd.Series(np.where(rng.random(len(T)) < 0.5, T.usd_long, T.usd_short), index=T.d.values).groupby(level=0).sum().reindex(days, fill_value=0.0)) for _ in range(200)]
    return T, daily, float(np.percentile(nulls, 95)) if nulls else 9.0


def run(mk):
    D = ml_lab.build(mk, horizons=HZ)
    if mk == "NQ":
        for k in HZ: D.loc[D.m + k > hm("15:59"), f"fwd{k}"] = np.nan
    feats = [c for c in D.columns if c not in ("d", "m", "fwd") and not c.startswith("fwd")]
    say(f"ML LAB 2 {mk} | {len(D):,} decision points | horizons {HZ} min | confidence tops {TOPS} | feature groups left out one at a time")
    rng = np.random.default_rng(5); best = None
    for hz in HZ:
        yc = f"fwd{hz}"; P, cut = walk(D, feats, yc); ok = P.notna()
        y = (D.loc[ok, yc] > 0).astype(int); auc = roc_auc_score(y, P[ok]); n1, n0 = int(y.sum()), int((1 - y).sum())
        z = (auc - 0.5) / np.sqrt((n1 + n0 + 1) / (12 * n1 * n0))
        say(f"\n## horizon {hz} min: OOS AUC {auc:.3f} (z {z:+.1f}), accuracy {((P[ok] > 0.5) == (y == 1)).mean():.1%}")
        days = pd.DatetimeIndex(sorted(D.loc[ok, "d"].unique()))
        for top in TOPS:
            T, daily, bar = trade_book(D, P, cut, yc, hz, mk, top, days, rng); sh = sharpe(daily)
            edge = sh > bar and sh > 0 and len(T) >= 300 and z >= 3
            by_y = daily.groupby(daily.index.year).sum(); cy = daily[daily.index >= CY0]
            say(f"   top {int(top * 100):2d}%: {len(T):,} trades ({len(T) / len(days):.1f}/day), win {100 * (T.usd > 0).mean():.0f}%, avg ${T.usd.mean():.2f}, net ${T.usd.sum():,.0f}"
                f" | Sharpe {sh:+.2f} (random 95% {bar:+.2f}) -> {'EDGE' if edge else 'no edge'}")
            say("      by year: " + " ".join(f"{yy} ${v:+,.0f}" for yy, v in by_y.items()) + f" | Chrysos year Sharpe {sharpe(cy):+.2f} net ${cy.sum():,.0f}")
            if edge and (best is None or sh > best[0]): best = (sh, hz, top, cy)
        base = auc
        drops = []
        for g, cols in GROUPS.items():
            f2 = [c for c in feats if c not in cols]; P2, _ = walk(D, f2, yc); ok2 = P2.notna()
            a2 = roc_auc_score((D.loc[ok2, yc] > 0).astype(int), P2[ok2]); drops.append((g, base - a2))
        say("   AUC lost without each group: " + " | ".join(f"{g} {d:+.4f}" for g, d in sorted(drops, key=lambda x: -x[1])))
    if best:
        sh, hz, top, cy = best; say(f"\nLucidFlex on the Chrysos year - best EDGE book (horizon {hz}, top {int(top * 100)}%):")
        for zc in (1, 2, 4, 8):
            mm = simulate(cy.values, zc, R=1000, seed=7)
            say(f"   {zc} ct: pass {mm['pass_rate']:.0%} in {mm['median_days'] or 0:.0f} d | funded lost {mm['funded_lost']:.0%} | paid avg ${mm['avg_paid']:,.0f}"
                f"{'  <- BAR' if meets_bar(mm) else '  <- bar without days' if meets_bar_no_time(mm) else ''}")
    else: say("\nno book passed all four EDGE tests")
    os.makedirs(os.path.join(H, "out"), exist_ok=True)
    open(os.path.join(H, "out", f"ml_lab2_{mk}.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "NQ")
