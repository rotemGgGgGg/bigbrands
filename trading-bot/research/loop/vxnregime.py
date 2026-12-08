"""Shared for rounds 49-51: trades on high / low VXN-percentile days (q from round 47)."""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
from r47_vxnnight_long import pct


def run(name, rnd, fn, out_name):
    """fn(s, late) -> (side, entry, exit) or None for one session"""
    OUT = []
    def say(x=""): print(x, flush=True); OUT.append(x)
    def trades(sym, cost_mult=1.0, late=0, control=False):
        out = []
        for s in S1.load(sym):
            if s["d"].year < 2012: continue
            q = pct(s["d"].normalize())
            if q is None or not ((q < 0.33) if control else (q > 0.67)): continue
            r = fn(s, late)
            if r is None: continue
            side, e, x = r; out.append((s["d"], side * (x - e) / e, S1.COSTS[sym] * cost_mult / e))
        return out
    net = np.array([g - c for d, g, c in trades("NQ") if d.year <= 2019])
    say(f"## 2012-19 (one variant): n {len(net)} | avg {1e4 * net.mean():+.1f} bp | t {B._t(net):+.2f} | win {100 * np.mean(net > 0):.0f}%\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", cost_mult, late, control)
    v = B.run(name, make, sister=True, say=say)
    say(f"\nVERDICT round {rnd}: {v}")
    open(os.path.join(H, out_name), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
