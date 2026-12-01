import html
import json
import os
import re
import threading
import time
import requests
import telebot
from telebot import types
import urllib3

# تعطيل تحذيرات شهادات SSL
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ==============================================================================
# الإعدادات الأساسية
# ==============================================================================
BOT_TOKEN = "8900488455:AAHT1JBfQ9JsWrJlfmPMOj2xF-a8OCGvqyU"

# ضع الـ Telegram ID الخاص بك هنا
ADMIN_IDS = {8980518728}

bot = telebot.TeleBot(BOT_TOKEN)

BASE_URL = "https://egy.app.spx-learning-square.com"
SUBJECT_ID = 7  # مادة الثقافة المالية

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML,"
        " like Gecko) Chrome/156.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "ar-EG,ar;q=0.9,en-US;q=0.8,en;q=0.7",
    "Content-Type": "application/json",
    "Origin": BASE_URL,
    "Referer": f"{BASE_URL}/subjects/{SUBJECT_ID}/curriculum",
}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_FILE = os.path.join(BASE_DIR, "known_answers.json")
BOT_STATE_FILE = os.path.join(BASE_DIR, "bot_data.json")

STOP_WORDS = {
    "في", "من", "على", "إلى", "عن", "مع", "هذا", "هذه", "ذلك", "تلك",
    "التي", "الذي", "هو", "هي", "هم", "هن", "نحن", "أنا", "أنت", "كان",
    "كانت", "يكون", "تكون", "أن", "إن", "ما", "ماذا", "هل", "أو", "أم",
    "ثم", "بل", "لكن", "كل", "بعض", "غير", "أي", "إذا", "لو", "وقد",
    "فقد", "بين", "حول", "عند", "لدى", "مثل",
}

SMART_FINANCIAL_KEYWORDS = [
    ("الاحتياجات ٥٠%", "الاحتياجات 50%", "ثلاثة إلى ستة أشهر", "قاعدة ٧٢", "قاعدة 72"),
    "ينضم فيها النمو من الفائدة", "تستثمر الأقساط", "بنك البنوك", "بنك الإصدار",
    "شركة الأوراق المالية", "شركة الائتمان تدفع للمتجر", "صندوق مشترك للجميع",
    "المصروفات الصغيرة بالمدخرات، والكبيرة بالتأمين", "إيجاب وقبول",
    "توثّق مضمون الوعد", "دوامة الدين", "خطة سداد قوية", "أصدقاء موثوقون",
    "يوصّل المال من أصحاب الفائض", "التمويل المباشر", "التمويل غير المباشر",
    "الدورة الحميدة", "أقرضت البنوك مبالغ كبيرة حتى لأشخاص ذوي قدرة سداد منخفضة",
    "لا يستطيع الحصول على حساب بنكي", "المساعدة الذاتية: صندوق طوارئ",
    "المساعدة العامة", "التعاضد", "تقسيم العمل الدولي", "الاستعانة بمصادر خارجية",
    "قسّم التخصيص بوعي", "طريقة تفكير تلتقط قيمة ما تنازلت عنه",
    "تضطر دائمًا للتخلّي عن شيء آخر", "فهم توازن الدخل والنفقات",
    "قبل الوصول لحائط مسدود، تواصل مع المُقرِض", "لا تُدخِل الرقم السري",
    "الادّخار لا يتقلّص أساسًا؛ الاستثمار ينمو", "دفعة واحدة الشهر القادم",
    "يُصدر عملة الدولة، ويدعم البنوك التجارية", "يُصدر عملة الدولة",
    "يحافظ على استقرار قيمة العملة", "تتوسّط في الأسهم والسندات",
    "تجمع أقساطًا وتستعد للخطر", "تستلم ودائع وتُقرض الشركات",
    "الأشخاص الذين لا يستطيعون الاقتراض من البنوك", "التمويل الجماعي",
    "تُصدر شركة أسهمًا أو سندات وتجمع المال مباشرة", "جمع البنك مال المودِع",
    "وسيط للتبادل ومقياس للقيمة", "مستودع للقيمة", "المسؤولية الاجتماعية للشركات",
    "سلسلة القيمة", "سلسلة التوريد", "النصاب والحول", "2.5%", "٢٫٥٪",
    "مصارف الزكاة الثمانية", "الفقراء والمساكين والغارمين", "التكافل الاجتماعي",
    "الاحتياجات مقابل الرغبات", "تخصيص الموارد المحدودة", "صندوق الطوارئ",
    "الفائدة المركبة", "الجدارة الائتمانية", "حقوق المستهلك المالي",
    "التكلفة البديلة", "المفاضلة", "ريادة أعمال اجتماعية", "شركة ناشئة",
    "حل مشكلة شخص ما", "المنتج الأولي القابل للتطبيق", "MVP",
    "نموذج العمل التجاري", "تنويع مصادر الإيرادات", "هامش الربح التشغيلي",
    "التدفق النقدي", "إعادة استثمار الأرباح في تطوير المشروع",
    "سياسة الاستمرار في إعادة استثمار الربح", "عدم وضع البيض كله في سلة واحدة",
    "تقليل المخاطر الإجمالية دون التضحية بالعائد", "توزيع الاستثمارات عبر أصول مختلفة",
    "فئات أصول متعددة", "مبادئ التنويع", "حصة ملكية في الشركة",
    "توزيعات الأرباح", "مكاسب رأسمالية",
    "تذبذب أسعار الأسهم وفق العرض والطلب وأداء الشركة",
    "حق التصويت في الجمعية العامة", "سندات: دين يقدم للمُصدِر بفائدة محددة",
    "استرداد القيمة الاسمية عند الاستحقاق", "صناديق المؤشرات المتداولة",
    "ETF", "إدارة محترفة بتكلفة منخفضة", "نسبة السعر إلى الأرباح",
    "P/E", "القيمة السوقية والقيمة الدفترية", "علاقة طردية بين المخاطرة والعائد",
    "الاستثمار طويل الأجل يتجاوز التقلبات المؤقتة", "أدوات الاستثمار المالية",
    "أتمتة المهام الروتينية المتكررة", "تحسين الكفاءة والإنتاجية وسرعة اتخاذ القرار",
    "تحليل البيانات الضخمة للتنبؤ باتجاهات السوق", "التكنولوجيا المالية",
    "FinTech", "المستشارون الآليون", "Robo-advisors",
    "كشف الاحتيال الفوري والأمن السيبراني", "المدفوعات الرقمية والمحافظ الإلكترونية",
    "تقييم الجدارة الائتمانية بالذكاء الاصطناعي", "التكامل بين الإنسان والآلة",
    "تطوير المهارات البشرية التكميلية كالإبداع والتفكير النقدي",
    "إعادة التأهيل المهني والتعلم المستمر", "التحقق من صحة المعلومات ومكافحة التزييف",
    "حماية البيانات والخصوصية والأمان الرقمي", "الاستخدام الأخلاقي المسؤول والشفاف للذكاء الاصطناعي",
]


