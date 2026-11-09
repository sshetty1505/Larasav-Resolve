import unittest
from larasav_resolve import analyze_case

POLICY = {"policy_id":"test","requirements":[
    {"key":"form","kind":"document"},
    {"key":"approval","kind":"approval","owner":"internal","depends_on":["form"]}]}

class ResolveTests(unittest.TestCase):
    def test_missing_and_blocked(self):
        r=analyze_case({"facts":{"approval":False}},POLICY,"2026-11-09")
        self.assertEqual(r["requirements"][0]["status"],"missing")
        self.assertEqual(r["actions"][1]["action"],"wait_for_prerequisite")
        self.assertFalse(r["ready_for_human_final_review"])
    def test_complete(self):
        r=analyze_case({"facts":{"form":"ok","approval":True}},POLICY,"2026-11-09")
        self.assertTrue(r["ready_for_human_final_review"])
        self.assertEqual(r["actions"],[])
    def test_expired(self):
        r=analyze_case({"facts":{"form":{"value":"ok","expires_on":"2020-01-01"}}},POLICY,"2026-11-09")
        self.assertEqual(r["requirements"][0]["status"],"expired")
    def test_cycle(self):
        with self.assertRaises(ValueError):
            analyze_case({"facts":{}},{"requirements":[{"key":"a","depends_on":["b"]},{"key":"b","depends_on":["a"]}]},"2026-11-09")
if __name__=="__main__":
    unittest.main()
