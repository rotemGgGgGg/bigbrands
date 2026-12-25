"""Bot + map DIRECTION, year by year (26 Dec 2026). Run on the PC:
    cd C:\\Users\\User\\bigbrands\\trading-bot\\research\\hodlod\\mapedge
    python botdir.py
The bot: first touch of the 08:45-10:05 range, entry until 12:00, target 10, stop 250, one add at -20, no Wednesday.
Question: its day-direction rule (with the 18:00 open) was found on the same years it was tested on, and it lost money
in most years before Oct 2023. Does the map's direction do better?
  map direction: long only if the map says the day's LOW is already in (>= thr), short only if the HIGH is already in.
Versions: no direction | day direction (current) | map >= .5 .6 .7 .8 .9 | day direction AND map >= .5 / .7
Years 2014-2026, distances scaled to today's price (10 pts at NQ 22,000). Against skipping the same trades at random.
The map's odds formula was fitted on 2011-2019, never on bot results. Output: botdir.txt"""
import sys, os
os.environ.setdefault("BT_TMP", os.path.join(os.path.expanduser("~"), "edge-data", "bt_tmp")); os.makedirs(os.environ["BT_TMP"], exist_ok=True)
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, "..", "..", "botnq"); sys.path[:0] = [H, B + "/streak", B + "/wide"]
from eng import *; import more as M, oldlevel as L, oldyears as Y
O = Y.O; START = pd.Timestamp("2014-01-01")

def trades(sym, how):
    """all bot trades WITHOUT the direction rule; returns day, trade rows, points (scaled), scale, day-direction flag"""
    z = L.data(sym); d = z["days"]; s = 1. if sym == "NQ" else L.dayrange(z) / L.dayrange(L.data("NQ"))
    lastop = 22000 if sym == "NQ" else np.nanmedian(z["op"][d >= Y.CUT]); f = np.full(len(d), s) if how == "raw" else s * z["op"] / lastop
    g = Y.signals(z, 525, 605, 115); di = g[:, 0].astype(int)
    k = (d[di] >= START) & np.isfinite(z["op"][di]) & (z["dow"][di] != 2) & np.isfinite(f[di]); g = g[k]
    p, ex, ad, w = Y.sim(z, g, f, 10, 250, 1, 20, comm=M.FEE if sym == "NQ" else .38, slip=1.25 if sym == "NQ" else .25 / s)
    T = np.c_[g, p, ex, ad, w]; di = T[:, 0].astype(int); dayd = (T[:, 3] - z["op"][di]) * T[:, 1] > 0
    return d[di], T, p * f[di], f[di], dayd

def mapdir(sym, day, T):
    W = world(sym); q = W["day"].get_indexer(day); ok = q >= 0; l = last(T[:, 2].astype(int) + O); qq = np.where(ok, q, 0)
    pl, ph = W["pl"][qq, l], W["ph"][qq, l]; odds = np.where(T[:, 1] > 0, pl, ph); odds[~ok] = np.nan; return odds

def one_at_a_time(T, keep):
    """the bot holds one position at a time: re-run the queue on the kept signals only"""
    X = T[keep]; return M.join(X) if len(X) else X

def stats(p):
    if len(p) == 0: return "n 0"
    w = p > 0; return f"n {len(p):4d} losers {(~w).sum():3d} win {w.mean():6.1%} avg {p.mean():+6.2f} pts  total {p.sum():+8.0f} pts"

def main():
    out = [__doc__.split("\n", 1)[1], ""]; rng = np.random.default_rng(7)
    for sym in ("NQ", "ES"):
        day, T, pts, f, dayd = trades(sym, "price"); odds = mapdir(sym, day, T); have = np.isfinite(odds)
        out.append(f"=== {sym}: {len(T)} signals 2014-2026 without direction, {(~have).sum()} without a map (dropped)")
        V = {"no direction": have, "day direction (current)": have & dayd}
        for t in (.5, .6, .7, .8, .9): V[f"map >= {t:.0%}"] = have & (odds >= t)
        for t in (.5, .7): V[f"day direction AND map >= {t:.0%}"] = have & dayd & (odds >= t)
        yrs = sorted(set(day.year)); rows = {}
        for name, keep in V.items():
            J = one_at_a_time(np.c_[T, pts, day.year], keep)                     # col 8 points, col 9 year
            rows[name] = J
        base = rows["no direction"]
        out += ["", "whole period (2014-2026, scaled to today's price):"]
        for name, J in rows.items():
            p = J[:, 8]; x = base[:, 8]; n = len(p)
            if 0 < n < len(x):
                R = np.array([x[rng.choice(len(x), n, replace=False)].sum() for _ in range(2000)]); vs = f"beats random skipping {np.mean(p.sum() > R):.0%}"
            else: vs = ""
            out.append(f"  {name:32s} {stats(p)}  {vs}")
        out += ["", "average points per trade by year (n in brackets):", "  version".ljust(34) + "".join(f"{y:>12d}" for y in yrs) + "   years > 0"]
        for name, J in rows.items():
            cells, pos = [], 0
            for y in yrs:
                p = J[J[:, 9] == y, 8]
                if len(p): cells.append(f"{p.mean():+7.2f}({len(p):3d})"); pos += p.mean() > 0
                else: cells.append(" " * 12)
            out.append(f"  {name:32s}" + "".join(cells) + f"   {pos}/{len(yrs)}")
        # the key question: 2018 - Jun 2023
        out += ["", "2018 - 2023 (the years the bot lost):"]
        for name, J in rows.items():
            k = (J[:, 9] >= 2018) & (J[:, 9] <= 2023); out.append(f"  {name:32s} {stats(J[k, 8])}")
        out.append("")
    txt = "\n".join(out); open(os.path.join(H, "botdir.txt"), "w", encoding="utf-8").write(txt); print(txt)

if __name__ == "__main__":
    main()
