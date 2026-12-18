"""Local replay server (offline). Serves replay.html and the API the page uses; the page never receives a bar it has not
revealed: bars come only from /api/bars?day=..&upto=K (the first K bars), and the server never sends more than asked.
It also writes the journal (journal.csv), an action log (actions.csv) and the pre-entry screenshots (shots/).

    cd trading-bot\\research\\manual
    python serve.py            then open http://localhost:8765/replay.html
(A plain `python -m http.server` cannot save the journal or screenshots, so this small server replaces it.)"""
import os, sys, json, csv, base64, datetime as dt
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

H = os.path.dirname(os.path.abspath(__file__))
DATA, SHOTS = os.path.join(H, "data"), os.path.join(H, "shots")
JOURNAL, ACTIONS = os.path.join(H, "journal.csv"), os.path.join(H, "actions.csv")
JCOLS = ["day_id", "direction", "traded", "skip_reason", "sweep_level", "entry", "stop", "stop_atr", "confidence", "reason",
         "screenshot", "result_R", "entry_time", "entry_index", "stop_widened", "exit", "logged_at"]
_cache = {}


def day(did):
    if did not in _cache:
        p = os.path.join(DATA, f"{did}.json")
        if not os.path.basename(p).startswith("D") or not os.path.exists(p): return None
        _cache[did] = json.load(open(p))
    return _cache[did]


def done_days():
    if not os.path.exists(JOURNAL): return set()
    return {r["day_id"] for r in csv.DictReader(open(JOURNAL, encoding="utf-8"))}


class Hd(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=H, **k)

    def log_message(self, *a): pass

    def list_directory(self, path):
        self.send_error(403, "no listing"); return None

    def send_json(self, obj, code=200):
        b = json.dumps(obj).encode(); self.send_response(code)
        self.send_header("Content-Type", "application/json"); self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        if u.path.startswith(("/key", "/data", "/journal", "/actions")):
            return self.send_json({"error": "not served"}, 403)                     # the key and raw day files stay hidden
        if u.path == "/api/state":
            ids = [l.strip() for l in open(os.path.join(H, "days.csv")).read().split("\n")[1:] if l.strip()]
            dn = done_days(); return self.send_json(dict(days=ids, done=sorted(dn), next=next((i for i in ids if i not in dn), None)))
        if u.path == "/api/meta":
            d = day(q.get("day", [""])[0])
            return self.send_json(d["meta"] if d else {"error": "no such day"}, 200 if d else 404)
        if u.path == "/api/bars":
            d = day(q.get("day", [""])[0])
            if not d: return self.send_json({"error": "no such day"}, 404)
            k = max(0, min(int(q.get("upto", ["0"])[0]), len(d["bars"])))
            return self.send_json(d["bars"][:k])                                    # never more than asked
        return super().do_GET()

    def do_POST(self):
        u = urlparse(self.path); body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if u.path == "/api/journal":
            if body.get("day_id") in done_days(): return self.send_json({"error": "day already in the journal"}, 409)
            new = not os.path.exists(JOURNAL)
            with open(JOURNAL, "a", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=JCOLS, extrasaction="ignore")
                if new: w.writeheader()
                w.writerow({**body, "logged_at": dt.datetime.now().isoformat(timespec="seconds")})
            return self.send_json({"ok": True})
        if u.path == "/api/action":
            new = not os.path.exists(ACTIONS)
            with open(ACTIONS, "a", newline="", encoding="utf-8") as fh:
                if new: fh.write("time,day_id,action,detail\n")
                csv.writer(fh).writerow([dt.datetime.now().isoformat(timespec="seconds"), body.get("day_id", ""), body.get("action", ""), body.get("detail", "")])
            return self.send_json({"ok": True})
        if u.path == "/api/shot":
            os.makedirs(SHOTS, exist_ok=True)
            name = f"{body['day_id']}_pre_entry.png"
            open(os.path.join(SHOTS, name), "wb").write(base64.b64decode(body["png"].split(",", 1)[1]))
            return self.send_json({"ok": True, "file": f"shots/{name}"})
        return self.send_json({"error": "unknown"}, 404)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f"replay server on http://localhost:{port}/replay.html  (Ctrl+C to stop)", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Hd).serve_forever()
