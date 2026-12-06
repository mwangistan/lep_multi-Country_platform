from rest_framework.permissions import BasePermission

from core.access import is_lep_admin


class IsLepAdmin(BasePermission):
    message = "Only LEP administrators can view consolidated data."

    def has_permission(self, request, view):
        return is_lep_admin(request.user)
