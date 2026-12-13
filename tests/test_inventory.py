"""AI-generated unit tests; no live network or HA instance."""
import importlib.util
import pathlib
import unittest
spec = importlib.util.spec_from_file_location("inventory", pathlib.Path(__file__).parents[1]/"custom_components/shelly_manager/inventory.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class InventoryTests(unittest.TestCase):
    def test_mac(self):
        self.assertEqual(m.mac_key("AA:BB:CC:DD:EE:FF"), "aabbccddeeff")
        self.assertIsNone(m.mac_key("wrong"))
    def test_network(self):
        self.assertEqual(m.scan_ips("192.168.1.0/30"), ["192.168.1.1","192.168.1.2"])
        for raw in ["8.8.8.0/24","192.168.0.0/16","127.0.0.0/24"]:
            with self.assertRaises(ValueError): m.scan_ips(raw)
    def test_shelly(self):
        self.assertEqual(m.shelly_identity({"mac":"AABBCCDDEEFF","type":"SHSW-1","fw":"1"})["generation"],1)
        self.assertEqual(m.shelly_identity({"mac":"AABBCCDDEEFF","id":"shellyplus1-aabbccddeeff","model":"SNSW","gen":2})["generation"],2)
        self.assertIsNone(m.shelly_identity({"mac":"AABBCCDDEEFF","model":"other"}))

    def test_private_addresses(self):
        for ip in ["192.168.0.1", "10.1.2.3", "172.16.1.1"]:
            self.assertEqual(m.local_ip(ip), ip)
        for ip in ["http://192.168.0.1", "172.32.0.1", "169.254.169.254", "127.0.0.1", "::1", None]:
            self.assertIsNone(m.local_ip(ip))

    def test_scan_deduplicates(self):
        self.assertEqual(m.scan_ips("10.0.0.0/30,10.0.0.0/30"), ["10.0.0.1","10.0.0.2"])

    def test_reject_invalid_identity(self):
        for data in [[], None, {"mac":"bad","type":"SHSW-1","fw":"a"}, {"mac":"AABBCCDDEEFF","id":"other","model":"X"}]:
            self.assertIsNone(m.shelly_identity(data))

    def test_malformed_identity(self):
        base={"id":"shelly-test","mac":"AABBCCDDEEFF","model":"SNSW","gen":3,"ver":"2.2.0"}
        for fields in ({"gen":True},{"gen":{}},{"gen":99},{"ver":{}},{"model":"<script>"},{"ver":"x"*129}):
            self.assertIsNone(m.shelly_identity({**base,**fields}))
        self.assertIsNotNone(m.shelly_identity(base))
        self.assertIsNone(m.local_ip(3232235777))
    def test_combined_scan_bound(self):
        known=["192.168.1.2"]
        hinted=["192.168.1.3","8.8.8.8"]
        configured=["192.168.1.4","192.168.1.5"]
        self.assertEqual(m.bounded_candidates(known,hinted,configured,3),{"192.168.1.2","192.168.1.3","192.168.1.4"})
