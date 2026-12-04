"""Telegram math study bot (v2). Standard library only. Long polling.
Run: BOT_TOKEN=... python3 bot.py
Optional: OWNER_CHAT_ID=<teacher chat id> so students' inquiries are forwarded to the teacher."""
import json, os, random, re, threading, time, urllib.request, urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
import questions as Q
import curriculum as C

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("DATA_FILE", os.path.join(HERE, "scores.json"))
OWNER = os.environ.get("OWNER_CHAT_ID", "").strip()
TREE = C.load(os.path.join(HERE, "bank.json"))
LETTERS = ["أ", "ب", "ج", "د"]
MODES = {"e": "📘 شرح", "q": "✍️ أسئلة"}
state = {}       # chat -> current question
awaiting = {}    # chat -> "inquiry"
lock = threading.Lock()

def load_scores():
    try:
        with open(DATA, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}
scores = load_scores()

def save_scores():
    try:
        tmp = DATA + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(scores, f, ensure_ascii=False)
        os.replace(tmp, DATA)
    except Exception as e:
        print("save error", e, flush=True)

class API:
    def __init__(self, token):
        self.base = f"https://api.telegram.org/bot{token}/"
    def call(self, method, **params):
        data = urllib.parse.urlencode({k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in params.items()}).encode()
        with urllib.request.urlopen(urllib.request.Request(self.base + method, data), timeout=70) as r:
            return json.load(r)

def kb(rows):
    return {"inline_keyboard": [[{"text": t, "callback_data": d} for t, d in row] for row in rows]}

# ---------- menus ----------
def main_menu():
    return kb([[("📘 شرح", "m:e"), ("✍️ أسئلة", "m:q")],
               [("❓ استفسارات", "m:i"), ("📊 نتيجتي", "score")]])

def grades_menu(mode):
    rows = [[(name, f"g:{mode}:{i}")] for i, (code, name) in enumerate(C.GRADES)]
    rows.append([("⬅️ القائمة الرئيسية", "menu")])
    return kb(rows)

def units_menu(mode, gi):
    units = TREE[C.GRADES[gi][0]]
    rows = [[(u, f"u:{mode}:{gi}:{ui}")] for ui, (u, _) in enumerate(units)]
    rows.append([("⬅️ الصفوف", f"m:{mode}"), ("🏠 الرئيسية", "menu")])
    return kb(rows)

def lessons_menu(mode, gi, ui):
    lessons = TREE[C.GRADES[gi][0]][ui][1]
    rows = [[(l, f"l:{mode}:{gi}:{ui}:{li}")] for li, (l, _) in enumerate(lessons)]
    rows.append([("⬅️ الوحدات", f"g:{mode}:{gi}"), ("🏠 الرئيسية", "menu")])
    return kb(rows)

def lesson_actions(gi, ui, li):
    return kb([[("📘 الشرح", f"l:e:{gi}:{ui}:{li}"), ("✍️ سؤال", f"l:q:{gi}:{ui}:{li}")],
               [("⬅️ الدروس", f"u:q:{gi}:{ui}"), ("🏠 الرئيسية", "menu")]])

# ---------- content ----------
def lesson_obj(gi, ui, li):
    return TREE[C.GRADES[gi][0]][ui][1][li][1]

def make_question(gi, ui, li):
    obj = lesson_obj(gi, ui, li)
    if obj["gen"] and (not obj["qs"] or random.random() < 0.5):
        q = Q.TOPICS[obj["gen"]]["gen"](random)
    elif obj["qs"]:
        q = dict(random.choice(obj["qs"]))
        order = list(range(4)); random.shuffle(order)
        q["options"] = [q["options"][i] for i in order]
        q["answer"] = order.index(q["answer"])
    else:
        return None
    q["ref"] = (gi, ui, li)
    return q

def explain_text(gi, ui, li):
    obj = lesson_obj(gi, ui, li)
    if obj["gen"]:
        return Q.TOPICS[obj["gen"]]["explain"]
    qs = [q for q in obj["qs"] if q.get("solution")]
    if not qs:
        return "لسه مفيش شرح مكتوب للدرس ده. جرّب الأسئلة."
    pick = random.sample(qs, min(3, len(qs)))
    parts = ["📘 أمثلة محلولة على الدرس:\n"]
    for n, q in enumerate(pick, 1):
        parts.append(f"{n}) {q['text']}\nالإجابة: {q['options'][q['answer']]}\n📝 {q['solution']}\n")
    return "\n".join(parts)

def question_msg(q):
    text = "❓ " + q["text"] + "\n\n" + "\n".join(f"{LETTERS[i]}) {o}" for i, o in enumerate(q["options"]))
    return text, kb([[(LETTERS[i], f"a:{i}") for i in range(4)]])

def bump(chat, correct):
    s = scores.setdefault(str(chat), {"right": 0, "total": 0, "streak": 0})
    s["total"] += 1
    if correct:
        s["right"] += 1; s["streak"] += 1
    else:
        s["streak"] = 0
    save_scores()
    return s

# ---------- handlers ----------
def send(api, chat, text, markup=None):
    p = {"chat_id": chat, "text": text}
    if markup:
        p["reply_markup"] = markup
    return api.call("sendMessage", **p)

def send_score(api, chat):
    s = scores.get(str(chat), {"right": 0, "total": 0})
    pct = round(100 * s["right"] / s["total"]) if s["total"] else 0
    send(api, chat, f"📊 نتيجتك: {s['right']} صح من {s['total']} ({pct}%)", main_menu())

