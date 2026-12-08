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
