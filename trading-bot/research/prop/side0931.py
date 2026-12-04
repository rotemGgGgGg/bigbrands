"""Which way at 09:31? Two questions for the Lucid Pro structure (4 MNQ, +80 / -160, one trade a day, 60-min hold):
  A. EDGE VALUE   how much is a direction edge worth? Force the better side on a share p of days (p = 50% is the coin):
                  p 50 / 52 / 55 / 58 / 60 / 65% -> $ back per $1. Tells how much edge a predictor needs to matter.
  B. PREDICTORS   rules that pick the side from what is known at 09:31 NY (no look-ahead: data up to the 09:30 bar),
                  each in FOLLOW and FADE form; no signal -> coin. Chosen on 2023-24 trades, judged on 2025-26 trades,
                  then the top 3 (by 2023-24) as whole accounts: 2023-24 starts vs 2025 starts, vs the coin.
     gap         09:30 price vs yesterday's 16:00 close
     prev_day    yesterday 09:30 -> 16:00
     overnight   18:00 open -> 09:30
     premarket   08:00 -> 09:30
     last_hour   08:30 -> 09:30
     asia        09:30 price above the Asia (18:00-00:00) high -> up, below its low -> down, inside -> none
     london      the same with London 02:00-05:00
     vwap        09:30 price vs the session VWAP since 18:00
     prev_vwap   09:30 price vs yesterday's VWAP
     open5       09:30 -> 09:35 move (entry moved to 09:36)
  'right' = the side that made more on that day. A rule only counts if it beats 50% in BOTH periods and its 2025-26
  result is outside what a coin gives (binomial p < 0.05).
    python prop\\side0931.py     (~15-30 min)  -> prop\\side0931_results.txt
"""
import os, sys, math, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import accounts
from accounts import ACC, run_eval
from audit import table, Acct, funded_timed, BASE, J
PRO = ACC["Pro"]; NACC = 20
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def binom_p(k, n):
    """two-sided normal approx p-value for k right out of n vs 50%"""
    if n == 0: return 1.0
    z = (k - n / 2) / math.sqrt(n / 4); return math.erfc(abs(z) / math.sqrt(2))


def features(S, i):
    s, p = S[i], S[i - 1]; c, o, h, l = s["c"], s["o"], s["h"], s["l"]; now = c[J(9, 30)]
    tp = (h + l + c) / 3; v = s["v"][:J(9, 31)]; tpv = tp[:J(9, 31)]
    vw = (tpv * v).sum() / v.sum() if v.sum() > 0 else tpv.mean()
    ah, al = h[J(18, 0):J(0, 0)].max(), l[J(18, 0):J(0, 0)].min(); lh, ll = h[J(2, 0):J(5, 0)].max(), l[J(2, 0):J(5, 0)].min()
    sg = lambda x: int(np.sign(x))
    return dict(gap=sg(now - p["c"][J(16, 0) - 1]), prev_day=sg(p["c"][J(16, 0) - 1] - p["c"][J(9, 30) - 1]),
                overnight=sg(now - o[0]), premarket=sg(now - c[J(8, 0) - 1]), last_hour=sg(now - c[J(8, 30) - 1]),
                asia=1 if now > ah else -1 if now < al else 0, london=1 if now > lh else -1 if now < ll else 0,
                vwap=sg(now - vw), prev_vwap=sg(now - s["M"]), open5=sg(c[J(9, 35)] - now))


def study(T, starts, months, rng, side_fn, n=NACC):
    if not starts: return dict(net=np.nan, lo=np.nan, hi=np.nan, funded=np.nan, payout=np.nan, back=np.nan)
    per = []; fund = []; pays = []
    for i in starts:
        tot = 0.0
        for _ in range(n):
            acc = Acct(T, side_fn(rng)); f0 = run_eval(acc, i, PRO)
            p = sum(x[1] for x in funded_timed(acc, f0, PRO)) if f0 is not None else 0.0
            fund.append(f0 is not None); pays.append(p); tot += p
        per.append(tot / n - PRO["price"])
    per = np.array(per); m = np.array(months); um = np.unique(m); g = {u: per[m == u] for u in um}
    bs = [np.concatenate([g[u] for u in rng.choice(um, len(um))]).mean() for _ in range(1000)]
    pays = np.array(pays)
    return dict(net=per.mean(), lo=np.percentile(bs, 5), hi=np.percentile(bs, 95), funded=np.mean(fund), payout=np.mean(pays > 0), back=pays.mean() / PRO["price"])


