import unittest
from larasav_resolve_batch import analyze_batch

POLICY={"requirements":[{"key":"insurance","kind":"document"},{"key":"approval","kind":"approval","owner":"internal","depends_on":["insurance"]}]}

class TriageTests(unittest.TestCase):
    def test_expired_before_complete(self):
        cases=[{"case_id":"complete","facts":{"insurance":"valid","approval":True}},
               {"case_id":"expired","facts":{"insurance":{"value":"doc","expires_on":"2020-01-01"},"approval":False}}]
        r=analyze_batch(cases,POLICY,"2026-11-09")
        self.assertEqual(r["results"][0]["case_id"],"expired")
        self.assertEqual(r["results"][1]["triage"]["score"],0)
    def test_tie_is_deterministic(self):
        cases=[{"case_id":"z","facts":{}},{"case_id":"a","facts":{}}]
        r=analyze_batch(cases,POLICY,"2026-11-09")
        self.assertEqual([x["case_id"] for x in r["results"]],["a","z"])
if __name__=="__main__":
    unittest.main()
