"""ML LAB 3 - IS THE FIND REAL? ml_lab2 found one book that passed all four tests: NQ, predict the next 30 minutes, trade
only the 5 % most confident signals (863 trades 2022-26, +$6,021 a micro, daily Sharpe 0.94 vs 0.42 for random sides,
Chrysos year Sharpe 2.73). It was 1 of 12 tries and its neighbours were weak, so here it is attacked from every side.
THE BOOK UNDER TEST (fixed, nothing is re-chosen here): 30-minute horizon, top 5 % confidence, quarterly re-training,
seed 0, the ml_lab model. Twelve checks, written down BEFORE the run:
  1  SIDES      daily Sharpe above the 95th percentile of the same trades with the sides SHUFFLED (keeps the share of
                longs, so a rising market cannot fake it) and above 0
  2  DOSE       the more confident the model, the bigger the gross move its way: the 5 % most confident decision points
                average > 0 points with a day-clustered t >= 2, and more than the least confident half
  3  NEIGHBOURS tops 2-10 % x horizons 20 / 30 / 45 min: at least 2/3 of the 24 books make money, and so do the four
                next to the book (4 % and 6 % at 30 min, 5 % at 20 and 45 min)
  4  FAMILY     Sharpe above the 95th percentile of the BEST of all 24 books when the model's sides are dealt to the
                wrong trades - ONE deal for all 24 books at a time, because they share trades (a separate shuffle per
                book would count them as 24 independent tries and set the bar too high; that number is printed too)
  5  MONTHLY    re-training every month instead of every quarter: still net > 0 and above its own shuffled-sides bar
  6  SEEDS      five model seeds: all five net > 0 and their median Sharpe at least half the book's
  7  FILLS      still net > 0 when entered at the NEXT minute's open, one whole minute late, and at double costs
  8  SPREAD     net > 0 without its 10 best trades, and contract-roll weeks carry less than half the profit
  9  NOT BETA   makes more than always-long and always-short at the same entry times
 10  YEARS      at least 3 of the 5 calendar years > 0 and 2022-2025 together > 0 (not only 2026)
 11  TICKS      the Chrysos-year trades re-run on the MNQ ticks (real bid / ask where the file has it): net > 0 and at
                least half of what the 1-minute bars said   (skipped when there are no tick files)
 12  SISTER     the same recipe trained on ES: forecasts carry information (AUC z >= 3) and its top 5 % gross > 0
                (skipped when there is no ES file)
VERDICT, and what each one means for us (decided before the run):
  all applicable pass                                   -> REAL ENOUGH TO PAPER-TRADE: build the live path, 1 micro on paper
  1, 4, 7 pass, 11 does not fail, at most 2 others fail -> PROMISING: the same paper path, no evaluation bought yet
  else, but 1 and 7 pass and 11 does not fail           -> NOT PROVEN, STILL ALIVE: beats its own shuffled sides and
                                                           survives real fills, luck not ruled out - forward trades decide
  else                                                  -> NOT PROVEN - DEAD: drop it
Then, whatever the verdict: the model's "rule" in words (a small tree that imitates it), what its knowledge is made of,
and LucidFlex - pass / lost / paid and the JOURNEY: starting today, how likely is money OUT within 40 / 60 / 90 trading
days and what is left after the evaluation fees.
Data hygiene new here: half-day dead time and contract-roll sessions are dropped (see ml_lab.roll_gaps).
CONTROLS on random-walk data before the real run (13 Dec 2026): NEGATIVE - noise: 0 of 12 pass (NQ), 0 of 10 (gold).
POSITIVE - a reversal planted in the labels after big 30-minute moves (10 % of points), costs scaled to the fake
market's noise: 0.10 sd -> book Sharpe 1.2, 10 of 11, PROMISING (only the ES check short: its AUC z 2.3); 0.15 sd ->
Sharpe 2.6, 11 of 11, REAL; 0.25 sd -> Sharpe 4.2, 11 of 11, REAL. So an edge the size of the find (Sharpe ~1) can
reach PROMISING and FAMILY is its coin-flip check (the bar sits at Sharpe ~0.9-1.0); REAL needs about Sharpe 2+.
    python pipe\\ml_lab3.py [NQ|ES|GOLD]      (~10-25 min) -> pipe\\out\\ml_lab3_<market>.md  (ES / GOLD = a side look)
"""
import os, sys, glob, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import hm, MK, DATA
from prop import simulate, meets_bar, meets_bar_no_time, journey
import ml_lab
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_auc_score
from sklearn.tree import DecisionTreeClassifier, export_text
HZ = (20, 30, 45); MAIN_HZ, MAIN_TOP = 30, 0.05
TOPS = (0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.10)
OOS0, CY0 = pd.Timestamp("2022-01-01"), pd.Timestamp("2025-12-12")
BASE = dict(max_depth=3, learning_rate=0.05, max_iter=200, min_samples_leaf=200, l2_regularization=1.0)   # = ml_lab, ml_lab2
GROUPS = dict(micro=["r5", "r15"], momentum=["r30", "r60", "r120", "since18", "since930", "yday", "gap", "y2"],
              levels=["d_vah", "d_val", "d_poc", "d_pdh", "d_pdl", "d_pdc", "d_onh", "d_onl", "pos_day", "d_vwap", "d_round"],
              flags=["above_va", "below_va", "swept_hi", "swept_lo"], vol=["day_rng", "vol30", "vol_reg", "volu"],
              calendar=["tod", "wd", "dom", "mend", "rdm"])
