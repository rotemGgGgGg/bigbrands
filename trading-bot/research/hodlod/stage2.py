"""HOD / LOD stage 2 - ONE pre-registered strategy (spec: PROMPT_STAGE2.md, decisions: PREREG.md). Run once.

Sweep of the 09:30 open or the overnight high / low (18:00-09:30) between 09:35 and 11:00, first sweep of each level,
5m reclaim within the sweep candle + 2, market entry at the reclaim candle's close, reversal side, structural stop
(furthest extreme since the sweep + 2 ticks, widened to 0.10 ATR, skipped above 0.35 ATR), 3R target, flat 15:55,
one trade a day. Placebos: shifted levels (+-0.25 / +-0.5 ATR), coin side, random walk; causality check.

    python hodlod\\stage2.py          -> hodlod\\RESULTS_STAGE2.md   (refuses if the code differs from PREREG.md's hash,
                                                                     or if RESULTS_STAGE2.md already exists: run once)
The sweep, ATR, levels, data and random walk are stage 1's (hodlod.py), imported unchanged."""
import os, sys, hashlib, argparse, numpy as np
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_)
import hodlod as S1

R0, EXIT, TICK = S1.R0, S1.EXIT, S1.TICK
SW0, SW1 = 935, 1020                       # sweep window 09:35-11:00 (session minutes, 18:00 = 0)
FAMS = ("OP0930", "ON")                    # tie order on the same entry minute: 09:30 open, ON high, ON low
STOP_MIN, STOP_MAX = 0.10, 0.35            # x ATR
TARGETS = (2, 3, 4, None)                  # None = hold to 15:55; 3R is the primary
COSTS = (0.87, 1.5)                        # points a trade; 0.87 primary, 1.5 stress
SHIFTS = (-0.5, -0.25, 0.25, 0.5)
PN = S1.PN
OUT = []


def say(x=""):
    print(x, flush=True); OUT.append(x)


def own_hash():
    return hashlib.sha256(open(os.path.abspath(__file__), "rb").read().replace(b"\r", b"")).hexdigest()


# ---------------------------------------------------------------- the strategy (one day)
def day_trade(D, s, shift=0.0, H=None, L=None, O=None, C=None):
    """-> the day's one trade (dict) or None. Arrays may be passed cut at a minute (causality check)."""
    H = D["H"] if H is None else H; L = D["L"] if L is None else L; O = D["O"] if O is None else O; C = D["C"] if C is None else C
    atr = D["atr"][s]
    Hs, Ls, Cs = H[s], L[s], C[s]
    CPs = np.r_[C[s - 1, -1], Cs[:-1]]
    # the same three levels stage 1's levels() builds (09:30 open from 09:31; ON high / low of 18:00-09:30 from 09:30),
    # written out here so the equal-highs scan stage 1 also runs is not repeated ten times a day
    lev = [("OP0930", "O", O[s, 930], 931, S1.N), ("ON", "H", np.max(H[s, 0:930]), 930, S1.N), ("ON", "L", np.min(L[s, 0:930]), 930, S1.N)]
    cands = []
    for k, (f, sd, v, a0, a1) in enumerate(lev):
        v = v + shift * atr
        j, d = S1.first_cross(Hs, Ls, CPs, sd, v, a0, a1)
        if not (SW0 <= j < SW1): continue                       # first sweep only; outside the window -> no event
        B = j // 5; rb = None
        for bb in range(B, B + 3):
            cl = Cs[5 * bb + 4]
            if np.isnan(cl): break
            if (d == 1 and cl < v) or (d == -1 and cl > v): rb = bb; break
        if rb is None: continue                                 # no reclaim, no trade
        em = 5 * rb + 4; e = Cs[em]; side = -d                  # entry at the reclaim candle's close, reversal side
        if side == 1: stop = np.min(Ls[j:em + 1]) - 2 * TICK; dist = e - stop
        else: stop = np.max(Hs[j:em + 1]) + 2 * TICK; dist = stop - e
        if dist < STOP_MIN * atr: dist = STOP_MIN * atr; stop = e - side * dist
        if dist > STOP_MAX * atr: continue                      # skipped: did not enter, a later event may
        cands.append(dict(k=k, fam=f + ("" if f == "OP0930" else sd), side=side, j=int(j), em=int(em), e=float(e), stop=float(stop), dist=float(dist)))
    if not cands: return None
    return min(cands, key=lambda c: (c["em"], c["k"]))


