"""THE PIPELINE - every idea in ideas.json through the same stages, automatically. Read pipe/README.md first.
Periods (the Chrysos year, split so nothing is judged on what chose it):
  H1  2025-12-12 .. 2026-06-18   choose        H2  2026-06-19 .. 2026-10-14   judge        VAULT 2026-10-15 .. end   untouched
STAGE 1 SCREEN   on H1: >= 30 trades, net > 0, and t beats 95 % of the null (the same trades with random sides), where the
                 null takes the BEST of all the idea's variants each time - so a big grid needs a bigger t.
STAGE 2 ROBUST   H2 net > 0 and t >= 1 | H1+H2 at costs x2 > 0 | every entry 1 minute late > 0 | >= 2/3 of the grid
                 neighbours (one setting one step away) positive on H1+H2.
STAGE 3 PROP     LucidFlex 50K, 2,000 reshuffles of H1+H2 days, sizes 1-40 micros (Lucid's max), the 4 Chrysos presets. PASS = some size
                 reaches the bar in rules_lucidflex50k.json (pass >= 85 %, median days <= 10, funded lost <= 12 %).
STAGE 5 VAULT    only for stage-3 passes: the vault's net must be > 0. (Stage 4, ticks, joins when the tick data does.)
Everything is shown both ways: the H1 / H2 split and the full year (H1+H2) the Chrysos way.
    cd C:\\Users\\User\\bigbrands\\trading-bot\\research
    python pipe\\run.py [ideas.json]     -> pipe\\out\\report.md + results.json
    python pipe\\run.py --long          -> POWER MODE: choose 2018-23, judge 2024-25, prop on the Chrysos year -> out\\report_long.md
"""
import os, sys, json, datetime as dt, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import load, MK
from blocks import variants, trades, dollars
from prop import simulate, meets_bar, meets_bar_no_time
import blocks
TICKS = ("2025-12-15", "2026-12-11")      # MNQ ticks on the PC (pipe/ticks.py); stage 4 runs on the trades inside this window
LONG = "--long" in sys.argv or "--recent" in sys.argv
if "--recent" in sys.argv:   # new years only: choose 2022 - mid 2024, judge mid 2024 - 2025, prop on the Chrysos year
    P = dict(H1=("2022-01-01", "2024-06-30"), H2=("2024-07-01", "2025-12-11"), VAULT=("2026-10-15", "2027-12-31"))
    PROP = ("2025-12-12", "2026-10-14"); SINCE = "2021-12-01"
elif LONG:   # power mode: choose on 2018-2023, judge on 2024-2025, the Chrysos year is only for the prop simulation, vault after
    P = dict(H1=("2018-07-01", "2023-12-31"), H2=("2024-01-01", "2025-12-11"), VAULT=("2026-10-15", "2027-12-31"))
    PROP = ("2025-12-12", "2026-10-14"); SINCE = "2018-06-01"
else:
    P = dict(H1=("2025-12-12", "2026-06-18"), H2=("2026-06-19", "2026-10-14"), VAULT=("2026-10-15", "2027-12-31"))
    PROP = (P["H1"][0], P["H2"][1]); SINCE = "2025-06-01"
FULL = (P["H1"][0], P["H2"][1]); NULLS = 200; SIZES = (1, 2, 3, 4, 6, 8, 10, 15, 20, 30, 40)
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def inp(d, per): return pd.Timestamp(per[0]) <= d <= pd.Timestamp(per[1])
def st(x):
    x = np.asarray(x, float)
    if len(x) < 3 or x.std(ddof=1) == 0: return dict(n=len(x), net=float(x.sum()), avg=float(x.mean()) if len(x) else 0.0, t=0.0, win=float((x > 0).mean()) if len(x) else 0.0)
    return dict(n=len(x), net=float(x.sum()), avg=float(x.mean()), t=float(x.mean() / x.std(ddof=1) * np.sqrt(len(x))), win=float((x > 0).mean()))
def part(D, per): return [u for d, u in D if inp(d, per)]


def daily(D, S, per):
    days = [s["d"] for s in S if inp(s["d"], per)]; m = dict.fromkeys(days, 0.0)
    for d, u in D:
        if d in m: m[d] += u
    return [m[d] for d in days]