def row(name, r):
    return (f"{name:34} net {r['net']:+6.0f}  90% CI [{r['lo']:+5.0f}, {r['hi']:+5.0f}]  funded {r['funded']:4.0%}  "
            f"payout {r['payout']:4.0%}  $ back per $1 {r['back']:4.2f}")


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); N = len(S); d = [s["d"] for s in S]; yr = np.array([x.year for x in d]); mo = np.array([x.year * 12 + x.month for x in d])
    rng = np.random.default_rng(11)
    full = lambda y0, y1: [i for i in range(N) if y0 <= yr[i] <= y1 and i + 60 + accounts.HZ <= N]
    IS, OOS = full(2023, 2024), full(2025, 2025)
    T = table(S, BASE); T5 = table(S, dict(BASE, t0=J(9, 36)))
    best = lambda TT: (TT[:, 1, 0] > TT[:, 0, 0]).astype(int)          # index of the better side (0 long, 1 short)
    say(f"Which way at 09:31 - Lucid Pro, 4 MNQ +80/-160. Data {d[0]:%Y-%m-%d} .. {d[-1]:%Y-%m-%d}. Starts: 2023-24 {len(IS)}, 2025 {len(OOS)}; {NACC} accounts each.")

    say("\nA. EDGE VALUE - the better side forced on a share p of days, coin otherwise (2023-25 starts)")
    allS = IS + OOS; B = best(T)
    for p in (0.50, 0.52, 0.55, 0.58, 0.60, 0.65):
        fn = lambda r, p=p: np.where(r.random(N) < p, B, 1 - B)
        say(row(f"   right {p:.0%} of days", study(T, allS, mo[allS], rng, fn)))

    say("\nB. PREDICTORS - trade level (side right = the side that made more that day)")
    F = {i: features(S, i) for i in range(1, N) if yr[i] >= 2023}
    names = list(next(iter(F.values())).keys()); rules = []
    say(f"   {'rule':18} | {'2023-24 right':>13} {'n':>4} {'$/trade':>8} | {'2025-26 right':>13} {'n':>4} {'$/trade':>8} {'p':>6}")
    for nm in names:
        TT = T5 if nm == "open5" else T; BB = best(TT)
        for form, sgn in (("follow", 1), ("fade", -1)):
            res = []
            for y0, y1 in ((2023, 2024), (2025, 2026)):
                days = [i for i in F if y0 <= yr[i] <= y1 and F[i][nm] != 0]
                side = np.array([0 if F[i][nm] * sgn > 0 else 1 for i in days]); idx = np.array(days)
                right = int((side == BB[idx]).sum()); usd = TT[idx, side, 0].mean() if len(idx) else 0.0
                res.append((right / max(len(idx), 1), len(idx), usd, binom_p(right, len(idx))))
            (a, na, ua, _), (b, nb, ub, pb) = res
            rules.append((nm, form, a, b, ua, ub, pb))
            say(f"   {nm + ' ' + form:18} | {a:13.1%} {na:4d} {ua:+8.1f} | {b:13.1%} {nb:4d} {ub:+8.1f} {pb:6.3f}")
    coin = T[np.array([i for i in F if yr[i] >= 2025])][:, :, 0].mean()
    say(f"   coin, 2025-26: {coin:+.1f} $/trade")
    pos = [r for r in rules if r[2] > 0.5]; stay = [r for r in pos if r[3] > 0.5]
    say(f"   rules right > 50% on 2023-24: {len(pos)} of {len(rules)}; of those, still > 50% on 2025-26: {len(stay)} ({len(stay) / max(len(pos), 1):.0%}; noise = 50%)")
    passed = [r for r in rules if r[2] > 0.5 and r[3] > 0.5 and r[6] < 0.05]
    say("   passes all (both > 50%, 2025-26 p < 0.05): " + (", ".join(f"{r[0]} {r[1]}" for r in passed) or "none"))

    say("\n   top 3 by 2023-24 as whole accounts (coin on days with no signal):")
    say(row("   coin", study(T, OOS, mo[OOS], rng, lambda r: r.integers(0, 2, N))) + "   <- 2025 starts")
    for nm, form, a, b, *_ in sorted(rules, key=lambda r: -r[2])[:3]:
        TT = T5 if nm == "open5" else T; sgn = 1 if form == "follow" else -1
        fixed = np.full(N, -1)
        for i, f in F.items():
            if f[nm] != 0: fixed[i] = 0 if f[nm] * sgn > 0 else 1
        fn = lambda r, fixed=fixed: np.where(fixed >= 0, fixed, r.integers(0, 2, N))
        say(row(f"   {nm} {form} 2023-24", study(TT, IS, mo[IS], rng, fn)))
        say(row(f"   {nm} {form} 2025", study(TT, OOS, mo[OOS], rng, fn)))
    say("\nRead A: the p where $ back per $1 jumps is the edge worth hunting for. Read B: a predictor counts only if it")
    say("passes all and its 2025 account result beats the coin's 2025 line.")
    open(os.path.join(H, "side0931_results.txt"), "w").write("\n".join(OUT) + "\n")
