"""Generate synthetic Hinglish (Roman) and Hindi (Devanagari) training messages.

Why: the public datasets are ~99% English with no Devanagari. These templates are
written by us, are labelled synthetic in the README, and are ONLY used for training.
The Hindi/Hinglish test set (data/hi_test.csv) is hand-written separately so the
score isn't just "did the model memorise our templates".
"""
import random
from pathlib import Path

import pandas as pd

SLOTS = {
    "bank": ["SBI", "HDFC", "ICICI", "PNB", "Axis", "Bank of Baroda", "Kotak"],
    "bank_hi": ["एसबीआई", "एचडीएफसी", "पीएनबी", "बैंक ऑफ बड़ौदा", "आईसीआईसीआई"],
    "amt": ["2,000", "5,000", "10,000", "25,000", "1,00,000", "499", "1,499", "50,000"],
    "link": ["http://sbi-kyc-update.in", "bit.ly/kyc-verify", "http://rewards-claim.co", "www.bijli-bill-pay.in",
             "tinyurl.com/refund-now", "http://pm-yojana-reg.com", "bit.ly/job-offer24"],
    "num": ["9876543210", "8899001122", "7011223344", "6299887766"],
    "time": ["aaj raat 9:30", "2 ghante mein", "24 ghante mein", "aaj shaam tak"],
    "time_hi": ["आज रात 9:30 बजे", "2 घंटे में", "24 घंटे में", "आज शाम तक"],
    "name": ["Rahul", "Priya", "Amit", "Neha", "Sunita", "Rohit", "Pooja", "Vikas"],
    "rel": ["mummy", "papa", "bhaiya", "didi", "chachu", "nani"],
    "rel_hi": ["मम्मी", "पापा", "भैया", "दीदी", "चाचा", "नानी"],
    "name_hi": ["राहुल", "प्रिया", "अमित", "नेहा", "सुनीता", "रोहित"],
    "place_hi": ["स्टेशन", "ऑफिस", "मंदिर", "बाज़ार", "कॉलेज", "मेट्रो गेट"],
    "item_hi": ["सब्ज़ी", "दूध", "दवाई", "आटा", "किताब", "चार्जर"],
    "place": ["station", "office", "mandir", "market", "college", "metro gate"],
    "item": ["sabzi", "doodh", "dawai", "atta", "kitaab", "charger"],
}

SCAM = {
    "hinglish": [
        "Dear customer, aapka {bank} account {time} block ho jayega. Turant KYC update karein: {link}",
        "{bank} alert: aapka PAN link nahi hai, account band hoga. Abhi update karein {link}",
        "Bijli vibhag: aapka bill pending hai, connection {time} kat jayega. Turant call karein {num}",
        "Badhai ho! Aapne Rs {amt} ka inaam jeeta hai. Claim karne ke liye {link} par click karein",
        "Congratulations! KBC lottery mein aapka number select hua, Rs {amt} jeete. Processing fee bhejein",
        "Aapke account mein Rs {amt} refund aaya hai, receive karne ke liye UPI PIN dalein",
        "Galti se aapke number par Rs {amt} bhej diye, please wapas bhej do {num} pe",
        "Work from home job! Roz Rs {amt} kamaye, sirf like karna hai. Registration fee 499, join {link}",
        "Aapka parcel customs mein ruka hai, Rs {amt} bharein warna case darj hoga. {link}",
        "Main CBI officer bol raha hoon, aapke Aadhaar se illegal parcel mila hai, video call par aayein warna arrest hoga",
        "Aapka loan Rs {amt} approve ho gaya hai, sirf processing fee bhejein aur paise turant paayein {link}",
        "Bank se bol raha hoon, aapka card band ho raha hai, OTP batayein jo abhi aaya hai",
        "Crypto mein Rs {amt} lagao aur 7 din mein double pao! Abhi join karein {link}",
        "PM Kisan yojana: aapka Rs {amt} pending hai, {time} registration karein {link}",
        "Aapka SIM {time} band ho jayega, KYC ke liye call karein {num}",
        "Electricity bill update nahi hua, aaj raat light kat jayegi. Officer se baat karein {num}",
        "Hi beta, main {rel} ka dost hoon, emergency hai, Rs {amt} is number pe bhejo {num}, baad mein bataunga",
    ],
    "hindi": [
        "प्रिय ग्राहक, आपका {bank_hi} खाता {time_hi} बंद हो जाएगा। तुरंत KYC अपडेट करें: {link}",
        "बिजली विभाग: आपका बिल बकाया है, कनेक्शन {time_hi} काट दिया जाएगा। तुरंत {num} पर कॉल करें",
        "बधाई हो! आपने ₹{amt} का इनाम जीता है। दावा करने के लिए {link} पर क्लिक करें",
        "आपके खाते में ₹{amt} रिफंड आया है, पाने के लिए अपना UPI PIN डालें",
        "घर बैठे नौकरी! रोज़ ₹{amt} कमाएं, रजिस्ट्रेशन शुल्क ₹499 भेजें {link}",
        "आपका पार्सल कस्टम में रुका है, ₹{amt} जमा करें वरना केस दर्ज होगा",
        "मैं पुलिस अधिकारी बोल रहा हूँ, आपके आधार से गैरकानूनी पार्सल मिला है, वीडियो कॉल पर आएं वरना गिरफ्तारी होगी",
        "आपका ₹{amt} का लोन मंज़ूर हो गया है, बस प्रोसेसिंग शुल्क भेजें {link}",
        "बैंक से बोल रहा हूँ, आपका कार्ड बंद हो रहा है, अभी आया OTP बताएं",
        "आपकी लॉटरी लगी है! ₹{amt} पाने के लिए {num} पर संपर्क करें",
        "आपका सिम {time_hi} बंद हो जाएगा, KYC के लिए {num} पर कॉल करें",
        "पीएम योजना: आपके ₹{amt} रुके हुए हैं, {time_hi} पंजीकरण करें {link}",
    ],
}

