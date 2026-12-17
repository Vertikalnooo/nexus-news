"""Conservative draft-only editorial checks; flags never authorize publication."""
import re
import unicodedata
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlsplit, parse_qsl, urlencode, urlunsplit

def norm(s):
    return unicodedata.normalize("NFKC", s).casefold().replace("ё","е").replace("–","-").replace("—","-")

def load_glossary():
    result={}
    for line in Path(__file__).with_name("glossary.tsv").read_text(encoding="utf-8").splitlines():
        category, term, anchors=line.split("\t")
        if term in result:
            raise ValueError(f"duplicate glossary term: {term}")
        result[term]=(category, tuple(anchors.split("|")))
    return result
GLOSSARY=load_glossary()
# Explicit equivalences for selected terms. All other anchor groups are conservative AND checks.
ALTERNATIVES={
    "quantum-resistant":(("устойчив","квантов","атак"),("защит","квантов","атак")),
    "bitcoin":(("биткоин",),("bitcoin",)),
    "ethereum":(("эфириум",),("ethereum",)),
    "federal reserve":(("фрс",),("федеральн","резерв")),
    "united nations":(("оон",),("организац","объединенн","наци")),
    "on-chain":(("ончейн",),("в блокчейн",)),
    "off-chain":(("оффчейн",),("вне блокчейн",)),
    "airdrop":(("аирдроп",),("эйрдроп",)),
    "inference":(("инференс",),("вывод",)),
    "goodwill":(("гудвил",),("делов","репутац")),
    "proof of stake":(("доказательство доли",),("proof-of-stake",)),
    "proof of work":(("доказательство работы",),("proof-of-work",)),
    "benchmark":(("бенчмарк",),("тест",)),
}
PATTERNS={term:re.compile(r"(?<!\w)"+re.escape(norm(term))+r"(?!\w)") for term in GLOSSARY}
NUMBER=re.compile(r"(?<![\w.])(?P<sign>[+−-])?(?P<currency>[$€£])?\s*(?P<num>\d+(?:[,.]\d+|[ \u00a0\u202f]\d{3})*)(?:\s*(?P<scale>trillion|billion|million|thousand|трлн\.?|млрд\.?|млн\.?|тыс\.?|bn|tn|[kmbt])(?!\w))?(?:\s*(?P<pct>%))?", re.I)
SCALES={"k":1000,"тыс":1000,"thousand":1000,"m":10**6,"million":10**6,"млн":10**6,"b":10**9,"bn":10**9,"billion":10**9,"млрд":10**9,"t":10**12,"tn":10**12,"trillion":10**12,"трлн":10**12}
TICKERS=frozenset("BTC ETH SOL BNB XRP ADA DOGE DOT AVAX LINK LTC BCH XMR ZEC USDT USDC DAI TON SUI AAVE UNI NEAR ATOM NVDA AAPL MSFT TSLA AMZN GOOGL META SPY QQQ IBIT".split())
# Bare ambiguous words (LINK, TON, META) are only matched in exact uppercase.
TICKER_RE=re.compile(r"(?<![\w$])(?:\$[A-Z][A-Z0-9]{0,9}|[A-Z][A-Z0-9]{1,9}/[A-Z][A-Z0-9]{1,9}|"+ "|".join(sorted(TICKERS,key=lambda s:(-len(s),s)))+r")(?![\w])")
NAMES={"OpenAI":("OpenAI",),"Anthropic":("Anthropic",),"Google":("Google","Гугл"),"Microsoft":("Microsoft","Майкрософт"),"Amazon":("Amazon",),"Meta":("Meta",),"Nvidia":("Nvidia","NVIDIA"),"Zcash":("Zcash",),"Robinhood":("Robinhood",),"Tornado Cash":("Tornado Cash",),"BancFirst":("BancFirst",),"Bank of Hawaii":("Bank of Hawaii",),"Frost Bank":("Frost Bank",),"First Bancorp":("First Bancorp",),"Poundland":("Poundland",),"Schwab":("Schwab","Шваб")}
def canonical_url(url):
    p=urlsplit(url)
    if p.scheme.lower() not in ("http","https") or not p.hostname or p.username or p.password or any(c.isspace() for c in url):
        raise ValueError("invalid source URL")
    port=p.port # reject invalid port
    host=p.hostname.lower()
    if ":" in host: host="["+host+"]"
    if port and (p.scheme.lower(), port) not in (("http",80),("https",443)): host+=f":{port}"
    q=[(k,v) for k,v in parse_qsl(p.query,keep_blank_values=True) if not k.lower().startswith("utm_") and k.lower() not in ("fbclid","gclid")]
    return urlunsplit((p.scheme.lower(),host,p.path or "/",urlencode(sorted(q)),""))
