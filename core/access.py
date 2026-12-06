"""Tenant isolation: the single place that decides which countries a user may see."""
from .models import Country, Membership, Role


def is_lep_admin(user):
    return user.is_superuser or Membership.objects.filter(user=user, role=Role.LEP_ADMIN).exists()


def visible_countries(user):
    """Countries the user may see."""
    if is_lep_admin(user):
        return Country.objects.all()
    return Country.objects.filter(memberships__user=user, is_active=True)


def admin_countries(user):
    """Active countries where the user is a country administrator."""
    return Country.objects.filter(
        memberships__user=user, memberships__role=Role.COUNTRY_ADMIN, is_active=True
    )


def writable_countries(user):
    """Active countries where the user is country staff and may create records.

    LEP administrators have read-only (oversight) access to records.
    """
    return Country.objects.filter(
        memberships__user=user,
        memberships__role__in=[Role.COUNTRY_ADMIN, Role.COUNTRY_OFFICER],
        is_active=True,
    )
