"""Kavach demo: paste a message, get a verdict, red flags and where to report."""
from pathlib import Path

import streamlit as st

from kavach.baseline import load
from kavach.data import normalize_text
from kavach.explain import key_words, red_flags, verdict
from kavach.report import REPORT_LINKS

MODEL_PATH = Path("models/baseline.joblib")
STYLE_PATH = Path("style.css")
# Scam SMS/WhatsApp texts are short. The cap stops huge pastes from tying up the shared CPU;
# Streamlit enforces max_chars on the server too, not just in the browser.
MAX_CHARS = 2000
REPO_URL = "https://github.com/45luckyy/kavach"

# (button label, message). The .example domain is reserved, so these links can never be live.
EXAMPLES = [
    ("Hinglish · KYC scam",
     "Aapka KYC expire ho gaya hai. Account block hone se bachane ke liye turant is link par "
     "update karein: http://kyc-update.example/verify"),
    ("हिन्दी · बिजली scam",
     "प्रिय ग्राहक, आपका बिजली कनेक्शन आज रात 9:30 बजे काट दिया जाएगा क्योंकि पिछला बिल अपडेट नहीं हुआ। "
     "तुरंत बिजली अधिकारी को 98XXXXXX10 पर कॉल करें।"),
    ("English · lottery scam",
     "Congratulations! You have won Rs 25,00,000 in our lucky draw lottery. Pay a processing fee "
     "of Rs 4,999 by UPI today to claim your prize."),
    ("Hinglish · normal",
     "Bhai kal 7 baje office ke bahar milte hain, chai peeyenge. Late mat hona."),
    ("हिन्दी · normal",
     "मम्मी, मैं शाम 6 बजे तक घर पहुँच जाऊँगा। खाना मत बनाना, बाहर से ले आऊँगा।"),
    ("English · normal",
     "Your order #4821 has been delivered. Thank you for shopping with us!"),
]

# Short titles for the rule ids in kavach.explain: (icon, English, Hindi).
FLAG_TITLES = {
    "link": ("🔗", "Suspicious link", "संदिग्ध लिंक"),
    "otp": ("🔑", "Asks for OTP / PIN", "OTP या PIN की माँग"),
    "kyc": ("🪪", "KYC / ID update", "KYC या पहचान अपडेट"),
    "urgency": ("⏰", "Pressure to act fast", "जल्दबाज़ी का दबाव"),
    "threat": ("⚠️", "Threat", "धमकी"),
    "prize": ("🎁", "Prize bait", "इनाम का लालच"),
    "money": ("💸", "Money request", "पैसों की माँग"),
    "job": ("💼", "Easy-money job offer", "आसान कमाई वाली नौकरी"),
}

# UI text as (English, Hindi).
T = {
    "scam": ("Likely scam ({:.0%} confidence)", "संभावित धोखाधड़ी ({:.0%} भरोसा)"),
    "careful": ("Model says legit ({:.0%}), but the message has warning signs. Be careful.",
                "मॉडल के हिसाब से सुरक्षित ({:.0%}), पर संदेश में ख़तरे के संकेत हैं। सावधान रहें।"),
    "unsure": ("Not sure ({:.0%} scam score). The model leans towards scam but found no clear warning signs. "
               "Check with the sender through their official app or website before you act.",
               "पक्का नहीं ({:.0%} धोखाधड़ी स्कोर)। मॉडल को कुछ शक है, पर कोई साफ़ ख़तरे का संकेत नहीं मिला। "
               "कुछ भी करने से पहले भेजने वाले से उनके आधिकारिक ऐप या वेबसाइट से पुष्टि करें।"),
    "safe": ("Looks safe ({:.0%} confidence)", "सुरक्षित लगता है ({:.0%} भरोसा)"),
    "risk": ("Scam risk: {:.0%}", "धोखाधड़ी का जोखिम: {:.0%}"),
    "flags": ("Red flags", "ख़तरे के संकेत"),
    "found": ("Found in the message:", "संदेश में मिला:"),
    "why": ("**Why this looks like a scam:** the model rates it {:.0%} likely to be a scam, "
            "and Kavach found {} warning sign(s), explained below.",
            "**यह धोखाधड़ी क्यों लगता है:** मॉडल के हिसाब से इसके धोखाधड़ी होने की संभावना {:.0%} है, "
            "और Kavach को {} ख़तरे के संकेत मिले। कारण नीचे दिए हैं।"),
    "todo": ("What to do now", "अब क्या करें"),
    "overall": ("🧠 The overall wording matches scam messages the model has seen before.",
                "🧠 संदेश की भाषा उन धोखाधड़ी संदेशों जैसी है जो मॉडल ने पहले देखे हैं।"),
    "words": ("🧠 **Words that made the model suspicious:** {}",
              "🧠 **इन शब्दों से मॉडल को शक हुआ:** {}"),
    "tips": ("Don't click the link, don't pay, and never share an OTP or PIN. "
             "Block the sender, then report it:",
             "लिंक न खोलें, पैसे न भेजें, और OTP या PIN किसी को न बताएं। "
             "भेजने वाले को ब्लॉक करें, फिर रिपोर्ट करें:"),
    "safe_tip": ("No red flags found. Still unsure? Contact the company through its official app "
                 "or website, not through a number in the message.",
                 "कोई ख़तरे का संकेत नहीं मिला। फिर भी शक हो तो कंपनी से उसके आधिकारिक ऐप या वेबसाइट से "
                 "संपर्क करें, संदेश में दिए नंबर से नहीं।"),
}


