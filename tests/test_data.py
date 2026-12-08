import pandas as pd
from kavach.data import normalize_text, clean, split, drop_overlap


def test_normalize_text_lowercases_and_collapses_space():
    assert normalize_text("  Aapka  KYC\nexpire  ") == "aapka kyc expire"


def test_normalize_text_masks_numbers_so_templates_dedupe():
    assert normalize_text("Call 487 to claim ₹565") == normalize_text("Call 664 to claim ₹1,000")


def test_normalize_text_keeps_devanagari():
    assert normalize_text("आपका खाता बंद") == "आपका खाता बंद"


def test_clean_drops_empty_and_duplicates_after_normalising():
    df = pd.DataFrame({"text": ["Win Rs 5000!", "win  rs 5000!", "", None, "hello"],
                       "label": ["scam", "scam", "legit", "legit", "legit"]})
    out = clean(df)
    assert list(out["text"]) == ["win rs #!", "hello"]


def test_clean_drops_texts_with_conflicting_labels():
    df = pd.DataFrame({"text": ["same msg", "Same msg"], "label": ["scam", "legit"]})
    assert clean(df).empty


def test_split_is_disjoint_stratified_and_reproducible():
    df = pd.DataFrame({"text": [f"m{i}" for i in range(100)],
                       "label": ["scam"] * 50 + ["legit"] * 50})
    a = split(df, seed=1)
    b = split(df, seed=1)
    assert [len(a[k]) for k in ("train", "val", "test")] == [80, 10, 10]
    assert a["test"]["text"].tolist() == b["test"]["text"].tolist()
    sets = [set(a[k]["text"]) for k in ("train", "val", "test")]
    assert not (sets[0] & sets[1] or sets[0] & sets[2] or sets[1] & sets[2])
    assert a["test"]["label"].value_counts().to_dict() == {"scam": 5, "legit": 5}


def test_drop_overlap_removes_holdout_texts_after_normalising():
    df = clean(pd.DataFrame({"text": ["Ghar pahunch gaya", "kuch aur"], "label": ["legit", "legit"]}))
    assert drop_overlap(df, ["GHAR  pahunch gaya"])["text"].tolist() == ["kuch aur"]
