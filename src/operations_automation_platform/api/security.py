from __future__ import annotations

from enum import StrEnum

from fastapi import Header, HTTPException, status


class Role(StrEnum):
    VIEWER = "viewer"
    OPERATOR = "operator"
    ADMIN = "admin"


def require_roles(*allowed_roles: Role):
    allowed = set(allowed_roles)

    def dependency(x_role: str | None = Header(default=None, alias="X-Role")) -> Role:
        if not x_role:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="X-Role header required",
            )
        try:
            role = Role(x_role.lower())
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="role is not allowed",
            ) from exc
        if role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="role is not allowed",
            )
        return role

    return dependency
