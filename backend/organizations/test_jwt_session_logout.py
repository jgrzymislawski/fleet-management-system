from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from config.auth_views import COOKIE_NAME
from config.jwt_sessions import SESSION_CLAIM, renew_session
from organizations.models import JWTSession, Organization, OrganizationMembership


@override_settings(SECURE_SSL_REDIRECT=False)
class JWTSessionLogoutTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.password = "JwtSessionTestPassword123!"
        self.user = get_user_model().objects.create_user(
            username="jwt_session_test",
            password=self.password,
        )
        organization = Organization.objects.create(name="JWT session tests")
        OrganizationMembership.objects.create(
            user=self.user, organization=organization, role="admin"
        )

    def tearDown(self):
        cache.clear()

    def new_client(self):
        client = APIClient(enforce_csrf_checks=True)
        self.assertEqual(client.get(reverse("auth_csrf")).status_code, 200)
        return client

    def post(self, client, url, data=None, access=None):
        headers = {"HTTP_X_CSRFTOKEN": client.cookies["csrftoken"].value}
        if access:
            headers["HTTP_AUTHORIZATION"] = f"Bearer {access}"
        return client.post(reverse(url), data or {}, format="json", **headers)

    def login(self):
        client = self.new_client()
        response = self.post(
            client,
            "token_obtain_pair",
            {"username": self.user.username, "password": self.password},
        )
        self.assertEqual(response.status_code, 200, response.data)
        return client, response.data["access"], client.cookies[COOKIE_NAME].value

    def access_status(self, access):
        return APIClient().get(
            reverse("current-user"), HTTP_AUTHORIZATION=f"Bearer {access}"
        ).status_code

    def refresh_status(self, refresh):
        client = self.new_client()
        client.cookies[COOKIE_NAME] = refresh
        return self.post(client, "token_refresh").status_code

    def rotate(self, client):
        response = self.post(client, "token_refresh")
        self.assertEqual(response.status_code, 200, response.data)
        return response.data["access"], client.cookies[COOKIE_NAME].value

    def assert_revoked(self, access, refresh):
        self.assertEqual(self.access_status(access), 401)
        self.assertEqual(self.refresh_status(refresh), 401)

    def test_logout_revokes_access_and_refresh_immediately(self):
        client, access, refresh = self.login()
        self.assertEqual(self.access_status(access), 200)
        sid = AccessToken(access)[SESSION_CLAIM]
        self.assertEqual(RefreshToken(refresh)[SESSION_CLAIM], sid)
        self.assertTrue(JWTSession.objects.filter(pk=sid, user=self.user).exists())

        response = self.post(client, "token_blacklist")
        self.assertEqual(response.status_code, 204)
        self.assertFalse(JWTSession.objects.filter(pk=sid).exists())
        self.assert_revoked(access, refresh)
        self.assertEqual(response.cookies[COOKIE_NAME].value, "")

    def test_all_access_tokens_from_same_rotated_session_are_revoked(self):
        client, first_access, first_refresh = self.login()
        sid = AccessToken(first_access)[SESSION_CLAIM]
        JWTSession.objects.filter(pk=sid).update(
            expires_at=timezone.now() + timedelta(days=1)
        )
        second_access, second_refresh = self.rotate(client)

        self.assertNotEqual(first_refresh, second_refresh)
        self.assertEqual(
            AccessToken(first_access)[SESSION_CLAIM],
            AccessToken(second_access)[SESSION_CLAIM],
        )
        self.assertEqual(JWTSession.objects.filter(user=self.user).count(), 1)
        self.assertLessEqual(
            abs(
                JWTSession.objects.get(pk=sid).expires_at.timestamp()
                - RefreshToken(second_refresh)["exp"]
            ),
            1,
        )
        self.assertEqual(self.access_status(first_access), 200)
        self.assertEqual(self.access_status(second_access), 200)
        self.assertEqual(self.refresh_status(first_refresh), 401)

        self.assertEqual(self.post(client, "token_blacklist").status_code, 204)
        self.assert_revoked(first_access, first_refresh)
        self.assert_revoked(second_access, second_refresh)

    def test_logout_preserves_separate_login(self):
        first, first_access, first_refresh = self.login()
        second, second_access, _ = self.login()
        self.assertNotEqual(
            AccessToken(first_access)[SESSION_CLAIM],
            AccessToken(second_access)[SESSION_CLAIM],
        )
        self.assertEqual(self.post(first, "token_blacklist").status_code, 204)
        self.assert_revoked(first_access, first_refresh)
        self.assertEqual(self.access_status(second_access), 200)
        new_access, _ = self.rotate(second)
        self.assertEqual(self.access_status(new_access), 200)

    def test_logout_can_revoke_using_bearer_without_refresh_cookie(self):
        client, access, refresh = self.login()
        del client.cookies[COOKIE_NAME]
        response = self.post(client, "token_blacklist", access=access)
        self.assertEqual(response.status_code, 204)
        self.assert_revoked(access, refresh)

    def test_logout_with_rotated_refresh_revokes_entire_session(self):
        client, first_access, first_refresh = self.login()
        second_access, second_refresh = self.rotate(client)
        client.cookies[COOKIE_NAME] = first_refresh
        self.assertEqual(self.post(client, "token_blacklist").status_code, 204)
        self.assert_revoked(first_access, first_refresh)
        self.assert_revoked(second_access, second_refresh)

    def test_legacy_tokens_require_new_login(self):
        legacy_refresh = RefreshToken.for_user(self.user)
        self.assert_revoked(str(legacy_refresh.access_token), str(legacy_refresh))
        _, access, _ = self.login()
        self.assertEqual(self.access_status(access), 200)

    def test_expired_session_is_rejected_and_pruned_on_new_login(self):
        _, access, refresh = self.login()
        sid = AccessToken(access)[SESSION_CLAIM]
        JWTSession.objects.filter(pk=sid).update(
            expires_at=timezone.now() - timedelta(seconds=1)
        )
        self.assert_revoked(access, refresh)
        _, new_access, _ = self.login()
        self.assertEqual(self.access_status(new_access), 200)
        self.assertFalse(JWTSession.objects.filter(pk=sid).exists())

    def test_logout_without_csrf_does_not_revoke_session(self):
        client, access, refresh = self.login()
        response = client.post(reverse("token_blacklist"), {}, format="json")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.access_status(access), 200)
        self.assertEqual(self.refresh_status(refresh), 200)

    def test_invalid_signature_cannot_revoke_session(self):
        client, access, refresh = self.login()
        # Change the first signature character, avoiding padding-bit ambiguity.
        parts = refresh.split(".")
        parts[2] = ("A" if parts[2][0] != "A" else "B") + parts[2][1:]
        client.cookies[COOKIE_NAME] = ".".join(parts)
        self.assertEqual(self.post(client, "token_blacklist").status_code, 204)
        self.assertEqual(self.access_status(access), 200)
        self.assertEqual(self.refresh_status(refresh), 200)

    def test_refresh_in_flight_cannot_recreate_revoked_session(self):
        client, access, refresh = self.login()
        sid = AccessToken(access)[SESSION_CLAIM]

        def revoke_before_update(previous, latest, user):
            JWTSession.objects.filter(pk=sid).delete()
            return renew_session(previous, latest, user)

        with patch("config.auth_views.renew_session", side_effect=revoke_before_update):
            response = self.post(client, "token_refresh")

        self.assertEqual(response.status_code, 401)
        self.assertNotIn("access", response.data)
        self.assertFalse(JWTSession.objects.filter(pk=sid).exists())
        self.assert_revoked(access, refresh)
