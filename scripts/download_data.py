"""Step 1 of the data pipeline (run on your own machine; needs internet).

Downloads each candidate dataset, saves it untouched to data/hf/<name>.csv, and writes
data/inspect.md with each dataset's license, columns and label counts. We read that file
to check licenses and to write the label mapping in scripts/map_labels.py.
"""
from pathlib import Path

import pandas as pd
from datasets import load_dataset
from huggingface_hub import dataset_info

DATASETS = [
    "Shade63/scam-classification-multiclass",
    "haxrits/ScamShield-IN",
    "CloveAI/india-spam-sms",
    "bolewara/hinglish-scam-text-dataset",
]
OUT = Path("data/hf")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    lines = ["# Dataset inspection\n"]
    for name in DATASETS:
        lines.append(f"## {name}")
        try:
            info = dataset_info(name)
            card = info.card_data.to_dict() if info.card_data else {}
            lines.append(f"- license: {card.get('license', 'NOT STATED')}")
            ds = load_dataset(name)
            df = pd.concat([ds[s].to_pandas().assign(_split=s) for s in ds], ignore_index=True)
            df.to_csv(OUT / f"{name.replace('/', '__')}.csv", index=False)
            lines.append(f"- rows: {len(df)}, columns: {list(df.columns)}")
            for col in df.columns:
                if col != "_split" and df[col].nunique() <= 30:
                    lines.append(f"- `{col}` values: {df[col].value_counts().to_dict()}")
            lines.append(f"- sample rows:\n\n{df.head(3).to_markdown(index=False)}\n")
        except Exception as e:  # keep going so one bad dataset doesn't hide the others
            lines.append(f"- FAILED: {type(e).__name__}: {e}")
        lines.append("")
    Path("data/inspect.md").write_text("\n".join(lines), encoding="utf-8")
    print("Wrote data/inspect.md")


if __name__ == "__main__":
    main()
