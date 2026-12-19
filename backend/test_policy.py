import unittest
from policy import authorize
class PolicyTests(unittest.TestCase):
 def test_allowed_read(self): self.assertTrue(authorize('a','a',{'contacts.read'},'contacts.read'))
 def test_cross_tenant(self): self.assertFalse(authorize('a','b',{'contacts.read'},'contacts.read'))
 def test_missing_permission(self): self.assertFalse(authorize('a','a',set(),'contacts.read'))
 def test_destructive_requires_approval(self): self.assertFalse(authorize('a','a',{'contacts.purge'},'contacts.purge'))
 def test_unknown_action(self): self.assertFalse(authorize('a','a',{'unknown'},'unknown'))
 def test_empty_tenant(self): self.assertFalse(authorize('','',{'contacts.read'},'contacts.read'))
