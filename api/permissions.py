from rest_framework.permissions import SAFE_METHODS, BasePermission

from core.access import admin_countries, is_lep_admin, writable_countries


class IsLepAdmin(BasePermission):
    message = "Only LEP administrators can view consolidated data."

    def has_permission(self, request, view):
        return is_lep_admin(request.user)


class CanListUsers(BasePermission):
    message = "Only LEP administrators and country administrators can list users."

    def has_permission(self, request, view):
        return is_lep_admin(request.user) or admin_countries(request.user).exists()


class CanCreateRecords(BasePermission):
    """Reading is scoped by the queryset; creating requires a country staff role."""

    message = "Only country administrators and officers can create records."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return writable_countries(request.user).exists()
