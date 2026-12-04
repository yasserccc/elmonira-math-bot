"""Telegram math study bot. Standard library only. Long polling.
Run: BOT_TOKEN=... python3 bot.py     (token comes from the environment, never hardcoded)"""
import json, os, random, threading, time, urllib.request, urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
import questions as Q

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("DATA_FILE", os.path.join(HERE, "scores.json"))
BANK = Q.load_bank(os.path.join(HERE, "bank.json"))
LETTERS = ["أ", "ب", "ج", "د"]
state = {}   # chat_id -> current question
lock = threading.Lock()

def load_scores():
    try:
        with open(DATA, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}
scores = load_scores()

def save_scores():
    tmp = DATA + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(scores, f, ensure_ascii=False)
    os.replace(tmp, DATA)

class API:
    def __init__(self, token):
        self.base = f"https://api.telegram.org/bot{token}/"
    def call(self, method, **params):
        data = urllib.parse.urlencode({k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in params.items()}).encode()
        with urllib.request.urlopen(urllib.request.Request(self.base + method, data), timeout=70) as r:
            return json.load(r)

def kb(rows):
    return {"inline_keyboard": [[{"text": t, "callback_data": d} for t, d in row] for row in rows]}

def menu_markup():
    rows = [[(t["name"], f"t:{k}")] for k, t in Q.TOPICS.items()]
    rows.append([("🎲 أسئلة متنوعة", "t:mix"), ("📊 نتيجتي", "score")])
    return kb(rows)

def topic_markup(k):
    return kb([[("📘 الشرح", f"e:{k}"), ("✍️ سؤال", f"q:{k}")], [("⬅️ القائمة", "menu")]])

def make_question(k):
    if k == "mix":
        k = random.choice(list(Q.TOPICS))
    pool = [b for b in BANK if b.get("topic") == k]
    if pool and random.random() < 0.4:
        q = dict(random.choice(pool))
    else:
        q = Q.TOPICS[k]["gen"](random)
    q["topic"] = k
    return q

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

def handle(api, upd):
    if "message" in upd:
        m = upd["message"]; chat = m["chat"]["id"]; t = (m.get("text") or "").strip()
        if t.startswith("/score"):
            return send_score(api, chat)
        api.call("sendMessage", chat_id=chat,
                 text="أهلاً بيك في بوت الرياضيات 🧮\nاختار الدرس، وهتلاقي شرح بسيط وأسئلة بتتصحح فوراً.",
                 reply_markup=menu_markup())
        return
    cb = upd.get("callback_query")
    if not cb:
        return
    chat = cb["message"]["chat"]["id"]; mid = cb["message"]["message_id"]; d = cb["data"]
    api.call("answerCallbackQuery", callback_query_id=cb["id"])
    kind, _, val = d.partition(":")
    if d == "menu":
        api.call("sendMessage", chat_id=chat, text="اختار الدرس:", reply_markup=menu_markup())
    elif d == "score":
        send_score(api, chat)
    elif kind == "t" and val == "mix":
        send_q(api, chat, "mix")
    elif kind == "t" and val in Q.TOPICS:
        api.call("sendMessage", chat_id=chat, text=f"🔹 {Q.TOPICS[val]['name']}", reply_markup=topic_markup(val))
    elif kind == "e" and val in Q.TOPICS:
        api.call("sendMessage", chat_id=chat, text=Q.TOPICS[val]["explain"], reply_markup=topic_markup(val))
    elif kind == "q" and (val in Q.TOPICS or val == "mix"):
        send_q(api, chat, val)
    elif kind == "a":
        with lock:
            q = state.pop(chat, None)
        if not q:
            api.call("sendMessage", chat_id=chat, text="السؤال ده اتجاوب عليه. اختار سؤال جديد:", reply_markup=menu_markup())
            return
        ok = int(val) == q["answer"]
        s = bump(chat, ok)
        head = "✅ إجابة صحيحة! برافو" if ok else f"❌ غلط. الإجابة الصحيحة: {LETTERS[q['answer']]}) {q['options'][q['answer']]}"
        if ok and s["streak"] >= 3:
            head += f" 🔥 {s['streak']} ورا بعض"
        body = head + ("\n\n📝 الحل:\n" + q["solution"] if q.get("solution") else "")
        k = q["topic"]
        api.call("sendMessage", chat_id=chat, text=body,
                 reply_markup=kb([[("✍️ سؤال تاني", f"q:{k}"), ("📘 الشرح", f"e:{k}" if k in Q.TOPICS else "menu")], [("⬅️ القائمة", "menu")]]))

def send_q(api, chat, k):
    q = make_question(k)
    with lock:
        state[chat] = q
    text, markup = question_msg(q)
    api.call("sendMessage", chat_id=chat, text=text, reply_markup=markup)

def send_score(api, chat):
    s = scores.get(str(chat), {"right": 0, "total": 0})
    pct = round(100 * s["right"] / s["total"]) if s["total"] else 0
    api.call("sendMessage", chat_id=chat, text=f"📊 نتيجتك: {s['right']} صح من {s['total']} ({pct}%)", reply_markup=menu_markup())

class Health(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"ok")
    def log_message(self, *a): pass

def main():
    token = os.environ["BOT_TOKEN"]
    port = os.environ.get("PORT")
    if port:  # lets web-service hosts see a listening port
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
