"""HTTP integration contracts, exercised in the dependency-enabled CI job."""
import importlib.util
import os
import unittest
from unittest.mock import patch


@unittest.skipUnless(importlib.util.find_spec('django'), 'Requires Django runtime')
class HttpContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import django
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'crm.settings')
        os.environ.setdefault('DJANGO_SECRET_KEY', 'ci-only-not-a-production-secret')
        os.environ.setdefault('DJANGO_ALLOWED_HOSTS', 'testserver')
        django.setup()

    def test_liveness(self):
        from django.test import Client
        response = Client().get('/health/live/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok'})

    def test_readiness_when_database_unavailable(self):
        from django.db import OperationalError
        from django.test import Client
        with patch('django.db.backends.base.base.BaseDatabaseWrapper.cursor', side_effect=OperationalError('private diagnostic')):
            response = Client().get('/health/ready/')
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {'status': 'unavailable'})

    @unittest.skipUnless(os.environ.get('CRM_TEST_POSTGRES') == '1', 'Requires CI PostgreSQL')
    def test_readiness_with_real_postgres(self):
        from django.test import Client
        response = Client().get('/health/ready/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok'})
