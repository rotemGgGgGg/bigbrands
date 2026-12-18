"""DIP FULL - every check before the NQ dip buyer may join The Algo. Written 19 Dec 2026, BEFORE the run. Run once:
    python book2\\dip_full.py     (~10-30 min)  -> book2\\DIP_FULL.md   (refuses to run again once that file exists)

Context: book_test.py (rule fixed before) FAILED +DIP on one point only: full-sample max DD -9.3 % vs -8.0 %, while Sharpe
rose in every period and at doubled costs. That fail stays on the record. This is a new, separate stage, labelled as
such: a broader battery whose gates are fixed here, before any number is seen.

DIP (unchanged from strange7.s_dip): NQ RTH day closes <= -1.5 x its previous-20-day std of daily returns -> buy the
next RTH open, sell the close of the 3rd day. R = 1.5 sd x close. Cost 0.87 pt. In the book its R is spread over the 3
days. NEW = The Algo v2 (8 legs). V3 = NEW + DIP. Books built exactly as prop/algo5.combine (equal risk, 10 % vol).

GATES (all must pass):
 G1 Walk-forward 2016-26 (weights from past years only, prop/algo8.book). (a) V3 chained Sharpe >= NEW chained;
    (b) a chooser that each year takes V3 or NEW by Sharpe 2012..year-1 >= NEW chained; (c) V3 2023-26 >= NEW 2023-26.
 G2 Costs x2 (every leg): V3 Sharpe >= NEW and >= 0.8.
 G3 One minute late (every leg; DIP enters at the 09:30 bar's close): V3 Sharpe >= NEW late.
 G4 Paired block bootstrap (2,000 x 20-day blocks): V3 Sharpe beats NEW in >= 80 % of resamples.
 G5 V3 bootstrap 5th percentile Sharpe > 0.3, and V3 without its best year >= 0.8.
 G6 Monte Carlo (5,000 one-year paths, 20-day blocks, R = 0.63 % of account): V3 median and 5th-pct one-year drawdown
    no worse than NEW's by more than 1.0R; V3 losing-year share no more than 1 point above NEW's.
 G7 Parameter robustness, 16 variants (drop 1.25 / 1.5 / 1.75 / 2.0 sd x hold 2 / 3 / 4 / 5 days): V3 Sharpe > NEW in
    >= 12 of 16, and DIP mean R > 0 in >= 14 of 16.
 G8 ES out of sample (ES never used to pick anything; cost 0.30 pt): DIP mean R > 0 with t >= 2, and beats the exact
    random-3-day-long expectation on ES by >= 0.10R.
 G9 Every period: V3 Sharpe >= NEW in 2012-22, 2023-24 and 2025-26.
 G10 Beyond R40 (both buy crashes, corr 0.44): DIP with every day R40 trades removed still lifts the book: Sharpe > NEW.

IF ALL PASS: V3 becomes the CANDIDATE for "best found so far" and trades on paper beside NEW from the run date.
REAL MONEY only after >= 6 months (>= 126 trading days) on paper AND: V3's paper total above the 5th percentile of its
126-day Monte Carlo, and DIP's paper fills within one cost (0.87 pt) of the backtest's on average.
IF ANY FAIL: DIP stays a shadow leg on paper only; V3 is not a candidate."""
import os, sys, hashlib, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(H, "..", "prop")
sys.path.insert(0, H); sys.path.insert(0, P)
import strange7 as S7
import algo5 as A5, algo8 as A8, algo_book as AB
from algo4 import dd
A3 = A5.A3
NEW = list(AB.BOOK); V3 = NEW + ["DIP"]; RUNIT = AB.RUNIT
OUTF = os.path.join(H, "DIP_FULL.md"); OUT = []
COST_ES = 0.30


def say(x=""): print(x, flush=True); OUT.append(x)


def sh(r): return float(r.mean() / (r.std(ddof=1) + 1e-12) * np.sqrt(252)) if len(r) > 40 else float("nan")


def daily(df):
    rth = df.between_time("09:30", "15:59")
    d = rth.groupby(rth.index.normalize()).agg(o=("o", "first"), o1=("c", "first"), c=("c", "last"), n=("c", "size"))
    return d[d.n >= 300]


