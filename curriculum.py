"""Grades, units and lessons. Built from bank.json (grade, unit, lesson) plus the auto-generated practice topics."""
import json, os, random, re
import questions as Q

GRADES = [("p4", "الرابع الابتدائي"), ("p5", "الخامس الابتدائي"), ("p6", "السادس الابتدائي"),
          ("m1", "الأول الإعدادي"), ("m2", "الثاني الإعدادي"), ("m3", "الثالث الإعدادي")]
# which auto-generated topics suit which grade (assumption, easy to change)
AUTO = {"p4": ["area"], "p5": ["area", "percent"], "p6": ["percent"],
        "m1": ["linear", "percent"], "m2": ["linear", "square", "pyth"], "m3": ["square", "pyth", "quad"]}
AUTO_UNIT = "تدريبات تلقائية"

_ORD = [("الأول", "الأولى"), ("الثاني", "الثانية"), ("الثالث", "الثالثة"), ("الرابع", "الرابعة"), ("الخامس", "الخامسة"),
        ("السادس", "السادسة"), ("السابع", "السابعة"), ("الثامن", "الثامنة"), ("التاسع", "التاسعة"), ("العاشر", "العاشرة")]
def _ord(name):
    for i, (m, f) in enumerate(_ORD):
        if re.search(r"(^|\s)(%s|%s)($|\s|:)" % (m, f), name):
            return i
    return 99

def _disp(u):
    return "الوحدة " + u if _ord(u) != 99 and not u.startswith("الوحدة") else u

def load(bank_path):
    """Return tree: {grade: [(unit_name, [(lesson_name, {"qs":[...], "gen":key|None})])]}  (order stable)."""
    import glob
    raw = []
    for p in [bank_path] + sorted(glob.glob(os.path.join(os.path.dirname(bank_path), "bank_*.json"))):
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                raw += json.load(f)
    tree = {g: {} for g, _ in GRADES}
    for it in raw:
        g = it.get("grade")
        if g not in tree or len(it.get("options", [])) != 4 or it.get("answer") not in range(4) or not it.get("text"):
            continue
        it.setdefault("solution", "")
        unit = it.get("unit") or "عام"
        lesson = it.get("lesson") or "أسئلة متنوعة"
        tree[g].setdefault(unit, {}).setdefault(lesson, {"qs": [], "gen": None})["qs"].append(it)
    out = {}
    for g, _ in GRADES:
        units = [(_disp(u), list(ls.items())) for u, ls in tree[g].items()]
        units.sort(key=lambda x: _ord(x[0]))
        autos = [(Q.TOPICS[k]["name"], {"qs": [], "gen": k}) for k in AUTO.get(g, [])]
        if autos:
            units.append((AUTO_UNIT, autos))
        out[g] = units
    return out

def grade_name(code):
    return dict(GRADES)[code]
