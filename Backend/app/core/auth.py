from uuid import UUID

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import InvalidTokenError
from sqlmodel import Session

from app.core.config import settings
from app.core.database import get_session
from app.models.schema import User

bearer_scheme = HTTPBearer(auto_error=True)

# Supabase signs tokens with a per-project key pair (ES256) rather than a
# shared secret; PyJWKClient fetches and caches the public key by `kid`.
_jwks_client = jwt.PyJWKClient(f"{settings.supabase_url}/auth/v1/.well-known/jwks.json")


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    session: Session = Depends(get_session),
) -> User:
    """Verifies the Supabase JWT and returns the matching User row,
    creating it on first sight if it doesn't exist yet."""
    try:
        signing_key = _jwks_client.get_signing_key_from_jwt(credentials.credentials)
        payload = jwt.decode(
            credentials.credentials,
            signing_key.key,
            algorithms=["ES256"],
            options={"verify_aud": False},
        )
    except InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    sub = payload.get("sub")
    if not sub:
        raise HTTPException(status_code=401, detail="Token missing subject claim")
    user_id = UUID(sub)

    user = session.get(User, user_id)
    if user is None:
        user = User(id=user_id, email=payload.get("email", ""), first_name="", last_name="")
        session.add(user)
        session.commit()
        session.refresh(user)

    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """The signed-in user, if their email is in ADMIN_EMAILS. Otherwise 403."""
    admins = {e.strip().lower() for e in settings.admin_emails.split(",") if e.strip()}
    if (current_user.email or "").lower() not in admins:
        raise HTTPException(status_code=403, detail="Only admins can change the course catalog")
    return current_user