def dip(d, k=1.5, hold=3, late=False, cost=0.87):
    """strange7.s_dip with the threshold, holding days and entry made explicit (k=1.5, hold=3, late=False is s_dip)"""
    ret = d.c.pct_change(); sd = ret.rolling(20).std().shift(1); out = []
    for i in range(21, len(d) - hold):
        if ret.iloc[i] <= -k * sd.iloc[i]:
            e = d.o1.iloc[i + 1] if late else d.o.iloc[i + 1]; x = d.c.iloc[i + hold]; R1 = 1.5 * sd.iloc[i] * d.c.iloc[i]
            out.append(dict(t=d.index[i + 1], R=(x - e) / R1 - cost / R1, held=hold))
    return out


def drift(d, hold=3, cost=0.87):
    """exact expectation of a 3-day long after a RANDOM day: the mean over every eligible day, same R definition"""
    ret = d.c.pct_change(); sd = ret.rolling(20).std().shift(1); r = []
    for i in range(21, len(d) - hold):
        R1 = 1.5 * sd.iloc[i] * d.c.iloc[i]
        if np.isfinite(R1) and R1 > 0: r.append((d.c.iloc[i + hold] - d.o.iloc[i + 1]) / R1 - cost / R1)
    return float(np.mean(r))


def series(tr, idx):
    out = pd.Series(0.0, index=idx); pos = idx.searchsorted([pd.Timestamp(x["t"]).normalize() for x in tr])
    for x, p in zip(tr, pos):
        n = max(1, int(x["held"]))
        for k in range(n):
            if p + k < len(idx): out.iloc[p + k] += x["R"] / n
    return out


def book(F, names):
    r = A5.combine(F, names); return r[r.index.year >= 2012].replace([np.inf, -np.inf], np.nan).dropna()


