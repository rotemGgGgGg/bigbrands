"""RUN ALL - one command for the whole research machine; every report lands in pipe\\out\\.
    cd C:\\Users\\User\\bigbrands\\trading-bot\\research
    python pipe\\run_all.py
Takes about 1.5-2.5 hours. Leave the window open. When it ends, push the whole folder:
    Commit and push trading-bot/research/pipe/out/*.md only.
"""
import os, sys, subprocess, time
H = os.path.dirname(os.path.abspath(__file__))
STEPS = [
    ("ML lab NQ", ["ml_lab.py", "NQ"]),
    ("ML lab GOLD", ["ml_lab.py", "GOLD"]),
    ("ML lab 2 NQ", ["ml_lab2.py", "NQ"]),
    ("ML lab 3 NQ (is the find real?)", ["ml_lab3.py", "NQ"]),
    ("ML lab 3 ES", ["ml_lab3.py", "ES"]),
    ("ML lab 4 NQ debias", ["ml_lab4.py", "NQ", "debias"]),
    ("ML lab 4 NQ cross", ["ml_lab4.py", "NQ", "cross"]),
    ("SP model NQ, new years", ["sp_model.py", "NQ", "--recent"]),
    ("SP model GOLD, new years", ["sp_model.py", "GOLD", "--recent"]),
    ("SP model NQ, 2018 on", ["sp_model.py", "NQ"]),
    ("SP model GOLD, 2018 on", ["sp_model.py", "GOLD"]),
    ("pipeline --recent (all ideas)", ["run.py", "--recent"]),
    ("pipeline --long (all ideas)", ["run.py", "--long"]),
    ("zone map NQ", ["zone_map.py", "NQ"]),
    ("zone map GOLD", ["zone_map.py", "GOLD"]),
    ("time map NQ", ["time_map.py", "NQ"]),
    ("time map GOLD", ["time_map.py", "GOLD"]),
    ("London fix", ["fix.py"]),
    ("walk-forward", ["wf.py"]),
    ("sub-minute lab (ticks)", ["sec_lab.py"]),
]
os.makedirs(os.path.join(H, "out"), exist_ok=True); log = open(os.path.join(H, "out", "run_all_log.md"), "w", encoding="utf-8")
for name, args in STEPS:
    t0 = time.time(); print(f"\n===== {name} =====", flush=True)
    r = subprocess.run([sys.executable, os.path.join(H, args[0])] + args[1:])
    line = f"{name}: exit {r.returncode}, {(time.time() - t0) / 60:.1f} min"; print(line, flush=True)
    if log: log.write(line + "\n"); log.flush()
print("\nALL DONE. Reports: pipe\\out\\*.md", flush=True)