def resolve(D, s, t, side, T, opt):
    """gross R of a trade with entry t['e'], stop distance t['dist'] on `side`; target T R (None = hold); flat 15:55"""
    Hs, Ls, Cs = D["H"][s], D["L"][s], D["C"][s]
    e, R = t["e"], t["dist"]; st = e - side * R
    a, b = t["em"] + 1, EXIT
    if a >= b: return 0.0
    hs, ls = Hs[a:b], Ls[a:b]
    sh = (ls <= st) if side == 1 else (hs >= st)
    i_s = int(np.argmax(sh)) if sh.any() else 10 ** 9
    if T is not None:
        tg = e + side * T * R; th = (hs >= tg) if side == 1 else (ls <= tg)
        i_t = int(np.argmax(th)) if th.any() else 10 ** 9
    else: i_t = 10 ** 9
    if i_s == 10 ** 9 and i_t == 10 ** 9: return side * (Cs[b - 1] - e) / R
    if i_t < i_s or (i_t == i_s and opt): return float(T)
    return -1.0


def run(D, shift=0.0, quick=False):
    """one universe -> list of trades with gross R for every target (cons / opt), both sides for the coin"""
    days = [s for s in range(2, len(D["C"])) if D["valid"][s] and np.isfinite(D["atr"][s]) and D["per"][s] >= 0]
    if quick: days = days[::3]
    out = []
    for s in days:
        t = day_trade(D, s, shift)
        if t is None: continue
        t["s"] = s; t["p"] = int(D["per"][s])
        for T in TARGETS:
            for opt in (False, True):
                t[(T, opt)] = resolve(D, s, t, t["side"], T, opt)
                t[("other", T, opt)] = resolve(D, s, t, -t["side"], T, opt)
        out.append(t)
    return out


# ---------------------------------------------------------------- statistics
def net(tr, T=3, opt=False, cost=0.87, coin=False):
    """net R per trade; coin = the exact expectation of a fair coin choosing the side (mean of the two sides)"""
    if coin: g = np.array([(t[(T, opt)] + t[("other", T, opt)]) / 2 for t in tr])
    else: g = np.array([t[(T, opt)] for t in tr])
    return g - np.array([cost / t["dist"] for t in tr]) if len(tr) else np.zeros(0)


def stats(x):
    if not len(x): return dict(n=0)
    cum = np.cumsum(x); dd = float((cum - np.maximum.accumulate(np.r_[0, cum])[1:]).min())
    m = c = 0
    for v in x:
        c = c + 1 if v < 0 else 0; m = max(m, c)
    t = float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 1 and x.std() > 0 else 0.0
    return dict(n=len(x), win=float((x > 0).mean()), avg=float(x.mean()), t=t, dd=dd, streak=m)


def by_p(tr, p):
    return [t for t in tr if t["p"] == p]


def avg_p(tr, p, **kw):
    x = net(by_p(tr, p), **kw); return float(x.mean()) if len(x) else np.nan


def table(head, rows):
    say("| " + " | ".join(head) + " |"); say("|" + "---|" * len(head))
    for r in rows: say("| " + " | ".join(str(x) for x in r) + " |")
    say()


def causality(D, tr, n=300, seed=11):
    rng = np.random.default_rng(seed); ok = bad = 0
    pick = rng.choice(len(tr), min(n, len(tr)), replace=False) if tr else []
    for i in pick:
        t = tr[i]; s, m = t["s"], t["em"]
        Hc, Lc, Oc, Cc = (D[k][:s + 1].copy() for k in "HLOC")
        for X in (Hc, Lc, Oc, Cc): X[s, m + 1:] = np.nan
        r = day_trade(D, s, 0.0, Hc, Lc, Oc, Cc)
        same = r is not None and all(r[k] == t[k] for k in ("fam", "side", "j", "em", "e", "stop", "dist"))
        ok += same; bad += not same
    return ok, bad


