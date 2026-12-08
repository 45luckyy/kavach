"""Rule-based red flags. Free, offline and explainable; the model gives the verdict,
these rules say *why* a message looks risky."""
import re

# id -> (pattern, English reason, Hindi reason)
_RULES = {
    "link": (r"https?://|www\.|bit\.ly|tinyurl|\.apk\b",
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
    "threat": (r"\b(?:block(?:ed)?|suspend(?:ed)?|band ho|kat jayega|disconnect(?:ed)?|arrest|police)\b|काट|बंद|गिरफ्तार",
               "Threatens a block, disconnection or arrest. Officials don't threaten over SMS or WhatsApp.",
               "ब्लॉक, कनेक्शन काटने या गिरफ्तारी की धमकी है। अधिकारी SMS/WhatsApp पर धमकी नहीं देते।"),
    "prize": (r"\b(?:won|winner|lottery|prize|jeete?|inaam|cashback)\b|लॉटरी|इनाम|जीत",
              "Promises a prize, lottery or cashback you didn't enter for.",
              "ऐसे इनाम, लॉटरी या कैशबैक का वादा है जिसके लिए आपने भाग नहीं लिया।"),
    "money": (r"\bupi\b|pay now|processing fee|registration fee|refund|paise bhej|भुगतान|शुल्क",
              "Asks you to pay or 'receive' money. Receiving money never needs a UPI PIN.",
              "पैसे भेजने या 'पाने' को कहा गया है। पैसे पाने के लिए UPI PIN की ज़रूरत नहीं होती।"),
}
_COMPILED = {k: re.compile(p, re.IGNORECASE) for k, (p, _, _) in _RULES.items()}


def red_flags(text: str) -> list[dict]:
    return [{"id": k, "en": _RULES[k][1], "hi": _RULES[k][2]}
            for k, rx in _COMPILED.items() if rx.search(text)]
