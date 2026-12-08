"""TF-IDF + Logistic Regression baseline. Char n-grams cope with Hinglish spelling
variation ("turant"/"turnt") and Devanagari without a tokenizer."""
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline


def train(df: pd.DataFrame):
    model = make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True),
        LogisticRegression(max_iter=2000, class_weight="balanced"),
    )
    return model.fit(df["text"], df["label"])


def save(model, path: Path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, path)


def load(path: Path):
    return joblib.load(path)


if __name__ == "__main__":
    from kavach.data import normalize_text
    from kavach.eval import evaluate

    train_df = pd.read_csv("data/processed/train.csv")
    test_df = pd.read_csv("data/processed/test.csv")
    model = train(train_df)
    save(model, Path("models/baseline.joblib"))
    m = evaluate(test_df["text"], test_df["label"], model.predict(test_df["text"]), Path("reports/baseline"))
    print(f"test: accuracy={m['accuracy']:.3f} macro_f1={m['macro_f1']:.3f} -> reports/baseline/")

    # Hand-written Hindi/Hinglish holdout, scored overall and per language.
    hi = pd.read_csv("data_eval/hi_test.csv")
    hi["pred"] = model.predict(hi["text"].map(normalize_text))
    for lang, part in [("all", hi), *hi.groupby("language")]:
        m = evaluate(part["text"], part["label"], part["pred"], Path(f"reports/baseline/hi_test_{lang}"))
        print(f"hi_test[{lang}]: accuracy={m['accuracy']:.3f} macro_f1={m['macro_f1']:.3f}")
