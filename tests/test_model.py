import json
import pandas as pd
from kavach.baseline import train, save, load
from kavach.eval import evaluate

SCAM = ["aapka kyc expire ho gaya, turant link pe click karein", "you won rs 50000 lottery send otp",
        "bijli bill pending, connection aaj raat kat jayega call karein", "send otp to claim refund now"]
LEGIT = ["kal milte hain office mein", "mummy ne khana bheja hai", "meeting at 5 pm tomorrow",
         "your order has been delivered, thanks"]


def _df():
    return pd.DataFrame({"text": SCAM * 5 + LEGIT * 5, "label": ["scam"] * 20 + ["legit"] * 20})


def test_baseline_learns_toy_data_and_round_trips(tmp_path):
    model = train(_df())
    assert model.predict(["kyc expire link click karein"])[0] == "scam"
    save(model, tmp_path / "m.joblib")
    again = load(tmp_path / "m.joblib")
    assert again.predict(["kal office mein milte hain"])[0] == "legit"


def test_evaluate_writes_metrics_confusion_and_failures(tmp_path):
    texts = ["a", "b", "c", "d"]
    m = evaluate(texts, ["scam", "scam", "legit", "legit"], ["scam", "legit", "legit", "legit"], tmp_path)
    assert m["per_class"]["scam"]["precision"] == 1.0
    assert m["per_class"]["scam"]["recall"] == 0.5
    assert json.loads((tmp_path / "metrics.json").read_text())["accuracy"] == 0.75
    assert (tmp_path / "confusion_matrix.png").stat().st_size > 0
    fails = pd.read_csv(tmp_path / "failures.csv")
    assert fails.to_dict("records") == [{"text": "b", "true": "scam", "pred": "legit"}]
