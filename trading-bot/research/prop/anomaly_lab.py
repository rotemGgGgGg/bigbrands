"""ANOMALY LAB - five documented market effects, each with ONE fixed rule (no parameters to tune), NQ 2011-26.
Nothing is chosen on any period, so every period is out-of-sample. A rule counts only if it is positive in all four
blocks 2011-16 | 2017-22 | 2023-24 | 2025-26 AND t >= 2 on 2011-26. Cost 0.5 pt per NQ trade (1.0 for the pair).
  OVN    overnight hold: buy the 15:59 close, sell the next 09:30 open (the 'overnight premium')
  OVNR   the same, only after a red RTH day (09:30 -> 16:00 down)
  OVNT   the same, only when the close is above the 20-day average close (trend filter)
  TOM    turn of the month: long from the close of the last trading day before the month's last day to the close of the
         3rd trading day of the new month (held through the nights)
  GAP    gap fade: if the 09:30 open is more than 0.3 x the 20-day average RTH range away from yesterday's 16:00 close,
         trade back toward that close at 09:30; target = the prior close, stop = the gap size beyond the open, out 12:00
  PAIR   NQ / ES intraday pair: every 30 min 10:00-15:30, z = (NQ return - ES return since 09:30) / its 20-day stdev at
         that minute; z > 2 -> short NQ / long ES (dollar-neutral), z < -2 -> the opposite; out when z crosses 0 or 15:55
    python prop\\anomaly_lab.py      (~3-8 min; NQ + ES) -> prop\\anomaly_lab_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
O930, C1559, N1200, F1555 = J(9, 30), J(15, 59), J(12, 0), J(15, 55)
BLOCKS = ((2011, 2016), (2017, 2022), (2023, 2024), (2025, 2026))
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def rth_range(S, i): return S[i]["h"][O930:C1559 + 1].max() - S[i]["l"][O930:C1559 + 1].min()


def ovn(S, mode):
    out = []
    for i in range(21, len(S)):
        p = S[i - 1]; e = p["c"][C1559]; x = S[i]["o"][O930]
        if mode == "R" and not p["c"][C1559] < p["o"][O930]: continue
        if mode == "T" and not e > np.mean([S[j]["c"][C1559] for j in range(i - 21, i - 1)]): continue
        out.append((S[i]["d"].year, (x - e) - 0.5, e))
    return out


def tom(S):
    out = []; mo = [s["d"].month for s in S]
    for i in range(2, len(S) - 4):
        if mo[i] != mo[i + 1]:                                           # i = last trading day of the month
            a, b = i - 1, i + 3
            if b < len(S) and mo[b] == mo[i + 1]: e = S[a]["c"][C1559]; out.append((S[b]["d"].year, S[b]["c"][C1559] - e - 0.5, e))
    return out


def gap(S):
    out = []
    for i in range(21, len(S)):
        pc = S[i - 1]["c"][C1559]; s = S[i]; op = s["o"][O930]; g = op - pc; atr = np.mean([rth_range(S, j) for j in range(i - 20, i)])
        if abs(g) < 0.3 * atr: continue
        sd = -np.sign(g); tp = abs(g); sl = abs(g); res = None
        for m in range(O930, N1200):
            adv = (op - s["l"][m]) if sd == 1 else (s["h"][m] - op); fav = (s["h"][m] - op) if sd == 1 else (op - s["l"][m])
            if adv >= sl: res = -sl; break
            if fav >= tp: res = tp; break
        if res is None: res = (s["c"][N1200 - 1] - op) * sd
        out.append((s["d"].year, res - 0.5, op))
    return out


def pair(S, SE):
    byd = {s["d"]: s for s in SE}; days = [s for s in S if s["d"] in byd]; checks = list(range(J(10, 0), J(15, 31), 30))
    R = {}
    for s in days:
        e = byd[s["d"]]; R[s["d"]] = np.array([np.log(s["c"][k - 1] / s["o"][O930]) - np.log(e["c"][k - 1] / e["o"][O930]) for k in checks])
    keys = list(R); out = []
    for n in range(20, len(keys)):
        d = keys[n]; sdv = np.std([R[keys[q]] for q in range(n - 20, n)], axis=0) + 1e-9; s, e = days[n], byd[d]; pos = 0
        for c_i, k in enumerate(checks):
            z = R[d][c_i] / sdv[c_i]
            if pos == 0 and abs(z) > 2: pos = -int(np.sign(z)); k0 = k
            elif pos != 0 and (np.sign(z) == pos or c_i == len(checks) - 1):
                kx = k if np.sign(z) == pos else F1555
                rn = s["c"][kx - 1] / s["c"][k0 - 1] - 1; re_ = e["c"][kx - 1] / e["c"][k0 - 1] - 1
                out.append((d.year, (pos * (rn - re_) - 2 * 0.5 / s["c"][k0 - 1]) * s["c"][k0 - 1], s["c"][k0 - 1])); pos = 0
        if pos != 0:
            rn = s["c"][F1555] / s["c"][k0 - 1] - 1; re_ = e["c"][F1555] / e["c"][k0 - 1] - 1
            out.append((d.year, (pos * (rn - re_) - 2 * 0.5 / s["c"][k0 - 1]) * s["c"][k0 - 1], s["c"][k0 - 1]))
    return out


def report(name, T):
    if len(T) < 30: say(f"{name:5} only {len(T)} trades"); return
    a = np.array(T, float); y, p, px = a[:, 0], a[:, 1], a[:, 2]; r = p / px          # % per trade, so 2011 and 2026 compare
    t_all = r.mean() / r.std(ddof=1) * np.sqrt(len(r)); blk = []
    for b0, b1 in BLOCKS:
        m = (y >= b0) & (y <= b1); blk.append((m.sum(), 100 * np.mean(p[m] > 0) if m.any() else np.nan, p[m].mean() if m.any() else np.nan, r[m].mean() if m.any() else np.nan))
    ok = all(b[3] > 0 for b in blk) and t_all >= 2
    say(f"{name:5} n {len(p):5d} | t {t_all:+5.2f} | " + " | ".join(f"{b0}-{str(b1)[2:]} win {w:4.0f}% {pt:+6.2f} pts" for (b0, b1), (n, w, pt, _) in zip(BLOCKS, blk))
        + f" -> {'KEEP' if ok else 'no'}")


if __name__ == "__main__":
    import dfr_zones
    S = [s for s in dfr_zones.load() if s["d"].year >= 2010]; dfr_zones.SYMBOL = "ES"; SE = dfr_zones.load(); dfr_zones.SYMBOL = "NQ"
    say(f"ANOMALY LAB - NQ {S[0]['d'].date()} .. {S[-1]['d'].date()}, fixed rules, pts per NQ after cost (MNQ $ = pts x 2)\n")
    report("OVN", ovn(S, "")); report("OVNR", ovn(S, "R")); report("OVNT", ovn(S, "T"))
    report("TOM", tom(S)); report("GAP", gap(S)); report("PAIR", pair(S, SE))
    say("\nKEEP = positive in all four blocks and t >= 2 over 2011-26. OVN / TOM are long-only: they carry market beta;")
    say("a KEEP there is a risk premium you get paid for holding NQ at those hours, not a free edge.")
    open(os.path.join(H, "anomaly_lab_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
