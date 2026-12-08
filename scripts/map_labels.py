"""Step 2: turn each downloaded dataset into data/raw/<name>.csv with columns text,label
(label is "scam" or "legit"). Schemas below come from data/inspect.md.

Dropped: Shade63/scam-classification-multiclass (no license stated, and it isn't a loadable dataset).
"""
import ast
from pathlib import Path

import pandas as pd

BINARY = {1: "scam", 0: "legit"}


def map_scamshield(df):  # license: openrail. Only ~578 of 8066 rows carry a label.
    df = df.dropna(subset=["message", "label"])
    return pd.DataFrame({"text": df["message"], "label": df["label"].map({"fraud": "scam", "legit": "legit"})})


def map_clove(df):  # license: mit. Templated messages; numbers are masked in kavach.data.
    return pd.DataFrame({"text": df["text"], "label": df["label"].map(BINARY)})


def map_bolewara(df):  # license: cc-by-4.0. Each row is a stringified {'text', 'label'} dict.
    rows = pd.DataFrame([ast.literal_eval(r) for r in df["rows"]])
    return pd.DataFrame({"text": rows["text"], "label": rows["label"].map(BINARY)})


SOURCES = {
    "scamshield_in": ("haxrits__ScamShield-IN.csv", map_scamshield),
    "clove_india_spam": ("CloveAI__india-spam-sms.csv", map_clove),
    "bolewara_hinglish": ("bolewara__hinglish-scam-text-dataset.csv", map_bolewara),
}


def main(hf_dir=Path("data/hf"), raw_dir=Path("data/raw")):
    raw_dir.mkdir(parents=True, exist_ok=True)
    for name, (file, fn) in SOURCES.items():
        out = fn(pd.read_csv(hf_dir / file)).dropna()
        out.to_csv(raw_dir / f"{name}.csv", index=False)
        print(name, len(out), out["label"].value_counts().to_dict())


if __name__ == "__main__":
    main()
