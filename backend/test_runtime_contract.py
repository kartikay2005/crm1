"""Runtime contract: a health response must not expose configuration."""
import unittest


class RuntimeContractTests(unittest.TestCase):
    def test_health_response(self):
        from importlib.util import find_spec
        self.assertIsNotNone(find_spec('health'), 'Health module must exist')
        from health import health_payload
        self.assertEqual(health_payload(), {'status': 'ok'})
