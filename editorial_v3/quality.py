"""Conservative draft-only editorial checks; never authorizes publication."""
import re
import unicodedata
from urllib.parse import urlsplit, parse_qsl, urlencode, urlunsplit

GLOSSARY = {
    "quantum-resistant": "устойчивые к квантовым атакам",
    "enforcement actions": "меры надзорного реагирования",
    "federal reserve board": "совет управляющих фрс",
    "basis points": "базисных пунктов",
    "regulatory capital": "регуляторный капитал",
    "tariffs": "торговые пошлины",
    "defi lending": "defi-кредитование",
}
NUMBER = re.compile(r'\d+(?:[.,]\d+)*')
def canonical_url(url):
    p = urlsplit(url)
    if p.scheme not in ("http", "https") or not p.hostname or p.username or p.password:
        raise ValueError("invalid source URL")
    q = [(k,v) for k,v in parse_qsl(p.query, keep_blank_values=True)
         if not k.lower().startswith("utm_") and k.lower() not in ("fbclid","gclid")]
    return urlunsplit((p.scheme.lower(),p.netloc.lower(),p.path or "/",urlencode(sorted(q)),""))

def tokens(text):
    return set(re.findall(r'\w+', unicodedata.normalize("NFKC", text).casefold()))

def similarity(a,b):
    x,y=tokens(a),tokens(b)
    return len(x & y)/len(x | y) if x or y else 0.0

def review(original, translated, prior_titles=()):
    flags=[]
    if not original.strip() or not translated.strip():
        flags.append("missing_text")
    if sorted(NUMBER.findall(original)) != sorted(NUMBER.findall(translated)):
        flags.append("number_review")
    for term, expected in GLOSSARY.items():
        if term in original.casefold() and expected not in translated.casefold():
            flags.append("term_review:"+term)
    if any(similarity(original,t)>=0.75 for t in prior_titles):
        flags.append("possible_duplicate")
    return {"flags":flags,"status":"editorial_hold","review_required":True,
            "publication_enabled":False,"sent":False}
