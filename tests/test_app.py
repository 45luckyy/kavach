import shutil
from pathlib import Path

import streamlit as st
from streamlit.testing.v1 import AppTest

from kavach.baseline import save, train
from tests.test_model import _df

ROOT = Path(__file__).resolve().parents[1]


def _app(tmp_path, monkeypatch):
    shutil.copy(ROOT / "app.py", tmp_path / "app.py")
    shutil.copy(ROOT / "style.css", tmp_path / "style.css")
    shutil.copytree(ROOT / "kavach", tmp_path / "kavach")
    save(train(_df()), tmp_path / "models" / "baseline.joblib")
    monkeypatch.chdir(tmp_path)
    st.cache_resource.clear()
    return AppTest.from_file(str(tmp_path / "app.py")).run()


def _check(at, text):
    at.text_area(key="message").input(text).run()
    at.button(key="check").click().run()
    assert not at.exception
    return at


def test_app_flags_a_scam(tmp_path, monkeypatch):
    at = _check(_app(tmp_path, monkeypatch), "Aapka KYC expire ho gaya, turant link pe click karein http://bit.ly/x")
    assert "Likely scam" in at.error[0].value
    assert any("1930" in m.value for m in at.markdown)
    # Full reason sentences, plus the words from the message that triggered them.
    assert any("Fake KYC updates are a common scam" in m.value and "`KYC`" in m.value for m in at.markdown)
    assert any("Why this looks like a scam" in m.value for m in at.markdown)


def test_scam_verdict_always_shows_a_reason(tmp_path, monkeypatch):
    # No regex rule matches this text, so the reason must come from the model's key words.
    at = _check(_app(tmp_path, monkeypatch), "bijli bill pending, connection aaj raat call karein, expire ho gaya")
    assert "Likely scam" in at.error[0].value
    assert any("pending" in m.value or "bill" in m.value for m in at.markdown)


def test_app_says_legit_for_a_normal_message(tmp_path, monkeypatch):
    at = _check(_app(tmp_path, monkeypatch), "kal milte hain office mein")
    assert "Looks safe" in at.success[0].value
    assert not at.error


def test_app_asks_for_a_message_when_empty(tmp_path, monkeypatch):
    at = _check(_app(tmp_path, monkeypatch), "   ")
    assert "Paste a message" in at.info[0].value


def test_example_button_fills_and_checks(tmp_path, monkeypatch):
    at = _app(tmp_path, monkeypatch)
    at.button(key="example_0").click().run()
    assert not at.exception
    assert "KYC" in at.text_area(key="message").value
    assert "Likely scam" in at.error[0].value


def test_app_explains_in_hindi(tmp_path, monkeypatch):
    at = _app(tmp_path, monkeypatch)
    at.radio(key="lang").set_value("हिन्दी").run()
    at = _check(at, "Aapka KYC expire ho gaya, turant link pe click karein http://bit.ly/x")
    assert any("ख़तरे के संकेत" in m.value for m in [*at.markdown, *at.subheader])
    assert "धोखाधड़ी" in at.error[0].value


def test_app_caps_message_length(tmp_path, monkeypatch):
    at = _app(tmp_path, monkeypatch)
    assert at.text_area(key="message").proto.max_chars == 2000
    _check(at, "turant otp bhejo " * 2000)


def test_app_does_not_render_message_as_html(tmp_path, monkeypatch):
    at = _check(_app(tmp_path, monkeypatch), "<script>alert(1)</script> KYC turant http://bit.ly/x")
    assert not any("<script>" in m.value for m in at.markdown)
    # The only raw HTML on the page is our own stylesheet.
    assert all(h.value.startswith("<style>") and "alert(1)" not in h.value for h in at.get("html"))


def test_app_loads_the_stylesheet(tmp_path, monkeypatch):
    at = _app(tmp_path, monkeypatch)
    assert any("prefers-reduced-motion" in h.value for h in at.get("html"))


def test_real_model_gets_the_example_chips_right(monkeypatch):
    # Regression guard: the shipped model must call the 3 scam examples scam and the 3 normal ones safe.
    monkeypatch.chdir(ROOT)
    st.cache_resource.clear()  # other tests cache a toy model under the same function
    at = AppTest.from_file(str(ROOT / "app.py")).run()
    for i in range(6):
        at.button(key=f"example_{i}").click().run()
        assert not at.exception
        assert bool(at.error) == (i < 3), f"example {i}"


def test_real_model_is_unsure_not_scam_on_a_formal_bank_email(monkeypatch):
    monkeypatch.chdir(ROOT)
    st.cache_resource.clear()
    at = AppTest.from_file(str(ROOT / "app.py")).run()
    email = ("Dear SBI Cardholder, We welcome you to the SBI Card family. We are pleased to inform you that your "
             "SBI Credit Card application has been approved. You will receive your card at the mailing address "
             "mentioned on the application form. Please refer to the attached letter for more details. "
             "Assuring you the best of our service at all times. Warm regards, SBI Card")
    at = _check(at, email)
    assert not at.error
    assert "Not sure" in at.warning[0].value
