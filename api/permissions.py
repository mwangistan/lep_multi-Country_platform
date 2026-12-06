from rest_framework.permissions import BasePermission

from core.access import admin_countries, is_lep_admin


class IsLepAdmin(BasePermission):
    message = "Only LEP administrators can view consolidated data."

    def has_permission(self, request, view):
        return is_lep_admin(request.user)


class CanListUsers(BasePermission):
    message = "Only LEP administrators and country administrators can list users."

    def has_permission(self, request, view):
        return is_lep_admin(request.user) or admin_countries(request.user).exists()
