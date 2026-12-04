"""Convert the teacher's question-bank xlsx (14 columns) to bank.json. Needs openpyxl.
Usage: python3 import_bank.py bank.xlsx bank.json
Only multiple-choice rows with 4 options and a recognizable correct answer are kept."""
import sys, json, re
from openpyxl import load_workbook
GR = {"الرابع الابتدائي": "p4", "الخامس الابتدائي": "p5", "السادس الابتدائي": "p6",
      "الأول الإعدادي": "m1", "الثاني الإعدادي": "m2", "الثالث الإعدادي": "m3"}
L = {"أ": 0, "ب": 1, "ج": 2, "د": 3, "1": 0, "2": 1, "3": 2, "4": 3, "a": 0, "b": 1, "c": 2, "d": 3}

def main(src, dst):
    ws = load_workbook(src, read_only=True, data_only=True)["نموذج الأسئلة"]
    rows = ws.iter_rows(values_only=True)
    head = [str(h or "").strip() for h in next(rows)]
    ix = {h: i for i, h in enumerate(head)}
    out, skipped = [], 0
    for r in rows:
        g = GR.get(str(r[ix["الصف الدراسي"]] or "").strip())
        opts = [str(r[ix[f"الاختيار {n}"]] or "").strip() for n in ("الأول", "الثاني", "الثالث", "الرابع")]
        text = str(r[ix["نص السؤال"]] or "").strip()
        ans = str(r[ix["الإجابة الصحيحة"]] or "").strip()
        if not g or not text or not all(opts):
            skipped += 1; continue
        if ans in opts:
            a = opts.index(ans)
        elif ans[:1] in L and len(ans) <= 3:
            a = L[ans[:1].lower() if ans[:1].isascii() else ans[:1]]
        else:
            skipped += 1; continue
        unit_full = str(r[ix["الوحدة / الفصل"]] or "").strip()
        if r[ix["المادة"]] != "الرياضيات":
            skipped += 1; continue
        sep = " - " if " - " in unit_full else ":"
        unit, _, lesson = unit_full.partition(sep)
        if not lesson:
            unit, lesson = "عام", unit_full or "أسئلة متنوعة"
        # drop an explanation suffix repeated on all four options
        m = re.search(r"\s*\([^()]*\)\.?$", opts[0])
        if m and all(o.endswith(m.group(0).strip()) or o.endswith(m.group(0)) for o in opts):
            opts = [o[:o.rfind("(")].strip() or o for o in opts]
        if len(set(opts)) != 4:
            skipped += 1; continue
        out.append({"grade": g, "unit": unit.strip(), "lesson": lesson.strip(), "text": text, "options": opts,
                    "answer": a, "solution": str(r[ix["الشرح / التوضيح"]] or "").strip()})
    json.dump(out, open(dst, "w", encoding="utf-8"), ensure_ascii=False)
    print(len(out), "kept,", skipped, "skipped")
main(sys.argv[1], sys.argv[2])
