"""Every sentence of the website, in English and in Egyptian Arabic.

app.py never writes a sentence itself. It calls t("name"), and gets the sentence
in the language that the visitor chose. To change a sentence, change it here.
"""

import streamlit as st

TEXTS = {
    # Top bar
    "tagline": ("Lecture study assistant", "مساعد مذاكرة المحاضرات"),
    "other_language": ("العربية", "English"),
    "theme_button": ("Dark mode", "الوضع الليلي"),
    "nav_how": ("How it works", "بيشتغل إزاي"),
    "nav_ask": ("Ask", "اسأل"),
    "nav_quiz": ("Quiz", "اختبر نفسك"),
    "nav_checklist": ("Checklist", "الخطوات"),
    "nav_about": ("About", "عن الموقع"),
    # Welcome screen
    "hero_title": (
        "Every answer, with its page number",
        "كل إجابة ومعاها رقم الصفحة",
    ),
    "hero_text": (
        "Upload a dental lecture and study from it: ask questions, take a quiz, "
        "and turn procedures into steps.",
        "ارفع محاضرة أسنان وذاكر منها: اسأل، وامتحن نفسك، وحوّل الإجراءات "
        "لخطوات.",
    ),
    "upload_label": ("Upload a lecture PDF", "ارفع محاضرة PDF"),
    "upload_help": (
        "Text PDFs only (not scans), up to {pages} pages.",
        "لازم الـ PDF يكون فيه نص يتحدد بالماوس (مش سكان)، لحد {pages} صفحة.",
    ),
    "sample_button": (
        "No PDF? Try the sample lecture",
        "مفيش PDF؟ جرّب المحاضرة التجريبية",
    ),
    "upload_error": ("We could not open this lecture", "ماقدرناش نفتح المحاضرة دي"),
    "reading": ("Reading your lecture...", "بنقرا المحاضرة..."),
    # Open lecture
    "current_lecture": ("Current lecture", "المحاضرة المفتوحة"),
    "page_count": ("{count} pages", "عدد الصفحات: {count}"),
    "missing_pages": (
        "{count} page(s) have no readable text (maybe pictures), so DentaMate "
        "cannot use them.",
        "فيه {count} صفحة من غير نص مقروء (ممكن تكون صور)، فمش هنقدر نستخدمها.",
    ),
    "switch": ("Switch lecture", "غيّر المحاضرة"),
    # How it works
    "how_title": ("How it works", "بيشتغل إزاي"),
    "how_text": ("From a PDF to a study session.", "من ملف PDF لجلسة مذاكرة."),
    "how_1_title": ("Upload the lecture", "ارفع المحاضرة"),
    "how_1_text": (
        "DentaMate reads the text and remembers which page each part is on.",
        "DentaMate بيقرا النص، وبيحفظ كل جزء موجود في أنهي صفحة.",
    ),
    "how_2_title": ("Ask in your own words", "اسأل بطريقتك"),
    "how_2_text": (
        "English or Arabic. If the lecture does not have the answer, it tells you.",
        "بالعربي أو بالإنجليزي. ولو الإجابة مش في المحاضرة، هيقولك.",
    ),
    "how_3_title": ("Test and review", "امتحن نفسك وراجع"),
    "how_3_text": (
        "Take a quiz from the lecture, then tick the steps of a procedure.",
        "حل كويز من المحاضرة، وعلّم على خطوات الإجراء وإنت بتراجع.",
    ),
    # Ask
    "ask_title": ("Ask your lecture", "اسأل محاضرتك"),
    "ask_text": (
        "Answers come only from your lecture, with the page number.",
        "الإجابات من محاضرتك بس، ومعاها رقم الصفحة.",
    ),
    "explain_toggle": (
        "Explain hard terms in Egyptian Arabic",
        "اشرح المصطلحات الصعبة بالمصري",
    ),
    "example_1": (
        "Which instruments or materials are mentioned?",
        "إيه الأدوات والمواد المذكورة؟",
    ),
    "example_2": (
        "What precautions should I remember?",
        "إيه الاحتياطات اللي لازم أفتكرها؟",
    ),
    "example_3": (
        "What are the main steps of the procedure?",
        "إيه الخطوات الأساسية؟",
    ),
    "ask_placeholder": ("Ask in English or Arabic...", "اسأل بالعربي أو بالإنجليزي..."),
    "searching": ("Looking through your lecture...", "بندوّر في محاضرتك..."),
    "ask_error": ("We could not answer this time", "ماقدرناش نجاوب المرة دي"),
    "not_found_title": ("Not found in your lecture", "مش موجود في محاضرتك"),
    "not_found_text": (
        "This lecture does not cover that, so I will not guess. Try other words, "
        "or ask your instructor.",
        "المحاضرة دي مافيهاش إجابة للسؤال ده، فمش هخمّن. جرّب كلمات تانية، أو اسأل "
        "الدكتور.",
    ),
    "arabic_label": ("Hard terms in Egyptian Arabic", "المصطلحات الصعبة بالمصري"),
    "page": ("Page {number}", "صفحة {number}"),
    "show_source": ("Show source text", "اعرض النص الأصلي"),
    # Quiz
    "quiz_title": ("Test yourself", "اختبر نفسك"),
    "quiz_text": (
        "One question at a time, and each one comes from a page of your lecture.",
        "سؤال ورا سؤال، وكل سؤال من صفحة في محاضرتك. الأسئلة بلغة المحاضرة.",
    ),
    "quiz_count": ("How many questions?", "عايز كام سؤال؟"),
    "quiz_button": ("Generate quiz", "اعمل الكويز"),
    "quiz_loading": (
        "Writing questions from your lecture...",
        "بنكتب أسئلة من محاضرتك...",
    ),
    "quiz_error": ("We could not make the quiz", "ماقدرناش نعمل الكويز"),
    "quiz_progress": ("Question {number} of {total}", "سؤال {number} من {total}"),
    "correct_answer": ("Correct answer", "الإجابة الصح"),
    "your_answer": ("Your answer", "إجابتك"),
    "right": ("Correct, well done!", "إجابة صح، برافو!"),
    "wrong": ("Not quite.", "مش دي الإجابة."),
    "next": ("Next question", "السؤال اللي بعده"),
    "see_score": ("See my score", "شوف نتيجتي"),
    "your_score": ("Your score", "نتيجتك"),
    "score_good": (
        "Great work. You know this lecture well.",
        "شغل ممتاز. إنت مذاكر المحاضرة دي كويس.",
    ),
    "score_low": (
        "Good practice. Read the pages you missed, then try again.",
        "محاولة كويسة. راجع الصفحات اللي غلطت فيها وجرّب تاني.",
    ),
    "review_pages": ("Pages to review", "صفحات محتاجة مراجعة"),
    "try_again": ("Try again", "حاول تاني"),
    "new_quiz": ("New quiz", "كويز جديد"),
    # Checklist
    "list_title": ("Procedure checklist", "خطوات الإجراء"),
    "list_text": (
        "The steps from your lecture, ready to review before the clinic.",
        "الخطوات من محاضرتك، جاهزة تراجعها قبل العيادة. الخطوات بلغة المحاضرة.",
    ),
    "list_name": ("Procedure name (optional)", "اسم الإجراء (اختياري)"),
    "list_example": (
        "For example: placing the rubber dam",
        "مثلًا: placing the rubber dam",
    ),
    "list_hint": (
        "Leave it empty to get the steps from the whole lecture.",
        "سيبه فاضي عشان نجيب كل الخطوات اللي في المحاضرة.",
    ),
    "list_button": ("Generate checklist", "طلّع الخطوات"),
    "list_loading": (
        "Collecting the steps from your lecture...",
        "بنجمّع الخطوات من محاضرتك...",
    ),
    "list_error": ("We could not make the checklist", "ماقدرناش نطلّع الخطوات"),
    "list_not_found": (
        "We did not find the steps of this procedure in your lecture. Check the "
        "name, or leave it empty to use the whole lecture.",
        "مالقيناش خطوات الإجراء ده في محاضرتك. راجع الاسم، أو سيبه فاضي عشان "
        "ندوّر في المحاضرة كلها.",
    ),
    "list_progress": ("{done} of {total} steps done.", "خلصت {done} من {total} خطوة."),
    "all_done": ("All done!", "خلصت كله!"),
    "download": ("Download as .txt", "نزّلها كملف نصي"),
    # About
    "about_title": ("About DentaMate", "عن DentaMate"),
    "about_text": (
        "A CS100x project from MSA University.",
        "مشروع مادة CS100x في جامعة MSA.",
    ),
    "about_1_title": ("How it avoids made-up answers", "إزاي بيتجنب الإجابات المخترعة"),
    "about_1_text": (
        "Answers come only from your lecture. If it does not cover your question, "
        "DentaMate says so instead of guessing. AI can still make mistakes, so "
        "open the page badge and check the source text.",
        "الإجابات من محاضرتك بس. ولو السؤال مش متغطي فيها، DentaMate بيقولك كده بدل "
        "ما يخمّن. الـ AI ممكن يغلط برضه، فافتح رقم الصفحة وراجع النص الأصلي.",
    ),
    "about_2_title": ("Your lecture and privacy", "محاضرتك والخصوصية"),
    "about_2_text": (
        "The text of your lecture is sent to Google Gemini, and a searchable copy "
        "is kept on our server. With a free Gemini key, Google may use this text "
        "to improve its products. Do not upload patient information or private "
        "files.",
        "نص المحاضرة بيتبعت لـ Google Gemini، ونسخة منه بتتحفظ على السيرفر عشان "
        "البحث. مع المفتاح المجاني، ممكن Google تستخدم النص في تحسين منتجاتها. "
        "ماترفعش بيانات مرضى أو ملفات خاصة.",
    ),
    "about_3_title": ("Please remember", "خليك فاكر"),
    "disclaimer": (
        "Study aid only. Not a substitute for your instructor or clinical judgment.",
        "ده للمساعدة في المذاكرة بس. مش بديل عن الدكتور ولا عن التقييم الإكلينيكي.",
    ),
    "team": ("Team", "الفريق"),
}

