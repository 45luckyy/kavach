"""Load, clean and split labelled messages. Every frame has columns: text, label."""
import re
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

_SPACE = re.compile(r"\s+")
_NUMBER = re.compile(r"\d[\d,.]*")


def normalize_text(text: str) -> str:
    """Lowercase, collapse spaces, and mask numbers. Masking matters: some datasets are
    templates ("Call 487 to claim") that only differ by digits, which would leak across splits."""
    return _SPACE.sub(" ", _NUMBER.sub("#", str(text))).strip().lower()


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Normalise text, drop empties and duplicates. A text seen with two different
    labels is dropped entirely, since we can't tell which label is right."""
    df = df.dropna(subset=["text", "label"]).copy()
    df["text"] = df["text"].map(normalize_text)
    df = df[df["text"] != ""]
    n_labels = df.groupby("text")["label"].transform("nunique")
    df = df[n_labels == 1]
    return df.drop_duplicates(subset="text").reset_index(drop=True)[["text", "label"]]


def split(df: pd.DataFrame, seed: int = 42) -> dict:
    """80/10/10 stratified split. Run clean() first so duplicates can't leak across splits."""
    train, rest = train_test_split(df, test_size=0.2, random_state=seed, stratify=df["label"])
    val, test = train_test_split(rest, test_size=0.5, random_state=seed, stratify=rest["label"])
    return {"train": train.reset_index(drop=True),
            "val": val.reset_index(drop=True),
            "test": test.reset_index(drop=True)}


def drop_overlap(df: pd.DataFrame, holdout_texts) -> pd.DataFrame:
    """Remove rows whose normalised text appears in a held-out eval set."""
    held = {normalize_text(t) for t in holdout_texts}
    return df[~df["text"].isin(held)].reset_index(drop=True)


def build_splits(raw_dir: Path, out_dir: Path, seed: int = 42, holdout: Path = Path("data_eval/hi_test.csv")) -> dict:
    """Read every data/raw/*.csv (columns text,label), clean, drop anything in the hand-written
    holdout, split, write data/processed/*.csv."""
    files = sorted(Path(raw_dir).glob("*.csv"))
    if not files:
        raise FileNotFoundError(f"No CSVs in {raw_dir}. Run scripts/download_data.py first.")
    df = clean(pd.concat([pd.read_csv(f) for f in files], ignore_index=True))
    if Path(holdout).exists():
        df = drop_overlap(df, pd.read_csv(holdout)["text"])
    parts = split(df, seed=seed)
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    for name, part in parts.items():
        part.to_csv(Path(out_dir) / f"{name}.csv", index=False)
    return parts


if __name__ == "__main__":
    parts = build_splits(Path("data/raw"), Path("data/processed"))
    for name, part in parts.items():
        print(name, len(part), part["label"].value_counts().to_dict())