# ---------------------------------------------------------------- report
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=os.path.join(H_, "RESULTS_STAGE2.md"))
    ap.add_argument("--quick", action="store_true", help="every 3rd day - engine testing on fake data only")
    a = ap.parse_args()
    pre = open(os.path.join(H_, "PREREG.md"), encoding="utf-8").read()
    hh = own_hash()
    if hh not in pre: sys.exit(f"stage2.py differs from the code registered in PREREG.md (hash {hh[:16]}...). Not running.")
    if os.path.abspath(a.out) == os.path.join(H_, "RESULTS_STAGE2.md") and os.path.exists(a.out):
        sys.exit("RESULTS_STAGE2.md already exists: the pre-registered test runs once. Not running.")
    print("loading NQ ...", flush=True)
    D = S1.load("NQ")
    say("# HOD / LOD stage 2 — pre-registered test (run once)")
    say(f"Code hash {hh} (= PREREG.md). Data: Databento NQ 1-minute {D['d'][0].date()} to {D['d'][-1].date()}, "
        f"{int(D['valid'].sum())} full days{' — QUICK (every 3rd day), NOT the registered run' if a.quick else ''}.")
    say("Every period was already seen in stage 1: this backtest is a filter, not proof. Only the forward test is proof.")
    say()
    real = run(D, 0.0, a.quick)
    ok, bad = causality(D, real)
    say(f"**Causality:** {ok} of {ok + bad} trades rebuilt from data cut at the entry minute are identical.")
    say()
    tw = [run(D, sh, a.quick) for sh in SHIFTS]
    print("random walk ...", flush=True)
    W, _ = S1.walk(D, None, seed=3)
    wr = run(W, 0.0, a.quick); wtw = [run(W, sh, a.quick) for sh in SHIFTS]

    def row(name, tr, T=3, opt=False, cost=0.87):
        rows = []
        for p in range(4):
            x = net(by_p(tr, p), T, opt, cost); st = stats(x)
            if not st["n"]: rows.append([PN[p], 0] + ["-"] * 10); continue
            med = np.median([t["dist"] for t in by_p(tr, p)])
            twm = np.nanmean([avg_p(z, p, T=T, opt=opt, cost=cost) for z in tw])
            co = avg_p(tr, p, T=T, opt=opt, cost=cost, coin=True)
            wv = avg_p(wr, p, T=T, opt=opt, cost=cost); wtv = np.nanmean([avg_p(z, p, T=T, opt=opt, cost=cost) for z in wtw])
            rows.append([PN[p], st["n"], f"{100 * st['win']:.1f}", f"{st['avg']:+.3f}", f"{st['t']:+.2f}", f"{st['dd']:.1f}", st["streak"],
                         f"{med:.1f}", f"{twm:+.3f}", f"{co:+.3f}", f"{wv:+.3f} / {wtv:+.3f}"])
        x = net(tr, T, opt, cost); st = stats(x)
        rows.append(["all", st.get("n", 0), f"{100 * st.get('win', 0):.1f}", f"{st.get('avg', 0):+.3f}", f"{st.get('t', 0):+.2f}",
                     f"{st.get('dd', 0):.1f}", st.get("streak", 0), f"{np.median([t['dist'] for t in tr]):.1f}" if tr else "-",
                     f"{np.mean([net(z, T, opt, cost).mean() for z in tw if z]):+.3f}", f"{net(tr, T, opt, cost, coin=True).mean():+.3f}" if tr else "-",
                     f"{net(wr, T, opt, cost).mean():+.3f} / {np.mean([net(z, T, opt, cost).mean() for z in wtw if z]):+.3f}" if wr else "-"])
        say(f"**{name}**")
        table(["period", "trades", "win %", "avg R net", "t", "max DD (R)", "longest losing run", "median stop (pts)",
               "twins avg R", "coin avg R", "walk avg R / walk twins"], rows)

    say("## Primary: 3R, conservative, cost 0.87 pts")
    row("3R · cons · 0.87", real)
    say("## Secondary (reported, not chosen between)")
    for T in (2, 4, None):
        row(f"{'hold to 15:55' if T is None else f'{T}R'} · cons · 0.87", real, T=T)
    row("3R · optimistic (target first in a shared minute) · 0.87", real, opt=True)
    row("3R · cons · stress cost 1.5 pts", real, cost=1.5)
    say("## Diagnostics (no rule changes from these)")
    for nm, fn in (("09:30 open only", lambda t: t["fam"] == "OP0930"), ("ON high / low only", lambda t: t["fam"] != "OP0930"),
                   ("long only", lambda t: t["side"] == 1), ("short only", lambda t: t["side"] == -1),
                   ("sweep 09:35-10:00", lambda t: t["j"] < 960), ("sweep 10:00-10:30", lambda t: 960 <= t["j"] < 990),
                   ("sweep 10:30-11:00", lambda t: t["j"] >= 990)):
        sub = [t for t in real if fn(t)]; rows = []
        for p in range(4):
            st = stats(net(by_p(sub, p)))
            rows.append([PN[p], st.get("n", 0), f"{100 * st['win']:.1f}" if st["n"] else "-", f"{st['avg']:+.3f}" if st["n"] else "-"])
        st = stats(net(sub)); rows.append(["all", st.get("n", 0), f"{100 * st['win']:.1f}" if st["n"] else "-", f"{st['avg']:+.3f}" if st["n"] else "-"])
        say(f"**{nm}** (3R · cons · 0.87)"); table(["period", "trades", "win %", "avg R net"], rows)

    # ---- verdict
    say("## Verdict against the 5 pre-registered criteria (3R · cons · 0.87)")
    c1 = sum(1 for p in range(4) if avg_p(real, p) > 0)
    c2 = sum(1 for p in range(4) if (avg_p(real, p) - np.nanmean([avg_p(z, p) for z in tw])) > (avg_p(wr, p) - np.nanmean([avg_p(z, p) for z in wtw])))
    c3 = sum(1 for p in range(4) if avg_p(real, p) > avg_p(real, p, coin=True))
    t_all = stats(net(real)).get("t", 0.0); c5 = float(net(real, cost=1.5).mean()) if real else -1
    crit = [("1. avg R net > 0 in >= 3 of 4 periods", f"{c1}/4", c1 >= 3),
            ("2. beats shifted twins, walk-corrected, in >= 3 of 4", f"{c2}/4", c2 >= 3),
            ("3. beats the coin side in >= 3 of 4", f"{c3}/4", c3 >= 3),
            ("4. t >= 2 on the whole sample", f"{t_all:+.2f}", t_all >= 2),
            ("5. mean > 0 at 1.5 pts cost", f"{c5:+.3f}", c5 > 0)]
    table(["criterion", "value", "pass"], [[a_, b_, "yes" if c_ else "**no**"] for a_, b_, c_ in crit])
    alive = all(c for _, _, c in crit)
    say(f"**RESULT: {'PASSED — freeze the code and start the paper forward test on 21.12.2026' if alive else 'DEAD — no variations'}**")
    say()
    say("## סיכום")
    st = stats(net(real))
    say(f"- נבדקה אסטרטגיה אחת שנקבעה מראש: סוויפ של פתיחת 09:30 או של טווח הלילה, reclaim, סטופ מבני, יעד 3R. {st.get('n', 0)} עסקאות.")
    say(f"- ממוצע נטו {st.get('avg', 0):+.3f}R לעסקה, t {st.get('t', 0):+.2f}, הצלחה {100 * st.get('win', 0):.1f}%.")
    say(f"- חיובי ב-{c1}/4 תקופות, מעל התאומים (מתוקן להילוך מקרי) ב-{c2}/4, מעל המטבע ב-{c3}/4.")
    say(f"- עם עלות של 1.5 נקודות: {c5:+.3f}R לעסקה.")
    say("- " + ("עבר את 5 הקריטריונים. זה עדיין לא הוכחה, כי כל השנים כבר נראו בשלב 1. ההוכחה היא ה-forward על נייר מ-21.12." if alive
                else "נכשל לפחות בקריטריון אחד, ולכן הפסיקה היא מת. לפי הרישום המוקדם לא מנסים וריאציות."))
    with open(a.out, "w", encoding="utf-8") as fh: fh.write("\n".join(OUT) + "\n")
    print(f"\nwritten {a.out}", flush=True)


if __name__ == "__main__":
    main()
