"""Rule-based red flags. Free, offline and explainable; the model gives the verdict,
these rules say *why* a message looks risky."""
import re
import unicodedata

# id -> (pattern, English reason, Hindi reason)
_RULES = {
    "link": (r"https?://|www\.|bit\.ly|tinyurl|\.apk\b|\b[\w-]+\.(?:com|in|top|xyz|info|net|org|link|site|online|live|club)\b",
             "Contains a link or app file. Banks and government never ask you to update details through SMS links.",
             "इसमें लिंक या ऐप फ़ाइल है। बैंक या सरकार SMS लिंक से जानकारी अपडेट नहीं करवाते।"),
    "otp": (r"\b(?:otp|one time password|pin|cvv)\b|ओटीपी",
            "Asks for an OTP, PIN or CVV. Never share these with anyone.",
            "OTP, PIN या CVV मांगा गया है। इन्हें किसी से साझा न करें।"),
    "kyc": (r"\b(?:kyc|pan card|aadhaa?r)\b|आधार|केवाईसी",
            "Mentions KYC, PAN or Aadhaar. Fake KYC updates are a common scam.",
            "KYC, PAN या आधार का ज़िक्र है। नकली KYC अपडेट आम धोखाधड़ी है।"),
    "urgency": (r"\b(?:urgent|immediately|turant|turnt|jaldi|abhi|within 24 ?h|today only)\b|तुरंत|जल्दी|अभी",
                "Creates urgency so you act without thinking.",
                "जल्दबाज़ी करवाई जा रही है ताकि आप बिना सोचे कदम उठाएं।"),
    "threat": (r"\b(?:block(?:ed)?|suspend(?:ed)?|band ho|kat jayega|disconnect(?:ed)?|deactivat\w*|arrest|police)\b|काट|बंद|गिरफ्तार",
               "Threatens a block, disconnection or arrest. Officials don't threaten over SMS or WhatsApp.",
               "ब्लॉक, कनेक्शन काटने या गिरफ्तारी की धमकी है। अधिकारी SMS/WhatsApp पर धमकी नहीं देते।"),
    "prize": (r"\b(?:won|winner|lottery|lucky draw|prize|jeete?|jeetne|inaam|cashback)\b|लॉटरी|इनाम|जीत",
              "Promises a prize, lottery or cashback you didn't enter for.",
              "ऐसे इनाम, लॉटरी या कैशबैक का वादा है जिसके लिए आपने भाग नहीं लिया।"),
    "money": (r"\bupi\b|pay now|pay karke|processing fee|registration fee|shipping charge|jama kar\w*|refund|paise bhej|भुगतान|शुल्क",
              "Asks you to pay or 'receive' money. Receiving money never needs a UPI PIN.",
              "पैसे भेजने या 'पाने' को कहा गया है। पैसे पाने के लिए UPI PIN की ज़रूरत नहीं होती।"),
    "job": (r"\bpart[ -]?time\b|work from home|\bkamao\b|per like|daily earning|ghar baithe",
            "Offers easy money for simple tasks. Real jobs don't pay per like or ask for a deposit.",
            "आसान काम के बदले आसान कमाई का वादा है। असली नौकरी 'लाइक' पर पैसे नहीं देती, न जमा राशि मांगती है।"),
}
_COMPILED = {k: re.compile(p, re.IGNORECASE) for k, (p, _, _) in _RULES.items()}


def red_flags(text: str) -> list[dict]:
    """Each rule that fires, with its reason and the text in the message that triggered it."""
    hits = ((k, rx.search(text)) for k, rx in _COMPILED.items())
    return [{"id": k, "en": _RULES[k][1], "hi": _RULES[k][2], "match": _whole_words(text, m)} for k, m in hits if m]


def _whole_words(text: str, m: re.Match) -> str:
    """Grow a match to the whole words around it, so 'http://' shows as the full link."""
    start = max(text.rfind(c, 0, m.start()) for c in " \n\t") + 1
    ends = [i for i in (text.find(c, m.end()) for c in " \n\t") if i != -1]
    return text[start:min(ends, default=len(text))].strip(".,!?;:'\"()")


def _clean_word(word: str) -> str:
    """Keep letters, combining marks (Devanagari matras) and digits, so a word is safe to show in markdown."""
    word = word.strip(".-")
    return "".join(c for c in word if unicodedata.category(c)[0] in "LMN" or c in ".-")


def key_words(model, text: str, k: int = 3, prep=lambda s: s, max_words: int = 80) -> list[str]:
    """Words that push the model towards "scam" most: drop each word and see how much the scam
    probability falls. Gives a reason even when no rule fires. Costs one batch prediction."""
    # Links are already covered by the "link" rule, and look garbled once cleaned.
    tokens = [t for t in text.split() if "://" not in t and "www." not in t.lower()]
    words = list(dict.fromkeys(w for w in (_clean_word(t).lower() for t in tokens) if len(w) > 1))[:max_words]
    if not words:
        return []
    scam = list(model.classes_).index("scam")
    variants = [" ".join(t for t in text.split() if _clean_word(t).lower() != w) for w in words]
    probs = model.predict_proba([prep(t) for t in [text, *variants]])[:, scam]
    drops = sorted(zip(probs[0] - probs[1:], words), reverse=True)
    return [w for d, w in drops[:k] if d > 0.005]


# Below this scam probability, with no red flags, we say "not sure" instead of "scam".
# Picked on the validation split: at 0.7 half the model's false alarms (9 of 18) become "not sure",
# and the 7 real scams in that band still get a warning, never a "looks safe".
UNSURE_BELOW = 0.7


def verdict(scam_prob: float, n_flags: int) -> str:
    """scam / unsure / careful / safe, from the model score and the rule hits."""
    if scam_prob >= 0.5:
        return "scam" if scam_prob >= UNSURE_BELOW or n_flags else "unsure"
    return "careful" if n_flags else "safe"