NULLS = 300
DEBIAS = False          # ml_lab4: train on 'beats the usual drift for this time of day' instead of 'goes up'
TAG = "ml_lab3"         # report name
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
sharpe = ml_lab.sharpe
def clock(m): return f"{(m + 18 * 60) // 60 % 24:02d}:{(m + 18 * 60) % 60:02d}"


def make(model, seed, params):
    if model == "lin":
        try: lr = LogisticRegression(alpha=20.0, max_iter=300)                 # scikit-learn >= 1.10: alpha = 1 / C
        except TypeError: lr = LogisticRegression(C=0.05, max_iter=300)
        return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), lr)
    return HistGradientBoostingClassifier(**{**BASE, **(params or {})}, random_state=seed)


def walk(D, feats, ycol, freq="QS", seed=0, params=None, model="hgb", keep=False):
    """Walk-forward: for each quarter (or month) from 2022, train on everything before it (the last day dropped) and predict
    it. -> P(up) out of sample, the confidence cut-off per top % (from the model's own predictions on its last 6 months of
    training data), and with keep=True the fitted models and those training-window predictions."""
    P = pd.Series(np.nan, index=D.index); cut = {t: pd.Series(np.nan, index=D.index) for t in TOPS}; models, recent = [], []
    okc = D[ycol].notna()
    for q0 in pd.date_range(OOS0, D.d.max(), freq=freq):
        q1 = q0 + (pd.offsets.MonthBegin(1) if freq == "MS" else pd.offsets.QuarterBegin(1, startingMonth=1))
        tr = (D.d < (q0 - pd.Timedelta(days=1))) & okc; te = (D.d >= q0) & (D.d < q1) & okc
        if te.sum() == 0 or tr.sum() < 2000: continue
        y = D.loc[tr, ycol]
        if DEBIAS: y = y - D.loc[tr, "tod"].map(y.groupby(D.loc[tr, "tod"]).agg("median" if DEBIAS == "median" else "mean"))   # training window only
        mdl = make(model, seed, params); mdl.fit(D.loc[tr, feats], (y > 0).astype(int))
        P[te] = mdl.predict_proba(D.loc[te, feats])[:, 1]
        rec = tr & (D.d >= q0 - pd.DateOffset(months=6)); pr = mdl.predict_proba(D.loc[rec, feats])[:, 1]
        for t in TOPS: cut[t][te] = np.quantile(np.abs(pr - 0.5), 1 - t)
        if keep: models.append((mdl, np.flatnonzero(te.values))); recent.append((pr, np.flatnonzero(te.values)))
    return P, cut, models, recent


def book(D, P, cutS, ycol, hz):
    """The trades: every decision point whose confidence |P - 0.5| reaches the cut-off, long if P > 0.5 else short, one
    position at a time. pts = gross points entered at the decision minute's close; pts_o1 / pts_c1 = entered at the next
    minute's open / close (one minute late), same exit."""
    ok = (P.notna() & cutS.notna()).values
    O = D.loc[ok, ["d", "m", ycol, "x_p", "x_o1", "x_c1"]].copy(); O["p"] = P[ok]; O["cut"] = cutS[ok]
    O = O[np.abs(O.p - 0.5) >= O.cut].copy(); O["sd"] = np.where(O.p > 0.5, 1, -1); O = O.sort_values(["d", "m"])
    keep, last_d, last_m = [], None, -1
    for idx, d, m in zip(O.index, O.d.values, O.m.values):
        if d != last_d: last_d, last_m = d, -1
        if m >= last_m: keep.append(idx); last_m = m + hz
    T = O.loc[keep].copy(); f = T[ycol].values
    T["f"] = f; T["pts"] = f * T.sd; T["pts_o1"] = (T.x_p + f - T.x_o1) * T.sd; T["pts_c1"] = (T.x_p + f - T.x_c1) * T.sd
    return T


def usd(T, m_, col="pts", k=1.0): return (T[col].values - m_["slip"] * k) * m_["pv"] - m_["comm"] * k
def dly(T, u, days): return np.bincount(days.get_indexer(pd.DatetimeIndex(T.d)), weights=u, minlength=len(days)) if len(T) else np.zeros(len(days))


