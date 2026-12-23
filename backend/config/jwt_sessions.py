"""Persistent JWT session validation and revocation."""

import uuid
from datetime import datetime, timezone as datetime_timezone

from django.db import transaction
from django.db.models import Value
from django.db.models.functions import Greatest
from django.utils import timezone
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import RefreshToken, UntypedToken

from organizations.models import JWTSession


SESSION_CLAIM = "sid"
SESSION_EXPIRED = "Sesja wygasła. Zaloguj się ponownie."


def session_id(token):
    try:
        return uuid.UUID(token.get(SESSION_CLAIM, ""))
    except (ValueError, TypeError, AttributeError) as exc:
        raise InvalidToken(SESSION_EXPIRED) from exc


def token_expires_at(token):
    return datetime.fromtimestamp(token["exp"], tz=datetime_timezone.utc)


def active_sessions(token, user):
    return JWTSession.objects.filter(
        pk=session_id(token),
        user_id=user.pk,
        expires_at__gt=timezone.now(),
    )


class SessionRefreshToken(RefreshToken):
    @classmethod
    @transaction.atomic
    def for_user(cls, user):
        token = super().for_user(user)

        # Expired sessions are never accepted; prune them on new logins.
        JWTSession.objects.filter(expires_at__lte=timezone.now()).delete()
        session = JWTSession.objects.create(
            user=user,
            expires_at=token_expires_at(token),
        )
        # Simple JWT copies this claim to access tokens and retains it on rotation.
        token[SESSION_CLAIM] = str(session.pk)
        return token


class SessionTokenObtainPairSerializer(TokenObtainPairSerializer):
    token_class = SessionRefreshToken


class SessionJWTAuthentication(JWTAuthentication):
    def get_user(self, validated_token):
        user = super().get_user(validated_token)
        if not active_sessions(validated_token, user).exists():
            raise InvalidToken(SESSION_EXPIRED)
        return user


def renew_session(previous_refresh, latest_refresh, user):
    """Extend an active session without recreating a revoked session."""
    if session_id(previous_refresh) != session_id(latest_refresh):
        raise InvalidToken(SESSION_EXPIRED)

    updated = active_sessions(previous_refresh, user).update(
        expires_at=Greatest("expires_at", Value(token_expires_at(latest_refresh)))
    )
    if not updated:
        raise InvalidToken(SESSION_EXPIRED)


def revoke_session(raw_token, expected_type):
    """Use a signed, unexpired credential only to identify a session to revoke."""
    if not raw_token:
        return

    try:
        # UntypedToken verifies signature/expiry without checking the blacklist.
        # This is intentional for logout after refresh rotation, never for auth.
        token = UntypedToken(raw_token)
        if token.get(api_settings.TOKEN_TYPE_CLAIM) != expected_type:
            return
        sid = session_id(token)
    except (TokenError, InvalidToken):
        return

    JWTSession.objects.filter(pk=sid).delete()
