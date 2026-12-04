"""Every historical signal of the AVP 10:00 pierce rule (same rule as pine/avp_pierce.pine and avp_pierce.py:
L1 only, stop 0.4 S, target 1.5 x stop, 90 min) -> prop/avp_pierce_trades.csv, newest first, for checking each one
in TradingView Replay. Columns: date, time New York, time Israel, side, entry, stop, target, result R, points, exit.
    python prop\\avp_pierce_list.py [first year, default 2023]
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from avp10 import zones, J
from avp_pierce import setup, SETS, EXITMAX, COST
SK, RK = 0.4, 1.5


def detail(s, k, e, side, sl, tp):
    h, l, c = s["h"], s["l"], s["c"]; end = min(k + 90, EXITMAX)
    for j in range(k, end):
        if ((h[j] - e) if side == -1 else (e - l[j])) >= sl: return -1.0, -sl - COST, "stop", j
        if j > k and ((e - l[j]) if side == -1 else (h[j] - e)) >= tp: return (tp - COST) / sl, tp - COST, "target", j
    pts = (c[end - 1] - e) * side - COST; return pts / sl, pts, "time", end - 1


def clock(d, k):
    ny = pd.Timestamp(d) - pd.Timedelta(hours=6) + pd.Timedelta(minutes=int(k))       # session minute 0 = 18:00 NY the day before
    il = ny.tz_localize("America/New_York").tz_convert("Asia/Jerusalem")
    return ny.strftime("%H:%M"), il.strftime("%H:%M")


if __name__ == "__main__":
    from dfr_zones import load
    y0 = int(sys.argv[1]) if len(sys.argv) > 1 else 2023
    S = load(); rows = []
    for i in range(1, len(S)):
        s = S[i]
        if s["d"].year < y0: continue
        Z, Sd = zones(s); st = setup(s, Z, SETS["L1"])
        if not st: continue
        k, e, side = st; sl = SK * Sd; tp = RK * sl; r, pts, why, kx = detail(s, k, e, side, sl, tp)
        ny, il = clock(s["d"], k); _, ilx = clock(s["d"], kx)
        rows.append(dict(date=s["d"].strftime("%Y-%m-%d"), ny=ny, israel=il, side="BUY" if side == 1 else "SELL", entry=round(e, 2),
                         stop=round(e - side * sl, 2), target=round(e + side * tp, 2), R=round(r, 2), points=round(pts, 1), exit=why, exit_israel=ilx))
    D = pd.DataFrame(rows).iloc[::-1]; f = os.path.join(H, "avp_pierce_trades.csv"); D.to_csv(f, index=False)
    print(D.to_string(index=False))
    print(f"\n{len(D)} trades since {y0}: win {np.mean(D.R > 0):.0%}, avg {D.R.mean():+.2f} R, total {D.R.sum():+.1f} R, {D.points.mean():+.1f} pts a trade -> {f}")