# ==============================================================================
# قاعدة بيانات البوت ونظام البرومو كود (مقفول للجميع بدون برومو كود)
# ==============================================================================
state_lock = threading.Lock()
user_sessions = {}   # {user_id: dict}
active_solvers = {}  # {user_id: status_str}


def load_bot_db():
    default_db = {
        "users": {},
        "banned": [],
        "admins": list(ADMIN_IDS),
        "promo_codes": {},  # {code: {"max_uses": int, "used_count": int, "expires_at": float, "used_by": []}}
        "maintenance": False,
    }
    if os.path.exists(BOT_STATE_FILE):
        try:
            with open(BOT_STATE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    for k, v in default_db.items():
                        data.setdefault(k, v)
                    for aid in ADMIN_IDS:
                        if aid not in data["admins"]:
                            data["admins"].append(aid)
                    return data
        except Exception:
            pass
    return default_db


def save_bot_db(db):
    try:
        with open(BOT_STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(db, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def get_all_admins(db=None):
    if db is None:
        with state_lock:
            db = load_bot_db()
    return set(ADMIN_IDS) | set(int(x) for x in db.get("admins", []))


def is_admin(user_id):
    return int(user_id) in get_all_admins()


def is_banned(user_id):
    with state_lock:
        db = load_bot_db()
        return int(user_id) in [int(x) for x in db.get("banned", [])]


def is_maintenance():
    with state_lock:
        db = load_bot_db()
        return bool(db.get("maintenance", False))


def has_solve_credit(user_id):
    """يتحقق هل يملك المستخدم فرصة حل متاحة حالياً (مقفول للجميع حتى تفعيل برومو كود)."""
    uid = str(user_id)
    with state_lock:
        db = load_bot_db()
        u = db.get("users", {}).get(uid, {})
        credits = int(u.get("promo_credits", 0))
        exp = float(u.get("promo_expires_at", 0))
        if credits <= 0:
            return False
        if exp > 0 and time.time() > exp:
            u["promo_credits"] = 0
            u["promo_code"] = None
            save_bot_db(db)
            return False
        return True


def redeem_promo_code(user_id, code_str):
    """يفعّل البرومو كود للمستخدم ويمنحه فرصة حل واحدة فقط."""
    code = code_str.strip().upper()
    uid = str(user_id)
    with state_lock:
        db = load_bot_db()
        promos = db.get("promo_codes", {})
        if code not in promos:
            return False, "❌ برومو كود غير صحيح أو غير موجود."

        p = promos[code]
        exp = float(p.get("expires_at", 0))
        if exp > 0 and time.time() > exp:
            return False, "⌛ هذا البرومو كود منتهي الصلاحية."

        used_by = p.get("used_by", [])
        if uid in used_by:
            return False, "⚠️ لقد استخدمت هذا البرومو كود من قبل! اطلب برومو كود جديداً لحل مرة أخرى."

        max_uses = int(p.get("max_uses", 1))
        used_count = int(p.get("used_count", 0))
        if max_uses > 0 and used_count >= max_uses:
            return False, "🚫 تم استنفاد الحد الأقصى لاستخدام هذا البرومو كود."

        u = db.setdefault("users", {}).setdefault(uid, {})
        if int(u.get("promo_credits", 0)) > 0:
            return False, "ℹ️ لديك فرصة حل فعالة بالفعل؛ استخدمها أولاً ثم أدخل برومو كود جديداً للمرة التالية."

        p["used_count"] = used_count + 1
        p["used_by"].append(uid)

        u["promo_code"] = code
        u["promo_expires_at"] = exp
        u["promo_credits"] = 1  # فرصة حل واحدة فقط
        redeemed = u.setdefault("redeemed_codes", [])
        if code not in redeemed:
            redeemed.append(code)

        save_bot_db(db)
        return True, f"✅ تم تفعيل البرومو كود `{code}` (فرصة حل واحدة فقط). يمكنك البدء الآن."


def consume_solve_credit(user_id, login_id):
    """يستهلك فرصة الحل الواحدة للجميع بمجرد بدء تشغيل الحل."""
    uid = str(user_id)
    with state_lock:
        db = load_bot_db()
        u = db.setdefault("users", {}).setdefault(uid, {})
        u["runs"] = int(u.get("runs", 0)) + 1
        u["last_login_id"] = login_id
        u["promo_credits"] = 0
        u["promo_code"] = None
        u["promo_expires_at"] = 0
        save_bot_db(db)


def record_user_activity(message):
    uid = str(message.from_user.id)
    with state_lock:
        db = load_bot_db()
        u = db["users"].get(
            uid,
            {
                "runs": 0,
                "last_login_id": None,
                "promo_code": None,
                "promo_expires_at": 0,
                "promo_credits": 0,
                "redeemed_codes": [],
            },
        )
        u["first_name"] = message.from_user.first_name or ""
        u["username"] = message.from_user.username or ""
        db["users"][uid] = u
        save_bot_db(db)


# ==============================================================================
# محرك الحل التلقائي (AutoSolver)
# ==============================================================================
class AutoSolver:
    def __init__(self, login_id, password, chat_id, user_id, subject_id=7):
        self.session = requests.Session()
        self.session.verify = False
        self.session.headers.update(HEADERS)
        self.login_id = login_id
        self.password = password
        self.chat_id = chat_id
        self.user_id = user_id
        self.subject_id = subject_id

        self.known_answers, self.text_answers = self.load_database()
        self.wrong_attempts = {}

    def send_log(self, text):
        try:
            bot.send_message(self.chat_id, text)
        except Exception:
            pass

    def load_database(self):
        by_id = {}
        by_text = {}
        if os.path.exists(CACHE_FILE):
            try:
                with open(CACHE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if "by_id" in data and isinstance(data["by_id"], dict):
                        by_id.update(data["by_id"])
                        if "by_text" in data and isinstance(data["by_text"], dict):
                            by_text.update(data["by_text"])
                    elif isinstance(data, dict):
                        for k, v in data.items():
                            if str(k).isdigit():
                                by_id[str(k)] = v
                            else:
                                by_text[str(k)] = str(v)
            except Exception:
                pass
        return by_id, by_text

    def save_database(self):
        unified = {"by_id": self.known_answers, "by_text": self.text_answers}
        with state_lock:
            try:
                with open(CACHE_FILE, "w", encoding="utf-8") as f:
                    json.dump(unified, f, ensure_ascii=False, indent=2)
            except Exception:
                pass

    def save_known_answer(self, q_id, opt_id):
        self.known_answers[str(q_id)] = opt_id
        self.save_database()

    def save_text_answer(self, q_text, opt_text):
        if q_text and opt_text:
            clean_q = html.unescape(q_text).replace("\n", " ").replace("  ", " ").strip()[:80]
            clean_opt = html.unescape(opt_text).replace("\n", " ").strip()
            self.text_answers[clean_q] = clean_opt
            self.save_database()

    def login(self):
        login_url = f"{BASE_URL}/api/v1/auth/login"
        payload = {"login_id": self.login_id, "password": self.password}
        res = self.session.post(login_url, json=payload)
        if res.status_code == 200 and res.json().get("success"):
            user_name = res.json().get("data", {}).get("name", "")
            self.send_log(
                f"✅ تم تسجيل الدخول بنجاح:\n👤 الاسم: {user_name}\n🆔 اليوزر: {self.login_id}"
            )
            self.session.get(f"{BASE_URL}/api/v1/auth/me")
            return True
        else:
            self.send_log(
                f"❌ فشل تسجيل الدخول! تأكد من اليوزر وكلمة السر. (رمز الخطأ: {res.status_code})"
            )
            return False

    def get_curriculum(self):
        url = f"{BASE_URL}/api/v1/subjects/{self.subject_id}/curriculum"
        res = self.session.get(url)
        if res.status_code == 200:
            return res.json().get("data", [])
        return []

    def predict_best_options(self, question_id, question_text, options, context_text="", hint=""):
        str_qid = str(question_id) if question_id else ""

        if str_qid and str_qid in self.known_answers:
            cached_opt_id = self.known_answers[str_qid]
            for opt in options:
                if opt["id"] == cached_opt_id:
                    return [opt] + [o for o in options if o["id"] != cached_opt_id]

        clean_q = html.unescape(question_text or "").replace("\n", " ").replace("  ", " ").strip()[:80]
        if clean_q in self.text_answers:
            target_text = self.text_answers[clean_q]
            for opt in options:
                opt_t = html.unescape(opt.get("text", "")).replace("\n", " ").strip()
                if opt_t == target_text:
                    return [opt] + [o for o in options if o["id"] != opt["id"]]

        for saved_q, saved_ans in self.text_answers.items():
            if len(saved_q) > 20 and (saved_q in clean_q or clean_q in saved_q):
                for opt in options:
                    opt_t = html.unescape(opt.get("text", "")).replace("\n", " ").strip()
                    if opt_t == saved_ans or saved_ans in opt_t:
                        return [opt] + [o for o in options if o["id"] != opt["id"]]

        bad_options = self.wrong_attempts.get(str_qid, set())
        clean_hint = html.unescape(hint or "")
        hint_words = [w for w in re.findall(r"[\w]+", clean_hint) if len(w) > 2 and w not in STOP_WORDS]
        context_clean = html.unescape(context_text or "")

        scored_options = []
        for opt in options:
            opt_id = opt["id"]
            if opt_id in bad_options:
                scored_options.append((-999999, opt))
                continue

            opt_text = html.unescape(opt.get("text", "")).strip()
            opt_words = [w for w in re.findall(r"[\w]+", opt_text) if len(w) > 2 and w not in STOP_WORDS]
            score = 0

            for kw in SMART_FINANCIAL_KEYWORDS:
                if isinstance(kw, str) and kw in opt_text:
                    score += 450
                elif isinstance(kw, tuple) and any(k in opt_text for k in kw):
                    score += 450

            if clean_hint:
                for n in [3, 2]:
                    for idx in range(len(opt_words) - n + 1):
                        phrase = " ".join(opt_words[idx : idx + n])
                        if phrase in clean_hint:
                            score += 180 * n
                common_hint = set(hint_words) & set(opt_words)
                score += len(common_hint) * 50

            if context_clean:
                for n in [4, 3, 2]:
                    for idx in range(len(opt_words) - n + 1):
                        phrase = " ".join(opt_words[idx : idx + n])
                        if phrase in context_clean:
                            score += (n**2) * 30
                for w in set(opt_words):
                    if w in context_clean:
                        score += min(context_clean.count(w), 5) * 5

            scored_options.append((score, opt))

        scored_options.sort(key=lambda x: x[0], reverse=True)
        return [item[1] for item in scored_options]

    def solve_chapter(self, chapter_id, chapter_title=""):
        blocks_url = f"{BASE_URL}/api/v1/chapters/{chapter_id}/blocks"
        res = self.session.get(blocks_url)
        if res.status_code != 200:
            return False

        data = res.json().get("data", {})
        chapter_info = data.get("chapter", {})
        if chapter_info.get("is_completed"):
            return True

        cleared_ids = set(chapter_info.get("cleared_block_ids", []))
        blocks = data.get("blocks", [])
        question_blocks = [b for b in blocks if b.get("type") == "question" and b.get("id") not in cleared_ids]

        for block in question_blocks:
            block_id = block["id"]
            question = block.get("question", {})
            q_text = html.unescape(question.get("question_text", "سؤال"))
            hint_text = html.unescape(question.get("hint1", "") or "")
            options = block.get("options", [])

            b_idx = next((i for i, b in enumerate(blocks) if b.get("id") == block_id), -1)
            local_context = ""
            if b_idx != -1:
                start_i = max(0, b_idx - 15)
                end_i = min(len(blocks), b_idx + 8)
                local_context = " ".join(
                    html.unescape(b.get("content", "") or "")
                    for b in blocks[start_i:end_i]
                    if b.get("type") == "dialogue"
                )

            ranked_options = self.predict_best_options(
                question_id=question.get("id"),
                question_text=q_text,
                options=options,
                context_text=local_context,
                hint=hint_text,
            )

            for opt in ranked_options:
                opt_id = opt["id"]
                opt_text = html.unescape(opt.get("text", ""))
                answer_url = f"{BASE_URL}/api/v1/chapters/{chapter_id}/answer"
                payload = {"block_id": block_id, "selected_option_id": opt_id, "hint_used": 0}

                ans_res = self.session.post(answer_url, json=payload)
                if ans_res.status_code == 200 and ans_res.json().get("data", {}).get("is_correct"):
                    if question.get("id"):
                        self.save_known_answer(question["id"], opt_id)
                    self.save_text_answer(q_text, opt_text)
                    break

        complete_url = f"{BASE_URL}/api/v1/chapters/{chapter_id}/complete"
        comp_res = self.session.post(complete_url, json={})
        if comp_res.status_code == 200 and comp_res.json().get("success"):
            star_score = comp_res.json().get("data", {}).get("star_score", 5)
            self.send_log(f"✔️ اكتمل شابتر: {chapter_title} ({star_score}★)")
            self.session.post(f"{BASE_URL}/api/v1/subjects/{self.subject_id}/achievements/unlock", json={})
            return True
        return False

    def complete_review(self, review_id, review_title=""):
        self.session.get(f"{BASE_URL}/api/v1/reviews/{review_id}/items")
        complete_url = f"{BASE_URL}/api/v1/reviews/{review_id}/complete"
        res = self.session.post(complete_url, json={})
        if res.status_code == 200 and res.json().get("success"):
            self.send_log(f"✔️ اكتملت مراجعة: {review_title}")
            return True
        return False

    def solve_test(self, test_id, test_title="", passing_score=80):
        max_attempts = 15
        for _ in range(1, max_attempts + 1):
            start_url = f"{BASE_URL}/api/v1/tests/{test_id}/start"
            res = self.session.post(start_url, json={})
            if res.status_code != 200:
                return False

            data = res.json().get("data", {})
            test_questions = data.get("test_questions", [])
            questions = data.get("questions", {})
            options_dict = data.get("options", {})

            current_choices = {}
            for tq in test_questions:
                tq_id = tq["id"]
                q_id = str(tq["question_id"])
                q_obj = questions.get(q_id, {})
                q_text = q_obj.get("question_text", "سؤال")
                opts = options_dict.get(q_id, [])

                ranked = self.predict_best_options(q_id, q_text, opts)
                selected_opt_id = ranked[0]["id"] if ranked else opts[0]["id"]
                selected_opt_text = next((o["text"] for o in opts if o["id"] == selected_opt_id), "")
                current_choices[tq_id] = (q_id, selected_opt_id, q_text, selected_opt_text)

                ans_url = f"{BASE_URL}/api/v1/tests/{test_id}/questions/{tq_id}/answer"
                self.session.put(ans_url, json={"selected_option_id": selected_opt_id})

            submit_url = f"{BASE_URL}/api/v1/tests/{test_id}/submit"
            sub_res = self.session.post(submit_url, json={})

            if sub_res.status_code == 200 and sub_res.json().get("success"):
                sub_data = sub_res.json().get("data", {})
                resp_info = sub_data.get("response", {})
                score = resp_info.get("total_score", 0)
                passed = resp_info.get("passed", False)

                for qr in sub_data.get("question_responses", []):
                    tq_id = qr.get("test_question_id")
                    is_correct = qr.get("is_correct")
                    if tq_id in current_choices:
                        q_id, chosen_opt, q_text, opt_text = current_choices[tq_id]
                        if is_correct:
                            self.save_known_answer(q_id, chosen_opt)
                            self.save_text_answer(q_text, opt_text)
                        else:
                            if q_id not in self.wrong_attempts:
                                self.wrong_attempts[q_id] = set()
                            self.wrong_attempts[q_id].add(chosen_opt)

                if score == 100 or passed:
                    self.send_log(f"🏆 تم اجتياز اختبار: {test_title} بنجاح ({score}%)!")
                    return True
            else:
                return False
        return False

    def run_auto(self):
        with state_lock:
            active_solvers[self.user_id] = "جاري تسجيل الدخول..."

        try:
            if not self.login():
                return

            # استهلاك فرصة الحل الواحدة للبرومو كود للجميع
            consume_solve_credit(self.user_id, self.login_id)
            processed_count = 0

            while True:
                with state_lock:
                    active_solvers[self.user_id] = f"يحل الآن (مكتمل: {processed_count})"

                curriculum = self.get_curriculum()
                next_item = None
                for unit in curriculum:
                    for item in unit.get("items", []):
                        if item.get("is_unlocked") and not item.get("is_completed"):
                            next_item = item
                            break
                    if next_item:
                        break

                if not next_item:
                    self.send_log(
                        f"🎉 مبروك! تم الانتهاء من جميع الشباتر والمراجعات والاختبارات المفتوحة بالكامل! (الإجمالي: {processed_count})\n"
                        "🔒 تم استهلاك فرصة الحل الخاصة بالبرومو كود؛ للحل مرة أخرى تحتاج برومو كود جديد."
                    )
                    break

                item_id = next_item["id"]
                item_type = next_item.get("item_type")
                title = next_item.get("title", "")

                if item_type == "chapter":
                    success = self.solve_chapter(item_id, title)
                elif item_type == "review":
                    success = self.complete_review(item_id, title)
                elif item_type == "test":
                    passing = next_item.get("passing_score", 80)
                    success = self.solve_test(item_id, title, passing_score=passing)
                else:
                    break

                if not success:
                    self.send_log(f"⚠️ توقف الحل عند: {title}")
                    break

                processed_count += 1
        finally:
            with state_lock:
                active_solvers.pop(self.user_id, None)


# ==============================================================================
# الأزرار الثابتة السفلى (ReplyKeyboard) وأزرار الخطوات
# ==============================================================================
def main_reply_keyboard(user_id):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    if is_admin(user_id):
        kb.row(types.KeyboardButton("start"), types.KeyboardButton("⚙️ لوحة الأدمن"))
    else:
        kb.row(types.KeyboardButton("start"))
    return kb


def promo_required_inline():
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(types.InlineKeyboardButton("🎟️ إدخال برومو كود", callback_data="enter_promo"))
    return kb


def grade_inline():
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        types.InlineKeyboardButton("📚 تانية ثانوي", callback_data="grade_sec2"),
        types.InlineKeyboardButton("❌ إلغاء", callback_data="cancel_step"),
    )
    return kb


def course_inline():
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        types.InlineKeyboardButton("💰 الثقافة المالية", callback_data="course_fin_edu"),
        types.InlineKeyboardButton("↩️ رجوع للصف", callback_data="start_grade_flow"),
    )
    return kb


def cancel_inline():
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(types.InlineKeyboardButton("❌ إلغاء", callback_data="cancel_step"))
    return kb


def admin_full_inline(maintenance_on=False):
    maint_label = "🟢 إيقاف الصيانة" if maintenance_on else "🔴 تفعيل الصيانة"
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("🚫 حظر عضو", callback_data="adm_ban"),
        types.InlineKeyboardButton("✅ فك حظر عضو", callback_data="adm_unban"),
    )
    kb.add(
        types.InlineKeyboardButton("🔍 فحص عضو", callback_data="adm_check"),
        types.InlineKeyboardButton("🔄 تصفير عضو", callback_data="adm_reset"),
    )
    kb.add(
        types.InlineKeyboardButton("✉️ رسالة لعضو", callback_data="adm_msg_user"),
        types.InlineKeyboardButton("🎟️ إنشاء كود برومو", callback_data="adm_create_promo"),
    )
    kb.add(
        types.InlineKeyboardButton("🗑️ حذف كود برومو", callback_data="adm_del_promo"),
        types.InlineKeyboardButton("📋 عرض أكواد البرومو", callback_data="adm_list_promo"),
    )
    kb.add(
        types.InlineKeyboardButton("📢 إذاعة للكل", callback_data="adm_broadcast"),
        types.InlineKeyboardButton("🧹 حذف المحظورين", callback_data="adm_clear_banned"),
    )
    kb.add(
        types.InlineKeyboardButton("👑 إضافة أدمن", callback_data="adm_add_admin"),
        types.InlineKeyboardButton("🗑️ إزالة أدمن", callback_data="adm_rm_admin"),
    )
    kb.add(
        types.InlineKeyboardButton(maint_label, callback_data="adm_toggle_maint"),
        types.InlineKeyboardButton("💾 نسخة احتياطية", callback_data="adm_backup"),
    )
    kb.add(
        types.InlineKeyboardButton("📊 الإحصائيات والنشطين", callback_data="adm_stats"),
        types.InlineKeyboardButton("🔄 تحديث القائمة", callback_data="adm_refresh"),
    )
    kb.add(types.InlineKeyboardButton("🏠 القائمة الرئيسية", callback_data="adm_home"))
    return kb


# ==============================================================================
# دوال مساعدة لبدء خطوات الحل بعد التحقق من فرصة البرومو كود
# ==============================================================================
def begin_grade_selection(chat_id, user_id, edit_msg_id=None):
    if is_banned(user_id):
        bot.send_message(chat_id, "🚫 تم حظرك من استخدام البوت.")
        return

    if is_maintenance() and not is_admin(user_id):
        bot.send_message(chat_id, "🔧 البوت في وضع الصيانة حالياً، يرجى المحاولة لاحقاً.")
        return

    if not has_solve_credit(user_id):
        text = (
            "🔒 *الحل مقفول حالياً؛ يجب تفعيل برومو كود أولاً!*\n\n"
            "كل برومو كود يمنح **فرصة حل واحدة فقط**. "
            "أرسل **البرومو كود** الآن أو اضغط على الزر بالأسفل لإدخاله."
        )
        with state_lock:
            user_sessions[user_id] = {"step": "waiting_promo"}
        if edit_msg_id:
            bot.edit_message_text(text, chat_id, edit_msg_id, parse_mode="Markdown", reply_markup=promo_required_inline())
        else:
            bot.send_message(chat_id, text, parse_mode="Markdown", reply_markup=promo_required_inline())
        return

    with state_lock:
        user_sessions[user_id] = {"step": "choosing_grade"}

    text = "🎓 اختر الصف:"
    if edit_msg_id:
        bot.edit_message_text(text, chat_id, edit_msg_id, reply_markup=grade_inline())
    else:
        bot.send_message(chat_id, text, reply_markup=grade_inline())


def open_admin_panel(chat_id, user_id, edit_msg_id=None):
    if not is_admin(user_id):
        bot.send_message(chat_id, "⛔ هذه اللوحة خاصة بالأدمن فقط.", reply_markup=main_reply_keyboard(user_id))
        return

    with state_lock:
        user_sessions.pop(user_id, None)
        db = load_bot_db()
        maint_on = bool(db.get("maintenance", False))

    text = "🛠️ *لوحة تحكم الأدمن الكاملة*\nاختر الإجراء المطلوب:"
    if edit_msg_id:
        bot.edit_message_text(text, chat_id, edit_msg_id, parse_mode="Markdown", reply_markup=admin_full_inline(maint_on))
    else:
        bot.send_message(chat_id, text, parse_mode="Markdown", reply_markup=admin_full_inline(maint_on))


# ==============================================================================
# معالجة /start والأزرار السفلى
# ==============================================================================
@bot.message_handler(commands=["start"])
def cmd_start(message):
    uid = message.from_user.id
    if is_banned(uid):
        return
    record_user_activity(message)
    with state_lock:
        user_sessions.pop(uid, None)

    bot.send_message(
        message.chat.id,
        "👋 أهلاً بك! اضغط على `start` من الأزرار بالأسفل لبدء الحل.",
        reply_markup=main_reply_keyboard(uid),
    )


# ==============================================================================
# معالجة الكولباك (Inline Buttons)
# ==============================================================================
@bot.callback_query_handler(func=lambda call: True)
def on_callback(call):
    uid = call.from_user.id
    chat_id = call.message.chat.id
    msg_id = call.message.message_id
    data = call.data

    if is_banned(uid):
        bot.answer_callback_query(call.id, "🚫 أنت محظور.", show_alert=True)
        return

    if data == "cancel_step":
        with state_lock:
            user_sessions.pop(uid, None)
        bot.edit_message_text("❌ تم الإلغاء.", chat_id, msg_id)
        return

    if data == "enter_promo":
        with state_lock:
            user_sessions[uid] = {"step": "waiting_promo"}
        bot.edit_message_text(
            "🎟️ أرسل **البرومو كود** الخاص بك الآن (فرصة حل واحدة):",
            chat_id,
            msg_id,
            parse_mode="Markdown",
            reply_markup=cancel_inline(),
        )
        return

    if data == "start_grade_flow":
        begin_grade_selection(chat_id, uid, edit_msg_id=msg_id)
        return

    if data == "grade_sec2":
        if not has_solve_credit(uid):
            begin_grade_selection(chat_id, uid, edit_msg_id=msg_id)
            return
        with state_lock:
            user_sessions[uid] = {"step": "choosing_course", "grade": "تانية ثانوي"}
        bot.edit_message_text(
            "📘 الصف: *تانية ثانوي*\nاختر الكورس:",
            chat_id,
            msg_id,
            parse_mode="Markdown",
            reply_markup=course_inline(),
        )
        return

    if data == "course_fin_edu":
        if not has_solve_credit(uid):
            begin_grade_selection(chat_id, uid, edit_msg_id=msg_id)
            return
        with state_lock:
            user_sessions[uid] = {
                "step": "waiting_username",
                "grade": "تانية ثانوي",
                "course": "الثقافة المالية",
            }
        bot.edit_message_text(
            "💰 الكورس: *الثقافة المالية*\n\nأرسل **كلمة اليوزر**:",
            chat_id,
            msg_id,
            parse_mode="Markdown",
            reply_markup=cancel_inline(),
        )
        return

    # أزرار لوحة الأدمن
    if data.startswith("adm_"):
        if not is_admin(uid):
            bot.answer_callback_query(call.id, "⛔ للأدمن فقط.", show_alert=True)
            return

        if data == "adm_refresh":
            open_admin_panel(chat_id, uid, edit_msg_id=msg_id)

        elif data == "adm_home":
            with state_lock:
                user_sessions.pop(uid, None)
            bot.edit_message_text("🏠 تم الرجوع للقائمة الرئيسية.", chat_id, msg_id)
            bot.send_message(chat_id, "اختر من الأزرار بالأسفل:", reply_markup=main_reply_keyboard(uid))

        elif data == "adm_ban":
            with state_lock:
                user_sessions[uid] = {"step": "adm_ban"}
            bot.edit_message_text("🚫 أرسل `User ID` العضو لحظره:", chat_id, msg_id, parse_mode="Markdown", reply_markup=cancel_inline())

        elif data == "adm_unban":
            with state_lock:
                user_sessions[uid] = {"step": "adm_unban"}
            bot.edit_message_text("✅ أرسل `User ID` العضو لفك حظره:", chat_id, msg_id, parse_mode="Markdown", reply_markup=cancel_inline())

        elif data == "adm_check":
            with state_lock:
                user_sessions[uid] = {"step": "adm_check"}
            bot.edit_message_text("🔍 أرسل `User ID` العضو لفحصه:", chat_id, msg_id, parse_mode="Markdown", reply_markup=cancel_inline())

        elif data == "adm_reset":
            with state_lock:
                user_sessions[uid] = {"step": "adm_reset"}
            bot.edit_message_text("🔄 أرسل `User ID` العضو لتصفير بياناته:", chat_id, msg_id, parse_mode="Markdown", reply_markup=cancel_inline())

        elif data == "adm_msg_user":
            with state_lock:
                user_sessions[uid] = {"step": "adm_msg_user_id"}
            bot.edit_message_text("✉️ أرسل `User ID` العضو لإرسال رسالة له:", chat_id, msg_id, parse_mode="Markdown", reply_markup=cancel_inline())

        elif data == "adm_create_promo":
            with state_lock:
                user_sessions[uid] = {"step": "adm_create_promo"}
            bot.edit_message_text(
                "🎟️ *إنشاء كود برومو جديد (فرصة حل واحدة لكل مستخدم)*\n\n"
                "أرسل البيانات بالصيغة التالية:\n"
                "`اسم_الكود عدد_المستخدمين أيام_الصلاحية`\n\n"
                "• ضع `0` في المستخدمين أو الأيام ليكون غير محدود.\n"
                "• مثال: `VIP2026 10 30`",
                chat_id,
                msg_id,
                parse_mode="Markdown",
                reply_markup=cancel_inline(),
            )

        elif data == "adm_del_promo":
            with state_lock:
                user_sessions[uid] = {"step": "adm_del_promo"}
            bot.edit_message_text("🗑️ أرسل اسم **البرومو كود** لحذفه:", chat_id, msg_id, parse_mode="Markdown", reply_markup=cancel_inline())

        elif data == "adm_list_promo":
            with state_lock:
                db = load_bot_db()
                promos = db.get("promo_codes", {})
            if not promos:
                body = "لا توجد أكواد برومو حالياً."
            else:
                lines = []
                for c_name, info in promos.items():
                    used = info.get("used_count", 0)
                    mx = info.get("max_uses", 0)
                    mx_txt = "∞" if mx == 0 else str(mx)
                    exp = info.get("expires_at", 0)
                    if exp == 0:
                        exp_txt = "دائم"
                    elif time.time() > exp:
                        exp_txt = "منتهي"
                    else:
                        rem_days = max(1, int((exp - time.time()) // 86400))
                        exp_txt = f"{rem_days} يوم متبقي"
                    lines.append(f"• `{c_name}` | مستخدمون: `{used}/{mx_txt}` | {exp_txt}")
                body = "\n".join(lines)
            bot.edit_message_text(f"📋 *قائمة أكواد البرومو:*\n\n{body}", chat_id, msg_id, parse_mode="Markdown", reply_markup=cancel_inline())

        elif data == "adm_broadcast":
            with state_lock:
                user_sessions[uid] = {"step": "adm_broadcast"}
            bot.edit_message_text("📢 أرسل نص الإذاعة لكل المستخدمين:", chat_id, msg_id, reply_markup=cancel_inline())

        elif data == "adm_clear_banned":
            with state_lock:
                db = load_bot_db()
                cnt = len(db.get("banned", []))
                db["banned"] = []
                save_bot_db(db)
            bot.answer_callback_query(call.id, f"🧹 تم حذف {cnt} من المحظورين.", show_alert=True)
            open_admin_panel(chat_id, uid, edit_msg_id=msg_id)

        elif data == "adm_add_admin":
            with state_lock:
                user_sessions[uid] = {"step": "adm_add_admin"}
            bot.edit_message_text("👑 أرسل `User ID` لإضافته كأدمن:", chat_id, msg_id, parse_mode="Markdown", reply_markup=cancel_inline())

        elif data == "adm_rm_admin":
            with state_lock:
                user_sessions[uid] = {"step": "adm_rm_admin"}
            bot.edit_message_text("🗑️ أرسل `User ID` لإزالته من الأدمن:", chat_id, msg_id, parse_mode="Markdown", reply_markup=cancel_inline())

        elif data == "adm_toggle_maint":
            with state_lock:
                db = load_bot_db()
                db["maintenance"] = not bool(db.get("maintenance", False))
                now_maint = db["maintenance"]
                save_bot_db(db)
            status_txt = "تم تفعيل وضع الصيانة 🔴" if now_maint else "تم إيقاف وضع الصيانة 🟢"
            bot.answer_callback_query(call.id, status_txt, show_alert=True)
            open_admin_panel(chat_id, uid, edit_msg_id=msg_id)

        elif data == "adm_backup":
            bot.answer_callback_query(call.id, "💾 جاري إرسال ملفات النسخة الاحتياطية...")
            for fpath in [BOT_STATE_FILE, CACHE_FILE]:
                if os.path.exists(fpath):
                    try:
                        with open(fpath, "rb") as f:
                            bot.send_document(chat_id, f)
                    except Exception:
                        pass

        elif data == "adm_stats":
            with state_lock:
                db = load_bot_db()
                users = db.get("users", {})
                total_u = len(users)
                banned_c = len(db.get("banned", []))
                promos_c = len(db.get("promo_codes", {}))
                runs_c = sum(u.get("runs", 0) for u in users.values())
                active_list = [f"• `{k}`: {v}" for k, v in active_solvers.items()]

            active_txt = "\n".join(active_list) if active_list else "لا يوجد جلسات نشطة حالياً."
            txt = (
                "📊 *الإحصائيات العامة:*\n"
                f"• إجمالي المستخدمين: `{total_u}`\n"
                f"• المحظورون: `{banned_c}`\n"
                f"• أكواد البرومو: `{promos_c}`\n"
                f"• إجمالي مرات الحل: `{runs_c}`\n\n"
                f"⚡ *الجلسات النشطة:*\n{active_txt}"
            )
            bot.edit_message_text(txt, chat_id, msg_id, parse_mode="Markdown", reply_markup=cancel_inline())


# ==============================================================================
# معالجة الرسائل النصية والأزرار الثابتة (start / لوحة الأدمن / الخطوات)
# ==============================================================================
@bot.message_handler(func=lambda message: True)
def handle_all_text(message):
    if not message.text:
        return

    uid = message.from_user.id
    chat_id = message.chat.id
    text = message.text.strip()

    if is_banned(uid):
        return

    record_user_activity(message)

    # الأزرار الثابتة السفلى
    if text.lower() == "start" or text == "/start":
        with state_lock:
            user_sessions.pop(uid, None)
        bot.send_message(chat_id, "اختر من الأزرار بالأسفل:", reply_markup=main_reply_keyboard(uid))
        begin_grade_selection(chat_id, uid)
        return

    if text == "⚙️ لوحة الأدمن":
        open_admin_panel(chat_id, uid)
        return

    with state_lock:
        session = user_sessions.get(uid)

    # إذا لم يكن في خطوة محددة ولم يكن لديه فرصة حل، نعتبر الرسالة برومو كود
    if not session:
        if not has_solve_credit(uid):
            ok, msg = redeem_promo_code(uid, text)
            if ok:
                bot.send_message(chat_id, msg, parse_mode="Markdown")
                begin_grade_selection(chat_id, uid)
            else:
                bot.send_message(
                    chat_id,
                    msg + "\n\n🔒 أرسل **برومو كود جديد** للتمكن من الحل.",
                    parse_mode="Markdown",
                    reply_markup=promo_required_inline(),
                )
        return

    step = session.get("step")

    # 1. إدخال البرومو كود
    if step == "waiting_promo":
        ok, msg = redeem_promo_code(uid, text)
        bot.send_message(chat_id, msg, parse_mode="Markdown")
        if ok:
            with state_lock:
                user_sessions.pop(uid, None)
            begin_grade_selection(chat_id, uid)
        return

    # 2. إدخال كلمة اليوزر
    if step == "waiting_username":
        if not has_solve_credit(uid):
            bot.send_message(chat_id, "🔒 لا تملك فرصة حل متاحة، أدخل برومو كود جديداً.", reply_markup=promo_required_inline())
            return
        with state_lock:
            user_sessions[uid] = {
                "step": "waiting_password",
                "grade": session["grade"],
                "course": session["course"],
                "username": text,
            }
        bot.send_message(chat_id, "🔐 أرسل **كلمة السر**:", parse_mode="Markdown", reply_markup=cancel_inline())
        return

    # 3. إدخال كلمة السر وبدء الحل التلقائي
    if step == "waiting_password":
        if not has_solve_credit(uid):
            bot.send_message(chat_id, "🔒 لا تملك فرصة حل متاحة، أدخل برومو كود جديداً.", reply_markup=promo_required_inline())
            return
        password = text
        username = session["username"]
        with state_lock:
            user_sessions.pop(uid, None)

        bot.send_message(chat_id, "⏳ جاري تسجيل الدخول وبدء الحل التلقائي (فرصة حل واحدة)...")
        solver = AutoSolver(
            login_id=username,
            password=password,
            chat_id=chat_id,
            user_id=uid,
            subject_id=SUBJECT_ID,
        )
        threading.Thread(target=solver.run_auto, daemon=True).start()
        return

    # خطوات الأدمن النصية
    if not is_admin(uid):
        return

    with state_lock:
        user_sessions.pop(uid, None)
        db = load_bot_db()

    if step == "adm_ban":
        try:
            target = int(text)
            if target in ADMIN_IDS:
                bot.send_message(chat_id, "⚠️ لا يمكن حظر الأدمن الأساسي.")
            else:
                banned = set(int(x) for x in db.get("banned", []))
                banned.add(target)
                db["banned"] = list(banned)
                save_bot_db(db)
                bot.send_message(chat_id, f"🚫 تم حظر العضو `{target}` بنجاح.", parse_mode="Markdown")
        except ValueError:
            bot.send_message(chat_id, "❌ أرسل رقماً صحيحاً لـ User ID.")

    elif step == "adm_unban":
        try:
            target = int(text)
            banned = [int(x) for x in db.get("banned", []) if int(x) != target]
            db["banned"] = banned
            save_bot_db(db)
            bot.send_message(chat_id, f"✅ تم فك الحظر عن `{target}`.", parse_mode="Markdown")
        except ValueError:
            bot.send_message(chat_id, "❌ أرسل رقماً صحيحاً لـ User ID.")

    elif step == "adm_check":
        u = db.get("users", {}).get(text)
        if not u:
            bot.send_message(chat_id, f"⚠️ لا يوجد مستخدم بالمعرف `{text}`.", parse_mode="Markdown")
        else:
            credits = int(u.get("promo_credits", 0))
            p_status = f"فرصة متاحة (`{u.get('promo_code')}`)" if credits > 0 else "لا توجد فرصة متاحة"
            info = (
                f"🔍 *بيانات العضو `{text}`*\n"
                f"• الاسم: {u.get('first_name') or '-'}\n"
                f"• اليوزر: @{u.get('username') or '-'}\n"
                f"• حالة الفرصة: {p_status}\n"
                f"• مرات الحل: `{u.get('runs', 0)}`\n"
                f"• آخر حساب حُلّ: `{u.get('last_login_id') or '-'}`"
            )
            bot.send_message(chat_id, info, parse_mode="Markdown")

    elif step == "adm_reset":
        if text in db.get("users", {}):
            db["users"][text]["runs"] = 0
            db["users"][text]["promo_code"] = None
            db["users"][text]["promo_expires_at"] = 0
            db["users"][text]["promo_credits"] = 0
            db["users"][text]["redeemed_codes"] = []
            save_bot_db(db)
            bot.send_message(chat_id, f"🔄 تم تصفير بيانات العضو `{text}`.", parse_mode="Markdown")
        else:
            bot.send_message(chat_id, "⚠️ العضو غير موجود.")

    elif step == "adm_msg_user_id":
        with state_lock:
            user_sessions[uid] = {"step": "adm_msg_user_text", "target_uid": text}
        bot.send_message(chat_id, f"✉️ أرسل نص الرسالة المراد إرسالها إلى `{text}`:", parse_mode="Markdown", reply_markup=cancel_inline())

    elif step == "adm_msg_user_text":
        target_uid = session.get("target_uid")
        try:
            bot.send_message(int(target_uid), f"📩 *رسالة من الإدارة:*\n\n{text}", parse_mode="Markdown")
            bot.send_message(chat_id, f"✅ تم إرسال الرسالة إلى `{target_uid}`.", parse_mode="Markdown")
        except Exception as e:
            bot.send_message(chat_id, f"❌ تعذر الإرسال: {e}")

    elif step == "adm_create_promo":
        parts = text.split()
        if len(parts) < 3:
            bot.send_message(chat_id, "❌ الصيغة غير صحيحة. مثال: `VIP2026 10 30`", parse_mode="Markdown")
            return
        code_name = parts[0].strip().upper()
        try:
            max_uses = int(parts[1])
            days = int(parts[2])
        except ValueError:
            bot.send_message(chat_id, "❌ عدد المستخدمين والأيام يجب أن تكون أرقاماً.")
            return

        expires_at = 0 if days <= 0 else time.time() + (days * 86400)
        db.setdefault("promo_codes", {})[code_name] = {
            "max_uses": max_uses,
            "used_count": 0,
            "expires_at": expires_at,
            "used_by": [],
        }
        save_bot_db(db)
        bot.send_message(
            chat_id,
            f"✅ تم إنشاء البرومو كود `{code_name}` بنجاح (فرصة حل واحدة لكل مستخدم)!\n"
            f"• الحد الأقصى للمستخدمين: `{'∞' if max_uses == 0 else max_uses}`\n"
            f"• المدة: `{'دائم' if days <= 0 else f'{days} يوم'}`",
            parse_mode="Markdown",
        )

    elif step == "adm_del_promo":
        code_name = text.upper()
        if code_name in db.get("promo_codes", {}):
            del db["promo_codes"][code_name]
            save_bot_db(db)
            bot.send_message(chat_id, f"🗑️ تم حذف الكود `{code_name}`.", parse_mode="Markdown")
        else:
            bot.send_message(chat_id, "⚠️ الكود غير موجود.")

    elif step == "adm_broadcast":
        uids = list(db.get("users", {}).keys())
        sent = 0
        failed = 0
        for target_u in uids:
            try:
                bot.send_message(int(target_u), f"📢 *إذاعة:*\n\n{text}", parse_mode="Markdown")
                sent += 1
            except Exception:
                failed += 1
        bot.send_message(chat_id, f"✅ تمت الإذاعة: نجح `{sent}` | فشل `{failed}`.", parse_mode="Markdown")

    elif step == "adm_add_admin":
        try:
            target = int(text)
            admins = set(int(x) for x in db.get("admins", []))
            admins.add(target)
            db["admins"] = list(admins)
            save_bot_db(db)
            bot.send_message(chat_id, f"👑 تمت إضافة `{target}` كأدمن.", parse_mode="Markdown")
        except ValueError:
            bot.send_message(chat_id, "❌ أرسل رقماً صحيحاً.")

    elif step == "adm_rm_admin":
        try:
            target = int(text)
            if target in ADMIN_IDS:
                bot.send_message(chat_id, "⚠️ لا يمكن إزالة الأدمن الأساسي من الكود.")
            else:
                db["admins"] = [int(x) for x in db.get("admins", []) if int(x) != target]
                save_bot_db(db)
                bot.send_message(chat_id, f"🗑️ تمت إزالة `{target}` من الأدمن.", parse_mode="Markdown")
        except ValueError:
            bot.send_message(chat_id, "❌ أرسل رقماً صحيحاً.")


if __name__ == "__main__":
    print("البوت يعمل الآن...")
    bot.infinity_polling()
