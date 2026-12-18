"""rg_trades1 decoding, step 2: rebuild every dated screenshot trade from the data and record what was on the chart at entry.
    python decode\\rg_context.py          -> decode\\rg_context.md (and printed)

For each trade (decode/rg_trades.csv: date, side, NY time window, entry / stop / target read off the screenshot, if any):
  entry minute = the first minute in the window that trades through the entry price (no price: the window's extreme bar
  for the reversal side, i.e. the low for a long / the high for a short, + 1 minute)
  outcome      = target or stop first, from the data (checks the screenshot's claim)
Context at the entry minute (only data up to that minute):
  killzone     Asia 20:00-00:00 · London 02:00-05:00 · NY AM 07:00-10:00 · NY lunch 12:00-13:30 · NY PM 13:30-16:00 · other
  QT           minutes from the nearest Quarterly-Theory open: day 18:00 / true day open 00:00, the 6-hour sessions'
               true opens 19:30 · 01:30 · 07:30 · 13:30, and the 90-minute cycles' true opens (cycle start + 22.5 min,
               e.g. 03:22:30, 09:22:30)
  sweep        the minutes since the last 60-minute low (long) / high (short) was taken before entry, and by how much
  FVG          a 1-minute fair value gap in the trade's direction formed in the 15 minutes before entry, and whether the
               entry price is inside it; same on 5-minute bars (30 minutes)
  SMT          NQ made a new 30-minute low (long) / high (short) in the 15 minutes before entry while ES did not
  premium      the price vs the middle of yesterday's RTH range and of last week's range (discount < 50 % < premium)
Data: $EDGE_DATA/databento NQ.npz + NQ_forward.npz, ES.npz."""
import os, sys, numpy as np, pandas as pd

DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "databento")
H = os.path.dirname(os.path.abspath(__file__))
OUT = []


def say(x=""): print(x, flush=True); OUT.append(x)


