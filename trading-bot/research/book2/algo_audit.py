"""ALGO AUDIT - hunt for bugs and technical errors in The Algo v3 (v2's 8 legs + DIP) before it goes on Edge Lab.
    python book2\\algo_audit.py     (~10-20 min)  -> book2\\ALGO_AUDIT.md

Suspects found by reading the code (19 Dec 2026), each measured here, not assumed:
 B1 CONTRACT ROLLS. databento NQ.v.0 is NOT back-adjusted: on the session it switches contract (Databento switches at
    00:00 UTC, inside the evening) prices jump by the calendar spread (~0.3-1 %). A real trader on the front contract
    never sees that jump. Legs that hold across 00:00 UTC on a roll session book the jump as profit or loss:
      ASIA-VXN (18:00 -> 03:00 long, roll weeks NOT skipped)  -> fix: subtract the gap on roll sessions
      DIP (3-day hold, close-to-close signal)                  -> fix: back-adjust the daily prices
      R54 (week-long long; sessions chained from 18:00)        -> fix: subtract the gap if a roll session falls inside
      R31 (signal = overnight range and overnight move)        -> fix: skip roll sessions (the gap fakes the signal)
    R58 skips roll weeks already; RDM, NB, R40 trade inside RTH only (after the switch).
 B2 DIP BOOKING. book_test / dip_full spread each DIP trade's R evenly over its 3 days. That smooths the leg, lowers
    its std, raises its weight and hides its drawdown. Fix: mark to market every day (close-to-close).
 B3 R54 BOOKING. The whole post-opex week is booked on its Friday. Fix: book each session on its own day.
 B4 Causality of DIP: every signal re-derived with data truncated at the signal day's close must be identical.
 B5 Integrity: NaN / inf / duplicate days in the leg frame, DIP entry days missing from the calendar, the book's
    realised vol per year (scaled to 10 %), each leg's share of the book's risk, and the 10 biggest days (data spikes).

VERDICT RULE (fixed before the run): a BUG that matters = after all fixes, V3's Sharpe drops by more than 0.10 OR its
max DD deepens by more than 1.0 point OR its Monte Carlo 5th-pct one-year DD deepens by more than 1.0R, OR any B4/B5
integrity check fails. Otherwise: clean."""
import os, sys, json, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(H, "..", "prop")
sys.path.insert(0, H); sys.path.insert(0, P)
import strange7 as S7
import algo5 as A5, algo_book as AB
from algo4 import dd
A3, L5, L31 = A5.A3, A5.L5, A5.L31
NEW = list(AB.BOOK); V3 = NEW + ["DIP"]; RUNIT = AB.RUNIT
OUT = []


def say(x=""): print(x, flush=True); OUT.append(x)


def sh(r): return float(r.mean() / (r.std(ddof=1) + 1e-12) * np.sqrt(252)) if len(r) > 40 else float("nan")


def roll_gaps(S):
    """{session date: gap in points}: NQ_rolls.json when present, plus a > 0.3 % jump across the UTC-midnight minute on
    day 5-22 of Mar / Jun / Sep / Dec (same method as pipe/ml_lab.roll_gaps)."""
    out = {}; f = S7.DATA + "databento/NQ_rolls.json"
    if os.path.exists(f): out.update({pd.Timestamp(k): float(g) for k, g in json.load(open(f)).items()})
    src = "NQ_rolls.json + data" if out else "data only (no NQ_rolls.json)"
    for s in S:
        d = s["d"]
        if d.month not in (3, 6, 9, 12) or not (5 <= d.day <= 22) or d in out: continue
        st = (d - pd.Timedelta(hours=6)).tz_localize("America/New_York").tz_convert("UTC")
        m0 = int(((st.normalize() + pd.Timedelta(days=1)) - st) / pd.Timedelta(minutes=1))
        if not (10 <= m0 < 1370): continue
        j = float(s["c"][m0 + 4]) - float(s["c"][m0 - 5])
        if abs(j) > 0.003 * float(s["c"][m0 - 5]): out[d] = j
    return out, src


def daily(df):
    rth = df.between_time("09:30", "15:59")
    d = rth.groupby(rth.index.normalize()).agg(o=("o", "first"), c=("c", "last"), n=("c", "size"))
    return d[d.n >= 300]


