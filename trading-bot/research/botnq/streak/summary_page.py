"""summary_page.html + summary_data.json -> ../SUMMARY_BEST.html   python summary_page.py"""
import json; d = json.load(open("summary_data.json")); d = {k: d[k] for k in ("runs", "run_avg", "months", "hist", "curve")}; s = open("summary_page.html", encoding="utf-8").read(); assert s.count("/*DATA*/null") == 1
open("../SUMMARY_BEST.html", "w", encoding="utf-8", newline="\n").write(s.replace("/*DATA*/null", json.dumps(d, separators=(",", ":"))))
