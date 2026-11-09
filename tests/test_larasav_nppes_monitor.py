import io
import json
import tempfile
import unittest
from datetime import datetime, timezone
from larasav_nppes_monitor import fetch_nppes, save_snapshot, latest_snapshot, compare_with_snapshot


class Response:
    def __init__(self, data):
        self.data = io.BytesIO(json.dumps(data).encode())
    def __enter__(self):
        return self
    def __exit__(self, *args):
        self.data.close()
    def read(self, size):
        return self.data.read(size)


class MonitorTests(unittest.TestCase):
    def test_reject_invalid_npi(self):
        with self.assertRaises(ValueError):
            fetch_nppes("123")

    def test_fetch_normalizes_public_facility(self):
        record = {"number": 1234567890, "enumeration_type": "NPI-2",
                  "basic": {"organization_name": "Demo Clinic"},
                  "addresses": [{"address_purpose": "LOCATION", "address_1": "10 Demo Rd",
                                 "city": "Boston", "state": "MA", "postal_code": "02101"}]}
        result = fetch_nppes("1234567890", opener=lambda *a, **kw: Response({"results": [record]}))
        self.assertEqual(result["facility_address"], "10 Demo Rd, Boston, MA, 02101")
        self.assertEqual(result["legal_name"], "Demo Clinic")

    def test_snapshot_detects_change_without_external_write(self):
        with tempfile.TemporaryDirectory() as folder:
            old = {"profile_id": "NPPES-1234567890", "provider_type": "facility",
                   "npi": "1234567890", "legal_name": "Demo Clinic",
                   "facility_address": "10 Demo Rd"}
            save_snapshot(folder, old, datetime(2026, 1, 1, tzinfo=timezone.utc))
            previous = latest_snapshot(folder, "1234567890")
            new = {**old, "facility_address": "20 Demo Rd"}
            changes = compare_with_snapshot(previous, new)
            self.assertEqual(changes["changes_detected"], 1)
            self.assertEqual(changes["external_updates_performed"], 0)


if __name__ == "__main__":
    unittest.main()