def signals(d, k=1.5, hold=3):
    ret = d.c.pct_change(); sd = ret.rolling(20).std().shift(1)
    return [(i, 1.5 * sd.iloc[i] * d.c.iloc[i]) for i in range(21, len(d) - hold) if ret.iloc[i] <= -k * sd.iloc[i]]


def dip_spread(d, idx, cost=0.87, hold=3):
    out = pd.Series(0.0, index=idx)
    for i, R1 in signals(d):
        r = (d.c.iloc[i + hold] - d.o.iloc[i + 1]) / R1 - cost / R1; p = idx.searchsorted(d.index[i + 1])
        for k in range(hold):
            if p + k < len(idx): out.iloc[p + k] += r / hold
    return out


def dip_mtm(d, idx, cost=0.87, hold=3):
    out = pd.Series(0.0, index=idx); miss = 0
    for i, R1 in signals(d):
        for j in range(i + 1, i + hold + 1):
            pnl = (d.c.iloc[j] - (d.o.iloc[i + 1] if j == i + 1 else d.c.iloc[j - 1])) / R1 - (cost / R1 if j == i + 1 else 0)
            p = idx.searchsorted(d.index[j]); miss += p >= len(idx) or idx[min(p, len(idx) - 1)] != d.index[j]
            if p < len(idx): out.iloc[p] += pnl
    return out, miss


def backadjust(d, gaps):
    d = d.copy()
    for g, v in gaps.items(): d.loc[d.index < g, ["o", "c"]] += v
    return d


def r54_rows(gaps, mtm):
    S = L5.S1.load("NQ"); cost = L5.S1.COSTS["NQ"]; Wd = {}; out = []; hit = 0
    for s in S: Wd.setdefault(L5.wk(s), []).append(s)
    for w in sorted(Wd):
        ss = Wd[w]
        if ss[-1]["d"].year < 2012 or len(ss) < 3 or w not in L5.AFTER: continue
        rs = []
        for j, s in enumerate(ss):
            a = float(s["o"][L5.R0]) if j == 0 else float(s["o"][0]); b = float(s["c"][L5.X1555]) if j == len(ss) - 1 else float(s["c"][-1])
            g = b - (gaps.get(s["d"], 0.0) if j > 0 else 0.0); hit += j > 0 and s["d"] in gaps; rs.append((s["d"], g / a))
        c = cost / float(ss[0]["o"][L5.R0])
        if mtm: out += [(dd_, r - 1, c if j == 0 else 0.0) for j, (dd_, r) in enumerate(rs)]
        else: out.append((ss[-1]["d"], float(np.prod([r for _, r in rs])) - 1, c))
    return out, hit


def book(F, names):
    r = A5.combine(F, names); return r[r.index.year >= 2012]


def mc_dd(x, n=5000, seed=5):
    rg = np.random.default_rng(seed); d = []
    for _ in range(n):
        q = np.cumsum(np.concatenate([x[s:s + 20] for s in rg.integers(0, len(x) - 20, 13)])[:252])
        d.append((q - np.maximum.accumulate(np.r_[0, q])[1:]).min())
    return float(np.percentile(d, 5))


def stats(r):
    p = lambda a, b: A3.shp(r, a, b)
    return dict(sh=sh(r), p1=p(2012, 2022), p2=p(2023, 2024), p3=p(2025, 2026), ann=100 * A5.ann(r), dd=100 * dd(r), mc=mc_dd((r / RUNIT).values))