def null_bars(T, m_, days, rng, n=None):
    """Sharpe of the same trades with (a) coin-flip sides, (b) the book's own sides shuffled among its trades."""
    n = n or NULLS
    if len(T) < 5: return 9.0, 9.0, np.full(n, -9.0)
    f = T.f.values; code = days.get_indexer(pd.DatetimeIndex(T.d)); sd = T.sd.values; coin, perm = [], []
    for _ in range(n):
        for s, acc in ((rng.choice([-1, 1], len(f)), coin), (rng.permutation(sd), perm)):
            acc.append(sharpe(np.bincount(code, weights=(f * s - m_["slip"]) * m_["pv"] - m_["comm"], minlength=len(days))))
    return float(np.percentile(coin, 95)), float(np.percentile(perm, 95)), np.array(perm)


def family_null(D, W, TB, m_, days, rng, n=1000):
    """The best of all the books when the sides carry no information. One draw = one deal: the decision points that any
    book traded are permuted, and every book keeps its own trades but takes the model's side (for its horizon) from the
    point dealt to it. The same deal serves all books, so books that share trades rise and fall together, as they do in
    the real run. -> the best Sharpe of each draw."""
    U = np.unique(np.concatenate([t.index.values for t in TB.values()])); S = {}
    sg = {hz: np.sign(W[hz][0].reindex(U).values - 0.5) for hz in HZ}                 # nan where that horizon has no forecast
    for hz in HZ:
        s = sg[hz].copy()
        for h2 in sorted(HZ, key=lambda x: abs(x - hz)):                             # fill from the nearest horizon
            s = np.where(np.isnan(s) | (s == 0), sg[h2], s)
        S[hz] = np.where(np.isnan(s) | (s == 0), 1.0, s)
    prep = [(hz, np.searchsorted(U, t.index.values), t.f.values, days.get_indexer(pd.DatetimeIndex(t.d))) for (hz, _), t in TB.items() if len(t) >= 5]
    best = np.full(n, -9.0)
    for j in range(n):
        deal = rng.permutation(len(U))
        for hz, pos, f, code in prep:
            best[j] = max(best[j], sharpe(np.bincount(code, weights=(f * S[hz][deal[pos]] - m_["slip"]) * m_["pv"] - m_["comm"], minlength=len(days))))
    return best


def line(T, m_, days, rng, col="pts", k=1.0, n=None):
    u = usd(T, m_, col, k); d = dly(T, u, days); cy = d[days >= CY0]
    coin, perm, arr = null_bars(T, m_, days, rng, n) if col == "pts" and k == 1.0 else (np.nan, np.nan, None)
    return dict(n=len(T), net=float(u.sum()), avg=float(u.mean()) if len(T) else 0.0, win=float((u > 0).mean()) if len(T) else 0.0,
                sh=sharpe(d), coin=coin, perm=perm, arr=arr, cy=float(cy.sum()), cysh=sharpe(cy), u=u, d=d)


def fmt(r): return (f"{r['n']:5,d} trades, win {100 * r['win']:3.0f}%, avg ${r['avg']:6.2f}, net ${r['net']:>8,.0f}, Sharpe {r['sh']:+5.2f}"
                    + (f" (shuffled 95% {r['perm']:+.2f})" if r["perm"] == r["perm"] else "") + f" | Chrysos yr ${r['cy']:>7,.0f}")


def auc_of(D, P, ycol):
    ok = P.notna().values; y = (D.loc[ok, ycol] > 0).astype(int).values; a = roc_auc_score(y, P[ok].values)
    n1, n0 = int(y.sum()), int((1 - y).sum()); return a, (a - 0.5) / np.sqrt((n1 + n0 + 1) / (12 * n1 * n0))


def dose(D, P, ycol, m_):
    """Gross points the model's way, by how confident it was (all out-of-sample decision points, no trade rule)."""
    ok = P.notna().values; f = D.loc[ok, ycol].values; p = P[ok].values; d = D.loc[ok, "d"].values
    conf = np.abs(p - 0.5); sg = np.sign(p - 0.5) * f; q = np.quantile(conf, [0, .5, .75, .9, .95, .98, 1.0]); rows = []
    def cell(k):
        dm = pd.Series(sg[k]).groupby(d[k]).mean()
        t = float(dm.mean() / dm.std(ddof=1) * np.sqrt(len(dm))) if len(dm) > 2 and dm.std() > 0 else 0.0
        return int(k.sum()), float(sg[k].mean()), t
    for a, b, lab in zip(q[:-1], q[1:], ("least confident 50%", "50-75%", "75-90%", "90-95%", "95-98%", "top 2%")):
        k = (conf >= a) & ((conf <= b) if lab == "top 2%" else (conf < b)); n, mu, t = cell(k)
        rows.append((lab, n, mu, t, mu * m_["pv"] - (m_["slip"] * m_["pv"] + m_["comm"])))
    return rows, cell(conf >= q[4]), cell(conf < q[1])


