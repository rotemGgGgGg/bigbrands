"""ML LAB - let a model find the combination. Every 15 minutes in the session the model sees ~35 features a trader reads
(where price is vs yesterday's value area / high / low / close, the overnight range, round numbers, VWAP; momentum over 5 to
120 minutes and since the opens; volatility and volume vs normal; the day's scenario; time, weekday, month-end; our RDM
signal) and predicts whether the NEXT 30 minutes go up.
WALK-FORWARD, the only honest way: for each quarter from 2022 on, train on everything BEFORE it (from 2018, the last day
before the quarter dropped) and predict the quarter; the model never sees the quarter it trades. Model: scikit-learn's
HistGradientBoostingClassifier (shallow trees, strong regularisation, fixed BEFORE the run - no tuning on results).
TRADE: when the model's P(up) is above 0.5 + edge go long, below 0.5 - edge go short, for 30 minutes, entered at the
decision minute's close + slippage; edge 0.02 / 0.04 / 0.06 (all three shown - none is chosen afterwards).
NULLS: (1) the same trades with random sides, 200 times -> 95th percentile of the daily Sharpe; (2) the whole thing on
random-walk data before the real run. There the AUC was 0.503 and one edge (0.06, 94 trades) still "beat" its random
sides - so an EDGE needs ALL of: Sharpe above the random-side 95 %, Sharpe > 0, >= 300 trades, and the model's AUC
above coin by z >= 3 (the forecasts themselves must carry information, not just one lucky threshold).
Out: accuracy and AUC out of sample, trades a day, net after costs, daily Sharpe by year and in the Chrysos year, LucidFlex.
    pip install scikit-learn     (once)
    python pipe\\ml_lab.py [NQ|GOLD]      (~10-30 min) -> pipe\\out\\ml_lab_<market>.md
"""
import os, sys, json, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import load, hm, MK, DATA
from prop import simulate, meets_bar, meets_bar_no_time
try:
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.metrics import roc_auc_score
except ImportError:
    sys.exit("scikit-learn is missing: run  pip install scikit-learn  and start again")
HOLD, STEP = 30, 15
WINDOW = dict(NQ=(hm("09:30"), hm("15:25")), GOLD=(hm("03:00"), hm("13:25")), ES=(hm("09:30"), hm("15:25")))
OOS0, CY0 = pd.Timestamp("2022-01-01"), pd.Timestamp("2025-12-12")
EDGES = (0.02, 0.04, 0.06)
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
def sharpe(d): d = np.asarray(d, float); return float(d.mean() / d.std(ddof=1) * np.sqrt(252)) if len(d) > 2 and d.std() > 0 else 0.0


def value_area(s, a, b):
    tp = (s["h"][a:b] + s["l"][a:b] + s["c"][a:b]) / 3; v = s["v"][a:b].astype(float)
    if v.sum() <= 0: v = np.ones_like(tp)
    binw = max(tp.mean() * 0.0002, 1e-9); lo = tp.min(); idx = ((tp - lo) / binw).astype(int); hist = np.bincount(idx, v)
    poc = int(np.argmax(hist)); i0 = i1 = poc; acc = hist[poc]; tot = hist.sum()
    while acc < 0.7 * tot and (i0 > 0 or i1 < len(hist) - 1):
        up = hist[i1 + 1] if i1 < len(hist) - 1 else -1; dn = hist[i0 - 1] if i0 > 0 else -1
        if up >= dn: i1 += 1; acc += up
        else: i0 -= 1; acc += dn
    return lo + i0 * binw, lo + (i1 + 1) * binw, lo + (poc + 0.5) * binw


def roll_gaps(S, mk):
    """-> {session date: gap in points} for the sessions in which a NOT back-adjusted continuous future (NQ.v.0 / ES.v.0)
    switches contract. Databento changes the mapping at 00:00 UTC (19:00 / 20:00 New York), i.e. inside the evening of
    the session, so that session mixes two contracts: its 18:00 open, overnight range and VWAP, and yesterday's levels,
    are off by the calendar spread (~1 % of price since 2023). Two sources, merged: $EDGE_DATA/databento/<SYM>_rolls.json
    (multi/databento_rolls.py) when it exists, and the data itself - a jump of more than 0.3 % across the UTC-midnight
    minute on day 5-22 of Mar / Jun / Sep / Dec."""
    out = {}
    if mk not in ("NQ", "ES"): return out
    f = DATA + f"databento/{mk}_rolls.json"
    if os.path.exists(f): out.update({pd.Timestamp(k): float(g) for k, g in json.load(open(f)).items()})
    for s in S:
        d = s["d"]
        if d.month not in (3, 6, 9, 12) or not (5 <= d.day <= 22) or d in out: continue
        st = (d - pd.Timedelta(hours=6)).tz_localize("America/New_York").tz_convert("UTC")
        m0 = int(((st.normalize() + pd.Timedelta(days=1)) - st) / pd.Timedelta(minutes=1))     # 60 (winter) or 120 (summer)
        if not (10 <= m0 < 1370): continue
        j = s["c"][m0 + 4] - s["c"][m0 - 5]
        if abs(j) > 0.003 * s["c"][m0 - 5]: out[d] = float(j)
    return out


