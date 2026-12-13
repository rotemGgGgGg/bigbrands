"""FACTORY 369 - Nikola Tesla's 3-6-9 as a full trading theory, plus a factory of deliberately dumb strategies (the user's
choice: "even crap like this can have an edge"). Every 3-6-9 rule has TWINS that are identical except the magic numbers:
2-5-8 and 1-4-7. If 3-6-9 is special, it must beat its twins; if it only matches them, any edge is the rule's shape, not
the numbers. Directions: CONTINUATION (with the move) and REVERSAL (against it).
  TIME   minutes of the hour whose digital root (repeated digit sum) is 3 / 6 / 9 (03 06 09 12 15 18 ... 57), 09:33-15:51;
         direction = the last 3 / 9 minutes, with it (CONT) or against it (REV)                   twins: roots 2-5-8, 1-4-7
  OPEN   minute N after the 09:30 open, N = 3 6 9 33 36 39 63 66 69 93 96 99 and 369 (= 15:39); direction = the move since
         09:30, CONT / REV                                                                       twins: N + 1, N - 1
  LEVEL  the first touch of open +/- D points, D = 33 / 66 / 99 / 369 (x price level vs 25,000); FADE it (REV) or go with
         the BREAK (CONT)                                                                         twins: D = 30 / 60 / 90 / 300
  DATE   the day's date digital root (day + month + year digits) 3 / 6 / 9 -> long, or short, 09:30 -> 15:55
                                                                                                  twins: roots 1-4-7, 2-5-8
  VORTEX Rodin's "vortex" doubling cycle 1-2-4-8-7-5 vs the 3-6-9 "axis": minute-of-hour root in the set -> hold 9 min
  EXITS  stop 33 / target 99 (1:3) | stop 66 / target 33 (high win) | time exit after 36 minutes (points x price level)
DUMB   600 random rules built from: a candle colour at a round hour, weekdays, the price's last digits, the moon (new / full),
       a Fibonacci 0.618 retracement of yesterday, an "angel" minute (11, 22, 33, 44), with / against the candle, an exit.
Every rule: choose 2018-22, judge 2023-26 (1-minute NQ, MNQ costs). Reported per family: the best 3-6-9 rule and the best
twin on the choose years and how both did on the judge years; and for the DUMB factory: how many pass t >= 2 on the choose
years and then hold (t >= 1.5, same sign) on the judge years, against what pure chance would give.
    python pipe\\factory369.py [NQ|ES|GOLD]     -> pipe\\out\\factory369_<mk>.md
"""
import os, sys, itertools, math, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import load, hm, MK
T0, X = hm("09:30"), hm("15:55")
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
def droot(n): n = abs(int(n)); return 0 if n == 0 else 1 + (n - 1) % 9
def clock(m): return f"{(m + 18 * 60) // 60 % 24:02d}:{(m + 18 * 60) % 60:02d}"


class Engine:
    def __init__(self, mk):
        self.m_ = MK[mk]; self.S = [s for s in load(mk, since="2017-12-01") if s["d"].year >= 2018]
        self.cost = self.m_["slip"] + self.m_["comm"] / self.m_["pv"]

    def trade(self, s, m, side, ex):
        """$ for one contract: entry at the close of minute m; ex = ('sl', stop, target) in points or ('time', minutes)."""
        c, h, l = s["c"], s["h"], s["l"]; e = c[m]; k = s["k"]
        if ex[0] == "time":
            end = min(m + ex[1], X); return ((c[end] - e) * side - self.cost) * self.m_["pv"]
        sl, tp = ex[1] * k, ex[2] * k; end = X
        if m + 1 > end: return None
        hh, ll = h[m + 1:end + 1], l[m + 1:end + 1]
        adv = (e - ll) if side == 1 else (hh - e); fav = (hh - e) if side == 1 else (e - ll)
        i_s = np.argmax(adv >= sl) if (adv >= sl).any() else 10 ** 9; i_t = np.argmax(fav >= tp) if (fav >= tp).any() else 10 ** 9
        if i_s == i_t == 10 ** 9: x = (c[end] - e) * side
        elif i_s <= i_t: x = -sl
        else: x = tp
        return (x - self.cost) * self.m_["pv"]

    def run(self, rule):
        """rule(s) -> list of (minute, side, exit) for that session (one position at a time is the rule's job)."""
        R = []
        for s in self.S:
            for m, side, ex in rule(s):
                u = self.trade(s, m, side, ex)
                if u is not None: R.append((s["d"].year, u))
        return np.array(R) if R else np.zeros((0, 2))


def stat(R, a, b):
    x = R[(R[:, 0] >= a) & (R[:, 0] <= b), 1] if len(R) else np.array([])
    if len(x) < 20: return dict(n=len(x), t=0.0, net=float(x.sum()) if len(x) else 0.0, avg=0.0)
    return dict(n=len(x), t=float(x.mean() / x.std(ddof=1) * np.sqrt(len(x))), net=float(x.sum()), avg=float(x.mean()))