def run(mk):
    m_ = MK[mk]; rng = np.random.default_rng(5); checks = {}
    D = ml_lab.build(mk, horizons=HZ, extras=True); n_all = len(D)
    rolls = sorted(D.loc[D.x_roll, "d"].unique()); dead = int((~D.x_live & ~D.x_roll).sum())
    D = D[D.x_live & ~D.x_roll].reset_index(drop=True)
    for k in HZ:
        bad = ~D[f"x_live{k}"]
        if mk in ("NQ", "ES"): bad |= (D.m + k > hm("15:59"))
        D.loc[bad, f"fwd{k}"] = np.nan
    feats = [c for c in D.columns if c not in ("d", "m", "fwd") and not c.startswith(("fwd", "x_"))]
    say(f"{TAG.upper().replace('_', ' ')} {mk}{' | label: beats the usual drift' if DEBIAS else ''} | {len(D):,} decision points kept of {n_all:,} ({D.d.min().date()} -> {D.d.max().date()}) | {len(feats)} features")
    say(f"dropped: {dead} dead-market points (half days), {len(rolls)} contract-roll sessions"
        + (f" (last: {', '.join(str(pd.Timestamp(x).date()) for x in rolls[-6:])})" if rolls else " (none found - is the rolls file there?)" if mk in ("NQ", "ES") else ""))

    # ---- the walks: one per horizon (seed 0, quarterly) -> 24 books; the book under test = 30 min, top 5 %
    W = {}
    for hz in HZ:
        W[hz] = walk(D, feats, f"fwd{hz}", keep=(hz == MAIN_HZ)); print(f"  walk {hz} min done", flush=True)
    P0, cut0, models0, recent0 = W[MAIN_HZ]; yc = f"fwd{MAIN_HZ}"
    days = pd.DatetimeIndex(sorted(D.loc[P0.notna(), "d"].unique()))
    auc, aucz = auc_of(D, P0, yc)
    T = book(D, P0, cut0[MAIN_TOP], yc, MAIN_HZ); R = line(T, m_, days, rng, n=2000 if NULLS >= 300 else NULLS); u = R["u"]
    p_sides = (1 + int((R["arr"] >= R["sh"]).sum())) / (1 + len(R["arr"]))
    say(f"\n## THE BOOK: {MAIN_HZ} min, top {int(MAIN_TOP * 100)} %, quarterly, seed 0"
        + ("   (ml_lab2 before the clean-up: 863 trades, +$6,021, Sharpe +0.94)" if mk == "NQ" and TAG == "ml_lab3" else "" if TAG != "ml_lab3" else "   (not the book the checks were written for - a side look)"))
    say(f"   model out of sample: AUC {auc:.3f} (z {aucz:+.1f})")
    say("   " + fmt(R) + f" | coin-flip sides 95% {R['coin']:+.2f}")
    by_y = pd.Series(u, index=pd.DatetimeIndex(T.d).year).groupby(level=0).sum()
    say("   by year: " + " ".join(f"{y} ${v:+,.0f}" for y, v in by_y.items()) + f" | Chrysos year Sharpe {R['cysh']:+.2f}")
    yy = pd.DatetimeIndex(T.d).year.values; cost_pts = m_["slip"] + m_["comm"] / m_["pv"]
    say("   gross edge by year (is it always there, or only now?): " + " | ".join(
        f"{y}: {int((yy == y).sum())} trades, {T.pts.values[yy == y].mean():+.2f} pts = {1e4 * (T.pts.values[yy == y] / T.x_p.values[yy == y]).mean():+.2f} bp"
        f" (costs {1e4 * cost_pts / T.x_p.values[yy == y].mean():.2f} bp)" for y in sorted(set(yy))))
    say(f"   longs {100 * (T.sd.values == 1).mean():.0f}% of trades")
    qv = pd.Series(R["d"], index=days).groupby(pd.PeriodIndex(days, freq="Q")).sum()
    say(f"   by quarter ({int((qv > 0).sum())}/{len(qv)} green): " + " ".join(f"{p} {v:+,.0f}" for p, v in qv.items()))
    checks[1] = ("SIDES", R["sh"] > R["perm"] and R["sh"] > 0, f"Sharpe {R['sh']:+.2f} vs shuffled-sides 95% {R['perm']:+.2f} (p {p_sides:.3f})")
    yrs_pos = int((by_y > 0).sum()); pre26 = float(by_y[by_y.index < 2026].sum())
    checks[10] = ("YEARS", yrs_pos >= 3 and pre26 > 0, f"{yrs_pos}/{len(by_y)} years > 0, 2022-25 together ${pre26:+,.0f}")

    # ---- 2 dose-response
    rows, top5, low50 = dose(D, P0, yc, m_)
    say("\n## 2 DOSE - gross points the model's way by confidence (all out-of-sample decision points; costs are "
        f"{m_['slip'] + m_['comm'] / m_['pv']:.2f} points a trade)")
    for lab, n, mu, t, net in rows: say(f"   {lab:20s} n {n:6,d}  gross {mu:+6.2f} pts (day-t {t:+5.1f})  after costs ${net:+7.2f} a trade")
    checks[2] = ("DOSE", top5[1] > 0 and top5[2] >= 2 and top5[1] > low50[1], f"top 5%: {top5[1]:+.2f} pts (day-t {top5[2]:+.1f}) vs least confident half {low50[1]:+.2f}")

    # ---- 3 + 4 neighbours and the family-wise null
    say("\n## 3 NEIGHBOURS - every top % x horizon (seed 0, quarterly)")
    B = {}; TB = {}; perms = []
    for hz in HZ:
        Ph, cuth = W[hz][0], W[hz][1]
        for t in TOPS:
            Th = T if (hz, t) == (MAIN_HZ, MAIN_TOP) else book(D, Ph, cuth[t], f"fwd{hz}", hz); TB[(hz, t)] = Th
            r = R if (hz, t) == (MAIN_HZ, MAIN_TOP) else line(Th, m_, days, rng); B[(hz, t)] = r; perms.append(r["arr"][:NULLS])
            say(f"   {hz:2d} min top {int(round(t * 100)):2d}%: " + fmt(r) + ("   <- THE BOOK" if (hz, t) == (MAIN_HZ, MAIN_TOP) else ""))
    pos = sum(r["net"] > 0 for r in B.values()); adj = [B[(30, 0.04)], B[(30, 0.06)], B[(20, 0.05)], B[(45, 0.05)]]
    checks[3] = ("NEIGHBOURS", pos >= 16 and all(r["net"] > 0 for r in adj), f"{pos}/24 books make money; the four next to it: " + ", ".join(f"${r['net']:+,.0f}" for r in adj))
    fbest = family_null(D, W, TB, m_, days, rng, n=1000 if NULLS >= 300 else NULLS); fam = float(np.percentile(fbest, 95))
    p_fam = (1 + int((fbest >= R["sh"]).sum())) / (1 + len(fbest)); fam_sep = float(np.percentile(np.max(np.stack(perms), 0), 95))
    say(f"\n## 4 FAMILY - the best of the 24 books when the model's sides are dealt to the wrong trades (one deal for all books, {len(fbest):,} deals)")
    say(f"   95th percentile of that best Sharpe {fam:+.2f} (median {np.median(fbest):+.2f}) | the book {R['sh']:+.2f} -> family-wise p {p_fam:.3f}"
        f" | stricter, a separate shuffle per book: {fam_sep:+.2f}")
    checks[4] = ("FAMILY", R["sh"] > fam, f"Sharpe {R['sh']:+.2f} vs best-of-24 bar {fam:+.2f} (family-wise p {p_fam:.3f})")

    # ---- 5 monthly, 6 seeds (+ the average of the seeds), other model shapes
    say("\n## 5-6 OTHER WAYS TO TRAIN THE SAME MODEL (30 min, top 5 %)")
    Pm, cutm, _, _ = walk(D, feats, yc, freq="MS"); Tm = book(D, Pm, cutm[MAIN_TOP], yc, MAIN_HZ); Rm = line(Tm, m_, days, rng)
    say("   re-trained monthly : " + fmt(Rm))
    checks[5] = ("MONTHLY", Rm["net"] > 0 and Rm["sh"] > Rm["perm"], f"net ${Rm['net']:+,.0f}, Sharpe {Rm['sh']:+.2f} vs its shuffled 95% {Rm['perm']:+.2f}")
    seeds = [(P0, recent0, R)]
    for sd in (1, 2, 3, 4):
        Ps, cuts, _, recs = walk(D, feats, yc, seed=sd, keep=True); Ts = book(D, Ps, cuts[MAIN_TOP], yc, MAIN_HZ); Rs = line(Ts, m_, days, rng)
        seeds.append((Ps, recs, Rs)); say(f"   seed {sd}             : " + fmt(Rs))
    shs = [x[2]["sh"] for x in seeds]; nets = [x[2]["net"] for x in seeds]
    checks[6] = ("SEEDS", all(v > 0 for v in nets) and np.median(shs) >= 0.5 * R["sh"] and R["sh"] > 0,
                 f"nets " + ", ".join(f"${v:+,.0f}" for v in nets) + f"; median Sharpe {np.median(shs):+.2f}")
    Pa = pd.concat([x[0] for x in seeds], axis=1).mean(axis=1, skipna=False); cuta = pd.Series(np.nan, index=D.index)
    for j in range(len(recent0)):                                 # the average model's own cut-off, quarter by quarter
        te = recent0[j][1]; cuta.iloc[te] = np.quantile(np.abs(np.mean([x[1][j][0] for x in seeds], 0) - 0.5), 1 - MAIN_TOP)
    Ta = book(D, Pa, cuta, yc, MAIN_HZ); Ra = line(Ta, m_, days, rng); say("   average of 5 seeds : " + fmt(Ra))
    for lab, kw in (("smaller trees (depth 2)", dict(params=dict(max_depth=2, max_iter=300))), ("bigger trees (depth 5)", dict(params=dict(max_depth=5, min_samples_leaf=400, max_iter=300))),
                    ("straight-line model   ", dict(model="lin"))):
        Px, cutx, _, _ = walk(D, feats, yc, **kw); Rx = line(book(D, Px, cutx[MAIN_TOP], yc, MAIN_HZ), m_, days, rng)
        say(f"   {lab}: " + fmt(Rx) + f" | AUC {auc_of(D, Px, yc)[0]:.3f}")

    # ---- 7 fills and costs
    say("\n## 7 FILLS AND COSTS - the book's trades, entered differently")
    F1, F2, F3, F4 = (line(T, m_, days, rng, col="pts_o1"), line(T, m_, days, rng, col="pts_c1"), line(T, m_, days, rng, k=1.5), line(T, m_, days, rng, k=2.0))
    for lab, r in (("at the next minute's open", F1), ("one whole minute late    ", F2), ("costs x 1.5              ", F3), ("costs x 2                ", F4)):
        say(f"   {lab}: avg ${r['avg']:6.2f}, net ${r['net']:>8,.0f}, Sharpe {r['sh']:+5.2f} | Chrysos yr ${r['cy']:>7,.0f}")
    checks[7] = ("FILLS", F1["net"] > 0 and F2["net"] > 0 and F4["net"] > 0, f"next open ${F1['net']:+,.0f}, 1 min late ${F2['net']:+,.0f}, costs x2 ${F4['net']:+,.0f}")

    # ---- 8 concentration, rolls, jumps; 9 long / short; time of day
    o = np.argsort(-u); top10 = float(u[o[:10]].sum()); dd = pd.DatetimeIndex(T.d)
    rollwk = np.asarray(dd.month.isin([3, 6, 9, 12]) & (dd.day >= 5) & (dd.day <= 22))
    say("\n## 8 SPREAD OF THE PROFIT")
    say(f"   the 10 best trades made ${top10:,.0f}; without them the book nets ${R['net'] - top10:+,.0f}")
    say("   best: " + " | ".join(f"{pd.Timestamp(T.d.values[i]).date()} {clock(int(T.m.values[i]))} ${u[i]:+,.0f}" for i in o[:5]))
    say(f"   contract-roll weeks (day 5-22 of Mar/Jun/Sep/Dec): {int(rollwk.sum())} trades, net ${u[rollwk].sum():+,.0f}, avg ${u[rollwk].mean() if rollwk.any() else 0:+.2f}"
        f" | other weeks: {int((~rollwk).sum())} trades, net ${u[~rollwk].sum():+,.0f}, avg ${u[~rollwk].mean() if (~rollwk).any() else 0:+.2f}")
    jm = D.loc[T.index, f"x_jump{MAIN_HZ}"].values; oj = np.argsort(-jm)[:3]
    say("   biggest 1-minute jumps inside a hold: " + " | ".join(f"{pd.Timestamp(T.d.values[i]).date()} {clock(int(T.m.values[i]))} {100 * jm[i]:.2f}% ${u[i]:+,.0f}" for i in oj))
    checks[8] = ("SPREAD", R["net"] - top10 > 0 and (u[rollwk].sum() < 0.5 * R["net"] or R["net"] <= 0),
                 f"without the 10 best ${R['net'] - top10:+,.0f}; roll weeks carry ${u[rollwk].sum():+,.0f} of ${R['net']:+,.0f}")
    lg = T.sd.values == 1; al = float(((T.f.values - m_["slip"]) * m_["pv"] - m_["comm"]).sum()); ash = float(((-T.f.values - m_["slip"]) * m_["pv"] - m_["comm"]).sum())
    say("\n## 9 LONG / SHORT")
    say(f"   longs {int(lg.sum())}: net ${u[lg].sum():+,.0f}, avg ${u[lg].mean() if lg.any() else 0:+.2f} | shorts {int((~lg).sum())}: net ${u[~lg].sum():+,.0f}, avg ${u[~lg].mean() if (~lg).any() else 0:+.2f}")
    say(f"   the same entries always long ${al:+,.0f}, always short ${ash:+,.0f}; the book ${R['net']:+,.0f}")
    checks[9] = ("NOT BETA", R["net"] > max(al, ash, 0), f"book ${R['net']:+,.0f} vs always long ${al:+,.0f} / always short ${ash:+,.0f}")
    say("   by time of day: " + " | ".join(f"{a}-{b} n {int(k.sum())} ${u[k].sum():+,.0f}" for a, b, k in
        ((a, b, (T.m.values >= hm(a)) & (T.m.values < hm(b))) for a, b in (("03:00", "09:30"), ("09:30", "10:30"), ("10:30", "12:00"), ("12:00", "14:00"), ("14:00", "16:00"))) if k.any()))

    # ---- what the knowledge is made of: groups left out (re-trained), single features shuffled, and the rule in words
    say("\n## WHAT THE MODEL KNOWS (30 min)")
    drops = []
    for g, cols in GROUPS.items():
        f2 = [c for c in feats if c not in cols]; Pg, cutg, _, _ = walk(D, f2, yc); Rg = line(book(D, Pg, cutg[MAIN_TOP], yc, MAIN_HZ), m_, days, rng)
        drops.append((g, auc - auc_of(D, Pg, yc)[0], Rg))
    for g, dA, Rg in sorted(drops, key=lambda x: -x[1]): say(f"   without {g:9s}: AUC {dA:+.4f} lower | its top-5% book: net ${Rg['net']:>8,.0f}, Sharpe {Rg['sh']:+.2f}")
    yall = (D[yc] > 0).astype(int).values; imp = []
    for f in feats:
        pp = np.full(len(D), np.nan)
        for mdl, te in models0:
            X = D.iloc[te][feats].copy(); X[f] = rng.permutation(X[f].values); pp[te] = mdl.predict_proba(X)[:, 1]
        ok = ~np.isnan(pp); imp.append((f, auc - roc_auc_score(yall[ok], pp[ok])))
    say("   single features, AUC lost when shuffled out of sample: " + ", ".join(f"{f} {v:+.4f}" for f, v in sorted(imp, key=lambda x: -x[1])[:10]))
    if len(T) >= 60:
        X = D.loc[T.index, feats].fillna(0.0); tree = DecisionTreeClassifier(max_depth=3, min_samples_leaf=max(20, len(T) // 25), random_state=0).fit(X, lg.astype(int))
        say("   the rule in words - a small tree that imitates WHEN the book goes long (class 1) or short (class 0); r = move so far / yesterday's range:")
        for ln in export_text(tree, feature_names=feats, decimals=2).strip().split("\n"): say("      " + ln)
        leaf = tree.apply(X)
        say("      leaves: " + " | ".join(f"n {int((leaf == q).sum())} long {100 * lg[leaf == q].mean():.0f}% avg ${u[leaf == q].mean():+.2f}" for q in np.unique(leaf)))

    # ---- 11 ticks
    tick_cy = None
    if mk == "NQ" and glob.glob(os.path.join(DATA, "ticks", "MNQ *.Last.npz")):
        from ticks import replay
        sel = np.flatnonzero(np.asarray(dd >= pd.Timestamp("2025-12-15")))
        recs = [dict(d=pd.Timestamp(T.d.values[i]), a=int(T.m.values[i]) + 1, end=int(T.m.values[i]) + 1 + MAIN_HZ, side=int(T.sd.values[i]), e=0.0,
                     stp=-1e12 if T.sd.values[i] == 1 else 1e12, tgt=None) for i in sel]
        got = replay(recs, pv=m_["pv"], comm=m_["comm"]); have = [j for j, g in enumerate(got) if g is not None]
        tu = np.array([got[j] for j in have]); mu_ = u[sel[have]]
        say(f"\n## 11 TICKS - {len(sel)} trades since 2025-12-15 re-run on the MNQ ticks ({len(have)} found)")
        if len(have):
            say(f"   1-minute bars: net ${mu_.sum():+,.0f}, avg ${mu_.mean():+.2f}, win {100 * (mu_ > 0).mean():.0f}% | ticks: net ${tu.sum():+,.0f}, avg ${tu.mean():+.2f}, win {100 * (tu > 0).mean():.0f}%"
                f" | same sign {100 * np.mean(np.sign(mu_) == np.sign(tu)):.0f}% of trades, correlation {np.corrcoef(mu_, tu)[0, 1]:+.2f}")
            tick_cy = pd.Series(tu, index=pd.DatetimeIndex(T.d.values[sel[have]])).groupby(level=0).sum().reindex(days[days >= pd.Timestamp('2025-12-15')], fill_value=0.0)
            say(f"   daily Sharpe on ticks {sharpe(tick_cy.values):+.2f} ({len(tick_cy)} days)")
            checks[11] = ("TICKS", tu.sum() > 0 and tu.sum() >= 0.5 * mu_.sum(), f"ticks ${tu.sum():+,.0f} vs 1-minute ${mu_.sum():+,.0f} on the same {len(have)} trades")
    # ---- 12 sister market
    if mk == "NQ" and os.path.exists(DATA + MK["ES"]["path"]):
        e_ = MK["ES"]; DE = ml_lab.build("ES", horizons=(MAIN_HZ,), extras=True); DE = DE[DE.x_live & ~DE.x_roll].reset_index(drop=True)
        DE.loc[~DE[f"x_live{MAIN_HZ}"] | (DE.m + MAIN_HZ > hm("15:59")), yc] = np.nan
        PE, cutE, _, _ = walk(DE, feats, yc); aE, zE = auc_of(DE, PE, yc); dE = pd.DatetimeIndex(sorted(DE.loc[PE.notna(), "d"].unique()))
        TE = book(DE, PE, cutE[MAIN_TOP], yc, MAIN_HZ); RE = line(TE, e_, dE, rng); gE = float(TE.pts.mean()) if len(TE) else 0.0
        say(f"\n## 12 SISTER MARKET - the same recipe trained on ES (MES: costs {e_['slip'] + e_['comm'] / e_['pv']:.2f} pts a trade)")
        say(f"   AUC {aE:.3f} (z {zE:+.1f}) | top 5%: " + fmt(RE) + f" | gross {gE:+.2f} pts a trade")
        checks[12] = ("SISTER", zE >= 3 and gE > 0, f"ES AUC z {zE:+.1f}, top-5% gross {gE:+.2f} pts a trade, net ${RE['net']:+,.0f}")

    # ---- verdict
    say("\n## VERDICT - the twelve checks")
    for i in range(1, 13):
        if i in checks: say(f"   {i:2d} {checks[i][0]:10s} {'PASS' if checks[i][1] else 'FAIL'}  {checks[i][2]}")
        else: say(f"   {i:2d} {'TICKS' if i == 11 else 'SISTER':10s} skipped (no data here)")
    fails = [i for i in checks if not checks[i][1]]; t_ok = 11 not in checks or checks[11][1]
    core = all(checks[i][1] for i in (1, 4, 7)) and t_ok; alive = checks[1][1] and checks[7][1] and t_ok
    verdict = ("REAL ENOUGH TO PAPER-TRADE" if not fails else "PROMISING - paper-trade it small, do not fund it yet" if core and len(fails) <= 2
               else "NOT PROVEN, STILL ALIVE - it beats its own shuffled sides and survives real fills, but luck is not ruled out: only forward trades can decide"
               if alive else "NOT PROVEN - DEAD: it does not beat chance, or does not survive real fills")
    say(f"   {len(checks) - len(fails)} of {len(checks)} pass -> {verdict}" + (f"   (failed: {', '.join(checks[i][0] for i in fails)})" if fails else ""))

    # ---- LucidFlex: the Chrysos numbers and the journey
    cyd = R["d"][days >= CY0]
    say(f"\n## LUCIDFLEX 50K on the Chrysos year ({len(cyd)} days from {CY0.date()}; per micro: ${cyd.sum():,.0f} net, a day ${cyd.mean():+.1f} +- {cyd.std(ddof=1):.0f})")
    for lab, series in (("1-minute bars", cyd), ("ticks        ", tick_cy.values if tick_cy is not None else None)):
        if series is None: continue
        say(f"   the Chrysos way, {lab.strip()} (evaluation at N micros, funded at N/2, 1,000 reshuffles):")
        for z in (2, 4, 6, 8, 10):
            mm = simulate(series, z, R=1000, seed=7)
            say(f"     {z:2d} micros: pass {mm['pass_rate']:4.0%} in {mm['median_days'] or 0:3.0f} d | funded lost {mm['funded_lost']:4.0%} | 5 payouts {mm['all_payouts']:4.0%} | paid avg ${mm['avg_paid']:>6,.0f}"
                f"{'  <- BAR' if meets_bar(mm) else '  <- bar without days' if meets_bar_no_time(mm) else ''}")
    jd = tick_cy.values if tick_cy is not None else cyd
    say(f"   THE JOURNEY ({'ticks' if tick_cy is not None else '1-minute bars'}): buy an evaluation ($127), re-buy on a fail, trade the funded account, 120 trading days."
        " Money out within 40 / 60 / 90 days, and what is left after fees.")
    say("     eval/funded micros | reshuffled days: out by 40d  60d  90d | net at 120d (share > 0) | REAL order, every start day: out by 60d  90d | net")
    for z in (2, 4, 6, 8, 10, 15, 20):
        for fz in sorted({max(1, z // 2), z}):
            a = journey(jd, z, fsize=fz, horizon=120, R=1000, seed=3); b = journey(jd, z, fsize=fz, horizon=120, real_order=True)
            say(f"     {z:2d} / {fz:2d}             | {a['paid40']:11.0%} {a['paid60']:4.0%} {a['paid90']:4.0%} | ${a['net']:>7,.0f} ({a['net_pos']:4.0%})       | {b['paid60']:21.0%} {b['paid90']:4.0%} | ${b['net']:>7,.0f}")
    z0 = journey(jd - jd.mean(), 6, fsize=6, horizon=120, R=1000, seed=3)
    say(f"     for scale - the same days with the average taken out (no edge), 6 / 6: out by 60d {z0['paid60']:.0%}, 90d {z0['paid90']:.0%}, net ${z0['net']:,.0f} ({z0['net_pos']:.0%} > 0)")
    say("   every calendar year in its REAL order (1-minute bars, 6 / 6 micros, every start day with 120 days after it):")
    for y in sorted(set(days.year)):
        dy = R["d"][days.year == y]
        if len(dy) < 150: continue
        b = journey(dy, 6, fsize=6, horizon=120, real_order=True)
        say(f"     {y}: per micro ${dy.sum():+,.0f} | out by 60d {b['paid60']:4.0%}, 90d {b['paid90']:4.0%} | net at 120d ${b['net']:>7,.0f} ({b['net_pos']:.0%} of starts > 0)")
    os.makedirs(os.path.join(H, "out"), exist_ok=True)
    open(os.path.join(H, "out", f"{TAG}_{mk}.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
    T.assign(usd=u)[["d", "m", "sd", "p", "x_p", "f", "usd"]].to_csv(os.path.join(H, "out", f"{TAG}_{mk}_trades.csv"), index=False)


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "NQ")