def build(mk, horizons=(HOLD,), extras=False):
    """extras=True (ml_lab3) adds columns that are NOT features (prefix x_): the decision price, the next minute's open
    and close (other entry fills), whether the market is trading at the decision and during each hold (half days are
    forward-filled flat), the biggest 1-minute jump inside each hold, and whether the session is a contract-roll session;
    it also repairs y2 on the session after a roll."""
    S = load(mk, since="2017-12-01"); T0, T1 = hm("09:30"), hm("16:00"); a0, a1 = WINDOW[mk]; rows = []
    rng20 = []; gaps = roll_gaps(S, mk) if extras else {}
    for i in range(2, len(S)):
        s, y, y2 = S[i], S[i - 1], S[i - 2]; c, h, l, o, v = s["c"], s["h"], s["l"], s["o"], s["v"].astype(float)
        hasv = v.sum() > 0; isroll = s["d"] in gaps; y2gap = gaps.get(y["d"], 0.0)       # yesterday was the first session on the new contract
        yh, yl, yc = y["h"][T0:T1].max(), y["l"][T0:T1].min(), y["c"][hm("15:59")]; rg = yh - yl
        rng20.append(rg); rg20 = np.mean(rng20[-20:])
        if rg <= 0: continue
        VAL, VAH, POC = value_area(y, T0, T1)
        rdm = np.sign(y["c"][hm("15:59")] - y["o"][T0]) * -1                   # RDM-like: today against yesterday's RTH candle
        tp = (h + l + c) / 3; cv = np.cumsum(tp * np.maximum(v, 1e-9)); cw = np.cumsum(np.maximum(v, 1e-9))
        av30 = pd.Series(v).rolling(30, min_periods=10).mean().values; av_day = v[max(0, a0 - 600):a0].mean() if a0 > 30 else v[:60].mean()
        for m in range(max(a0, 125), a1, STEP):
            if m + max(horizons) >= 1379: break
            p = c[m]; fwd = c[m + HOLD] - p if m + HOLD < 1379 else np.nan
            onh, onl = (h[:T0].max(), l[:T0].min()) if m > T0 else (h[:m].max(), l[:m].min())
            dh, dl = h[:m + 1].max(), l[:m + 1].min()
            r = lambda k: (p - c[m - k]) / rg
            f = dict(r5=r(5), r15=r(15), r30=r(30), r60=r(60), r120=r(120),
                     since18=(p - o[0]) / rg, since930=(p - o[T0]) / rg if m > T0 else 0.0, yday=(yc - y["o"][T0]) / rg,
                     gap=(o[T0] - yc) / rg if m > T0 else (p - yc) / rg,
                     d_vah=(p - VAH) / rg, d_val=(p - VAL) / rg, d_poc=(p - POC) / rg, d_pdh=(p - yh) / rg, d_pdl=(p - yl) / rg, d_pdc=(p - yc) / rg,
                     d_onh=(p - onh) / rg, d_onl=(p - onl) / rg, pos_day=(p - dl) / max(dh - dl, 1e-9), day_rng=(dh - dl) / rg,
                     d_vwap=(p - cv[m] / cw[m]) / rg, d_round=((p / (100 if mk == "NQ" else 10)) % 1) - 0.5,
                     vol30=(h[m - 29:m + 1].max() - l[m - 29:m + 1].min()) / rg, vol_reg=rg / max(rg20, 1e-9),
                     volu=av30[m] / max(av_day, 1e-9) if not np.isnan(av30[m]) else 1.0,
                     above_va=float(c[m - 30] > VAH and p > VAH), below_va=float(c[m - 30] < VAL and p < VAL),
                     swept_hi=float(dh > yh and p < yh), swept_lo=float(dl < yl and p > yl),
                     tod=m, wd=s["d"].weekday(), dom=s["d"].day, mend=float(s["d"].day >= 25), rdm=rdm if m >= hm("09:45") else 0.0,
                     y2=(y["c"][hm("15:59")] - y2["c"][hm("15:59")] - y2gap) / rg)
            x = {}
            if extras:
                x = dict(x_p=p, x_o1=o[m + 1], x_c1=c[m + 1], x_roll=isroll,
                         x_live=bool(v[m - 4:m + 1].sum() > 0) if hasv else bool(np.ptp(c[m - 9:m + 1]) > 0))
                for k in horizons:
                    x[f"x_live{k}"] = bool(v[m + 1:m + k + 1].sum() > 0) if hasv else bool(np.ptp(c[m:m + k + 1]) > 0)
                    x[f"x_jump{k}"] = float(np.abs(np.diff(c[m:m + k + 1])).max() / p)
            rows.append(dict(d=s["d"], m=m, fwd=fwd, **{f"fwd{k}": c[m + k] - p for k in horizons}, **f, **x))
        if i % 400 == 0: print(f"  features {s['d'].date()}", flush=True)
    return pd.DataFrame(rows)