def mc(x, n=5000, days=252, seed=5):
    rg = np.random.default_rng(seed); e, d = [], []
    for _ in range(n):
        z = np.concatenate([x[s:s + 20] for s in rg.integers(0, len(x) - 20, days // 20 + 1)])[:days]; q = np.cumsum(z)
        e.append(q[-1]); d.append((q - np.maximum.accumulate(np.r_[0, q])[1:]).min())
    e, d = np.array(e), np.array(d)
    return dict(median=float(np.median(e)), p5=float(np.percentile(e, 5)), losing=float(np.mean(e < 0) * 100),
                dd_med=float(np.median(d)), dd_p5=float(np.percentile(d, 5)))


def pboot(a, b, n=2000, blk=20, seed=7):
    x = pd.concat([a, b], axis=1).dropna().values; m = len(x); k = int(np.ceil(m / blk)); rng = np.random.default_rng(seed)
    win, s1s = 0, []
    for _ in range(n):
        idx = np.concatenate([np.arange(s, s + blk) % m for s in rng.integers(0, m, k)])[:m]; y = x[idx]
        s1 = y[:, 0].mean() / (y[:, 0].std() + 1e-12) * np.sqrt(252); s0 = y[:, 1].mean() / (y[:, 1].std() + 1e-12) * np.sqrt(252)
        win += s1 > s0; s1s.append(s1)
    return win / n, float(np.percentile(s1s, 5))


def tstat(tr):
    r = np.array([x["R"] for x in tr]); return len(r), float(r.mean()), float(r.mean() / (r.std(ddof=1) + 1e-12) * np.sqrt(len(r)))


def load_es():
    p = S7.DATA + "databento/ES.npz"
    if not os.path.exists(p): return None
    z = np.load(p); t = pd.to_datetime(z["t"].astype(np.int64) * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
    df = pd.DataFrame({k: z[k].astype(float) for k in "ohlc"}, index=t); df = df[~df.index.duplicated(keep="last")].sort_index()
    return df[df.index >= "2011-10-01"]


def main():
    if os.path.exists(OUTF): sys.exit(f"{OUTF} exists - this stage runs once. Delete it only if the run crashed before writing results.")
    code = open(os.path.abspath(__file__), "rb").read(); say("# DIP FULL — every check before the dip buyer may join The Algo (run once)")
    say(f"Code sha256 {hashlib.sha256(code).hexdigest()[:16]} · gates fixed in the docstring before the run.\n")
    import dfr_zones
    print("building the book's legs (several minutes) ...", flush=True)
    Sx = dfr_zones.load(); D = A5.NI.prep(Sx)
    F1 = A3.frame(A5.legs(Sx, D, 1.0)); F2 = A3.frame(A5.legs(Sx, D, 2.0)); FL = A3.frame(AB.legs_late(Sx, D))
    nq = daily(S7.load("NQ"))
    base_tr = dip(nq); ref = S7.s_dip(S7.load("NQ"))
    assert len(base_tr) == len(ref) and np.allclose([x["R"] for x in base_tr], [x["R"] for x in ref]), "dip() does not reproduce s_dip"
    F1["DIP"] = series(base_tr, F1.index); F2["DIP"] = series(dip(nq, cost=1.74), F2.index); FL["DIP"] = series(dip(nq, late=True), FL.index)
    G = {}
    n1 = book(F1, NEW); v1 = book(F1, V3)
    say(f"Full sample 2012-26: NEW Sharpe {sh(n1):+.2f}, max DD {100 * dd(n1):.1f}% | V3 Sharpe {sh(v1):+.2f}, max DD {100 * dd(v1):.1f}%"
        " (book_test.py: FAIL on this DD, on record)\n")

    # G1 walk-forward
    pn, pv, pc, picks = [], [], [], []
    for y in range(A8.Y0, A8.Y1 + 1):
        rn = A8.book(F1, NEW, y); rv = A8.book(F1, V3, y)
        pn.append(rn[rn.index.year == y]); pv.append(rv[rv.index.year == y])
        take = A3.shp(rv, 2012, y - 1) > A3.shp(rn, 2012, y - 1); picks.append((y, "V3" if take else "NEW"))
        pc.append((rv if take else rn)[(rv if take else rn).index.year == y])
    WN, WV, WC = pd.concat(pn), pd.concat(pv), pd.concat(pc)
    g1 = sh(WV) >= sh(WN) and sh(WC) >= sh(WN) and A3.shp(WV, 2023, 2026) >= A3.shp(WN, 2023, 2026); G["G1 walk-forward"] = g1
    say(f"## G1 walk-forward 2016-26 — {'PASS' if g1 else 'FAIL'}")
    say(f"NEW {sh(WN):+.2f} | V3 {sh(WV):+.2f} | chooser {sh(WC):+.2f} | 2023-26: NEW {A3.shp(WN, 2023, 2026):+.2f}, V3 {A3.shp(WV, 2023, 2026):+.2f}")
    say("Chooser picked: " + ", ".join(f"{y} {p}" for y, p in picks) + "\n")

    # G2 costs x2, G3 late
    n2, v2 = book(F2, NEW), book(F2, V3); g2 = sh(v2) >= sh(n2) and sh(v2) >= 0.8; G["G2 costs x2"] = g2
    say(f"## G2 costs x2 — {'PASS' if g2 else 'FAIL'}: NEW {sh(n2):+.2f} | V3 {sh(v2):+.2f}")
    nl, vl = book(FL, NEW), book(FL, V3); g3 = sh(vl) >= sh(nl); G["G3 one minute late"] = g3
    say(f"## G3 one minute late — {'PASS' if g3 else 'FAIL'}: NEW {sh(nl):+.2f} | V3 {sh(vl):+.2f}\n")

    # G4, G5 bootstrap
    win, p5 = pboot(v1, n1); ys = v1.groupby(v1.index.year).sum(); best = int(ys.idxmax()); nob = sh(v1[v1.index.year != best])
    g4 = win >= 0.80; g5 = p5 > 0.3 and nob >= 0.8; G["G4 paired bootstrap"] = g4; G["G5 bootstrap p5 / without best year"] = g5
    say(f"## G4 paired bootstrap — {'PASS' if g4 else 'FAIL'}: V3 beats NEW in {100 * win:.1f}% of 2,000 resamples")
    say(f"## G5 — {'PASS' if g5 else 'FAIL'}: V3 bootstrap 5th pct {p5:+.2f} | without {best} {nob:+.2f}\n")

    # G6 Monte Carlo drawdown
    mn, mv = mc((n1 / RUNIT).values), mc((v1 / RUNIT).values)
    g6 = mv["dd_med"] >= mn["dd_med"] - 1.0 and mv["dd_p5"] >= mn["dd_p5"] - 1.0 and mv["losing"] <= mn["losing"] + 1.0; G["G6 Monte Carlo drawdown"] = g6
    say(f"## G6 Monte Carlo, one-year paths (R; 1R = {100 * RUNIT:.2f}% of account) — {'PASS' if g6 else 'FAIL'}")
    say("| book | median year | 5th pct year | losing years | median DD | 5th pct DD |"); say("|---|---|---|---|---|---|")
    for nm, m in (("NEW", mn), ("V3", mv)):
        say(f"| {nm} | {m['median']:+.1f} | {m['p5']:+.1f} | {m['losing']:.1f}% | {m['dd_med']:.1f} | {m['dd_p5']:.1f} |")
    say()

    # G7 robustness grid
    say("## G7 parameter robustness (V3 Sharpe / DIP mean R)")
    say("| drop \\ hold | 2 | 3 | 4 | 5 |"); say("|---|---|---|---|---|")
    better = pos = 0
    for k in (1.25, 1.5, 1.75, 2.0):
        cells = []
        for hd in (2, 3, 4, 5):
            tr = dip(nq, k, hd); Fv = F1[NEW].copy(); Fv["DIP"] = series(tr, F1.index); s = sh(book(Fv, V3)); m = tstat(tr)[1]
            better += s > sh(n1); pos += m > 0; cells.append(f"{s:+.2f} / {m:+.2f}")
        say(f"| {k} sd | " + " | ".join(cells) + " |")
    g7 = better >= 12 and pos >= 14; G["G7 parameter robustness"] = g7
    say(f"V3 beats NEW in {better}/16, DIP positive in {pos}/16 — {'PASS' if g7 else 'FAIL'}\n")

    # G8 ES out of sample
    es = load_es()
    if es is None:
        G["G8 ES out of sample"] = False; say("## G8 ES — FAIL: databento/ES.npz not found\n")
    else:
        e = daily(es); tr = dip(e, cost=COST_ES); n, m, t = tstat(tr); dr = drift(e, cost=COST_ES)
        g8 = m > 0 and t >= 2 and m - dr >= 0.10; G["G8 ES out of sample"] = g8
        say(f"## G8 ES out of sample — {'PASS' if g8 else 'FAIL'}: {n} trades, mean {m:+.3f}R, t {t:+.2f} | random 3-day long {dr:+.3f}R | edge {m - dr:+.3f}R\n")

    # G9 periods
    per = [(a, b, A3.shp(n1, a, b), A3.shp(v1, a, b)) for a, b in ((2012, 2022), (2023, 2024), (2025, 2026))]
    g9 = all(v >= n for _, _, n, v in per); G["G9 every period"] = g9
    say(f"## G9 every period — {'PASS' if g9 else 'FAIL'}: " + " | ".join(f"{a}-{str(b)[2:]} NEW {n:+.2f} V3 {v:+.2f}" for a, b, n, v in per))

    # G10 beyond R40
    Fx = F1[NEW].copy(); Fx["DIP"] = F1["DIP"].where(F1["R40"] == 0, 0.0); sx = sh(book(Fx, V3)); g10 = sx > sh(n1); G["G10 beyond R40"] = g10
    say(f"## G10 beyond R40 — {'PASS' if g10 else 'FAIL'}: V3 with DIP off on R40 days {sx:+.2f} vs NEW {sh(n1):+.2f}\n")

    # verdict
    ok = all(G.values())
    say("## Verdict"); say("| gate | result |"); say("|---|---|")
    for k, v in G.items(): say(f"| {k} | {'PASS' if v else 'FAIL'} |")
    say(f"\n**{sum(G.values())}/{len(G)} gates.** " + (
        "V3 (NEW + DIP) is the CANDIDATE for best found so far: on paper beside NEW from today; real money only after >= 6 months "
        f"(126 trading days) on paper, with V3's paper total above {mc((v1 / RUNIT).values, days=126)['p5']:+.1f}R (5th pct of a 126-day path) "
        "and DIP's paper fills within 0.87 pt of the backtest." if ok else
        "DIP does NOT join The Algo. It stays a shadow leg on paper only."))
    say("\n## סיכום"); say(f"- {sum(G.values())}/{len(G)} בדיקות עברו. " + ("DIP נכנס לאלגו כמועמד: נייר מהיום, כסף אמיתי רק אחרי 6 חודשים לפחות."
                                                                       if ok else "DIP לא נכנס לאלגו, נשאר רגל צל על נייר."))
    open(OUTF, "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