EXITS = {"33/99": ("sl", 33, 99), "66/33": ("sl", 66, 33), "36min": ("time", 36)}
def dirn(s, m, kind, L):
    mv = s["c"][m] - (s["c"][m - L] if L else s["o"][T0]); sg = 1 if mv > 0 else -1 if mv < 0 else 0
    return sg if kind == "CONT" else -sg


def time_rule(roots, kind, L, ex):
    mins = [m for m in range(T0 + 3, hm("15:52")) if droot(((m + 18 * 60) % 60) or 0) in roots and ((m + 18 * 60) % 60) % 3 == 0 or droot((m + 18 * 60) % 60) in roots]
    def f(s):
        out, busy = [], -1
        for m in mins:
            if m <= busy: continue
            sd = dirn(s, m, kind, L)
            if sd: out.append((m, sd, ex)); busy = m + (ex[1] if ex[0] == "time" else 60)
        return out
    return f


def open_rule(N, kind, ex):
    m = T0 + N
    def f(s):
        if m >= X: return []
        sd = dirn(s, m, kind, 0); return [(m, sd, ex)] if sd else []
    return f


def level_rule(D, kind, ex):
    def f(s):
        o = s["o"][T0]; d = D * s["k"]; h, l = s["h"], s["l"]
        for m in range(T0 + 1, X):
            if h[m] >= o + d: return [(m, 1 if kind == "CONT" else -1, ex)]
            if l[m] <= o - d: return [(m, -1 if kind == "CONT" else 1, ex)]
        return []
    return f


def date_rule(roots, side):
    def f(s):
        d = s["d"]; r = droot(sum(int(ch) for ch in f"{d.day}{d.month}{d.year}"))
        return [(T0, side, ("time", X - T0))] if r in roots else []
    return f


def vortex_rule(roots, kind, ex):
    return time_rule(roots, kind, 3, ex)


def moon(d):
    p = ((d - pd.Timestamp("2000-01-06")).days % 29.530588) / 29.530588; return "new" if p < 0.07 or p > 0.93 else "full" if 0.43 < p < 0.57 else "mid"


def dumb_rule(rng):
    hour = int(rng.choice([10, 11, 12, 13, 14, 15])); colour = rng.choice(["green", "red"]); wd = sorted(rng.choice(5, int(rng.integers(1, 4)), replace=False).tolist())
    digits = rng.choice([None, None, None, "3", "6", "9"]); mn = rng.choice([None, "new", "full"]); fib = bool(rng.random() < 0.3)
    angel = bool(rng.random() < 0.3); way = rng.choice(["with", "against"]); exn = rng.choice(list(EXITS))
    m0 = hm(f"{hour:02d}:{'11' if angel else '00'}")
    name = (f"{hour}:{'11' if angel else '00'} candle {colour}, days {''.join('MTWRF'[w] for w in wd)}" + (f", price ends {digits}" if digits else "")
            + (f", moon {mn}" if mn else "") + (", near fib 0.618" if fib else "") + f" -> {way} it, exit {exn}")
    def f(s):
        if s["d"].weekday() not in wd or (mn and moon(s["d"]) != mn): return []
        o_, c_ = s["o"][m0 - 4], s["c"][m0]; g = c_ > o_
        if (colour == "green") != g: return []
        if digits and f"{int(c_) % 10}" != digits: return []
        if fib:
            S = s; yh, yl = s["_yh"], s["_yl"]; lvl = yh - 0.618 * (yh - yl)
            if abs(c_ - lvl) > 0.1 * (yh - yl): return []
        sd = (1 if g else -1) * (1 if way == "with" else -1)
        return [(m0, sd, EXITS[exn])]
    return name, f


