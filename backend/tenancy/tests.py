from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings


class MembershipApiTests(TestCase):
    def setUp(self):
        from .models import Membership, Tenant

        self.user = get_user_model().objects.create_user(username="alice", password="demo-password")
        self.tenant = Tenant.objects.create(name="North")
        self.membership = Membership.objects.create(user=self.user, tenant=self.tenant, role="member")
        other = get_user_model().objects.create_user(username="bob")
        Membership.objects.create(user=other, tenant=Tenant.objects.create(name="South"), role="admin")
        self.url = "/api/me/tenants/"

    def test_anonymous_denied(self):
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_authenticated_scope_and_revocation(self):
        from base64 import b64encode
        basic = "Basic " + b64encode(b"alice:demo-password").decode()
        sign_in = self.client.post("/api/auth/session/", HTTP_AUTHORIZATION=basic)
        self.assertEqual(sign_in.status_code, 201)
        headers = {"HTTP_AUTHORIZATION": "Session " + sign_in.json()["token"]}
        response = self.client.get(self.url, {"tenant": "South"}, **headers)
        self.assertEqual(response.json(), [{"id": str(self.tenant.pk), "name": "North", "role": "member"}])
        self.assertEqual(self.client.post(self.url, **headers).status_code, 405)
        self.membership.role = "admin"
        self.membership.save(update_fields=["role"])
        self.assertEqual(self.client.get(self.url, **headers).json()[0]["role"], "admin")
        self.membership.delete()
        self.assertEqual(self.client.get(self.url, **headers).json(), [])
        self.user.is_active = False
        self.user.save()
        self.assertEqual(self.client.get(self.url, **headers).status_code, 403)

    def test_duplicate_membership_rejected(self):
        from .models import Membership
        with self.assertRaises(IntegrityError), transaction.atomic():
            Membership.objects.create(user=self.user, tenant=self.tenant, role="admin")




class BrowserSessionTests(TestCase):
    def setUp(self):
        from base64 import b64encode
        from .models import Membership, Tenant

        self.user = get_user_model().objects.create_user(username="browser", password="demo-password")
        self.tenant = Tenant.objects.create(name="Browser workspace")
        Membership.objects.create(user=self.user, tenant=self.tenant, role="admin")
        self.basic = "Basic " + b64encode(b"browser:demo-password").decode()

    def test_session_works_for_navigation_and_is_revoked_on_sign_out(self):
        from .models import BrowserSession

        login = self.client.post("/api/auth/session/", HTTP_AUTHORIZATION=self.basic)
        self.assertEqual(login.status_code, 201)
        secret = login.json()["token"]
        self.assertEqual(BrowserSession.objects.count(), 1)
        header = {"HTTP_AUTHORIZATION": "Session " + secret}
        self.assertEqual(self.client.get("/api/me/tenants/", **header).json()[0]["name"], "Browser workspace")
        products = self.client.get(f"/api/tenants/{self.tenant.id}/products/", **header)
        self.assertEqual(products.status_code, 200)
        self.assertEqual(products.json(), [])
        self.assertEqual(self.client.delete("/api/auth/session/", **header).status_code, 204)
        self.assertEqual(BrowserSession.objects.count(), 0)
        self.assertEqual(self.client.get("/api/me/tenants/", **header).status_code, 403)

    def test_wrong_password_does_not_trigger_browser_popup(self):
        from base64 import b64encode
        invalid = "Basic " + b64encode(b"browser:wrong").decode()
        response = self.client.post("/api/auth/session/", HTTP_AUTHORIZATION=invalid)
        self.assertEqual(response.status_code, 403)
        self.assertNotIn("WWW-Authenticate", response.headers)

    def test_basic_auth_is_rejected_outside_sign_in(self):
        from base64 import b64encode

        basic = "Basic " + b64encode(b"browser:demo-password").decode()
        self.assertEqual(self.client.get("/api/me/tenants/", HTTP_AUTHORIZATION=basic).status_code, 403)

    @override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
    def test_sign_in_attempts_are_limited(self):
        from base64 import b64encode

        invalid = "Basic " + b64encode(b"missing-user:wrong-password").decode()
        for _ in range(30):
            self.assertEqual(self.client.post("/api/auth/session/", HTTP_AUTHORIZATION=invalid).status_code, 403)
        self.assertEqual(self.client.post("/api/auth/session/", HTTP_AUTHORIZATION=invalid).status_code, 429)
