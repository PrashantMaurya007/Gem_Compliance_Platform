"""Simple in-memory rate limit for public demo endpoints.

The published demo is open so recruiters can try it without an API key.
This limiter keeps a single visitor from flooding verification or, if a
Gemini key is later added, burning paid extraction quota.
"""
import time
from collections import defaultdict, deque
from typing import Deque, Dict

from fastapi import HTTPException, Request, status

WINDOW_SECONDS = 60
MAX_REQUESTS = 30

_hits: Dict[str, Deque[float]] = defaultdict(deque)


def _client_id(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


async def limit_public_requests(request: Request) -> None:
    now = time.monotonic()
    bucket = _hits[_client_id(request)]
    while bucket and now - bucket[0] > WINDOW_SECONDS:
        bucket.popleft()
    if len(bucket) >= MAX_REQUESTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many verification requests. Please wait a minute and try again.",
        )
    bucket.append(now)