def run(mk):
    D = build(mk); m_ = MK[mk]; feats = [c for c in D.columns if c not in ("d", "m", "fwd") and not c.startswith("fwd")]
    D["y"] = (D.fwd > 0).astype(int); D["usd_long"] = (D.fwd - m_["slip"]) * m_["pv"] - m_["comm"]; D["usd_short"] = (-D.fwd - m_["slip"]) * m_["pv"] - m_["comm"]
    say(f"ML LAB {mk} | {len(D):,} decision points ({D.d.min().date()} -> {D.d.max().date()}), every {STEP} min, predict the next {HOLD} min | {len(feats)} features")
    qs = pd.date_range(OOS0, D.d.max(), freq="QS"); P = pd.Series(np.nan, index=D.index)
    for q0 in qs:
        q1 = q0 + pd.offsets.QuarterBegin(1, startingMonth=1); tr = D.d < (q0 - pd.Timedelta(days=1)); te = (D.d >= q0) & (D.d < q1)
        if te.sum() == 0 or tr.sum() < 2000: continue
        mdl = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=200, min_samples_leaf=200, l2_regularization=1.0, random_state=0)
        mdl.fit(D.loc[tr, feats], D.loc[tr, "y"]); P[te] = mdl.predict_proba(D.loc[te, feats])[:, 1]
        print(f"  {q0.date()} trained on {tr.sum():,}", flush=True)
    O = D[P.notna()].copy(); O["p"] = P[P.notna()]
    acc = ((O.p > 0.5) == (O.y == 1)).mean(); auc = roc_auc_score(O.y, O.p)
    n1, n0 = int(O.y.sum()), int((1 - O.y).sum()); auc_z = (auc - 0.5) / np.sqrt((n1 + n0 + 1) / (12 * n1 * n0))
    say(f"out of sample {O.d.min().date()} -> {O.d.max().date()}: accuracy {acc:.1%} (coin 50%), AUC {auc:.3f} (coin 0.500, z {auc_z:+.1f}), base rate up {O.y.mean():.1%}")
    days = pd.DatetimeIndex(sorted(O.d.unique())); rng = np.random.default_rng(5)
    best = None
    for e in EDGES:
        sd = np.where(O.p > 0.5 + e, 1, np.where(O.p < 0.5 - e, -1, 0)); T = O[sd != 0].copy(); T["sd"] = sd[sd != 0]
        T = T.sort_values(["d", "m"]); keep, last = [], {}
        for idx, row in T.iterrows():                            # one position at a time: the next trade only after this one ends
            if row.m >= last.get(row.d, -1): keep.append(idx); last[row.d] = row.m + HOLD
        T = T.loc[keep]; T["usd"] = np.where(T.sd == 1, T.usd_long, T.usd_short)
        daily = T.groupby("d").usd.sum().reindex(days, fill_value=0.0)
        nulls = []
        for _ in range(200):
            rs = rng.random(len(T)) < 0.5; u = np.where(rs, T.usd_long, T.usd_short)
            nulls.append(sharpe(pd.Series(u, index=T.d.values).groupby(level=0).sum().reindex(days, fill_value=0.0)))
        bar = float(np.percentile(nulls, 95)); sh = sharpe(daily)
        by_y = daily.groupby(daily.index.year).sum()
        cy = daily[daily.index >= CY0]
        say(f"\n## edge {e:.2f}: {len(T):,} trades ({len(T) / len(days):.1f} a day), win {100 * (T.usd > 0).mean():.0f}%, net ${T.usd.sum():,.0f}, avg ${T.usd.mean():.2f}"
            f" | daily Sharpe {sh:+.2f} (random sides 95%: {bar:+.2f}) -> {'EDGE' if sh > bar and sh > 0 and len(T) >= 300 and auc_z >= 3 else 'no edge'}")
        say("   by year: " + " ".join(f"{yy} ${v:+,.0f}" for yy, v in by_y.items()) + f" | Chrysos year Sharpe {sharpe(cy):+.2f}, net ${cy.sum():,.0f}")
        if best is None or sh > best[0]: best = (sh, e, cy, sh > bar and sh > 0 and len(T) >= 300 and auc_z >= 3)
    sh, e, cy, ok = best
    if ok and len(cy) > 30:
        say(f"\nLucidFlex on the Chrysos year (edge {e:.2f}):")
        for z in (1, 2, 4, 8):
            mm = simulate(cy.values, z, R=1000, seed=7)
            say(f"   {z} ct: pass {mm['pass_rate']:.0%} in {mm['median_days'] or 0:.0f} d | funded lost {mm['funded_lost']:.0%} | paid avg ${mm['avg_paid']:,.0f}"
                f"{'  <- BAR' if meets_bar(mm) else '  <- bar without days' if meets_bar_no_time(mm) else ''}")
    os.makedirs(os.path.join(H, "out"), exist_ok=True)
    open(os.path.join(H, "out", f"ml_lab_{mk}.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "NQ")
