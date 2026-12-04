"""AUDIT of the prop result (accounts.py: Lucid Pro 25K, coin-flip side, 4 MNQ +80/-160, 1 trade a day at 09:31 NY).
Claim under test: with ZERO market edge, buying Lucid Pro evals pays on average ($2.6-3.65 back per $1).
Every test below tries to break that claim. Each account gets its OWN coin flips (accounts.py shared one coin across
accounts on the same day - fine for the mean, too optimistic for the error bars).
  0. sanity      the coin trade really has zero edge (mean pts per trade ~ -cost, long vs short)
  1. baseline    every start day 2023-26 (with a full horizon left), 20 accounts per start, block-bootstrap 90% CI by month
  2. by year     2023 / 2024 / 2025 starts separately + older years 2011-22 as unseen validation
  3. synthetic   the same rules on RANDOM-WALK prices (each day's real 1-min volatility, zero drift): if the money comes
                 from the rules it must survive here; if it comes from NQ's 2023-26 paths it dies
  4. entry time  03:00 / 09:31 / 10:30 / 12:00 / 14:00 NY - a structural effect should not hinge on one minute
  5. neighbours  target 60/80/100 x stop 1.5x/2x/3x x 3/4/5 MNQ - a real effect is a plateau, luck is a spike
  6. costs       0.5 / 1.5 / 3 pts round trip + 2 pts extra slippage on stops
  7. rules       min 3 / 5 trading days a cycle, 80% split, $500 cycle, 30% consistency, first payout <= $500,
                 eval cut at 30 days, funded horizon 120 days - which unknown rule kills it?
  8. who pays    how many payouts per account, share of the money from the top accounts
  9. budget      buy N evals a week for 6 months from a random real start date: chance of being down after 1/2/3/6/12
                 months, cash needed at the worst point, final result (10% / median / 90%)
    python prop\\audit.py      (~20-40 min)  -> prop\\audit_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import accounts
from accounts import ACC, run_eval, run_funded
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
TEND, HOLD, USD = J(15, 30), 60, 2.0
BASE = dict(t0=J(9, 31), tp=80, L=2.0, mnq=4, cost=0.5, slip=0.0)
NACC = 20
PRO = ACC["Pro"]
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def trade(s, k, side, tp, sl, cost, slip):
    """policy.one() with cost / stop-slippage as parameters -> (pts, worst open pts)"""
    h, l, c = s["h"], s["l"], s["c"]; e = c[k - 1]; b = min(k + HOLD, TEND + HOLD, 1379); worst = 0.0
    for m in range(k, b):
        adv = (e - l[m]) if side == 1 else (h[m] - e); fav = (h[m] - e) if side == 1 else (e - l[m]); worst = max(worst, min(adv, sl))
        if adv >= sl: return -sl - cost - slip, -sl - slip
        if fav >= tp: return tp - cost, -worst
    return (c[b - 1] - e) * side - cost, -worst


def table(S, P):
    """-> array [len(S), 2 sides, (pnl $, worst $)] ; side index 0 = long, 1 = short"""
    T = np.zeros((len(S), 2, 2)); sl = P["L"] * P["tp"]
    for i, s in enumerate(S):
        for j, side in enumerate((1, -1)):
            p, w = trade(s, P["t0"], side, P["tp"], sl, P["cost"], P["slip"]); T[i, j] = (p * P["mnq"] * USD, w * P["mnq"] * USD)
    return T


class Acct:
    """one account's day list with its own coin flips (accounts.run_eval / run_funded read days[i])"""
    def __init__(self, T, sides): self.T, self.s = T, sides
    def __len__(self): return len(self.T)
    def __getitem__(self, i): p, w = self.T[i, self.s[i]]; return [(p, w)]


LAST = [0, 0]                                                          # (funded start, last day alive) of the last account
def _end(ev, i): LAST[1] = i; return ev


