import unittest
from larasav_sync import compare_profiles
class SyncTests(unittest.TestCase):
    def test_practitioner_change(self):
        a={"provider_type":"practitioner","practice_address":"Old"}
        b={"provider_type":"practitioner","practice_address":"New"}
        result=compare_profiles(a,b,"2026-11-09")
        self.assertEqual(result["changes_detected"],1)
        self.assertEqual(result["external_updates_performed"],0)
    def test_facility_expiration(self):
        a={"provider_type":"facility","insurance_expiration":"2024-01-01"}
        b={"provider_type":"facility","insurance_expiration":"2025-01-01"}
        self.assertEqual(compare_profiles(a,b,"2026-11-09")["changes"][0]["status"],"proposed_date_expired")
    def test_mismatched_types(self):
        with self.assertRaises(ValueError):
            compare_profiles({"provider_type":"facility"},{"provider_type":"practitioner"})
if __name__=="__main__":
    unittest.main()