def stage4(r, S, mk):
    try:
        from ticks import replay
        blocks.REC = []; TT = trades(S, r["v"]); recs = blocks.REC; blocks.REC = None
        sel = [i for i, (d, *_x) in enumerate(TT) if inp(d, TICKS)]
        got = replay([dict(recs[i][0 if TT[i][1] == 1 else 1]) for i in sel])
        mins = [dollars([TT[i]], mk)[0][1] for i in sel]
        pair = [(m, g) for m, g in zip(mins, got) if g is not None]
        r["s4_detail"] = dict(trades=len(sel), with_ticks=len(pair), minute_net=round(sum(m for m, _ in pair), 1), tick_net=round(sum(g for _, g in pair), 1))
        r["s4"] = len(pair) >= 30 and r["s4_detail"]["tick_net"] > 0
    except SystemExit as e: r["s4_detail"] = f"no ticks: {e}"; r["s4"] = None


def run_idea(idea, rng):
    V, grid = variants(idea); S = load(idea.get("market", "NQ"), since=SINCE); mk = idea.get("market", "NQ")
    T = {v["name"]: trades(S, v) for v in V}
    R = {}
    for v in V:
        D = dollars(T[v["name"]], mk); R[v["name"]] = dict(v=v, D=D, h1=st(part(D, P["H1"])), h2=st(part(D, P["H2"])), full=st(part(D, FULL)), year=st(part(D, PROP)))
    # stage 1: null = random sides on the same trades, the best variant each time
    h1T = {k: [t for t in T[k] if inp(t[0], P["H1"])] for k in T}
    nullmax = []
    for _ in range(NULLS):
        ts = [st([u for _, u in dollars(tt, mk, side_override=rng.choice([1, -1], size=len(tt)))])["t"] for tt in h1T.values() if len(tt) >= 30]
        if ts: nullmax.append(max(ts))   # no variant with 30+ trades -> no null, and nothing can pass
    bar1 = float(np.percentile(nullmax, 95)) if nullmax else 9.0
    for k, r in R.items():
        r["s1"] = r["h1"]["n"] >= 30 and r["h1"]["net"] > 0 and r["h1"]["t"] > bar1
    # stage 2
    for k, r in R.items():
        if not r["s1"]: continue
        v = r["v"]; full2 = st(part(dollars(T[k], mk, cost_mult=2.0), FULL)); late = st(part(dollars(trades(S, v, late=1), mk), FULL))
        nb = []
        for k2, r2 in R.items():
            diff = [g for g in r["v"]["grid"] if r2["v"]["grid"][g] != r["v"]["grid"][g]]
            if len(diff) == 1:
                g = diff[0]; vals = grid[g]
                if abs(vals.index(r["v"]["grid"][g]) - vals.index(r2["v"]["grid"][g])) == 1: nb.append(r2["full"]["net"] > 0)
        r["s2_detail"] = dict(h2_net=r["h2"]["net"], h2_t=r["h2"]["t"], costs2=full2["net"], late1=late["net"], neighbours=f"{sum(nb)}/{len(nb)}")
        r["s2"] = r["h2"]["net"] > 0 and r["h2"]["t"] >= 1 and full2["net"] > 0 and late["net"] > 0 and (not nb or sum(nb) >= 2 * len(nb) / 3)
    # stage 4 (ticks, NQ only): every stage-2 pass is re-run on the MNQ ticks - real order of stop / target inside the
    # minute, real fills (bid / ask where the file has them). PASS = tick net > 0 on the trades in the tick window.
    for k, r in R.items():
        if r.get("s2") and mk == "NQ": stage4(r, S, mk)
    # stage 3 + 5
    for k, r in R.items():
        if not r.get("s2"): continue
        dl = daily(r["D"], S, PROP); M = [simulate(dl, z, seed=7) for z in SIZES]
        r["prop"] = M; r["s3"] = any(meets_bar(m) for m in M)
        ok = [m for m in M if m["pass_rate"] > 0]
        r["presets"] = {"01 fastest pass": min(ok, key=lambda m: m["median_days"] or 1e9)["size"] if ok else None,
                        "02 highest pass rate": max(M, key=lambda m: m["pass_rate"])["size"],
                        "03 highest funded EV": max(M, key=lambda m: m["ev_per_funded"])["size"],
                        "04 longest-lasting funded": min(M, key=lambda m: m["funded_lost"])["size"]}
        if r["s3"]: r["vault"] = st(part(r["D"], P["VAULT"])); r["s5"] = r["vault"]["net"] > 0
    return R, bar1, len(V)


