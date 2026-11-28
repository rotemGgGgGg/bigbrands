"""Is "OTE only when the leg has NO fair value gap" real, or an artifact of one definition?

ote_mega.py found it with 1-minute FVGs and no minimum gap. Here the same base OTE trades (entry 0.705, stop A,
target B + 0.27, NY 09:30-15:45, strict fills, 1 pt cost) are filtered with 16 FVG definitions:
bar size 1 / 2 / 3 / 5 minutes x minimum gap 0 / 1 / 3 / 5 points. If "no FVG" only works for one definition it is
noise; if it holds for most of them it is a real property of the legs.
Then, for the 1-minute / 0 pt version: one position at a time, by year, long vs short, AM vs PM, plus 12 random real
trades (NY time) to check on a chart.

    python dfr/ote_fvg_check.py      (~10 minutes)
"""
import itertools, numpy as np, pandas as pd
from dfr_zones import load
import ote_mega as OM

KEY = ("A", 0.27)


def has_fvg(s, d, jA, jB, k, gap):
    """any k-minute FVG in the leg direction between jA and jB (bars aligned to session minutes)."""
    a = (jA // k) * k; b = (jB // k + 1) * k
    if b - a < 3 * k: return False
    H = s["h"][a:b].reshape(-1, k).max(1); L = s["l"][a:b].reshape(-1, k).min(1)
    if d == 1: return bool(np.any(H[:-2] + gap < L[2:]))
    return bool(np.any(L[:-2] - gap > H[2:]))


def dstat(days, r):
    if len(r) < 20: return len(r), np.nan, np.nan
    df = pd.Series(r).groupby(np.asarray(days)).sum()
    return len(r), float(np.mean(r)), float(df.mean() / df.std(ddof=1) * np.sqrt(len(df)))


if __name__ == "__main__":
    S = load(); OM.prep(S); idx = [k for k, s in enumerate(S) if s["d"].year >= 2020 and k >= 20]
    E = []
    for k in idx:
        for e in OM.events(S[k], 0.705): e["day"] = S[k]["d"]; e["k"] = k; E.append(e)
    r = np.array([e["res"][KEY] for e in E]); days = np.array([e["day"] for e in E]); IS = np.array([e["day"].year <= 2023 for e in E])
    a0, b0 = dstat(days[IS], r[IS]), dstat(days[~IS], r[~IS])
    print(f"{len(E)} OTE trades. BASE: 2020-23 {a0[1]:+.3f}R t {a0[2]:.2f} | 2024-26 {b0[1]:+.3f}R t {b0[2]:.2f}\n")
    print(" FVG bars  min gap | no-FVG keep | 2020-23 avgR  t(d) | 2024-26 avgR  t(d) | with-FVG 2024-26 avgR")
    held = 0
    for k, gap in itertools.product((1, 2, 3, 5), (0.0, 1.0, 3.0, 5.0)):
        m = np.array([not has_fvg(S[e["k"]], e["d"], e["jA"], e["jB"], k, gap) for e in E])
        a, b = dstat(days[IS & m], r[IS & m]), dstat(days[~IS & m], r[~IS & m]); w = dstat(days[~IS & ~m], r[~IS & ~m])
        ok = a[1] > a0[1] and b[1] > b0[1]; held += ok
        print(f"  {k} min    {gap:4.0f} pt |   {100 * m.mean():4.0f}%    |   {a[1]:+.3f} {a[2]:5.2f}  |   {b[1]:+.3f} {b[2]:5.2f}  |   {w[1]:+.3f}   {'better in both' if ok else ''}", flush=True)
    print(f"\n'No FVG' beats the base in both periods for {held} of 16 definitions.\n")

    m = np.array([not has_fvg(S[e["k"]], e["d"], e["jA"], e["jB"], 1, 0.0) for e in E])
    K = [e for e, x in zip(E, m) if x]; L = OM.live(K)
    if len(L) < 30: raise SystemExit("too few no-FVG trades for the one-position test")
    rr = np.array([e["res"][KEY] for e in L]); dd = np.array([e["day"] for e in L])
    print("ONE POSITION AT A TIME, no 1-minute FVG in the leg:")
    for lo, hi in ((2020, 2023), (2024, 2026)):
        sel = np.array([lo <= d.year <= hi for d in dd]); x = rr[sel]
        df = pd.Series(x).groupby(dd[sel]).sum(); eq = np.cumsum(x)
        print(f"  {lo}-{hi}: {len(x)} trades, {len(x) / len(df):.1f}/day, win {100 * (x > 0).mean():.1f}%, {x.mean():+.3f}R/trade,"
              f" daily t {df.mean() / df.std(ddof=1) * np.sqrt(len(df)):.2f}, maxDD {(eq - np.maximum.accumulate(eq)).min():.0f}R, longest losing streak "
              f"{max((len(list(g)) for v, g in itertools.groupby(x < 0) if v), default=0)}")
    print("  by year R: " + "  ".join(f"{y}:{rr[[d.year == y for d in dd]].sum():+.0f}" for y in range(2020, 2027)))
    for nm, f in (("long", lambda e: e["d"] == 1), ("short", lambda e: e["d"] == -1), ("AM 09:30-12:00", lambda e: e["j"] < 1080), ("PM 12:00-15:45", lambda e: e["j"] >= 1080)):
        x = [e for e in L if f(e)]; a = dstat([e["day"] for e in x if e["day"].year <= 2023], [e["res"][KEY] for e in x if e["day"].year <= 2023])
        b = dstat([e["day"] for e in x if e["day"].year >= 2024], [e["res"][KEY] for e in x if e["day"].year >= 2024])
        print(f"  {nm:15}: 2020-23 {a[1]:+.3f}R t {a[2]:.2f} | 2024-26 {b[1]:+.3f}R t {b[2]:.2f}")
    hm = lambda j: f"{(18 * 60 + j) // 60 % 24:02d}:{(18 * 60 + j) % 60:02d}"
    rng = np.random.default_rng(5); pick = sorted(rng.choice(len(L), size=min(12, len(L)), replace=False), key=lambda q: (L[q]["day"], L[q]["j"]))
    print("\n12 RANDOM TRADES to check on a 1-minute NQ chart (NY time; TradingView MNQ1! is shifted by the roll adjustment):")
    print("  date        leg A (time)        leg B (time)        entry time  dir    entry      stop     target   result")
    for q in pick:
        e = L[q]; d = e["d"]; e705 = e["B"] - d * 0.705 * e["size"]
        print(f"  {e['day'].date()}  {e['A']:9.2f} ({hm(e['jA'])})  {e['B']:9.2f} ({hm(e['jB'])})   {hm(e['j'])}     {'long ' if d == 1 else 'short'} {e705:9.2f} "
              f"{e['A'] - d * 0.5:9.2f} {e['B'] + d * 0.27 * e['size']:9.2f}   {e['res'][KEY]:+.2f}R")