def load(sym):
    z = dict(np.load(os.path.join(DATA, f"{sym}.npz")))
    fw = os.path.join(DATA, f"{sym}_forward.npz")
    if os.path.exists(fw):
        f = dict(np.load(fw)); z = {k: np.r_[z[k], f[k]] for k in ("t", "o", "h", "l", "c")}
    t = pd.to_datetime(z["t"].astype(np.int64) * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
    df = pd.DataFrame({k: z[k] for k in ("o", "h", "l", "c")}, index=t)
    df = df[~df.index.duplicated(keep="last")].sort_index()
    return df[df.index >= "2025-07-01"]


def killzone(ts):
    m = ts.hour * 60 + ts.minute
    for nm, a, b in (("Asia", 1200, 1440), ("London", 120, 300), ("NY AM", 420, 600), ("NY lunch", 720, 810), ("NY PM", 810, 960)):
        if a <= m < b: return nm
    return "other"


def qt_dist(ts):
    """minutes to the nearest Quarterly-Theory open (signed: + = after it)"""
    m = (ts.hour * 60 + ts.minute - 1080) % 1440            # minutes since 18:00
    opens = {"18:00 day": 0, "00:00 TDO": 360, "19:30": 90, "01:30": 450, "07:30": 810, "13:30": 1170}
    for k in range(16): opens[f"cycle {((1080 + 90 * k + 22) // 60) % 24:02d}:{(1080 + 90 * k + 22) % 60:02d}"] = 90 * k + 22.5
    best = min(opens.items(), key=lambda kv: abs(m - kv[1]))
    return best[0], m - best[1]


def fvg(bars, side):
    """fair value gaps in the trade's direction: (low, high) zones; bullish gap = low[i] > high[i-2]"""
    h, l = bars.h.values, bars.l.values; out = []
    for i in range(2, len(bars)):
        if side == 1 and l[i] > h[i - 2]: out.append((h[i - 2], l[i]))
        if side == -1 and h[i] < l[i - 2]: out.append((h[i], l[i - 2]))
    return out


def main():
    NQ, ES = load("NQ"), load("ES")
    T = pd.read_csv(os.path.join(H, "rg_trades.csv")).rename(columns={"from": "t0"})
    rows = []
    for r in T.itertuples():
        side = 1 if r.side == "long" else -1
        day = pd.Timestamp(r.date)
        hm = lambda s: pd.Timedelta(hours=int(s[:2]), minutes=int(s[3:]))
        a, b = day + hm(r.t0), day + hm(r.to)
        w = NQ[(NQ.index >= a) & (NQ.index <= b)]
        if not len(w): rows.append(dict(id=r.id, note="no data in window")); continue
        if pd.notna(r.entry):
            hit = w[(w.l <= r.entry) & (w.h >= r.entry)]
            et = hit.index[0] if len(hit) else w.index[0]; e = float(r.entry) if len(hit) else float(w.c.iloc[0]); how = "price" if len(hit) else "window start"
        else:
            ext = w.l.idxmin() if side == 1 else w.h.idxmax(); et = ext + pd.Timedelta(minutes=1)
            e = float(NQ.c.get(et, w.c.iloc[-1])); how = "after the window's extreme"
        past = NQ[NQ.index <= et]
        # outcome
        stop = float(r.stop) if pd.notna(r.stop) else None; tgt = float(r.target) if pd.notna(r.target) else None
        fut = NQ[(NQ.index > et) & (NQ.index < day + pd.Timedelta(hours=16))]
        res = "-"
        if tgt is not None:
            th = fut[(fut.h >= tgt) if side == 1 else (fut.l <= tgt)].index
            sh = fut[(fut.l <= stop) if side == 1 else (fut.h >= stop)].index if stop is not None else pd.DatetimeIndex([])
            tt = th[0] if len(th) else None; ts_ = sh[0] if len(sh) else None
            res = ("target " + tt.strftime("%H:%M") if tt is not None and (ts_ is None or tt < ts_) else
                   "STOP " + ts_.strftime("%H:%M") if ts_ is not None else "neither by 16:00")
        # sweep of the 60-minute extreme before entry
        look = past[past.index > et - pd.Timedelta(minutes=75)]
        ref = look[look.index <= et - pd.Timedelta(minutes=15)]
        sweep = "-"
        if len(ref) > 10:
            lvl = ref.l.min() if side == 1 else ref.h.max(); after = look[look.index > ref.index[-1]]
            took = after[(after.l < lvl) if side == 1 else (after.h > lvl)]
            if len(took): sweep = f"{int((et - took.index[0]).total_seconds() // 60)} min ago, {abs((took.l.min() if side == 1 else took.h.max()) - lvl):.1f} pts"
        # FVG 1m (15 min) and 5m (30 min)
        f1 = fvg(past[past.index > et - pd.Timedelta(minutes=15)], side)
        b5 = past[past.index > et - pd.Timedelta(minutes=30)].resample("5min").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()
        f5 = fvg(b5, side)
        inside = lambda zs: any(lo - 0.5 <= e <= hi + 0.5 for lo, hi in zs)
        # SMT vs ES
        smt = "-"
        n30 = past[past.index > et - pd.Timedelta(minutes=45)]; e30 = ES[(ES.index > et - pd.Timedelta(minutes=45)) & (ES.index <= et)]
        if len(n30) > 20 and len(e30) > 20:
            cut = et - pd.Timedelta(minutes=15)
            nq_new = (n30[n30.index > cut].l.min() < n30[n30.index <= cut].l.min()) if side == 1 else (n30[n30.index > cut].h.max() > n30[n30.index <= cut].h.max())
            es_new = (e30[e30.index > cut].l.min() < e30[e30.index <= cut].l.min()) if side == 1 else (e30[e30.index > cut].h.max() > e30[e30.index <= cut].h.max())
            smt = "YES" if nq_new and not es_new else ("no (both)" if nq_new else "no (NQ did not)")
        # premium / discount
        yd = NQ[(NQ.index >= day - pd.Timedelta(days=4)) & (NQ.index < day)]
        yr = yd[(yd.index.hour * 60 + yd.index.minute >= 570) & (yd.index.hour * 60 + yd.index.minute < 960)]
        yr = yr[yr.index.normalize() == yr.index.normalize().max()] if len(yr) else yr
        wk = NQ[(NQ.index >= day - pd.Timedelta(days=day.weekday() + 7)) & (NQ.index < day - pd.Timedelta(days=day.weekday()))]
        pos = lambda g: f"{100 * (e - g.l.min()) / (g.h.max() - g.l.min()):.0f}%" if len(g) and g.h.max() > g.l.min() else "-"
        qn, qd = qt_dist(et)
        rows.append(dict(id=r.id, date=r.date, side=r.side, entry=f"{et:%H:%M} @{e:.2f} ({how})", outcome=res, killzone=killzone(et),
                         qt=f"{qn} {qd:+.0f}m", sweep=sweep, fvg1=f"{len(f1)}{' IN' if inside(f1) else ''}", fvg5=f"{len(f5)}{' IN' if inside(f5) else ''}",
                         smt=smt, day_pd=pos(yr), week_pd=pos(wk), conf=r.conf))
    cols = ["id", "date", "side", "entry", "outcome", "killzone", "qt", "sweep", "fvg1", "fvg5", "smt", "day_pd", "week_pd", "conf"]
    say("# rg_trades1 — the screenshot trades rebuilt from the data, and the chart at entry")
    say("fvg1 / fvg5 = gaps in the trade's direction (1m in 15 min / 5m in 30 min) before entry; IN = the entry price is inside one. "
        "day_pd / week_pd = where the entry sits in yesterday's RTH range / last week's range (0 % = low, 100 % = high).")
    say(); say("| " + " | ".join(cols) + " |"); say("|" + "---|" * len(cols))
    for x in rows: say("| " + " | ".join(str(x.get(c, "")) for c in cols) + " |")
    open(os.path.join(H, "rg_context.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
