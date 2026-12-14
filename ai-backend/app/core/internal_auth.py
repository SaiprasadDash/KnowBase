import hmac

from fastapi import Header, HTTPException, status

from app.core.config import settings


def verify_internal_api_key(
    x_internal_api_key: str = Header(
        ...,
        alias="X-Internal-API-Key"
    )
):
    if not hmac.compare_digest(
        x_internal_api_key,
        settings.INTERNAL_API_SECRET
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid internal API key"
        )

    return True