LEGIT = {
    "hinglish": [
        "{rel} ne bola hai shaam ko {item} le aana",
        "Kal {place} pe milte hain 10 baje, late mat hona",
        "{name}, meeting 4 baje shift ho gayi hai",
        "Ghar pahunch gaya, chinta mat karo",
        "Bhai kal cricket khelne chalega?",
        "Jaldi aao, khana thanda ho raha hai",
        "{name} ki shaadi ka card aaya hai, 12 tareek ko hai",
        "Your OTP for {bank} login is 482913. Do not share it with anyone, bank kabhi OTP nahi maangta.",
        "Rs {amt} debited from your {bank} account via UPI. Agar aapne nahi kiya to bank helpline par call karein.",
        "Aapka order deliver ho gaya hai. Shukriya!",
        "Aapka bijli bill Rs {amt} hai, last date 15 tareek. Official app ya office mein jama karein.",
        "{name} bhai, kal ki class cancel hai, sir ne bataya",
        "Exam ka result kal aayega, college website pe dekhna",
        "Doctor ne {item} lene ko bola hai, raste mein le aana",
        "Train 2 ghante late hai, {place} pe wait karna",
        "Happy birthday {name}! Bahut saara pyaar",
        "{rel} ki tabiyat theek hai ab, tension mat lo",
    ],
    "hindi": [
        "{rel_hi} ने कहा है शाम को {item_hi} ले आना",
        "{name_hi}, कल {place_hi} पर 10 बजे मिलते हैं",
        "{name_hi} की शादी 12 तारीख को है, कार्ड आ गया है",
        "{rel_hi} के लिए {item_hi} लेते आना, रास्ते में",
        "आपका {bank_hi} लॉगिन OTP 482913 है। इसे किसी से साझा न करें।",
        "{name_hi}, मीटिंग 4 बजे शिफ्ट हो गई है",
        "कल सुबह 10 बजे मीटिंग है, समय पर आ जाना",
        "घर पहुँच गया, चिंता मत करो",
        "जल्दी आओ, खाना ठंडा हो रहा है",
        "आपका ऑर्डर डिलीवर हो गया है। धन्यवाद!",
        "आपके {bank_hi} खाते से ₹{amt} UPI द्वारा कटे। अगर आपने नहीं किया तो बैंक हेल्पलाइन पर कॉल करें।",
        "आपका बिजली बिल ₹{amt} है, अंतिम तिथि 15 तारीख। आधिकारिक ऐप से भुगतान करें।",
        "जन्मदिन मुबारक हो {name}! ढेर सारा प्यार",
        "{rel_hi} की तबीयत अब ठीक है, चिंता मत करो",
        "कल की क्लास रद्द है, सर ने बताया",
        "ट्रेन दो घंटे लेट है, स्टेशन पर इंतज़ार करना",
        "परीक्षा का परिणाम कल आएगा, वेबसाइट पर देख लेना",
    ],
}


def fill(template: str, rng: random.Random) -> str:
    return template.format(**{k: rng.choice(v) for k, v in SLOTS.items()})


def generate(n: int = 3000, seed: int = 42) -> pd.DataFrame:
    rng = random.Random(seed)
    pools = [(t, label, lang) for label, groups in (("scam", SCAM), ("legit", LEGIT))
             for lang, ts in groups.items() for t in ts]
    rows = [{"text": fill(t, rng), "label": label, "language": lang}
            for t, label, lang in (rng.choice(pools) for _ in range(n))]
    return pd.DataFrame(rows).drop_duplicates(subset="text").reset_index(drop=True)


if __name__ == "__main__":
    df = generate()
    Path("data/raw").mkdir(parents=True, exist_ok=True)
    df[["text", "label"]].to_csv("data/raw/synthetic_hi.csv", index=False)
    print(len(df), df.groupby(["language", "label"]).size().to_dict())
