"""
Lightweight API-key protection.

Every verification/data endpoint is real procurement-compliance data, so it
shouldn't be left wide open to the internet. This adds an opt-in
`X-API-Key` header check: set API_KEY in the environment to turn it on.
If API_KEY is not set, the API stays open (useful for local demos) but a
warning is logged on startup so nobody ships that by accident.
"""
from fastapi import Header, HTTPException, status

from app.config import settings


async def require_api_key(x_api_key: str = Header(default=None)) -> None:
    if not settings.REQUIRE_API_KEY:
        return
    if not x_api_key or x_api_key != settings.API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid API key. Provide it via the 'X-API-Key' header.",
        )
