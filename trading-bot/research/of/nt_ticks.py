"""NinjaTrader 8 tick export -> order-flow files for the tests in of/PLAN.md.
Export in NinjaTrader: Tools > Historical Data > Export: Instrument NQ (continuous or each contract), Data type Last,
Interval Tick, the full date range -> .txt files. Put them, unchanged, in $EDGE_DATA/ninja/.
Each line: "yyyyMMdd HHmmss fffffff;last;bid;ask;volume" (the bid / ask at the moment of the trade). Lines without bid
and ask ("yyyyMMdd HHmmss fffffff;last;volume" or similar) cannot tell who aggressed: the script stops and says so.

Aggressor: price >= ask -> buyer (+1); price <= bid -> seller (-1); between -> unknown (0, kept, not counted in delta).
Time zone: NinjaTrader writes the export in the time zone set in Tools > Options > General. Pass it with --tz
(default America/New_York). The script checks it: the busiest minute of the day must be 09:30 New York.

    python of\\nt_ticks.py                          all .txt files in $EDGE_DATA/ninja
    python of\\nt_ticks.py --tz "Asia/Jerusalem"    if NinjaTrader is set to Israel time

Output in $EDGE_DATA/ninja/out/:
  NQ_ticks.npz  every trade: ms (UTC epoch ms), p, s (contracts), a (+1 / -1 / 0)          (O8 needs this)
  NQ_of.npz     one row per minute, the same columns as of_fetch.py: t, buy, sell, n, lbuy, lsell (lots >= 10), o, c
"""
import os, sys, glob, datetime as dt
import numpy as np
from zoneinfo import ZoneInfo

DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "")
SRC, OUT = DATA + "ninja/", DATA + "ninja/out/"
arg = lambda n, d: sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
TZ = ZoneInfo(arg("--tz", "America/New_York"))

def read(f):
    ms, p, s, a, bad = [], [], [], [], 0
    offs = {}
    with open(f, encoding="ascii", errors="ignore") as fh:
        for line in fh:
            x = line.strip().split(";")
            if len(x) < 5:
                bad += 1
                if bad > 1000 and not ms: sys.exit(f"{f}: lines have no bid / ask ({line.strip()[:60]}). Export 'Last' ticks with bid and ask.")
                continue
            ts = x[0]
            try:
                d, hm, frac = ts.split(" ") if ts.count(" ") == 2 else (ts.split(" ") + ["0"])[:3]
                day = (int(d[:4]), int(d[4:6]), int(d[6:8]))
                if day not in offs: offs[day] = int(dt.datetime(*day, 12, tzinfo=TZ).utcoffset().total_seconds())
                secs = int(hm[:2]) * 3600 + int(hm[2:4]) * 60 + int(hm[4:6])
                base = int(dt.datetime(*day, tzinfo=dt.timezone.utc).timestamp())
                t = (base + secs - offs[day]) * 1000 + int(frac[:3].ljust(3, "0"))
                last, bid, ask, vol = float(x[1]), float(x[2]), float(x[3]), float(x[4])
            except (ValueError, IndexError):
                bad += 1; continue
            ms.append(t); p.append(last); s.append(vol); a.append(1 if ask > 0 and last >= ask else -1 if bid > 0 and last <= bid else 0)
    return np.array(ms, np.int64), np.array(p), np.array(s), np.array(a, np.int8), bad

if __name__ == "__main__":
    files = sorted(glob.glob(SRC + "*.txt"))
    if not files: sys.exit(f"no .txt exports in {SRC}")
    parts = [read(f) for f in files]
    for f, q in zip(files, parts): print(f"{os.path.basename(f)}: {len(q[0]):,} trades, {q[4]} unreadable lines")
    ms = np.concatenate([q[0] for q in parts]); o = np.argsort(ms, kind="stable")
    ms, p, s, a = ms[o], np.concatenate([q[1] for q in parts])[o], np.concatenate([q[2] for q in parts])[o], np.concatenate([q[3] for q in parts])[o]
    os.makedirs(OUT, exist_ok=True)
    np.savez_compressed(OUT + "NQ_ticks.npz", ms=ms, p=p, s=s, a=a)
    # per minute
    m = ms // 60000; cut = np.flatnonzero(np.diff(m)) + 1; st = np.r_[0, cut]; en = np.r_[cut, len(m)] - 1
    add = lambda v: np.add.reduceat(v, st)
    big = s >= 10
    of = dict(t=m[st], buy=add(s * (a > 0)), sell=add(s * (a < 0)), n=add(np.ones(len(s))), lbuy=add(s * (a > 0) * big), lsell=add(s * (a < 0) * big), o=p[st], c=p[en])
    np.savez_compressed(OUT + "NQ_of.npz", **of)
    # checks: who aggressed, the clock, and the side sign
    known = (a != 0).mean()
    nym = np.array([(dt.datetime.fromtimestamp(int(t) * 60, ZoneInfo("America/New_York")).hour * 60 + dt.datetime.fromtimestamp(int(t) * 60, ZoneInfo("America/New_York")).minute) for t in of["t"]])
    vol = np.bincount(nym, weights=of["buy"] + of["sell"], minlength=1440); busiest = int(vol.argmax())
    delta = of["buy"] - of["sell"]; chg = of["c"] - of["o"]; corr = np.corrcoef(delta, chg)[0, 1] if len(delta) > 2 else float("nan")
    d0 = dt.datetime.fromtimestamp(int(ms[0]) // 1000, dt.timezone.utc); d1 = dt.datetime.fromtimestamp(int(ms[-1]) // 1000, dt.timezone.utc)
    print(f"\n{len(ms):,} trades, {d0:%Y-%m-%d} .. {d1:%Y-%m-%d}, {len(of['t']):,} minutes")
    print(f"aggressor known for {known*100:.1f}% of trades (the rest traded between bid and ask)")
    print(f"busiest minute of the day: {busiest // 60:02d}:{busiest % 60:02d} New York  ->  {'OK' if busiest in (569, 570, 571) else 'CHECK --tz: expected 09:30'}")
    print(f"corr(minute delta, minute price change) = {corr:+.2f}  ->  {'OK' if corr > 0.2 else 'CHECK: should be clearly positive'}")
    print(f"written: {OUT}NQ_ticks.npz, {OUT}NQ_of.npz")