def numeric_signature(text):
    result=[]
    for m in NUMBER.finditer(unicodedata.normalize("NFKC",text)):
        s=m["num"].replace(" ","")
        # A single comma followed by three digits is ambiguous: deliberately preserve raw.
        if "," in s and "." in s:
            if s.rfind(",")>s.rfind("."): s=s.replace(".","").replace(",",".")
            else: s=s.replace(",","")
        elif re.fullmatch(r"\d{1,3}(,\d{3})+",s): s=s.replace(",","")
        else: s=s.replace(",",".")
        try: v=Decimal(s)*SCALES.get((m["scale"] or "").lower().rstrip("."),1)
        except InvalidOperation: v=m["num"]
        if isinstance(v,Decimal) and m["sign"] in ("-", "−"): v=-v
        result.append((str(v.normalize()) if isinstance(v,Decimal) else v,m["currency"] or "",m["pct"] or ""))
    return result
def ticker_signature(text):
    return Counter(m.group().lstrip("$") for m in TICKER_RE.finditer(text))
def protect_tickers(text):
    if re.search(r"ZXNEXUS[A-Z0-9]+XZ",text): raise ValueError("reserved placeholder")
    values={}
    def replace(m):
        key=f"ZXNEXUS{len(values):04d}XZ"
        values[key]=m.group()
        return key
    return TICKER_RE.sub(replace,text),values
def restore_tickers(text,values):
    found=Counter(re.findall(r"ZXNEXUS[A-Z0-9]+XZ",text))
    if found != Counter(values.keys()): raise ValueError("missing, duplicated or unknown placeholder")
    return re.sub(r"ZXNEXUS[A-Z0-9]+XZ",lambda m:values[m.group()],text)
def tokens(text):
    return set(re.findall(r"\w+",norm(text)))
def similarity(a,b):
    x,y=tokens(a),tokens(b)
    return len(x & y)/len(x | y) if x or y else 0.0
def matched_terms(original):
    # Prefer longest phrase where a shorter term overlaps.
    occupied=set()
    for term in sorted(GLOSSARY,key=lambda v:(-len(v),v)):
        for m in PATTERNS[term].finditer(norm(original)):
            idx=set(range(*m.span()))
            if occupied & idx: continue
            occupied |= idx
            yield term
            break
def review(original, translated, prior_titles=(), source_url=None, prior_urls=()):
    flags=[]
    if not isinstance(original,str) or not isinstance(translated,str):
        raise TypeError("expected text")
    if not original.strip() or not translated.strip(): flags.append("missing_text")
    if numeric_signature(original)!=numeric_signature(translated): flags.append("number_review")
    if ticker_signature(original)!=ticker_signature(translated): flags.append("ticker_review")
    lower=norm(translated)
    for term in matched_terms(original):
        options=ALTERNATIVES.get(term,(GLOSSARY[term][1],))
        if not any(all(norm(a) in lower for a in opt) for opt in options):
            flags.append("term_review:"+term)
    for name,aliases in NAMES.items():
        if re.search(r"(?<!\w)"+re.escape(name)+r"(?!\w)",original,re.I) and not any(norm(a) in lower for a in aliases):
            flags.append("name_review:"+name)
    if any(similarity(original,t)>=0.75 for t in prior_titles): flags.append("possible_duplicate")
    if source_url is not None:
        try:
            if canonical_url(source_url) in {canonical_url(u) for u in prior_urls}: flags.append("duplicate_url")
        except ValueError: flags.append("invalid_url")
    return {"flags":flags,"status":"editorial_hold","review_required":True,"publication_enabled":False,"sent":False}
