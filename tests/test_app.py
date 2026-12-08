import shutil
from pathlib import Path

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
    at = _check(_app(tmp_path, monkeypatch), "bill pending call karein")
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
