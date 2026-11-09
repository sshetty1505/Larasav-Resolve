import unittest
from larasav_resolve_batch import analyze_batch, capacity_scenario

P={"requirements":[{"key":"name"},{"key":"form","depends_on":["name"]}]}

class BatchTests(unittest.TestCase):
    def test_batch(self):
        b=analyze_batch([{"case_id":"a","facts":{}},{"case_id":"b","facts":{"name":"Acme","form":"ok"}}],P,"2026-11-09")
        self.assertEqual(b["cases"],2)
        self.assertEqual(b["ready_for_human_review"],1)
        self.assertEqual(b["cases_with_blockers"],1)
    def test_capacity(self):
        v=capacity_scenario(100,30,0.5,40,100)
        self.assertEqual(v["hypothetical_hours_freed_monthly"],25)
        self.assertEqual(v["hypothetical_net_value_after_software_only_usd"],900)
    def test_invalid_reduction(self):
        with self.assertRaises(ValueError):
            capacity_scenario(100,30,1.5,40)
if __name__=="__main__":
    unittest.main()
