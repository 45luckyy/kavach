# Kavach: spec and plan (draft v1)

## Goal
Paste a Hindi / Hinglish / English SMS or WhatsApp message, get: scam or not, the scam type,
the red flags in plain Hindi/English, and where to report it (Chakshu on sancharsaathi.gov.in,
helpline 1930, cybercrime.gov.in). $0 to build and host. Portfolio piece for AI Engineer roles.

## Success criteria (verifiable)
- `python -m kavach.data` builds one clean, deduped train/val/test split with a fixed seed.
- Baseline (TF-IDF + Logistic Regression) has a reported per-class P/R/F1 on the held-out test set.
- `python -m kavach.eval` writes a metrics JSON, a confusion matrix PNG and a failure-examples CSV.
- Fine-tuned model must beat the baseline on macro-F1 on the same test set, or we say so in the README.
- Streamlit app runs locally with `streamlit run app.py` and works with no GPU (baseline model).
- `pytest` passes. No secrets in the repo.

## Scope
In: text classification, red-flag explanation, report links, Streamlit demo, README.
Out (for v1): images/screenshots, voice, phone-number lookups, browser extension.

## Data (licenses must be checked before use)
| Dataset (Hugging Face) | Use | License |
|---|---|---|
| Shade63/scam-classification-multiclass | multiclass scam types | to verify |
| haxrits/ScamShield-IN | India scams | to verify |
| CloveAI/india-spam-sms | India SMS spam | to verify |
| bolewara/hinglish-scam-text-dataset | Hinglish | to verify |
Rule: drop any dataset with no license or a non-commercial/no-derivatives one we can't honour.
Watch for: duplicates across datasets (test leakage), different label names (map to one label set).

## Architecture
```
data/ (raw HF downloads, git-ignored)
kavach/
  data.py      load, normalise text, map labels, dedupe, split
  baseline.py  TF-IDF (char 2-5 grams, good for Hinglish) + LogisticRegression
  eval.py      per-class P/R/F1, confusion matrix, failure examples
  explain.py   red flags: rule-based first (links, urgency, OTP, KYC, prize, UPI), optional LLM
  report.py    official reporting links and 1930
app.py         Streamlit UI
notebooks/finetune_kaggle.ipynb   QLoRA (Unsloth) on a ~3B model, Kaggle free GPU
tests/
```

## Plan (small, tested slices)
1. Repo skeleton, `requirements.txt`, `pytest` running. 
2. Data: license check, download, label map, dedupe, split + tests.
3. Baseline model + saved artifact + tests.
4. Eval script (metrics JSON, confusion matrix, failure CSV) + tests.
5. Red-flag explainer: rules first (tested), LLM optional behind a flag.
6. Report links module.
7. Streamlit app using the baseline.
8. Kaggle QLoRA notebook; compare against baseline with the same eval script.
9. README: problem, architecture, results table, limits, how to run.
10. Deploy to Streamlit Community Cloud (only after your OK; needs a public GitHub repo).

## Libraries (and why)
- pandas, scikit-learn: data handling and the baseline. Standard, CPU only.
- datasets (Hugging Face): download the four datasets.
- matplotlib: confusion matrix image.
- streamlit: free demo hosting.
- pytest: tests.
- Kaggle notebook only: unsloth, transformers, peft, bitsandbytes for QLoRA (not in the app).

## Open questions
- LLM for explanations: rules only for v1, or a free API? (Default: rules only, so the app stays $0 and offline.)
- GitHub repo name for deploy (needed at step 10).
