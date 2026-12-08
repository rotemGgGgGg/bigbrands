"""Round 15 - each January pick last 3 years' best 30-min window + side, trade it all year (NQ, sister ES).
    python loop\r15_select.py [--check]   -> loop\r15_select_results.txt
"""
import os, sys, importlib, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import battery as B
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; R0 = 930; WINS = [R0 + 30 * k for k in range(13)]; _S = {}


def load(sym):
    if sym not in _S:
        os.environ["EDGE_SYMBOL"] = sym
        import dfr_zones; importlib.reload(dfr_zones); _S[sym] = dfr_zones.load()
    return _S[sym]


def win_ret(s, w, late=0):
    e = float(s["c"][w - 1 + late]); return (float(s["c"][w + 29]) - e) / e, e


def picks(sym, cost_mult=1.0):
    S = load(sym); out = {}
    for y in range(2012, max(s["d"].year for s in S) + 1):
        past = [s for s in S if y - 3 <= s["d"].year < y]; best = None
        for w in WINS:
            r = np.array([win_ret(s, w) for s in past]); g, e = r[:, 0], r[:, 1]
            for side in (1, -1):
                t = B._t(side * g - COSTS[sym] * cost_mult / e)
                if best is None or t > best[0]: best = (t, w, side)
        out[y] = best
    return out


def trades(sym, cost_mult=1.0, late=0, control=False, detail=False):
    S = load(sym); cost = COSTS[sym] * cost_mult; P = picks(sym); out = []
    rng = np.random.default_rng(15); rnd = {y: (int(rng.choice(WINS)), int(rng.choice([1, -1]))) for y in range(2012, 2030)}
    for s in S:
        y = s["d"].year
        if y < 2012: continue
        w, side = rnd[y] if control else P[y][1:]
        g, e = win_ret(s, w, late)
        out.append((s["d"], side * g, cost / e) + ((w, side) if detail else ()))
    return out


if __name__ == "__main__":
    S = load("NQ"); E = load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    hm = lambda m: f"{m // 60 - 6}:{m % 60:02d}"
    for sym in ("NQ", "ES"):
        say(f"{sym} picks: " + " | ".join(f"{y} {hm(w)} {'L' if sd > 0 else 'S'} (t {t:+.1f})" for y, (t, w, sd) in picks(sym).items()))
    if "--check" in sys.argv: sys.exit()
    net = np.array([g - c for d, g, c in trades("NQ") if d.year <= 2019])
    say(f"\n## 2012-19 (one variant): n {len(net)} | avg {1e4 * net.mean():+.1f} bp | t {B._t(net):+.2f} | win {100 * np.mean(net > 0):.0f}%\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", cost_mult, late, control)
    v = B.run("selection: last 3 years' best window, NQ (sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 15: {v}")
    open(os.path.join(H, "r15_select_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
