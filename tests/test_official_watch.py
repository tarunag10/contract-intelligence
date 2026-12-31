import unittest
from unittest.mock import Mock

from contract_intelligence.official_watch import scan, _MAX


class Watch(unittest.TestCase):
    def test_no_external_input(self):
        fetch = Mock()
        self.assertTrue(scan(["india"], {}, fetch=fetch)["blockers"])
        with self.assertRaises(ValueError):
            scan(["https://example.com"], {}, allow_network=True, fetch=fetch)
        with self.assertRaises(ValueError):
            scan(["india"], {}, allow_network="false", fetch=fetch)
        fetch.assert_not_called()

    def test_distinct_pinpoints_and_drift(self):
        fetch = Mock(return_value=b"%PDF-" + bytes(301))
        first = scan(["india"], {}, allow_network=True, fetch=fetch)
        self.assertEqual(fetch.call_count, 1)
        pins = first["candidate_pins"]
        self.assertEqual(len(set(pins.values())), 2)
        self.assertTrue(first["blockers"])
        repeat = scan(["india"], pins, allow_network=True, fetch=fetch)
        self.assertFalse(repeat["blockers"])
        self.assertFalse(repeat["current_law_verified"])
        fetch.return_value += b"new"
        self.assertEqual(scan(["india"], pins, allow_network=True, fetch=fetch)["rows"][0]["state"], "changed")
        for bad in (b"", b"<html>Access denied" + bytes(300), b"%PDF-" + bytes(_MAX)):
            fetch.return_value = bad
            self.assertFalse(scan(["india"], pins, allow_network=True, fetch=fetch)["candidate_pins"])
