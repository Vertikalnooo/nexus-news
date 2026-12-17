import unittest
from editorial_v3.quality import *
class Quality(unittest.TestCase):
    def test_dictionary(self):
        self.assertEqual(len(GLOSSARY),350)
        self.assertEqual(len({x[0] for x in GLOSSARY.values()}),5)
        for t,(cat,anchors) in GLOSSARY.items():
            with self.subTest(t=t):
                self.assertTrue(t and cat and all(anchors))
                self.assertIn(t, list(matched_terms(t)))
    def test_terms(self):
        self.assertIn("term_review:quantum-resistant",review("quantum-resistant payments","платежи, устойчивые к квантовым ошибкам")["flags"])
        self.assertNotIn("term_review:quantum-resistant",review("quantum-resistant payments","платежи с защитой от квантовых атак, устойчивые к угрозам")["flags"])
    def test_boundary(self):
        self.assertNotIn("bill",list(matched_terms("billion")))
    def test_longest(self):
        self.assertEqual(list(matched_terms("Federal Reserve Board")),["federal reserve board"])
    def test_number(self):
        for a,b in [("$45K","$45 тыс."),("$18bn","$18 млрд"),("10,000","10 000"),("4.25%","4,25%"),("£83","£83")]:
            with self.subTest(a=a): self.assertEqual(numeric_signature(a),numeric_signature(b))
    def test_number_negative(self):
        for a,b in [("$45K","$45"),("$18bn","$18 млн"),("5%","5"),("£83","$83"),("2 to 3","3 до 2"),("8-9","8")]:
            with self.subTest(a=a): self.assertNotEqual(numeric_signature(a),numeric_signature(b))
    def test_ticker(self):
        self.assertEqual(ticker_signature("$BTC and ETH"),ticker_signature("BTC и ETH"))
        self.assertIn("ticker_review", review("BTC rises","ВТС растет")["flags"])
        self.assertIn("ticker_review", review("BTC rises","ETH растет")["flags"])
        self.assertNotIn("ticker_review",review("ETH rises","ETH растет")["flags"])
    def test_placeholder(self):
        text="BTC/USDT and $NVDA plus ETH"
        p,values=protect_tickers(text)
        self.assertEqual(restore_tickers(p,values),text)
        for bad in [p.replace("ZXNEXUS0000XZ",""),p+" ZXNEXUS0000XZ",p+" ZXNEXUS9999XZ",p.lower()]:
            with self.subTest(bad=bad): self.assertRaises(ValueError,restore_tickers,bad,values)
        self.assertRaises(ValueError,protect_tickers,"ZXNEXUS0001XZ")
    def test_name(self):
        self.assertIn("name_review:OpenAI",review("OpenAI releases model","Компания выпустила модель")["flags"])
        self.assertNotIn("name_review:OpenAI",review("OpenAI releases model","OpenAI выпустила модель")["flags"])
    def test_url(self):
        self.assertEqual(canonical_url("HTTPS://EXAMPLE.COM:443/a?utm_source=x&b=2&a=1#x"),"https://example.com/a?a=1&b=2")
        for u in ["ftp://x/a","https://u:p@x/","https://x:99999","https://x/a b"]:
            self.assertRaises(ValueError,canonical_url,u)
        self.assertIn("duplicate_url",review("X","Y",source_url="https://x/a?utm_source=x",prior_urls=["https://x/a"])["flags"])
    def test_duplicate(self):
        self.assertIn("possible_duplicate",review("Bitcoin rallies as stocks climb","Биткоин растет",["Bitcoin rallies as stocks climb."])["flags"])
        self.assertNotIn("possible_duplicate",review("Bitcoin falls","Биткоин падает",["Ethereum climbs"])["flags"])
    def test_hold(self):
        for a,b in [("ETH","ETH"),("",""),("BTC","ETH")]:
            r=review(a,b)
            self.assertEqual((r["status"],r["review_required"],r["publication_enabled"],r["sent"]),("editorial_hold",True,False,False))
if __name__=="__main__": unittest.main()
