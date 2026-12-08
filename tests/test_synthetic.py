from scripts.make_synthetic import generate


def test_generate_is_reproducible_balanced_ish_and_filled():
    a, b = generate(300, seed=1), generate(300, seed=1)
    assert a.equals(b)
    assert set(a["label"]) == {"scam", "legit"} and set(a["language"]) == {"hinglish", "hindi"}
    assert not a["text"].str.contains(r"[{}]").any()
    assert a["text"].str.contains(r"[ऀ-ॿ]").any()
