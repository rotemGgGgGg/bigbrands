"""MFFU Rapid 150K, first day of the record: a second, separately written simulation of factory.py that keeps the full ledger, and the workbook.    python factory_book.py -> factory.xlsx"""
import csv, json, datetime as dt
T = []
for r in csv.DictReader(open("final_trades.csv")):
    if r["version"] != "B": continue
    w = max(0., float(r["worst"])); stop = w >= 200; w = min(w, 200.75); legs = [0.] + ([20.] if w >= 20.25 else []) + ([40.] if w >= 40.25 else [])      # where each contract was bought, points against the first
    pts = sum(-200.75 + a - .67 for a in legs) if stop else float(r["pts"]); T.append((dt.date.fromisoformat(r["date"]), pts, max(sum(w - a + .67 for a in legs), -pts), pts if pts > 0 else 9.33 * len(legs), r["side"]))
def ledger(e, f, cushion=0, price=463):
    out, acc, i = [], 0, 0
    while i < len(T):
        acc += 1; A = dict(acc=acc, bought=T[i][0], size=e, passed=None, end=None, why="open at the end", pays=[]); out.append(A); bal, floor, top, best, days = 0., -4500., 0., 0., 0; ok = False
        while i < len(T) and not ok:                                                       # evaluation: end-of-day floor up to the start balance
            d = T[i][0]; b0 = bal; dead = False
            while i < len(T) and T[i][0] == d:
                if not dead:
                    if bal - 2 * e * T[i][2] <= floor: dead = True
                    else: bal += 2 * e * T[i][1]; dead = bal <= floor
                i += 1
            days += 1
            if dead: A["end"], A["why"] = d, "lost in the evaluation"; break
            best = max(best, bal - b0); top = max(top, bal); floor = max(floor, min(0, top - 4500)); ok = bal >= 9000 and days >= 2 and best <= bal / 2
            if ok: A["passed"] = d
        if not ok: continue
        bal, floor, top = 0., -4500., 0.
        while i < len(T):                                                                  # funded: the floor follows open profit until +$100
            d = T[i][0]; b0 = bal; dead = False
            while i < len(T) and T[i][0] == d:
                _, p, dn, up, _ = T[i]; i += 1
                if dead: continue
                if p <= 0: top = max(top, bal + 2 * f * up); floor = max(floor, min(100, top - 4500))
                if bal - 2 * f * dn <= floor: dead = True; continue
                bal += 2 * f * p; top = max(top, bal); floor = max(floor, min(100, top - 4500)); dead = bal <= floor
            if dead: A["end"], A["why"] = d, "lost after passing"; break
            x = bal - 4600 - cushion
            if x >= 500 and (d - A["passed"]).days >= 1: A["pays"].append((d, x * .9)); bal -= x
            if bal - b0 + (x if A["pays"] and A["pays"][-1][0] == d else 0) >= 10000: A["end"], A["why"] = d, "moved to live"; break
    return out
