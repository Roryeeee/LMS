from rest_framework.permissions import BasePermission


def _roles(request):
    auth = request.auth if isinstance(request.auth, dict) else {}
    return auth.get("realm_access", {}).get("roles", [])


class IsLibrarian(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and "librarian" in _roles(request))


class IsMember(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and "member" in _roles(request))
