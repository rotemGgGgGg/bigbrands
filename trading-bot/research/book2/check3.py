"""BOOK 2 - the three that passed strange7.py (19 Dec run), checked against what could fake them. Run once:
    python book2\\check3.py      -> book2\\CHECK3.md
Same rules and costs as strange7.py; nothing changed.
  S3 Asia-London USDJPY (long): USDJPY rose from ~80 to ~160 in 2012-2024, so a long-only rule can ride the trend.
     (a) the SHORT twin: a sell stop one tick under the Asia low, stop at the middle, exit 12:00 - if the breakout is
         the edge, this side should also make money (or at least beat its own mirror); if only the long side works it
         is the trend. (b) DRIFT twin: on the same days, a long at a random minute 02:00-08:00 with the same stop
         distance and exit - the drift a long gets for free.
  S5 Dip buyer (NQ): NQ rose for 15 years. DRIFT twin: buy the next open after a RANDOM day, sell at the close of the
     3rd day, same R definition - what any 3-day long made. The rule must beat it.
  S4 NY momentum (NQ): overlap with RDM, already live in our book. Share of S4 days on which RDM also trades, and in
     the same direction; S4's mean R on days RDM does not trade (what S4 adds to the book).
PASS for each: the rule beats its twin(s) by >= 0.10R in all three periods."""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import strange7 as S

OUT = []


def say(x=""): print(x, flush=True); OUT.append(x)


def per_means(rows):
    a = np.array(rows, float).reshape(-1, 2)
    return [a[a[:, 0] == p, 1].mean() if (a[:, 0] == p).any() else np.nan for p in range(3)], a[:, 1].mean() if len(a) else np.nan, len(a)


def line(name, rows):
    pm, m, n = per_means(rows)
    say(f"| {name} | {n} | " + " | ".join(f"{v:+.3f}" for v in pm) + f" | {m:+.3f} |")
    return pm


def asia_london_both(df, mk, rng):
    ix = df.index.values; Hh, Ll, Cc = df.h.values, df.l.values, df.c.values; tick = 0.001
    long_, short_, drift = [], [], []
    for day in pd.DatetimeIndex(np.unique(df.index.normalize())):
        pos = lambda ts: np.searchsorted(ix, np.datetime64(ts))
        a0, a1 = pos(day - pd.Timedelta(hours=5)), pos(day + pd.Timedelta(hours=2))
        if a1 - a0 < 200: continue
        hi, lo = Hh[a0:a1].max(), Ll[a0:a1].min(); mid = (hi + lo) / 2
        if hi - lo <= 0: continue
        w0, w8, w12 = a1, pos(day + pd.Timedelta(hours=8)), pos(day + pd.Timedelta(hours=12))
        if w12 - w0 < 100: continue
        p = S.per_of(day)
        if p < 0: continue
        hit = np.flatnonzero(Hh[w0:w8] >= hi + tick)
        if len(hit):
            k0 = w0 + hit[0]; e = hi + tick; d = e - mid
            r, _ = S.walk(Hh[k0:w12], Ll[k0:w12], Cc[k0:w12], 0, 1, e, mid, None, w12 - k0); long_.append((p, r - S.COST[mk] / d))
            k1 = int(rng.integers(w0, max(w0 + 1, w8)))           # drift twin: a long at a random minute 02:00-08:00, same stop size
            e1 = Cc[k1]; r1, _ = S.walk(Hh[k1 + 1:w12], Ll[k1 + 1:w12], Cc[k1 + 1:w12], 0, 1, e1, e1 - d, None, w12 - k1 - 1)
            drift.append((p, r1 - S.COST[mk] / d))
        hit = np.flatnonzero(Ll[w0:w8] <= lo - tick)
        if len(hit):
            k0 = w0 + hit[0]; e = lo - tick; d = mid - e
            r, _ = S.walk(Hh[k0:w12], Ll[k0:w12], Cc[k0:w12], 0, -1, e, mid, None, w12 - k0); short_.append((p, r - S.COST[mk] / d))
    return long_, short_, drift


