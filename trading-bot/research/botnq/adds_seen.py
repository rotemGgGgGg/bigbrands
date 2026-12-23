"""Does his chart show ADDS (a second entry after price went against him)? For every charted trade, on real ticks: how far did price go
against the touch entry before the small target was reached?   python botnq/adds_seen.py -> botnq/adds_seen.md   (arrow heads counted by eye on 14x crops)"""
import os, glob, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); TD = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "ticks"); OUT = []
def say(s=""): print(s, flush=True); OUT.append(s)
HEADS = {("2026-11-16", "14:08"): (1, 2), ("2026-11-17", "13:35"): (1, 2), ("2026-11-18", "16:33"): (1, 2), ("2026-11-20", "14:04"): (1, 3), ("2026-11-20", "16:56"): (2, 1), ("2026-11-23", "15:55"): (2, 2), ("2026-11-24", "13:14"): (2, 1), ("2026-11-25", "13:24"): (3, 1), ("2026-12-01", "13:00"): (2, 1)}
f = [x for x in glob.glob(os.path.join(TD, "MNQ *.Last.npz")) if "12-26" in x][0]; z = np.load(f); t = z["t"]; p = z["p"].astype(float)
at = lambda d, m: np.searchsorted(t, (pd.Timestamp(d) + pd.Timedelta(minutes=m)).tz_localize("America/New_York").tz_convert("UTC").value); mn = lambda s: int(s[:2]) * 60 + int(s[3:]) - 420
say("date side bar(Israel) | arrow heads in / out | level | adverse points before +3 / +4 / +5 / +10 | seconds to +4 | adverse in his bar after entry"); R = []
for r in pd.read_csv(os.path.join(H, "trades_exact.csv")).itertuples():
    s = 1 if r.side == "long" else -1; m0, m1 = mn(r.t0), mn(r.t1) + 1; a, b = (0, 360) if m0 < 600 else (540, 605); w = p[at(r.date, a):at(r.date, b)]; lv = w.max() if s == 1 else w.min(); i, e = at(r.date, m0 - 1), at(r.date, 960); x = (p[i:e] - lv) * s; h = np.flatnonzero(x >= 0); inb = i + h[0] < at(r.date, m1) if len(h) else False
    if not inb: say(f"{r.date} {r.side:5s} {r.t0} | {HEADS.get((r.date, r.t0), (1, 1))} | level {lv:.2f} not touched in his bar"); continue
    k = i + h[0]; x = (p[k:e] - lv) * s; adv = [max(0, -x[:np.argmax(x >= v) + 1].min()) if (x >= v).any() else np.nan for v in (3.25, 4.25, 5.25, 10.25)]; sec = (t[k + np.argmax(x >= 4.25)] - t[k]) / 1e9; ab = max(0, -(p[k:max(k + 1, at(r.date, m1))] - lv).min() if s == 1 else (p[k:max(k + 1, at(r.date, m1))] - lv).max())
    hd = HEADS.get((r.date, r.t0), (1, 1)); R.append((hd, adv, sec, ab, inb)); say(f"{r.date} {r.side:5s} {r.t0} | {hd[0]} / {hd[1]} | {lv:.2f}{'' if inb else ' (not touched in his bar)'} | " + " / ".join(f"{v:5.2f}" for v in adv) + f" | {sec:6.1f} | {ab:.2f}")
ok = [q for q in R if q[4]]; g = lambda c: [q[1][1] for q in ok if c(q)]
say(f"\nseveral heads on the ENTRY: {sum(q[0][0]>1 for q in R)} of {len(R)} matched trades; on the EXIT: {sum(q[0][1]>1 for q in R)}; both {sum(min(q[0])>1 for q in R)} (16 Dec 06:03, no ticks: exit looks double, blurred)")
say("time from the touch to +4, seconds: " + ", ".join(f"{v:.1f}" for v in sorted(q[2] for q in ok)))
for X_ in (1, 2, 3, 5, 8, 10): say(f"   an add at {X_:2d} points against: would show on {sum(q[1][1]>=X_ for q in ok)} trades, of them with several entry heads {sum(q[1][1]>=X_ and q[0][0]>1 for q in ok)}; several entry heads without such a move {sum(q[1][1]<X_ and q[0][0]>1 for q in ok)}")
say(f"adverse before +4: several entry heads {sorted(g(lambda q: q[0][0]>1))} | one entry head {sorted(g(lambda q: q[0][0]==1))}")
open(os.path.join(H, "adds_seen.md"), "w").write("\n".join(OUT) + "\n")