def funded_timed(days, start, A):
    """accounts.run_funded, but -> list of (day index, $ paid). Checked against run_funded below."""
    bal = peak = 0.0; floor = -accounts.MLL; npay = 0; cyc = []; ev = []
    for i in range(start, min(len(days), start + accounts.HZ)):
        d = 0.0; dead = False
        for pnl, w in days[i]:
            if bal + d + w <= floor: dead = True; break
            d += pnl
        if dead: return _end(ev, i)
        bal += d
        if days[i]: cyc.append(d)
        peak = max(peak, bal); floor = min(peak - accounts.MLL, accounts.LOCK)
        if bal <= floor: return _end(ev, i)
        cp = sum(cyc); req = 0.0
        ok = cp >= A["cycle"] and len(cyc) >= A["min_days"] and (A["cons"] is None or (cp > 0 and max(cyc) <= A["cons"] * cp))
        if ok: req = min(bal - A["buffer"], A["cap1"] if npay == 0 else A["cap"])
        if req >= A["min_req"]:
            ev.append((i, req * accounts.SPLIT)); bal -= req; npay += 1; cyc = []
            if npay >= A["maxpay"]: return _end(ev, i)
    return _end(ev, i)


def one_account(T, i0, rng, A=PRO, ev_days=60):
    acc = Acct(T, rng.integers(0, 2, len(T)))
    if ev_days != 60:                                                   # shorter eval window: cut the list
        class Cut(Acct):
            def __len__(s2): return min(len(T), i0 + ev_days)
        f0 = run_eval(Cut(T, acc.s), i0, A)
    else: f0 = run_eval(acc, i0, A)
    if f0 is None: return False, []
    LAST[0] = f0; return True, funded_timed(acc, f0, A)


def study(T, starts, months, rng, A=PRO, ev_days=60, n=NACC):
    """-> dict(net, funded, payout, back, lo, hi, npay list, paid list)"""
    per_start = []; fund = []; pays = []; npays = []
    for i in starts:
        tot = 0.0
        for _ in range(n):
            f, ev = one_account(T, i, rng, A, ev_days); p = sum(x[1] for x in ev)
            fund.append(f); pays.append(p); npays.append(len(ev)); tot += p
        per_start.append(tot / n - A["price"])
    per_start = np.array(per_start); m = np.array(months)
    um = np.unique(m); grp = {u: per_start[m == u] for u in um}; bs = []
    for _ in range(1000):
        pick = rng.choice(um, len(um)); bs.append(np.concatenate([grp[u] for u in pick]).mean())
    pays = np.array(pays)
    return dict(net=per_start.mean(), lo=np.percentile(bs, 5), hi=np.percentile(bs, 95), funded=np.mean(fund),
                payout=np.mean(pays > 0), back=pays.mean() / A["price"], pays=pays, npays=np.array(npays))


def row(name, r):
    return (f"{name:34} net {r['net']:+6.0f}  90% CI [{r['lo']:+5.0f}, {r['hi']:+5.0f}]  funded {r['funded']:4.0%}  "
            f"payout {r['payout']:4.0%}  $ back per $1 {r['back']:4.2f}")