def dip_drift(df, rng):
    rth = df.between_time("09:30", "15:59")
    d = rth.groupby(rth.index.normalize()).agg(o=("o", "first"), c=("c", "last"), n=("c", "size")); d = d[d.n >= 300]
    ret = d.c.pct_change(); sd = ret.rolling(20).std().shift(1)
    rule, drift = [], []
    for i in range(21, len(d) - 3):
        p = S.per_of(d.index[i + 1])
        if p < 0 or not np.isfinite(sd.iloc[i]): continue
        R1 = 1.5 * sd.iloc[i] * d.c.iloc[i]
        if ret.iloc[i] <= -1.5 * sd.iloc[i]:
            rule.append((p, (d.c.iloc[i + 3] - d.o.iloc[i + 1]) / R1 - S.COST["NQ"] / R1))
        j = int(rng.integers(21, len(d) - 3))                      # drift twin: a random day, same R definition
        Rj = 1.5 * sd.iloc[j] * d.c.iloc[j] if np.isfinite(sd.iloc[j]) else np.nan
        if np.isfinite(Rj) and S.per_of(d.index[j + 1]) == p:
            drift.append((p, (d.c.iloc[j + 3] - d.o.iloc[j + 1]) / Rj - S.COST["NQ"] / Rj))
    return rule, drift


def rdm_overlap(df):
    tr = S.s_ny_momentum(df)
    days = {pd.Timestamp(x["t"]).normalize(): x for x in tr}
    rth = df.between_time("09:00", "15:59")
    g = {d: x for d, x in rth.groupby(rth.index.normalize())}
    keys = sorted(g); both = 0; alone = []
    for i, dd in enumerate(keys):
        if dd not in days or i == 0: continue
        y, t = g[keys[i - 1]], g[dd]
        yr = y.between_time("09:30", "15:59")
        try:
            yd = np.sign(yr.c.iloc[-1] - yr.o.iloc[0]); td = np.sign(t.at_time("09:45").o.iloc[0] - t.at_time("09:00").o.iloc[0])
        except IndexError: continue
        rdm = int(td) if (yd and td and yd != td) else 0
        x = days[dd]
        if rdm: both += 1
        else: alone.append(x["R"])
    return len(days), both, np.mean(alone) if alone else np.nan, len(alone)


def main():
    rng = np.random.default_rng(11)
    say("# Book 2 — the three that passed, checked against trend and overlap (run once)"); say()
    jp, nq = S.load("USDJPY"), S.load("NQ")
    L, Sh, Dr = asia_london_both(jp, "USDJPY", rng)
    say("## S3 Asia-London USDJPY")
    say("| | trades | " + " | ".join(p for p, _, _ in S.PERS) + " | all |"); say("|---|---|---|---|---|---|")
    pl = line("long breakout (the rule)", L); ps = line("short breakout (sell stop under the Asia low)", Sh); pd_ = line("drift twin (long at a random minute)", Dr)
    ok3 = all(a - b >= 0.10 for a, b in zip(pl, pd_))
    say(f"\n**S3 vs drift: {'PASS' if ok3 else 'FAIL'}** · short side mean {np.nanmean(ps):+.3f}R (positive = the breakout works both ways)"); say()
    R5, D5 = dip_drift(nq, rng)
    say("## S5 Dip buyer NQ")
    say("| | trades | " + " | ".join(p for p, _, _ in S.PERS) + " | all |"); say("|---|---|---|---|---|---|")
    p5 = line("dip buyer (the rule)", R5); d5 = line("drift twin (any day, 3-day long)", D5)
    ok5 = all(a - b >= 0.10 for a, b in zip(p5, d5))
    say(f"\n**S5 vs drift: {'PASS' if ok5 else 'FAIL'}**"); say()
    n4, both, alone, na = rdm_overlap(nq)
    say("## S4 NY momentum vs RDM (already in the book)")
    say(f"S4 trade days {n4}; RDM also trades on {both} of them ({100 * both / max(n4, 1):.0f}%). S4 on days RDM does not trade: "
        f"{alone:+.3f}R over {na} trades - what S4 adds on top of RDM.")
    say()
    say("## סיכום")
    say(f"- S3 אסיה–לונדון ין: {'עבר את מבחן הטרנד' if ok3 else 'לא עבר את מבחן הטרנד: חלק גדול מהרווח הוא עליית הין'}; הצד הקצר {np.nanmean(ps):+.3f}R.")
    say(f"- S5 קונה ירידות: {'עבר את מבחן הטרנד' if ok5 else 'לא עבר את מבחן הטרנד: חלק גדול מהרווח הוא עליית הנאסד״ק'}.")
    say(f"- S4 מומנטום: חופף ל-RDM ב-{100 * both / max(n4, 1):.0f}% מהימים; בימים בלי RDM {alone:+.3f}R.")
    open(os.path.join(H, "CHECK3.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
