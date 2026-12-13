"""AI-generated isolated tests for admin parsing; no HA or live network."""
import ast
from collections.abc import Mapping
from pathlib import Path
import unittest

source = Path(__file__).parents[1] / "custom_components/shelly_manager/admin.py"
tree = ast.parse(source.read_text())
class ClientError(Exception):
    pass
ns = {"Mapping": Mapping, "ClientError": ClientError}
nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ("boolean", "failure_reason", "config_flags")]
exec(compile(ast.Module(body=nodes, type_ignores=[]), str(source), "exec"), ns)
flags = ns["config_flags"]
reason = ns["failure_reason"]

class AdminTests(unittest.TestCase):
    def test_gen1(self):
        result, errors = flags({"cloud":{"enabled":False},"wifi_ap":{"enabled":True}}, 1, "1.14")
        self.assertEqual(result, {"cloud":False,"ap":True,"ble":None})
        self.assertEqual(errors, {"ble":"gen1"})
    def test_gen2_legacy(self):
        result, errors = flags({"cloud":{"enable":True},"wifi":{"ap":{"enable":False}},"ble":{"enable":True}}, 2, "1.6.0")
        self.assertEqual(result, {"cloud":True,"ap":False,"ble":True})
        self.assertEqual(errors, {})
    def test_automatic_ble(self):
        result, errors = flags({"ble":{"rpc":{"enable":False}}}, 3, "2.2.0")
        self.assertIsNone(result["ble"])
        self.assertEqual(errors["ble"], "automatic_ble")
    def test_missing_not_false(self):
        result, errors = flags({"cloud":{"enable":0},"wifi":None}, 3, "2.2.0")
        self.assertTrue(all(value is None for value in result.values()))
        self.assertEqual(errors["ble"], "missing_field")
    def test_failures(self):
        self.assertEqual(reason(ValueError("HTTP 429")), "rate_limited")
        self.assertEqual(reason(ValueError("HTTP 401")), "authentication")
        self.assertEqual(reason(TimeoutError()), "timeout")
        self.assertEqual(reason(ValueError("private response")), "invalid_response")

if __name__ == "__main__":
    unittest.main()