def fmt(s): return f"n {s['n']:3d} net ${s['net']:>8,.0f} avg ${s['avg']:>6,.1f} t {s['t']:+5.2f} win {100 * s['win']:3.0f}%"


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]; f = args[0] if args else os.path.join(H, "ideas.json")
    ideas = json.load(open(f)); rng = np.random.default_rng(11); allres = {}
    say(f"PIPELINE {dt.datetime.now():%Y-%m-%d %H:%M} | {len(ideas)} ideas | H1 {P['H1']} choose | H2 {P['H2']} judge | vault from {P['VAULT'][0]}")
    for idea in ideas:
        R, bar1, nv = run_idea(idea, rng); allres[idea["name"]] = R
        n1 = sum(r["s1"] for r in R.values()); n2 = sum(bool(r.get("s2")) for r in R.values()); n3 = sum(bool(r.get("s3")) for r in R.values()); n5 = sum(bool(r.get("s5")) for r in R.values())
        say(f"\n## {idea['name']} ({idea.get('market', 'NQ')}, {MK[idea.get('market', 'NQ')]['contract']}): {nv} variants | stage 1 bar t > {bar1:.2f} | passed: S1 {n1} -> S2 {n2} -> S3 {n3} -> vault {n5}")
        for k, r in sorted(R.items(), key=lambda kv: -kv[1]["h1"]["t"])[:5]:
            say(f"  {k}\n     H1 {fmt(r['h1'])} | H2 {fmt(r['h2'])} | full {fmt(r['full'])}" + (f" | Chrysos year {fmt(r['year'])}" if LONG else ""))
            stage = "S5 vault PASS" if r.get("s5") else "S3 bar met, vault fail" if r.get("s3") else "S2 pass, prop bar not met" if r.get("s2") else "S1 pass, S2 fail" if r["s1"] else "S1 fail"
            say(f"     -> {stage}" + (f" | S2 {r['s2_detail']}" if "s2_detail" in r else "") + (f" | S4 ticks {r['s4_detail']} -> {'PASS' if r.get('s4') else 'FAIL'}" if "s4_detail" in r else ""))
            if "prop" in r:
                for m in r["prop"]:
                    say(f"     prop {m['size']:2d}/{m['funded_size']} ct: pass {100 * m['pass_rate']:3.0f}% in {m['median_days'] or 0:4.0f} d | funded lost {100 * m['funded_lost']:3.0f}% | 5 payouts {100 * m['all_payouts']:3.0f}% | paid avg ${m['avg_paid']:,.0f} med ${m['median_paid']:,.0f} worst25 ${m['worst25_paid']:,.0f}{'  <- BAR' if meets_bar(m) else '  <- bar without the days limit' if meets_bar_no_time(m) else ''}")
                say(f"     presets (size): {r['presets']}" + (f" | vault {fmt(r['vault'])}" if "vault" in r else ""))
        if LONG and R:   # the idea's best on H1+H2 (2022/2018 -> 2025): when did it work, and did it break in the Chrysos year?
            k, r = max(R.items(), key=lambda kv: kv[1]["full"]["t"]); q = {}
            for d, u in r["D"]:
                if d >= pd.Timestamp(P["H1"][0]): q.setdefault(f"{d.year}Q{(d.month - 1) // 3 + 1}", []).append(u)
            say(f"  BEST ON H1+H2: {k} | full t {r['full']['t']:+.2f} | Chrysos year t {r['year']['t']:+.2f}")
            say("     by quarter ($): " + " ".join(f"{x} {sum(v):+,.0f}" for x, v in sorted(q.items())))
    os.makedirs(os.path.join(H, "out"), exist_ok=True)
    open(os.path.join(H, "out", ("report_recent.md" if "--recent" in sys.argv else "report_long.md") if LONG else "report.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
    slim = {i: {k: {x: r[x] for x in r if x not in ("v", "D")} for k, r in R.items()} for i, R in allres.items()}
    json.dump(slim, open(os.path.join(H, "out", ("results_recent.json" if "--recent" in sys.argv else "results_long.json") if LONG else "results.json"), "w"), indent=1, default=str)