# The other files raise errors in English. These are the same errors in Arabic.
# The key is the beginning of the English message.
ARABIC_ERRORS = {
    "We could not open this file": "الملف ده ممكن يكون بايظ أو مش PDF حقيقي. جرّب "
    "تحفظه PDF من جديد.",
    "This PDF is protected": "الملف ده عليه باسورد. شيل الباسورد وارفعه تاني.",
    "This PDF has": "الملف ده صفحاته أكتر من الحد المسموح. قسّمه وارفع محاضرة واحدة.",
    "We found no readable text": "مالقيناش نص مقروء في الملف. غالبًا ده سكان أو صور. "
    "جرّب نسخة تقدر تحدد الكلام اللي فيها بالماوس.",
    "The Gemini API key is missing": "مفتاح Gemini مش موجود. صاحب الموقع لازم يضيفه.",
    "Gemini did not accept": "Gemini رفض المفتاح. صاحب الموقع لازم يراجعه.",
    "Gemini does not know": "اسم الموديل اتغيّر. صاحب الموقع لازم يعدّله في config.py.",
    "The Gemini usage limit": "وصلنا لحد استخدام Gemini. استنى دقيقة وجرّب تاني. لو "
    "فضلت كده، يبقى حد اليوم خلص.",
    "Gemini is busy": "Gemini عليه ضغط دلوقتي. جرّب تاني كمان شوية.",
    "We could not reach Gemini": "ماقدرناش نوصل لـ Gemini. راجع النت وجرّب تاني.",
    "Gemini sent an empty reply": "Gemini رد برد فاضي. غيّر صيغة السؤال وجرّب تاني.",
    "Gemini did not process": "Gemini ماكملش قراءة المحاضرة. جرّب تاني.",
    "The AI reply was not": "رد الـ AI ماطلعش بالشكل المطلوب. جرّب تاني.",
    "You used DentaMate a lot": "استخدمت DentaMate كتير في الساعة دي. خد استراحة صغيرة!",
    "Many people are using": "ناس كتير بتستخدم DentaMate دلوقتي. جرّب بعد شوية.",
}


def is_arabic_site() -> bool:
    """The language is kept in the address (?lang=ar), so it can be shared."""
    return st.query_params.get("lang") == "ar"


def t(name: str, **values) -> str:
    """Return one sentence, and put the values in its {places}."""
    english, arabic = TEXTS[name]
    return (arabic if is_arabic_site() else english).format(**values)


def error_text(error: Exception) -> str:
    """Return the message of an error in the language of the site."""
    message = str(error)
    if not is_arabic_site():
        return message
    for beginning, arabic in ARABIC_ERRORS.items():
        if message.startswith(beginning):
            return arabic
    return "حصلت مشكلة. جرّب تاني."
