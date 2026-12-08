# 🛡️ Kavach: scam message detector for Hindi and Hinglish

Paste an SMS or WhatsApp message in Hindi, Hinglish or English. Kavach tells you if it looks like
a scam, explains the red flags in English or Hindi, and points you to the official places to report it
(1930, cybercrime.gov.in, Chakshu on Sanchar Saathi).

> **Live demo:** [kavach-scam-checker.streamlit.app](https://kavach-scam-checker.streamlit.app/)

## How it works
```
message ─► normalise ─► TF-IDF (char 2–5 grams) + Logistic Regression ─► verdict + confidence
        └────────────► rule-based red flags (EN / HI) ──────────────────► why it looks risky
                                                                        └► where to report
```
- **Baseline:** character n-grams handle Hinglish spelling variation and Devanagari with no tokenizer. Runs on CPU.
- **Fine-tune:** QLoRA on a ~3B instruct model on Kaggle's free GPU (`notebooks/finetune_kaggle.ipynb`), scored with the same eval script.
- **Explanations:** transparent regex rules, so the app stays free and offline.

## Run it
```bash
python -m venv .venv && .venv\Scripts\activate        # Windows
pip install -r requirements-dev.txt
python scripts/download_data.py    # downloads datasets, writes data/inspect.md (licenses, columns)
python -m scripts.map_labels       # -> data/raw/<name>.csv with columns text,label
python -m scripts.make_synthetic    # synthetic Hindi/Hinglish training messages -> data/raw/
python -m kavach.data              # clean, dedupe, 80/10/10 split -> data/processed/
python -m kavach.baseline          # train + eval -> models/, reports/baseline/
streamlit run app.py
pytest
```

## Results
Two test sets: the usual held-out split, and **150 Hindi/Hinglish messages written by hand**
(`data_eval/hi_test.csv`). Those are never used for training, and anything in them is removed from the training data.

| Model | Training data | Held-out split macro-F1 | Hindi (Devanagari) acc. | Hinglish acc. |
|---|---|---|---|---|
| TF-IDF + LR | public datasets only | 0.970 | 0.61 | 0.72 |
| TF-IDF + LR | + synthetic Hindi/Hinglish | 0.971 | 0.80 | 0.80 |
| **QLoRA Qwen2.5-3B** (4-bit, 1 epoch, Kaggle T4) | + synthetic Hindi/Hinglish | **0.984** | **0.93** | **0.93** |

On the Hindi/Hinglish set, QLoRA cut errors from 30 to 10 out of 150 (scam recall 0.90, precision 0.97).
What it still misses: "relative in hospital, send money" scams, job or work-from-home deposit scams, and fake army-officer
sellers. It also flags genuine bank debit alerts ("not you? call helpline") as scams.
Full metrics, confusion matrices and failure lists are in `docs/results/`.

The Streamlit demo uses the TF-IDF model, because a 3B model won't fit the free CPU hosting.

## Data
| Dataset | License | Rows used | Notes |
|---|---|---|---|
| haxrits/ScamShield-IN | OpenRAIL | 578 | only labelled rows |
| CloveAI/india-spam-sms | MIT | 20,010 | templated; ~5.6k unique once numbers are masked |
| bolewara/hinglish-scam-text-dataset | CC BY 4.0 | 3,787 | mostly English SMS, <1% Hinglish |
| Shade63/scam-classification-multiclass | none stated | 0 | dropped |
| Synthetic (`scripts/make_synthetic.py`) | ours | ~930 | template-generated Hindi + Hinglish, training only |

Numbers are masked and duplicates removed **before** splitting (24k rows → 9.7k), so templates can't leak into the test set.

## Limits
- Trained on public datasets that may not reflect today's scams; new scam scripts will be missed.
- Synthetic training data is template based, so its variety is limited (~450 unique once numbers are masked).
- The Hindi/Hinglish test set has only 150 messages, written by the author, so treat those scores as rough.
- Red-flag rules are keyword based and can fire on harmless messages.
- Not a guarantee. When in doubt: don't click, don't pay, and call **1930**.
