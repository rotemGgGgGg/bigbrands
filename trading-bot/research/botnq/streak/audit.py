"""Second, independent writing of the faster version B and of the account, straight from the raw minute bars; imports none of the other scripts. Compared with chosen_trades.csv.   python audit.py
Rules: range 09:00-10:04 bars; first touch of the high = long, of the low = short, 10:05-12:59; only if the level is above (long) / below (short) the 18:00 open; no Wednesday; one position; target 10 from the average, one add 20 against, stop 250; flat at 15:59 close."""
import os, numpy as np, pandas as pd
z = np.load(os.path.expanduser("~/edge-data/databento/NQ.npz")); t = pd.to_datetime(z["t"] * 60, unit="s", utc=True).tz_convert("America/New_York"); X = pd.DataFrame({k: z[k].astype(float) for k in "ohlc"}, index=t); X = X[~X.index.duplicated()].sort_index(); X = X[X.index >= "2023-10-20"]
SLIP, FEE = 1.25, .95; out = []; X["ses"] = (X.index.tz_localize(None) + pd.Timedelta(hours=6)).normalize()
for ses, D in X.groupby("ses"):
    if ses < pd.Timestamp("2023-10-23") or ses.weekday() in (2, 5, 6) or len(D) < 600: continue
    op = D.o.iloc[0]; m = D.index.hour * 60 + D.index.minute; same = D.index.tz_localize(None).normalize() == ses; rg = D[same & (m >= 540) & (m < 605)]; dy = D[same & (m >= 605) & (m < 960)]
    if len(rg) < 33 or not len(dy): continue
    hi, lo = rg.h.max(), rg.l.min(); done = {1: False, -1: False}; pos = None
    for ts, r in dy.iterrows():
        mm = ts.hour * 60 + ts.minute; new = False; touched = []
        if mm < 780:
            if r.h >= hi and not done[1]: done[1] = True; touched.append((1, hi))
            if r.l <= lo and not done[-1]: done[-1] = True; touched.append((-1, lo))
        if pos is None and not (out and out[-1][0] == ses and out[-1][6] == mm):
            for s, lv in touched:
                if pos is None and (lv - op) * s > 0: e = (max(lv, r.o) if s > 0 else min(lv, r.o)) + s * SLIP; pos = dict(s=s, e=e, adds=0, m=mm, worst=0., lv=lv); new = True
        if pos is None: continue
        s, e = pos["s"], pos["e"]; up = (r.h - e) if s > 0 else (e - r.l); dn = (e - r.l) if s > 0 else (r.h - e)
        if new:                                                                              # entry bar: the far side counts only if it came after the touch; which side was nearer the open tells
            near = (r.h - r.o < r.o - r.l) if s > 0 else (r.o - r.l < r.h - r.o)
            if not near: dn = -(r.c - e) * s
        need = 10 - 10 * pos["adds"] + .25; addnow = pos["adds"] == 0 and dn >= 20.25; pos["worst"] = max(pos["worst"], dn); p = None
        if up >= need and dn < 250 and (new or not addnow): p = (pos["adds"] + 1) * (10 - FEE)
        elif dn >= 250: k = 1; p = (k + 1) * (-max(250, 0 if new else -(r.o - e) * s) - .75 + 10 * k - FEE)
        else:
            if addnow: pos["adds"] = 1
            if ts == dy.index[-1]: k = pos["adds"]; p = (k + 1) * ((r.c - e) * s - .25 + 10 * k - FEE)
        if p is not None: out.append((ses, s, pos["m"], pos["lv"], p, pos["adds"], mm, pos["worst"])); pos = None
A = pd.DataFrame(out, columns="day side minute level pts adds exit worst".split()); C = pd.read_csv("chosen_trades.csv", parse_dates=["day"]); J = A.merge(C, on=["day", "side"], how="outer", suffixes=("", "_c"), indicator=True); b = J[J._merge == "both"]
print(f"independent: {len(A)} trades, {(A.pts<=0).sum()} losers, mean {A.pts.mean():+.2f}, longest {max(np.diff(np.flatnonzero(np.r_[True,(A.pts<=0).values,True]))-1)} | file: {len(C)}, {(C.pts<=0).sum()}, {C.pts.mean():+.2f} | common {len(b)}, same points {np.mean(abs(b.pts-b.pts_c)<.06):.1%}, only here {(J._merge=='left_only').sum()}, only there {(J._merge=='right_only').sum()}")
print(b[abs(b.pts - b.pts_c) >= .06][["day", "side", "minute", "minute_c", "pts", "pts_c", "adds", "adds_c"]].to_string()); print(J[J._merge != "both"][["day", "side", "minute", "minute_c", "pts", "pts_c", "_merge"]].to_string())
def account(T, ne, nf):                                                                     # plain account, one after another; the worst open loss is taken as if it came before the exit
    st, bal, floor, top, best, n0, log, acc, burn, pay, start = "eval", 0., -4500., 0., 0., 0, [], 1, 0, [], T.day.iloc[0]; first = True
    for d, G in T.groupby("day"):
        b0 = bal; n = ne if st == "eval" else nf; dead = False; n0 += 1
        for r in G.itertuples():
            k = r.adds; w = max(r.worst, 0); openloss = max(((k + 1) * w - 20 * k * (k + 1) / 2 + .95 * (k + 1)), -r.pts) * 2 * n
            if st == "fund" and r.pts > 0: top = max(top, bal + r.pts * 2 * n); floor = max(floor, min(100, top - 4500))
            if bal - openloss <= floor: dead = True; break
            bal += r.pts * 2 * n
        if dead: burn += 1; log.append((str(d.date()), "burned in " + st)); acc += 1; st, bal, floor, top, best, n0 = "eval", 0., -4500., 0., 0., 0; continue
        top = max(top, bal); floor = max(floor, min(0 if st == "eval" else 100, top - 4500)); best = max(best, bal - b0)
        if st == "eval" and bal >= 9000 and n0 >= 2 and best <= .5 * bal: log.append((str(d.date()), f"passed, best day {best/bal:.0%} of the profit")); st, bal, floor, top, n0 = "fund", 0., -4500., 0., 0
        elif st == "fund" and bal - 4600 >= 500: pay.append((d, .9 * (bal - 4600))); bal = 4600.
    return acc, burn, len(pay), sum(p for _, p in pay) - 200 * acc, (pay[0][0] - start).days / 30.4 if pay else None, log
for e, f in ((8, 4), (8, 5), (10, 5), (10, 6)): a = account(A, e, f); print(f"account {e} then {f}: bought {a[0]}, burned {a[1]}, payouts {a[2]}, net ${a[3]:,.0f}, first payout month {a[4]:.1f}", a[5][:4])