def main(mk):
    E = Engine(mk)
    for i in range(1, len(E.S)): E.S[i]["_yh"], E.S[i]["_yl"] = E.S[i - 1]["h"][T0:X].max(), E.S[i - 1]["l"][T0:X].min()
    E.S = E.S[1:]
    say(f"FACTORY 369 {mk} | {len(E.S)} days {E.S[0]['d'].date()} -> {E.S[-1]['d'].date()} | choose 2018-22, judge 2023-26 | costs {E.cost:.2f} pts")
    fams = {"TIME": [], "OPEN": [], "LEVEL": [], "DATE": [], "VORTEX": []}
    for (gname, roots), kind, L, (en, ex) in itertools.product((("3-6-9", {3, 6, 9}), ("2-5-8", {2, 5, 8}), ("1-4-7", {1, 4, 7})), ("CONT", "REV"), (3, 9), EXITS.items()):
        fams["TIME"].append((gname, f"TIME {gname} {kind} last {L} min, {en}", time_rule(roots, kind, L, ex)))
    for N, kind, (en, ex) in itertools.product((3, 6, 9, 33, 36, 39, 63, 66, 69, 93, 96, 99, 369), ("CONT", "REV"), EXITS.items()):
        for g, n2 in (("3-6-9", N), ("twin +1", N + 1), ("twin -1", N - 1)):
            fams["OPEN"].append((g, f"OPEN minute {n2} {kind}, {en}", open_rule(n2, kind, ex)))
    for (g, Ds), kind, (en, ex) in itertools.product((("3-6-9", (33, 66, 99, 369)), ("twin", (30, 60, 90, 300))), ("CONT", "REV"), EXITS.items()):
        for D in Ds: fams["LEVEL"].append((g, f"LEVEL open +/- {D} {'BREAK' if kind == 'CONT' else 'FADE'}, {en}", level_rule(D, kind, ex)))
    for (g, roots), side in itertools.product((("3-6-9", {3, 6, 9}), ("1-4-7", {1, 4, 7}), ("2-5-8", {2, 5, 8})), (1, -1)):
        fams["DATE"].append((g, f"DATE root {g} {'long' if side == 1 else 'short'} 09:30-15:55", date_rule(roots, side)))
    for (g, roots), kind, (en, ex) in itertools.product((("3-6-9 axis", {3, 6, 9}), ("vortex 1-2-4-8-7-5", {1, 2, 4, 8, 7, 5})), ("CONT", "REV"), EXITS.items()):
        fams["VORTEX"].append((g, f"VORTEX {g} {kind}, {en}", vortex_rule(roots, kind, ex)))
    allrows = []
    for fam, rules in fams.items():
        rows = []
        for g, name, f in rules:
            R = E.run(f); a, b = stat(R, 2018, 2022), stat(R, 2023, 2026); rows.append((g, name, a, b)); allrows.append((fam, g, name, a, b))
        say(f"\n## {fam} - {len(rules)} rules")
        for g in sorted({r[0] for r in rows}):
            best = max((r for r in rows if r[0] == g), key=lambda r: r[2]["t"])
            say(f"   best {g:18s}: {best[1]:52s} choose n {best[2]['n']:5d} t {best[2]['t']:+5.2f} ${best[2]['net']:>8,.0f} -> judge n {best[3]['n']:5d} t {best[3]['t']:+5.2f} ${best[3]['net']:>8,.0f}")
        p369 = sum(r[2]["t"] >= 2 for r in rows if r[0].startswith("3-6-9")); n369 = sum(r[0].startswith("3-6-9") for r in rows)   # positive only
        ptw = sum(r[2]["t"] >= 2 for r in rows if not r[0].startswith("3-6-9")); ntw = len(rows) - n369
        say(f"   choose t >= 2: 3-6-9 {p369}/{n369} | twins {ptw}/{ntw}   (chance: about 2.5 % of each)")
    rng = np.random.default_rng(369); dumb = []
    say("\n## DUMB FACTORY - 600 random rules")
    for j in range(600):
        name, f = dumb_rule(rng); R = E.run(f); a, b = stat(R, 2018, 2022), stat(R, 2023, 2026); dumb.append((name, a, b))
    ok = [d for d in dumb if d[1]["n"] >= 20]
    pc = [d for d in ok if d[1]["t"] >= 2]; held = [d for d in pc if d[2]["n"] >= 20 and d[2]["t"] >= 1.5]   # money-making only
    say(f"   {len(ok)} rules with >= 20 trades | t >= +2 on 2018-22: {len(pc)} (chance ~{0.025 * len(ok):.1f}) | of those, t >= +1.5 on 2023-26: {len(held)} (chance ~{0.07 * len(pc):.1f})")
    for name, a, b in sorted(pc, key=lambda d: -d[1]["t"])[:15]:
        say(f"   {name:100s} choose t {a['t']:+5.2f} (n {a['n']}) -> judge t {b['t']:+5.2f} (n {b['n']}) {'<- HELD' if (name, a, b) in held else ''}")
    allp = [r for r in allrows if r[3]["t"] >= 2 and r[4]["t"] >= 1.5 and r[3]["n"] >= 20 and r[4]["n"] >= 20]
    say(f"\n## THEORY rules (3-6-9 AND twins) with t >= +2 on 2018-22 AND t >= +1.5 on 2023-26: {len(allp)} of {len(allrows)} (chance ~{0.025 * 0.07 * len(allrows):.1f})")
    for fam, g, name, a, b in allp: say(f"   [{g}] {name}: choose t {a['t']:+.2f} -> judge t {b['t']:+.2f}, judge ${b['net']:+,.0f}")
    os.makedirs(os.path.join(H, "out"), exist_ok=True); open(os.path.join(H, "out", f"factory369_{mk}.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "NQ")