def main():
    say("# ALGO AUDIT — The Algo v3 (v2 + DIP): bugs and technical errors\n")
    import dfr_zones
    print("building legs (several minutes) ...", flush=True)
    Sx = dfr_zones.load(); D = A5.NI.prep(Sx); Smap = {s["d"]: s for s in Sx}
    F = A3.frame(A5.legs(Sx, D, 1.0)); idx = F.index
    gaps, src = roll_gaps(Sx); gaps = {k: v for k, v in gaps.items() if k.year >= 2011}
    say(f"## B1 contract rolls — {len(gaps)} roll sessions found ({src}); median gap {np.median(list(gaps.values())):+.1f} pt")
    say("Last 6: " + ", ".join(f"{k.date()} {v:+.1f}" for k, v in sorted(gaps.items())[-6:]))
    bad = []

    # ASIA-VXN
    rows = L5.r56("NQ"); on = [(d, g, c) for d, g, c in rows if d in gaps]
    fixed = [(d, g - (gaps[d] / float(Smap[d]["o"][0]) if d in gaps and d in Smap else 0.0), c) for d, g, c in rows]
    say(f"- ASIA-VXN: {len(on)} of {len(rows)} trades on roll sessions; they booked {1e4 * sum(g - c for _, g, c in on):+.0f} bp in total "
        f"(the leg's total {1e4 * sum(g - c for _, g, c in rows):+.0f} bp) -> fixed")
    # R31
    rows31 = L31.trades("NQ"); on31 = [(d, g, c) for d, g, c in rows31 if d in gaps]
    say(f"- R31: {len(on31)} of {len(rows31)} trades on roll sessions, {1e4 * sum(g - c for _, g, c in on31):+.0f} bp -> skipped")
    # R54
    r54_pub = L5.r54("NQ"); r54_fix, hit = r54_rows(gaps, mtm=True)
    say(f"- R54: {hit} roll sessions inside post-opex weeks -> gap removed; and booked per session (B3)")
    # R58
    on58 = [d for d, _, _ in L5.r58("NQ") if d in gaps]; say(f"- R58: {len(on58)} trades on roll sessions (should be 0)")
    if on58: bad.append("R58 trades on roll sessions")

    # DIP
    nq = daily(S7.load("NQ")); nqa = backadjust(nq, gaps)
    sig_raw = {nq.index[i] for i, _ in signals(nq)}; sig_adj = {nqa.index[i] for i, _ in signals(nqa)}
    cross = 0
    for i, _ in signals(nq):
        cross += any(nq.index[i + 1] < g <= nq.index[i + 3] for g in gaps)
    say(f"- DIP: {cross} of {len(sig_raw)} trades hold across a roll; signals raw {len(sig_raw)}, back-adjusted {len(sig_adj)} "
        f"(only raw {len(sig_raw - sig_adj)}, only adjusted {len(sig_adj - sig_raw)})\n")

    # B4 causality
    mism = 0
    for i, _ in signals(nq)[:: max(1, len(signals(nq)) // 100)]:
        t = nq.iloc[:i + 1]; ret = t.c.pct_change(); sd = ret.rolling(20).std().shift(1)
        mism += not (ret.iloc[-1] <= -1.5 * sd.iloc[-1])
    say(f"## B4 DIP causality — {'PASS' if mism == 0 else 'FAIL'}: {mism} of ~100 signals change when the data stops at the signal day")
    if mism: bad.append("DIP look-ahead")

    # build the four books
    Fp = F.copy(); Fp["DIP"] = dip_spread(nq, idx)
    Ff = F.copy(); Ff["ASIA-VXN"] = A3.frame({"x": A5.ser(fixed)})["x"].reindex(idx).fillna(0.0)
    Ff["R31"] = A3.frame({"x": A5.ser([r for r in rows31 if r[0] not in gaps])})["x"].reindex(idx).fillna(0.0)
    Ff["R54"] = A3.frame({"x": A5.ser(r54_fix)})["x"].reindex(idx).fillna(0.0)
    dm, miss = dip_mtm(nqa, idx); Ff["DIP"] = dm
    re54, _ = r54_rows({}, mtm=False); ok54 = len(re54) == len(r54_pub) and np.allclose([g for _, g, _ in re54], [g for _, g, _ in r54_pub])
    say(f"(rebuild check: my R54 without fixes reproduces the published R54: {ok54})")
    if not ok54: bad.append("R54 rebuild mismatch")

    # B5 integrity
    say("\n## B5 integrity")
    nan = int(np.isnan(Ff[V3].values).sum() + np.isinf(Ff[V3].values).sum()); dup = int(Ff.index.duplicated().sum())
    say(f"- NaN/inf in legs: {nan} | duplicate days: {dup} | DIP days not in the calendar: {miss}")
    if nan or dup: bad.append("NaN/duplicates")
    vf = book(Ff, V3); vol = vf.groupby(vf.index.year).std() * np.sqrt(252) * 100
    say("- realised vol per year (target 10 %): " + ", ".join(f"{y} {v:.1f}" for y, v in vol.items()))
    vall = float(vf.std() * np.sqrt(252) * 100); say(f"- realised vol 2012-26: {vall:.1f}%")
    if not 8 <= vall <= 12: bad.append("vol scaling off")
    X = Ff[V3]; w = 1 / X[X.index.year <= 2019].std(); C = (X * w).cov().values; ww = np.ones(len(V3))
    share = ww * (C @ ww) / (ww @ C @ ww)
    say("- share of the book's risk: " + ", ".join(f"{n} {100 * s:.0f}%" for n, s in zip(V3, share)))
    if share.max() > 0.35: bad.append(f"one leg holds {100 * share.max():.0f}% of the risk")
    top = vf.abs().sort_values(ascending=False).head(10); contrib = (X * w).div(len(V3))
    say("- 10 biggest book days (date, book %, biggest leg):")
    for d in top.index:
        row = contrib.loc[d]; say(f"    {d.date()} {100 * vf[d]:+.2f}% — {row.abs().idxmax()} ({100 * row[row.abs().idxmax()] / max(abs(row.sum()), 1e-12):.0f}% of the day)")
    t10 = float(vf.loc[vf.sort_values(ascending=False).head(10).index].sum() / vf.sum())
    say(f"- the 10 best days make {100 * t10:.0f}% of all profit")
    if t10 > 0.5: bad.append("profit from a few days")

    # compare
    say("\n## Books before / after the fixes")
    say("| book | Sharpe | 2012-22 | 2023-24 | 2025-26 | % a year | max DD | MC 5th pct 1-yr DD (R) |"); say("|---|---|---|---|---|---|---|---|")
    R = {}
    for nm, Fx, names in (("v2 published", F, NEW), ("v2 fixed (B1, B3)", Ff, NEW), ("v3 published (DIP spread)", Fp, V3), ("v3 fixed (B1, B2, B3)", Ff, V3)):
        s = stats(book(Fx, names)); R[nm] = s
        say(f"| {nm} | {s['sh']:+.2f} | {s['p1']:+.2f} | {s['p2']:+.2f} | {s['p3']:+.2f} | {s['ann']:+.1f}% | {s['dd']:.1f}% | {s['mc']:.1f} |")
    say("\nLeg by leg, Sharpe published -> fixed: " + ", ".join(f"{n} {sh(Fp[n][Fp.index.year >= 2012]):+.2f}->{sh(Ff[n][Ff.index.year >= 2012]):+.2f}"
                                                            for n in ("ASIA-VXN", "R31", "R54", "DIP")))
    a, b = R["v3 published (DIP spread)"], R["v3 fixed (B1, B2, B3)"]
    hurt = a["sh"] - b["sh"] > 0.10 or b["dd"] < a["dd"] - 1.0 or b["mc"] < a["mc"] - 1.0
    say("\n## Verdict")
    if hurt or bad:
        say(f"BUG — Sharpe {a['sh']:+.2f} -> {b['sh']:+.2f}, % a year {a['ann']:+.1f} -> {b['ann']:+.1f}, max DD {a['dd']:.1f}% -> {b['dd']:.1f}%, "
            f"MC DD {a['mc']:.1f} -> {b['mc']:.1f}R" + (f"; integrity: {', '.join(bad)}" if bad else ""))
        say(f"רותם מצאתי באג. Sharpe ‏{a['sh']:.2f} → {b['sh']:.2f}, רווח בשנה {a['ann']:.1f}% → {b['ann']:.1f}%, DD ‏{a['dd']:.1f}% → {b['dd']:.1f}%.")
    else:
        say(f"CLEAN — after every fix: Sharpe {b['sh']:+.2f}, % a year {b['ann']:+.1f}, max DD {b['dd']:.1f}% (published {a['sh']:+.2f} / {a['dd']:.1f}%)")
        say("רותם עלה לdedge אתה על הגל הכל נראה טוב נחכה לנייר")
    open(os.path.join(H, "ALGO_AUDIT.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
