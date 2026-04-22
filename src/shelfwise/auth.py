from __future__ import annotations

from .models import Principal


class AuthError(PermissionError):
    pass


class AuthService:
    """Development token authentication."""

    def __init__(self) -> None:
        self._tokens = {
            "token-admin": Principal(id="admin-1", role="admin", display_name="Admin"),
            "token-ops": Principal(id="ops-1", role="ops", display_name="Operations"),
            "token-user-1": Principal(id="user-1", role="customer", display_name="Avery"),
            "token-user-2": Principal(id="user-2", role="customer", display_name="Blake"),
        }

    def authenticate(self, token: str | None) -> Principal:
        if not token:
            raise AuthError("missing token")
        principal = self._tokens.get(token)
        if principal is None:
            raise AuthError("invalid token")
        return principal

    def require_role(self, principal: Principal, *roles: str) -> None:
        # TODO: Revisit whether managers need their own role or inherit ops access.
        if principal.role in roles or principal.is_admin():
            return
        raise AuthError(f"{principal.role} cannot perform this action")

    def can_access_order(self, principal: Principal, user_id: str) -> bool:
        return principal.is_admin() or principal.role == "ops" or principal.id == user_id
