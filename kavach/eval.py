"""Shared evaluation for every model, so baseline and fine-tune are compared the same way."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.metrics import ConfusionMatrixDisplay, classification_report


def evaluate(texts, y_true, y_pred, out_dir: Path) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    y_true, y_pred = list(y_true), list(y_pred)
    labels = sorted(set(y_true) | set(y_pred))
    rep = classification_report(y_true, y_pred, labels=labels, output_dict=True, zero_division=0)
    metrics = {
        "accuracy": rep["accuracy"],
        "macro_f1": rep["macro avg"]["f1-score"],
        "per_class": {l: {k: rep[l][k] for k in ("precision", "recall", "f1-score", "support")} for l in labels},
    }
    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2))

    disp = ConfusionMatrixDisplay.from_predictions(y_true, y_pred, labels=labels, xticks_rotation=45)
    disp.figure_.tight_layout()
    disp.figure_.savefig(out_dir / "confusion_matrix.png", dpi=120)
    plt.close(disp.figure_)

    df = pd.DataFrame({"text": list(texts), "true": y_true, "pred": y_pred})
    df[df["true"] != df["pred"]].to_csv(out_dir / "failures.csv", index=False)
    return metrics
