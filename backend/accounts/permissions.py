from rest_framework.permissions import BasePermission


def _roles(request):
    """The database is the source of truth, so a role change applies immediately."""
    user = request.user
    if user and user.is_authenticated and hasattr(user, "profile"):
        return [user.profile.role]
    return []


class IsLibrarian(BasePermission):
    def has_permission(self, request, view):
        return "librarian" in _roles(request)


class IsMember(BasePermission):
    def has_permission(self, request, view):
        return "member" in _roles(request)