def handle_message(api, m):
    chat = m["chat"]["id"]; t = (m.get("text") or "").strip()
    if OWNER and str(chat) == OWNER and m.get("reply_to_message"):
        src = (m["reply_to_message"].get("text") or "")
        mt = re.search(r"\[#(-?\d+)\]", src)
        if mt and t:
            send(api, int(mt.group(1)), "💬 رد المدرس:\n" + t)
            send(api, chat, "✅ وصل الرد للطالب.")
            return
    if t.startswith("/myid"):
        return send(api, chat, f"رقم الشات بتاعك: {chat}")
    if t.startswith("/score"):
        return send_score(api, chat)
    if awaiting.get(chat) == "inquiry" and t and not t.startswith("/"):
        awaiting.pop(chat, None)
        who = (m.get("from") or {}).get("first_name", "طالب")
        if OWNER:
            send(api, int(OWNER), f"❓ استفسار من {who} [#{chat}]:\n{t}\n\n(اعمل Reply على الرسالة دي للرد عليه)")
            send(api, chat, "✅ وصل سؤالك للمدرس، هيرد عليك هنا.", main_menu())
        else:
            send(api, chat, "استقبلت سؤالك، بس لسه مفيش مدرس متوصل لاستقبال الاستفسارات. جرّب بعدين.", main_menu())
        return
    awaiting.pop(chat, None)
    send(api, chat, "أهلاً بيك في بوت الرياضيات 🧮\nاختار من القائمة:", main_menu())

def handle_callback(api, cb):
    chat = cb["message"]["chat"]["id"]; d = cb["data"]
    api.call("answerCallbackQuery", callback_query_id=cb["id"])
    p = d.split(":")
    k = p[0]
    awaiting.pop(chat, None)
    if d == "menu":
        send(api, chat, "القائمة الرئيسية:", main_menu())
    elif d == "score":
        send_score(api, chat)
    elif k == "m" and p[1] in MODES:
        send(api, chat, f"{MODES[p[1]]}: اختار الصف", grades_menu(p[1]))
    elif k == "m" and p[1] == "i":
        awaiting[chat] = "inquiry"
        send(api, chat, "❓ اكتب سؤالك أو استفسارك في رسالة واحدة وهوصله للمدرس.", kb([[("⬅️ إلغاء", "menu")]]))
    elif k == "g":
        mode, gi = p[1], int(p[2])
        if not TREE[C.GRADES[gi][0]]:
            return send(api, chat, "الصف ده لسه محتواه بيتجهز 🔜", grades_menu(mode))
        send(api, chat, f"{C.GRADES[gi][1]} - اختار الوحدة:", units_menu(mode, gi))
    elif k == "u":
        mode, gi, ui = p[1], int(p[2]), int(p[3])
        send(api, chat, f"{TREE[C.GRADES[gi][0]][ui][0]} - اختار الدرس:", lessons_menu(mode, gi, ui))
    elif k == "l":
        mode, gi, ui, li = p[1], int(p[2]), int(p[3]), int(p[4])
        if mode == "e":
            send(api, chat, explain_text(gi, ui, li), lesson_actions(gi, ui, li))
        else:
            send_q(api, chat, gi, ui, li)
    elif k == "a":
        with lock:
            q = state.pop(chat, None)
        if not q:
            return send(api, chat, "السؤال ده اتجاوب عليه. اختار من القائمة:", main_menu())
        ok = int(p[1]) == q["answer"]
        s = bump(chat, ok)
        head = "✅ إجابة صحيحة! برافو" if ok else f"❌ غلط. الإجابة الصحيحة: {LETTERS[q['answer']]}) {q['options'][q['answer']]}"
        if ok and s["streak"] >= 3:
            head += f" 🔥 {s['streak']} ورا بعض"
        body = head + ("\n\n📝 الحل:\n" + q["solution"] if q.get("solution") else "")
        gi, ui, li = q["ref"]
        send(api, chat, body, kb([[("✍️ سؤال تاني", f"l:q:{gi}:{ui}:{li}"), ("📘 الشرح", f"l:e:{gi}:{ui}:{li}")],
                                   [("⬅️ الدروس", f"u:q:{gi}:{ui}"), ("🏠 الرئيسية", "menu")]]))

def send_q(api, chat, gi, ui, li):
    q = make_question(gi, ui, li)
    if not q:
        return send(api, chat, "مفيش أسئلة في الدرس ده لسه.", lessons_menu("q", gi, ui))
    with lock:
        state[chat] = q
    text, markup = question_msg(q)
    send(api, chat, text, markup)

def handle(api, upd):
    if "message" in upd:
        handle_message(api, upd["message"])
    elif "callback_query" in upd:
        handle_callback(api, upd["callback_query"])

class Health(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"ok")
    def do_HEAD(self):
        self.send_response(200); self.end_headers()
    def log_message(self, *a): pass

def main():
    token = os.environ["BOT_TOKEN"]
    port = os.environ.get("PORT")
    if port:
        threading.Thread(target=lambda: HTTPServer(("", int(port)), Health).serve_forever(), daemon=True).start()
    api = API(token); offset = 0
    while True:
        try:
            r = api.call("getUpdates", offset=offset, timeout=50, allowed_updates=["message", "callback_query"])
            for u in r.get("result", []):
                offset = u["update_id"] + 1
                try:
                    handle(api, u)
                except Exception as e:
                    print("handler error", e, flush=True)
        except Exception as e:
            print("poll error", e, flush=True); time.sleep(5)

if __name__ == "__main__":
    main()