def synthetic(S, rng):
    """each real day -> random walk with that day's 1-minute volatility, zero drift; 4 sub-steps per minute for h / l"""
    out = []
    for s in S:
        c = s["c"].astype(float); sd = np.nanstd(np.diff(c)) / 2.0 or 0.25
        x = c[0] + np.cumsum(rng.normal(0, sd, (len(c), 4)).ravel()).reshape(len(c), 4)
        out.append(dict(d=s["d"], h=x.max(1), l=x.min(1), c=x[:, -1]))
    return out


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); N = len(S); d = [s["d"] for s in S]; yr = np.array([x.year for x in d]); mo = np.array([x.year * 12 + x.month for x in d])
    rng = np.random.default_rng(7)
    full = lambda y0, y1: [i for i in range(N) if y0 <= yr[i] <= y1 and i + 60 + accounts.HZ <= N]
    S23 = full(2023, 2026)
    say(f"AUDIT - Lucid Pro 25K, coin flip, 4 MNQ +80/-160, 1 trade a day 09:31 NY. Data {d[0]:%Y-%m-%d} .. {d[-1]:%Y-%m-%d}, {N} days.")
    say(f"Starts with a full 310-day runway: {len(S23)} days from 2023 ({d[S23[0]]:%Y-%m-%d} .. {d[S23[-1]]:%Y-%m-%d}), {NACC} accounts each.")
    T = table(S, BASE)

    # self-check: funded_timed == accounts.run_funded on random accounts
    for _ in range(200):
        i = int(rng.choice(S23)); a = Acct(T, rng.integers(0, 2, N))
        assert abs(sum(x[1] for x in funded_timed(a, i, PRO)) - run_funded(a, i, PRO)) < 1e-6
    say("self-check: timed payout code == accounts.run_funded on 200 random accounts: OK")

    say("\n0. SANITY - is the coin trade really zero-edge? ($ per trade, 4 MNQ; cost alone = -$4)")
    I = np.array(S23)
    for nm, x in (("long", T[I, 0, 0]), ("short", T[I, 1, 0]), ("coin (both sides)", T[I, :, 0].ravel())):
        say(f"   {nm:20} mean {x.mean():+7.2f} $  t {x.mean() / (x.std(ddof=1) / np.sqrt(len(x))):+5.2f}  win {np.mean(x > 0):5.1%}")
    hv = np.array([np.nanstd(np.diff(S[i]["c"][BASE["t0"] - 1:BASE["t0"] + HOLD])) * np.sqrt(HOLD) for i in S23])
    say(f"   typical 1-hour move after 09:31: {np.median(hv):.0f} pts (target 80 / stop 160) - the structure lives on this number")

    say("\n1. BASELINE 2023-26 starts")
    base = study(T, S23, mo[S23], rng); say(row("Pro, own coin per account", base))

    say("\n2. BY START YEAR (+ older years, never used to choose anything)")
    for y0, y1 in ((2023, 2023), (2024, 2024), (2025, 2025), (2011, 2014), (2015, 2018), (2019, 2022)):
        st = full(y0, y1)
        if len(st) < 40: say(f"   {y0}-{y1}: not enough days"); continue
        say(row(f"   starts {y0}-{y1} (n {len(st)})", study(T, st, mo[st], rng)))

    say("\n3. SYNTHETIC random-walk prices (real daily volatility, zero drift), 2023-26 calendar")
    for k in range(3):
        SS = synthetic(S, np.random.default_rng(100 + k)); say(row(f"   random walk #{k + 1}", study(table(SS, BASE), S23, mo[S23], rng)))

    say("\n4. ENTRY TIME")
    for hh, mm in ((3, 0), (9, 31), (10, 30), (12, 0), (14, 0)):
        say(row(f"   {hh:02d}:{mm:02d} NY", study(table(S, dict(BASE, t0=J(hh, mm))), S23, mo[S23], rng)))

    say("\n5. NEIGHBOURS (plateau or spike?)  net per account, 2023-26")
    say("   " + " ".join(f"{f'+{tp}/-{int(tp * L)}':>11}" for tp in (60, 80, 100) for L in (1.5, 2, 3)))
    for mnq in (3, 4, 5):
        cells = []
        for tp in (60, 80, 100):
            for L in (1.5, 2, 3):
                cells.append(study(table(S, dict(BASE, tp=tp, L=L, mnq=mnq)), S23[::2], mo[S23[::2]], rng, n=10)["net"])
        say(f"{mnq} MNQ " + " ".join(f"{c:+11.0f}" for c in cells))

    say("\n6. COSTS")
    for cost, slip in ((0.5, 0), (1.5, 0), (3.0, 0), (1.5, 2.0)):
        say(row(f"   cost {cost} pts + stop slip {slip}", study(table(S, dict(BASE, cost=cost, slip=slip)), S23, mo[S23], rng)))

    say("\n7. RULES we may have wrong (ask Lucid)")
    variants = [("min 3 trading days per cycle", dict(min_days=3)), ("min 5 trading days per cycle", dict(min_days=5)),
                ("$500 profit per cycle", dict(cycle=500)), ("consistency 30%", dict(cons=0.30)), ("first payout <= $500", dict(cap1=500)),
                ("only 3 payouts", dict(maxpay=3))]
    for nm, ch in variants: say(row("   " + nm, study(T, S23, mo[S23], rng, A=dict(PRO, **ch))))
    old = accounts.SPLIT; accounts.SPLIT = 0.80; say(row("   80% split", study(T, S23, mo[S23], rng))); accounts.SPLIT = old
    old = accounts.HZ; accounts.HZ = 120; say(row("   funded horizon 120 days", study(T, S23, mo[S23], rng))); accounts.HZ = old
    say(row("   eval must pass within 30 days", study(T, S23, mo[S23], rng, ev_days=30)))

    say("\n8. WHO PAYS (baseline)")
    p, n = base["pays"], base["npays"]
    for k in range(0, 6): say(f"   {k} payouts: {np.mean(n == k):6.1%} of accounts bought")
    srt = np.sort(p)[::-1]; tot = srt.sum()
    say(f"   top 5% of accounts bring {srt[:len(srt) // 20].sum() / tot:4.0%} of all money; top 10% bring {srt[:len(srt) // 10].sum() / tot:4.0%}")

    say("\n9. BUDGET - buy N evals a week for 26 weeks from a random real start, own coins. Lucid cap: 5 funded accounts at once")
    say("   (no new eval bought while 5 funded are alive; an eval that passes while 5 are alive is wasted)")
    pool = [i for i in S23 if i + 130 + 60 + accounts.HZ <= N]
    say(f"   {'N/week':>6} {'max $':>7} | {'P(down) 1m':>10} {'2m':>5} {'3m':>5} {'6m':>5} {'12m':>5} | {'cash needed (median / 90%)':>27} | {'final 10% / median / 90%':>26}")
    for nw in (1, 3, 5, 10):
        res = []
        for _ in range(2000 if nw <= 3 else 600):
            i0 = int(rng.choice(pool)); flow = np.zeros(N + 400); live = []      # (funded start, end) of activated accounts
            for w in range(26):
                for _ in range(nw):
                    day = i0 + 5 * w
                    if sum(a <= day < e for a, e in live) >= 5: continue
                    flow[day] -= PRO["price"]
                    f, ev = one_account(T, day, rng)
                    if not f: continue
                    f0, end = LAST
                    if sum(a <= f0 < e for a, e in live) >= 5: continue
                    live.append((f0, end + 1))
                    for di, amt in ev: flow[di] += amt
            cum = np.cumsum(flow[i0:]); at = lambda m: cum[min(len(cum) - 1, 21 * m)]
            res.append((at(1), at(2), at(3), at(6), at(12), -cum.min(), cum[-1]))
        R = np.array(res)
        say(f"   {nw:6d} {26 * nw * PRO['price']:7.0f} | " + " ".join(f"{np.mean(R[:, j] < 0):5.0%}" for j in range(5)).replace("  ", " ", 1)
            + f" | {np.median(R[:, 5]):12.0f} / {np.percentile(R[:, 5], 90):6.0f}       | {np.percentile(R[:, 6], 10):+8.0f} / {np.median(R[:, 6]):+6.0f} / {np.percentile(R[:, 6], 90):+6.0f}")

    say("\nHow to read: the claim stands only if 1 is positive with a CI above 0, 2 is positive in most periods, 3 (random walk)")
    say("stays positive, 4-6 are positive across the board, and 7 shows which rule to confirm with Lucid.")
    open(os.path.join(H, "audit_results.txt"), "w").write("\n".join(OUT) + "\n")
