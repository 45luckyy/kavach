import shutil
from pathlib import Path

from streamlit.testing.v1 import AppTest

from kavach.baseline import save, train
from tests.test_model import _df

ROOT = Path(__file__).resolve().parents[1]


def _app(tmp_path, monkeypatch):
    shutil.copy(ROOT / "app.py", tmp_path / "app.py")
    shutil.copytree(ROOT / "kavach", tmp_path / "kavach")
    save(train(_df()), tmp_path / "models" / "baseline.joblib")
    monkeypatch.chdir(tmp_path)
    return AppTest.from_file(str(tmp_path / "app.py")).run()


def test_app_flags_a_scam(tmp_path, monkeypatch):
    at = _app(tmp_path, monkeypatch)
    at.text_area[0].input("Aapka KYC expire ho gaya, turant link pe click karein http://bit.ly/x").run()
    at.button[0].click().run()
    assert not at.exception
    assert "Likely scam" in at.error[0].value
    assert any("1930" in m.value for m in at.markdown)


def test_app_caps_message_length(tmp_path, monkeypatch):
    at = _app(tmp_path, monkeypatch)
    assert at.text_area[0].proto.max_chars == 2000
    at.text_area[0].input("turant otp bhejo " * 2000).run()
    at.button[0].click().run()
    assert not at.exception


def test_app_does_not_render_message_as_html(tmp_path, monkeypatch):
    at = _app(tmp_path, monkeypatch)
    at.text_area[0].input("<script>alert(1)</script> KYC turant http://bit.ly/x").run()
    at.button[0].click().run()
    assert not at.exception
    assert not any("<script>" in m.value for m in at.markdown)
