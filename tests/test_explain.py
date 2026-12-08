from kavach.explain import red_flags
from kavach.report import REPORT_LINKS


def _ids(text):
    return {f["id"] for f in red_flags(text)}


def test_flags_link_urgency_and_kyc_in_hinglish():
    assert {"link", "urgency", "kyc"} <= _ids("Aapka KYC expire ho gaya hai, turant http://bit.ly/x pe update karein")


def test_flags_otp_and_prize():
    assert {"otp", "prize"} <= _ids("Congratulations! You won Rs 25,000. Share OTP to claim")


def test_flags_devanagari_threat():
    assert "threat" in _ids("आपका बिजली कनेक्शन आज रात काट दिया जाएगा")


def test_plain_message_has_no_flags():
    assert red_flags("Kal shaam 6 baje milte hain") == []


def test_every_flag_has_english_and_hindi():
    for f in red_flags("Urgent: KYC block, click http://x.co, share OTP, you won lottery, pay via UPI"):
        assert f["en"] and f["hi"]


def test_report_links_include_1930_and_official_sites():
    text = " ".join(l["url"] for l in REPORT_LINKS)
    assert "tel:1930" in text and "cybercrime.gov.in" in text and "sancharsaathi.gov.in" in text


def test_no_false_flags_inside_ordinary_words():
    assert red_flags("Abhishek ka husband wonderful hai") == []


def test_key_words_finds_the_words_that_push_towards_scam():
    from kavach.baseline import train
    from kavach.explain import key_words
    from tests.test_model import _df
    words = key_words(train(_df()), "bill pending call karein, mummy")
    assert words and "mummy" not in words
    assert all(w.isalnum() or any(c.isalpha() for c in w) for w in words)


def test_key_words_strips_markdown_characters():
    from kavach.baseline import train
    from kavach.explain import key_words
    from tests.test_model import _df
    for w in key_words(train(_df()), "**bill** `pending` [call](http://x) <b>karein</b>", k=10):
        assert not set(w) & set("*`[]()<>/:")


def test_flags_bare_scam_domains_and_deactivation():
    assert "link" in _ids("card details dobara bharein netflix-billing-help.com")
    assert "threat" in _ids("aapka number 2 ghante me deactivate hoga")


def test_flags_job_and_fee_scams():
    assert "job" in _ids("part time task hai, YouTube video like karo aur 150 per like kamao")
    assert "money" in _ids("Processing ke liye 2,500 pehle jama karein")
    assert "prize" in _ids("Aapka number lucky draw me chuna gaya")


def test_each_flag_shows_the_words_that_triggered_it():
    flags = {f["id"]: f["match"] for f in red_flags("Aapka KYC expire, turant http://bit.ly/x pe jaayein")}
    assert flags["kyc"].lower() == "kyc" and flags["urgency"] == "turant" and "http" in flags["link"]


def test_verdict_bands():
    from kavach.explain import verdict
    assert verdict(0.95, 0) == "scam"
    assert verdict(0.58, 0) == "unsure"   # weak model score and no red flags
    assert verdict(0.58, 2) == "scam"     # weak score, but the rules agree
    assert verdict(0.30, 1) == "careful"
    assert verdict(0.10, 0) == "safe"
