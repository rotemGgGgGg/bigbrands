"""TRAIL 30 - the body30 signal with the user's exit: a 1-min candle with BODY >= 30 pts -> trade its direction at its close.
No target. Stop starts 30 pts away and moves 5 pts for every 5 pts the trade goes in favour (step trail:
stop = entry - 30 + 5 * floor(best move / 5) for a long). Out at the stop or at 15:55 NY. Cost 0.5 pt. One trade at a time.
Fixed before the run - three signal windows, no tuning, so every period is out-of-sample:
  RTH   signals 09:30-15:54 NY        ETH   signals 18:00-15:54 NY
  IL    signals 15:00-17:00 Israel time (= 08:00-10:00 NY, 09:00-11:00 in the weeks the clocks differ by 6 h)
1-min order unknown -> the stop is checked BEFORE the minute's new high/low moves it; a minute that opens beyond the stop
exits at that open (gap), not at the stop. Gate (2025-26): avg > 0, t >= 2, n >= 100, above the 95th pct of 200 random-side twins.
    python prop\\trail30.py           -> prop\\trail30_results.txt
    python prop\\trail30.py --csv F   information only
"""
import os, sys, numpy as np, pandas as pd
from zoneinfo import ZoneInfo
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import body30 as B
J, FLAT, COST = B.J, B.FLAT, B.COST
BODY = float(os.environ.get("BODY_PTS", 30)); STOP0, STEP = 30.0, 5.0
NY, IL = ZoneInfo("America/New_York"), ZoneInfo("Asia/Jerusalem")
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def il_window(d):
    """NY minute indexes of 15:00-17:00 Israel time on trading day d"""
    t = pd.Timestamp(d.date()).replace(hour=9).tz_localize(NY); off = int((t.tz_convert(IL).utcoffset() - t.utcoffset()).total_seconds() // 3600)
    return J(15 - off, 0), J(17 - off, 0)


def signals(S, win):
    out = []
    for di, s in enumerate(S):
        a, b = il_window(s["d"]) if win == "IL" else ((J(9, 30), FLAT) if win == "RTH" else (0, FLAT))
        body = s["c"] - s["o"]
        for m in np.nonzero(np.abs(body[a:min(b, FLAT)]) >= BODY)[0] + a:
            out.append((di, s["d"].year, int(m), 1 if body[m] > 0 else -1))
    return out


def trade(s, m, side):
    """-> (pts before cost, exit minute). Step trail as in the docstring."""
    o, h, l, c = s["o"], s["h"], s["l"], s["c"]; e = c[m]; best = 0.0
    for j in range(m + 1, FLAT + 1):
        stop = e - side * (STOP0 - STEP * np.floor(best / STEP))
        if (l[j] <= stop) if side == 1 else (h[j] >= stop):
            fill = min(stop, o[j]) if side == 1 else max(stop, o[j])          # gap through the stop -> the open
            return (fill - e) * side, j
        best = max(best, (h[j] - e) if side == 1 else (e - l[j]))
    return (c[FLAT] - e) * side, FLAT


def book(S, sig, years, rng=None):
    rows, busy = [], (-1, -1)
    for di, y, m, sd in sig:
        if not years[0] <= y <= years[1] or (di, m) <= busy: continue
        side = sd if rng is None else (1 if rng.random() < 0.5 else -1)
        p, x = trade(S[di], m, side); rows.append((y, p - COST)); busy = (di, x)
    return np.array(rows, float).reshape(-1, 2)


if __name__ == "__main__":
    if "--csv" in sys.argv:
        S = B.load_csv(sys.argv[sys.argv.index("--csv") + 1]); yy = (S[0]["d"].year, S[-1]["d"].year)
        say(f"CSV {S[0]['d'].date()} .. {S[-1]['d'].date()} - information only")
        for w in ("RTH", "ETH", "IL"): R = book(S, signals(S, w), yy); say(f"  {w:3}: {B.fmt(B.stats(R))}" + (f"\n       {B.detail(R)}" if len(R) > 1 else ""))
        sys.exit()
    import dfr_zones; os.environ.setdefault("EDGE_SYMBOL", "NQ"); S = [s for s in dfr_zones.load() if s["d"].year >= 2020]
    say(f"TRAIL 30 on NQ: 1-min body >= {BODY:.0f} -> its direction at its close; stop {STOP0:.0f}, moves {STEP:.0f} per {STEP:.0f} in favour; no target; cost {COST}\n")
    for w in ("RTH", "ETH", "IL"):
        sig = signals(S, w); say(f"===== {w} ({'15:00-17:00 Israel time' if w == 'IL' else w}): {len(sig)} signals 2020-26")
        for yrs in ((2020, 2022), (2023, 2024), (2025, 2026)):
            R = book(S, sig, yrs); say(f"  {yrs[0]}-{yrs[1]}: {B.fmt(B.stats(R))}")
            if len(R) > 1:
                p = R[:, 1]; say(f"      {B.detail(R)} | avg win {p[p > 0].mean() if (p > 0).any() else 0:+.1f} pts | biggest win {p.max():+.1f}")
        R = book(S, sig, (2025, 2026)); sb = B.stats(R); rng = np.random.default_rng(3)
        tw = np.array([B.stats(book(S, sig, (2025, 2026), rng))["avg"] for _ in range(200)]); p95 = np.nanpercentile(tw, 95)
        gate = sb["n"] >= 100 and sb["avg"] > 0 and sb["t"] >= 2 and sb["avg"] > p95
        say(f"  random-side twins 2025-26: median {np.nanmedian(tw):+.2f}, 95th pct {p95:+.2f}")
        say(f"  GATE 2025-26: avg>0 {sb['avg'] > 0} | t>=2 {sb['t'] >= 2} | n>=100 {sb['n'] >= 100} | beats twins {sb['avg'] > p95}  ->  {'PASS' if gate else 'FAIL'}")
        if len(R): say("  by year: " + " | ".join(f"{y}: {B.stats(R[R[:, 0] == y])['avg']:+.2f} (n {int((R[:, 0] == y).sum())})" for y in sorted(set(R[:, 0].astype(int)))))
        say()
    open(os.path.join(H, "trail30_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