def _quote(snippet: str) -> str:
    """Show a piece of the user's message as inline code, so markdown in it can't render."""
    return "`" + " ".join(snippet.replace("`", "'").split())[:60] + "`"


def _use_example(message: str):
    st.session_state.message = message
    st.session_state.auto_check = True


@st.cache_resource
def get_model():
    return load(MODEL_PATH) if MODEL_PATH.exists() else None


st.set_page_config(page_title="Kavach · Scam message checker", page_icon="🛡️")
if STYLE_PATH.exists():
    # Our own static stylesheet. User text never goes through st.html.
    st.html(f"<style>{STYLE_PATH.read_text(encoding='utf-8')}</style>")

with st.container(key="hero"):
    st.title("🛡️ Kavach")
    st.markdown("**Is this message a scam?** Paste any SMS or WhatsApp message in Hindi, Hinglish "
                "or English. Kavach gives a verdict, explains the red flags, and shows where to report it.")
    st.markdown("`🗣️ Hindi · Hinglish · English` `🎯 0.97 F1` `🚩 8 red-flag rules` `💻 Runs on CPU`")

model = get_model()
if model is None:
    st.error("No model found. Train it first: `python -m kavach.baseline`")
    st.stop()

st.caption("Try an example")
with st.container(key="examples", horizontal=True, gap="small"):
    for i, (label, message) in enumerate(EXAMPLES):
        st.button(label, key=f"example_{i}", on_click=_use_example, args=(message,))

text = st.text_area("Message", key="message", height=150, max_chars=MAX_CHARS,
                    placeholder="Aapka KYC expire ho gaya hai, turant is link par update karein...")
st.caption("🔒 Your message is checked on the spot and not saved. Works best on short SMS / WhatsApp messages.")

with st.container(horizontal=True, vertical_alignment="center"):
    check = st.button("Check message", key="check", type="primary", icon="🔍")
    lang = st.radio("Explain in", ["English", "हिन्दी"], key="lang", horizontal=True,
                    label_visibility="collapsed")
hi = int(lang != "English")

if check or st.session_state.pop("auto_check", False):
    if not text.strip():
        st.info("Paste a message first, or tap one of the examples above.")
    else:
        clean = normalize_text(text)
        proba = dict(zip(model.classes_, model.predict_proba([clean])[0]))
        risk = 1 - proba["legit"]
        flags = red_flags(text)
        kind = verdict(risk, len(flags))
        is_scam = kind == "scam"

        with st.container(border=True, key=f"verdict_{'warn' if kind in ('unsure', 'careful') else kind}"):
            if is_scam:
                st.error(T["scam"][hi].format(risk), icon="🚨")
            elif kind == "unsure":
                st.warning(T["unsure"][hi].format(risk), icon="🤔")
            elif kind == "careful":
                st.warning(T["careful"][hi].format(proba["legit"]), icon="⚠️")
            else:
                st.success(T["safe"][hi].format(proba["legit"]), icon="✅")
            st.progress(risk, text=T["risk"][hi].format(risk))

            if is_scam:
                st.markdown(T["why"][hi].format(risk, len(flags)))

            # The model's own reason: always shown for a scam, even when no rule fires.
            words = key_words(model, text, prep=normalize_text) if kind in ("scam", "unsure") else []
            if words:
                st.markdown(T["words"][hi].format(" ".join(f"`{w}`" for w in words)))
            elif is_scam and not flags:
                st.markdown(T["overall"][hi])

            if flags:
                st.subheader(T["flags"][hi])
                for i, f in enumerate(flags):
                    icon, en, hi_title = FLAG_TITLES[f["id"]]
                    with st.container(key=f"flag_{i}"):
                        st.markdown(f"{icon} **{hi_title if hi else en}**  \n{f['hi'] if hi else f['en']}  \n"
                                    f"{T['found'][hi]} {_quote(f['match'])}")
            elif kind == "safe":
                st.caption(T["safe_tip"][hi])

        if is_scam or flags:
            with st.container(key="report"):
                st.subheader(T["todo"][hi])
                st.markdown(T["tips"][hi])
                for link in REPORT_LINKS:
                    st.markdown(f"- **[{link['name']}]({link['url']})**: {link['when']}")

st.divider()
with st.expander("How Kavach works"):
    st.markdown(
        "1. The message is cleaned up (numbers masked, spacing fixed).\n"
        "2. A **TF-IDF + Logistic Regression** model reads character patterns, so it copes with "
        "Hinglish spellings (*turant*, *turnt*) and Devanagari without a tokenizer. It runs on a plain CPU.\n"
        "3. Simple, transparent **rules** point out the red flags, in English or Hindi.")
    st.markdown("**Scores of the model running here** (on messages it never saw in training):")
    c1, c2, c3 = st.columns(3)
    # From docs/results/baseline: held-out split, and the 150 hand-written Hindi/Hinglish messages.
    c1.metric("English test macro-F1", "0.97")
    c2.metric("Hindi accuracy", "0.80")
    c3.metric("Hinglish accuracy", "0.80")
    st.caption("A QLoRA fine-tuned Qwen2.5-3B scores 0.93 on Hindi and Hinglish, but it's too big for "
               f"free CPU hosting. Full results and code are on [GitHub]({REPO_URL}).")

st.caption("A machine learning demo, not a guarantee. When in doubt, don't click, don't pay, and call **1930**. "
           f"· [Source on GitHub]({REPO_URL})")
