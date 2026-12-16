"""HTTP integration contract, exercised in the dependency-enabled CI job."""
import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec('django'), 'Requires Django runtime')
class HttpContractTests(unittest.TestCase):
    def test_liveness(self):
        import os
        import django
        from django.test import Client
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'crm.settings')
        os.environ.setdefault('DJANGO_SECRET_KEY', 'ci-only-not-a-production-secret')
        os.environ.setdefault('DJANGO_ALLOWED_HOSTS', 'testserver')
        django.setup()
        response = Client().get('/health/live/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok'})
