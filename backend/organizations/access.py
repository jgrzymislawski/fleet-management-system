"""Data scopes are evaluated from the database, not from stale JWT claims."""
from rest_framework.permissions import BasePermission
from .models import OrganizationMembership


def data_scope(user):
    if not getattr(user, "is_authenticated", False) or not user.is_active:
        return False, False
    membership = (OrganizationMembership.objects.select_related("organization")
                  .filter(user=user).first())
    if membership is None:
        allowed = bool(user.is_superuser)
        return allowed, allowed
    if not membership.organization.is_active:
        return False, False
    if membership.role == "admin":
        return True, True
    drivers = membership.driver_access == "all"
    return drivers, drivers and membership.can_view_medical_dates


def has_driver_access(user):
    return data_scope(user)[0]


def has_medical_access(user):
    return data_scope(user)[1]


class HasDriverAccess(BasePermission):
    message = "Nie masz dostępu do danych kierowców."

    def has_permission(self, request, view):
        return has_driver_access(request.user)
