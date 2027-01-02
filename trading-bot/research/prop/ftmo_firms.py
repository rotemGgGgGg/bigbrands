"""Round 78 (reported): the frozen round 76 setting on the other firms' rules (taken from the Coin Flip Lab file).
python prop/ftmo_firms.py <dir with nq.pkl> <firms.json>"""
import sys, json, numpy as np
sys.argv = [sys.argv[0], sys.argv[1], "none"] + sys.argv[2:]
import ftmo_verify as V
S, yr, W, L = V.setup("nq"); B = np.array([i for i in range(21, len(S) - 252) if yr[i] >= 2021])
for f in json.load(open(sys.argv[3])):
    e, u = f["evals"], f["funded"]
    if not e or u["drawdown"]["type"] == "intradayTrailing": print(f["key"], "| not run: intraday trailing loss limit"); continue
    k = lambda x: x["usd"] / 1000; tr = 1 if u["drawdown"]["type"] == "eodTrailing" else 0
    V.RU = np.array([f["priceUsd"], e[0]["targetUsd"] / 1000, e[1]["targetUsd"] / 1000 if len(e) > 1 else 0, k(u["daily"]) if u.get("daily") else 99, k(u["drawdown"]), max(e[0]["minDays"], 1), max(u["minDays"], u.get("firstMinDays", 0)), u["split"], f["refundOnFirstPayout"], tr, u.get("consistency") or 0., e[0].get("consistency") or 0.])
    p = (min(2., f["maxRc"]), min(.75, f["maxRf"]), 2.); g = np.random.default_rng(9); h = []
    for s in range(8):
        LL = {}
        for x in V.BOOK: LL[x] = L[x].copy(); LL[x][g.random(len(L[x])) < .5, 2] += 1
        h.append(V.go(W, LL, B, p=p, c=1.5e-4, q=.1))
    print(f["key"], f"rules {V.RU.tolist()}\n   base      {V.F.desc(V.go(W, L, B, p=p))}\n   realistic {V.F.desc(np.vstack(h))}")