if __name__ == "__main__":
    F = [o for o in json.load(open("factory.json")) if o["kind"] == "new" and "Rapid" in o["firm"]][0]["res"]
    for n, z in (("size 1", (1, 1, 0)), ("size 2", (2, 2, 0)), ("size 3", (3, 3, 0)), ("one stop fits (4)", (4, 4, 0)), ("size 6", (6, 6, 0)), ("size 10", (10, 10, 0)), ("size 20", (20, 20, 0)), ("best", (31, 6, 4500))):
        L = ledger(*z); p = [x for a in L for x in a["pays"]]; c = F[n]["first_day"]; print(n, "accounts", len(L), c["bought"], "| payouts", len(p), c["payouts"], "| $", round(sum(x[1] for x in p)), round(c["paid"]), "| net", round(sum(x[1] for x in p) - 463 * len(L)), round(c["net"]))
        if n in ("size 3", "one stop fits (4)"):
            for a in L: print("   ", a["acc"], a["bought"], "pass", a["passed"], "end", a["end"], a["why"], len(a["pays"]), round(sum(x[1] for x in a["pays"])), [str(a["pays"][k][0]) for k in (0, -1)] if a["pays"] else "")
    # ---- workbook (Hebrew, for the user)
    from openpyxl import Workbook; from openpyxl.styles import Font, PatternFill, Alignment; from openpyxl.utils import get_column_letter
    J = {(o["kind"], o["firm"]): o["res"] for o in json.load(open("factory.json"))}; W = Workbook(); W.remove(W.active)
    WHY = {"open at the end": "עדיין חי בסוף התקופה", "lost in the evaluation": "נשרף במבחן", "lost after passing": "נשרף אחרי המעבר", "moved to live": "עבר לחשבון לייב"}
    def sheet(name, title, head, rows, note=""):
        s = W.create_sheet(name); s.sheet_view.rightToLeft = True; s["A1"] = title; s["A1"].font = Font(bold=True, size=14); s["A2"] = note; s.append([]); s.append(head)
        for c in s[4]: c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1F3A5F"); c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        for r in rows: s.append(r)
        for q in s.iter_rows(min_row=5):
            for c in q:
                c.alignment = Alignment(horizontal="center" if len(head) > 2 else "right", wrap_text=True, vertical="center")
                if isinstance(c.value, (int, float)) and "$" in str(s.cell(4, c.column).value): c.number_format = '#,##0;[Red]-#,##0'
                if isinstance(c.value, dt.date): c.number_format = "dd/mm/yyyy"
        for k in range(1, len(head) + 1): s.column_dimensions[get_column_letter(k)].width = 17 if len(head) > 2 else (34, 95)[k - 1]
        s.freeze_panes = "A5"; return s
    def row(v): c, a = v["first_day"], v["avg"]; return [v["eval"], v["fund"], c["bought"], c["passed"], c["failed"], c["funded_lost"], c["payouts"], c["paid"], c["cost"], c["net"], a["permonth"], a["worst"], a["best"]]
    H = ["MNQ בכניסה, מבחן", "MNQ בכניסה, ממומן", "תיקים שנקנו", "עברו מבחן", "נשרפו במבחן", "נשרפו אחרי מעבר", "משיכות", "נמשך $", "עלות תיקים $", "נטו $", "ממוצע לחודש מכל ימי ההתחלה $", "התחלה הכי גרועה, לחודש $", "התחלה הכי טובה, לחודש $"]
    SZ = ["size 1", "size 2", "size 3", "one stop fits (4)", "size 6", "size 8", "size 10", "size 12", "size 15", "size 20", "size 26"]
    sheet("גדלים", "MFFU Rapid 150K: כל גודל, מ-24/10/2023 עד 11/12/2026", H, [row(F[n]) for n in SZ], "כל כניסה יכולה לקבל עוד 2 הוספות באותו גודל. 4 MNQ הוא הגודל הכי גבוה שסטופ מלא אחד של 200 לא שורף איתו תיק חדש.")
    sheet("חברות", "אותו דבר בשלוש חברות", ["חברה", "גודל"] + H[2:], [[f, t] + row(J["new", f][n])[2:] for f in ("MFFU Rapid 150K", "MFFU Pro 150K", "LucidFlex 150K") for n, t in (("size 3", "3 MNQ"), ("one stop fits (4)", "4 MNQ"), ("size 10", "10 MNQ"), ("size 20", "20 MNQ"), ("best", f"הכי טוב בדיעבד: {J['new', f]['best']['eval']} במבחן, {J['new', f]['best']['fund']} בממומן"))])
    for z, nm in ((3, "3 MNQ"), (4, "4 MNQ"), (10, "10 MNQ")):
        L = ledger(z, z)
        sheet("תיקים " + nm, f"כל תיק שנקנה, {nm} בכניסה, MFFU Rapid 150K", ["תיק", "נקנה", "עבר מבחן", "נגמר", "מה קרה", "משיכות", "נמשך $", "נטו $"], [[a["acc"], a["bought"], a["passed"] or "לא", a["end"] or "-", WHY[a["why"]], len(a["pays"]), sum(x[1] for x in a["pays"]), sum(x[1] for x in a["pays"]) - 463] for a in L])
        t = 0; R = []
        for a in L:
            for d, x in a["pays"]: t += x; R.append([len(R) + 1, d, a["acc"], x, t])
        sheet("משיכות " + nm, f"כל משיכה, {nm} בכניסה (אחרי החלק של החברה)", ["מספר", "תאריך", "תיק", "סכום $", "מצטבר $"], R)
    sheet("תקופות", "MFFU Rapid 150K: אותו גודל בתקופות אחרות", ["תקופה", "גודל"] + H[2:], [[t, n2] + row(J[k, "MFFU Rapid 150K"][n])[2:] for k, t in (("new", "10/2023 עד 12/2026"), ("tick", "השנה האחרונה בלבד"), ("worse", "10/2023 עד 12/2026, מילוי גרוע בחצי נקודה לחוזה"), ("old", "2011 עד 10/2023, מותאם למחיר")) for n, n2 in (("size 3", "3 MNQ"), ("one stop fits (4)", "4 MNQ"), ("size 10", "10 MNQ"), ("size 20", "20 MNQ"))])
    sheet("חוקים", "מה הונח", ["נושא", "ערך"], [["אסטרטגיה", "גרסה B עם סטופ 200 במקום 300, יעד 10, עד 2 הוספות כל 20 נקודות"], ["עסקאות", "507, מתוכן 9 הפסדים ו-2 סטופים מלאים. ממוצע 8.89 נקודות"], ["סטופ מלא אחד", "כ-544 נקודות על כל החוזים יחד, כ-1,088$ לכל MNQ בכניסה"], ["תיק אחד בכל פעם", "כשתיק נשרף קונים חדש ביום המסחר הבא"], ["Rapid 150K: מבחן", "יעד 9,000$, הפסד מקסימלי 4,500$ לפי סוף יום, לפחות 2 ימים, יום אחד עד 50% מהרווח"], ["Rapid 150K: ממומן", "הפסד מקסימלי 4,500$ שעוקב גם אחרי רווח פתוח וננעל ב-100$+, משיכה מעל כרית של 4,600$, מינימום 500$, חלוקה 90%"], ["מחיר Rapid", "463$, ממקור צד שלישי. לא אומת באתר החברה"], ["לא ודאי", "תקרת משיכה, נעילת הרצפה, ומשיכה רק מעל הכרית: לא מופיע במפורש או שדפי החברה סותרים"], ["Lucid", "לפי התמיכה שלהם, צריך לבצע ידנית. בוט אוטומטי אסור"], ["לא נכלל", "איפוס תיק, ביקורת סיכונים של החברה, מס, הגבלות חדשות"]])
    W.save("factory.xlsx"); L = ledger(4, 4); print("saved", W.sheetnames)
