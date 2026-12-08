"""Kavach demo: paste a message, get a verdict, red flags and where to report."""
from pathlib import Path

import streamlit as st

from kavach.baseline import load
from kavach.data import normalize_text
from kavach.explain import red_flags
from kavach.report import REPORT_LINKS

MODEL_PATH = Path("models/baseline.joblib")
# Scam SMS/WhatsApp texts are short. The cap stops huge pastes from tying up the shared CPU;
# Streamlit enforces max_chars on the server too, not just in the browser.
MAX_CHARS = 2000

st.set_page_config(page_title="Kavach", page_icon="🛡️")
st.title("🛡️ Kavach")
st.caption("Scam message checker for Hindi, Hinglish and English SMS / WhatsApp messages.")


@st.cache_resource
def get_model():
    return load(MODEL_PATH) if MODEL_PATH.exists() else None


model = get_model()
if model is None:
    st.error("No model found. Train it first: `python -m kavach.baseline`")
    st.stop()

text = st.text_area("Message", height=150, max_chars=MAX_CHARS,
                    placeholder="Aapka KYC expire ho gaya hai, turant is link par update karein...")
lang = st.radio("Explain in", ["English", "हिन्दी"], horizontal=True)

if st.button("Check", type="primary") and text.strip():
    label = model.predict([normalize_text(text)])[0]
    proba = dict(zip(model.classes_, model.predict_proba([normalize_text(text)])[0]))
    flags = red_flags(text)
    is_scam = label != "legit"

    if is_scam:
        st.error(f"Likely scam ({proba[label]:.0%} confidence)")
    elif flags:
        st.warning(f"Model says legit ({proba[label]:.0%}), but the message has warning signs. Be careful.")
    else:
        st.success(f"Looks legit ({proba[label]:.0%} confidence)")

    if flags:
        st.subheader("Red flags" if lang == "English" else "ख़तरे के संकेत")
        for f in flags:
            st.markdown(f"- {f['en'] if lang == 'English' else f['hi']}")

    if is_scam or flags:
        st.subheader("Report it")
        for link in REPORT_LINKS:
            st.markdown(f"- [{link['name']}]({link['url']}): {link['when']}")

st.divider()
st.caption("A machine learning demo, not a guarantee. When in doubt, don't click, don't pay, and call 1930.")
