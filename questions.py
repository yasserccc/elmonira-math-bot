"""Question generators and explanations. Every question: dict(text, options[4], answer(index), solution)."""
import random

def _opts(correct, wrong_pool, fmt=str):
    wrong = []
    for w in wrong_pool:
        if w != correct and w not in wrong:
            wrong.append(w)
        if len(wrong) == 3:
            break
    i = 1
    while len(wrong) < 3:
        c = correct + i if isinstance(correct, int) else None
        if c is not None and c not in wrong and c != correct:
            wrong.append(c)
        i += 1
    items = [correct] + wrong[:3]
    random.shuffle(items)
    return [fmt(x) for x in items], items.index(correct)

def q_linear(r):
    x = r.randint(-9, 12); a = r.choice([2, 3, 4, 5, 6, 7]); b = r.randint(-9, 15)
    c = a * x + b
    sign = "+" if b >= 0 else "-"
    opts, ans = _opts(x, [x + 1, x - 1, -x, (c + b) // a if a else 0, x + 2])
    return dict(text=f"حل المعادلة: {a}س {sign} {abs(b)} = {c}", options=opts, answer=ans,
                solution=f"{a}س = {c} {'-' if b>=0 else '+'} {abs(b)} = {c-b}\nس = {c-b} ÷ {a} = {x}")

def q_square(r):
    b = r.randint(2, 9)
    mid, last = 2 * b, b * b
    correct = f"س² + {mid}س + {last}"
    cands = [f"س² + {b}س + {last}", f"س² + {mid}س + {b}", f"س² + {last}", f"س² + {mid}س - {last}", f"س² + {mid+2}س + {last}"]
    wrongs = list(dict.fromkeys(c for c in cands if c != correct))[:3]
    opts = [correct] + wrongs; random.shuffle(opts)
    return dict(text=f"فك المقدار: (س + {b})²", options=opts, answer=opts.index(correct),
                solution=f"(س + {b})² = س² + 2×{b}×س + {b}² = {correct}")

TRIPLES = [(3, 4, 5), (5, 12, 13), (8, 15, 17), (6, 8, 10), (7, 24, 25), (9, 12, 15), (20, 21, 29)]
def q_pyth(r):
    a, b, c = r.choice(TRIPLES)
    if r.random() < .5:
        a, b = b, a
    opts, ans = _opts(c, [a + b, abs(a - b), c + 1, c - 1, c + 2])
    return dict(text=f"مثلث قائم الزاوية طولا ضلعي القائمة فيه {a} سم و {b} سم. طول الوتر بالسنتيمتر = ؟",
                options=opts, answer=ans,
                solution=f"الوتر² = {a}² + {b}² = {a*a} + {b*b} = {a*a+b*b}\nالوتر = √{c*c} = {c} سم")

def q_percent(r):
    p = r.choice([5, 10, 15, 20, 25, 30, 40, 50]); n = r.choice([40, 60, 80, 120, 200, 240, 300, 500])
    v = n * p // 100
    if n * p % 100:
        return q_percent(r)
    opts, ans = _opts(v, [n - v, v * 2, v + 10, v // 2 if v > 1 else v + 5, v + 5])
    return dict(text=f"احسب {p}% من {n}", options=opts, answer=ans,
                solution=f"{p}% من {n} = {p}/100 × {n} = {v}")

def q_quadratic(r):
    p, q = r.sample([x for x in range(-8, 9) if x != 0], 2)
    s, pr = p + q, p * q
    def term(k, v):
        return f"{'+' if v>=0 else '-'} {abs(v)}{k}"
    eq = f"س² {term('س', -s)} {term('', pr)} = 0".replace(" 0س", "").replace("+ 1س", "+ س").replace("- 1س", "- س")
    correct = " ، ".join(map(str, sorted([p, q])))
    wr = [sorted([-p, -q]), sorted([p, -q]), sorted([p + 1, q])]
    opts = [correct] + [" ، ".join(map(str, w)) for w in wr]
    opts = list(dict.fromkeys(opts))
    while len(opts) < 4:
        opts.append(f"{p+q+len(opts)} ، {q}")
    random.shuffle(opts)
    return dict(text=f"حل المعادلة: {eq}", options=opts, answer=opts.index(correct),
                solution=f"نحلل: (س - {p})(س - {q}) = 0\n(حاصل ضرب = {pr}، مجموع = {s})\nإذن س = {p} أو س = {q}".replace("- -", "+ "))

def q_area(r):
    a = r.randint(3, 15); b = r.randint(3, 15)
    opts, ans = _opts(a * b, [2 * (a + b), a + b, a * b + a, a * b - b])
    return dict(text=f"مستطيل طوله {a} سم وعرضه {b} سم. مساحته بالسنتيمتر المربع = ؟", options=opts, answer=ans,
                solution=f"المساحة = الطول × العرض = {a} × {b} = {a*b} سم²")

TOPICS = {
    "linear": dict(name="المعادلات الخطية", gen=q_linear, explain=(
        "📘 المعادلات الخطية\n\nالهدف: نعزل س لوحدها.\n١) ننقل الرقم المجرد للطرف التاني بعكس إشارته.\n٢) نقسم على معامل س.\n\nمثال: ٣س + ٥ = ٢٠\n٣س = ٢٠ - ٥ = ١٥\nس = ١٥ ÷ ٣ = ٥\n\nراجع الناتج: ٣×٥ + ٥ = ٢٠ ✅")),
    "square": dict(name="مربع المجموع", gen=q_square, explain=(
        "📘 مربع مجموع حدين\n\n(أ + ب)² = أ² + ٢أب + ب²\n\nيعني: مربع الأول + ضعف حاصل ضرب الأول × التاني + مربع التاني.\n\nمثال: (س + ٣)² = س² + ٦س + ٩\n\nغلطة شائعة: كتابة (س+٣)² = س² + ٩ ❌ (ناسي الحد الأوسط)")),
    "pyth": dict(name="نظرية فيثاغورث", gen=q_pyth, explain=(
        "📘 نظرية فيثاغورث\n\nفي المثلث القائم: مربع الوتر = مجموع مربعي ضلعي القائمة.\n\nالوتر² = أ² + ب²\n\nمثال: ٣ و ٤ → ٩ + ١٦ = ٢٥ → الوتر = ٥\n\nالوتر هو أطول ضلع، وهو المقابل للزاوية القائمة.")),
    "percent": dict(name="النسبة المئوية", gen=q_percent, explain=(
        "📘 النسبة المئوية\n\nن% من عدد = (ن ÷ ١٠٠) × العدد\n\nمثال: ٢٠% من ٨٠ = ٠٫٢ × ٨٠ = ١٦\n\nحيلة: ١٠% = اقسم على ١٠، ٥٠% = نص العدد، ٢٥% = ربع العدد.")),
    "quad": dict(name="المعادلة التربيعية (بالتحليل)", gen=q_quadratic, explain=(
        "📘 حل المعادلة التربيعية بالتحليل\n\nس² + ب س + ج = 0\nندور على رقمين مجموعهم = ب وحاصل ضربهم = ج.\n\nمثال: س² - ٥س + ٦ = ٠\nرقمين مجموعهم -٥ وضربهم ٦ → (-٢) و(-٣)\n(س - ٢)(س - ٣) = ٠ → س = ٢ أو س = ٣")),
    "area": dict(name="مساحة المستطيل", gen=q_area, explain=(
        "📘 مساحة المستطيل\n\nالمساحة = الطول × العرض\nالمحيط = ٢ × (الطول + العرض)\n\nمثال: ٨ × ٥ = ٤٠ سم²\n\nانتبه: المساحة وحدتها مربعة (سم²) والمحيط وحدته عادية (سم).")),
}

def load_bank(path):
    """Teacher's own questions: JSON list of {topic, text, options[4], answer(0-3), solution}."""
    import json, os
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        items = json.load(f)
    ok = []
    for it in items:
        if len(it.get("options", [])) == 4 and it.get("answer") in range(4) and it.get("text"):
            it.setdefault("solution", "")
            ok.append(it)
    return ok
