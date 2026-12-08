import pandas as pd
from scripts.map_labels import map_scamshield, map_clove, map_bolewara


def test_scamshield_keeps_only_labelled_rows():
    df = pd.DataFrame({"message": ["a", "b", "c"], "label": ["fraud", "legit", None]})
    assert map_scamshield(df).to_dict("records") == [{"text": "a", "label": "scam"}, {"text": "b", "label": "legit"}]


def test_clove_maps_0_1():
    df = pd.DataFrame({"text": ["x", "y"], "label": [1, 0]})
    assert map_clove(df)["label"].tolist() == ["scam", "legit"]


def test_bolewara_parses_nested_rows():
    df = pd.DataFrame({"rows": ["{'text': 'hi', 'label': 0}", "{'text': 'win', 'label': 1}"]})
    assert map_bolewara(df).to_dict("records") == [{"text": "hi", "label": "legit"}, {"text": "win", "label": "scam"}]
