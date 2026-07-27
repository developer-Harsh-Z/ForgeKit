import html
import logging
import re
import time
import uuid
from collections import defaultdict
from typing import Callable, Dict, List, Optional

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

log = logging.getLogger("forgekit")


# ---------------------------------------------------------------------------
# 1. Rate Limiting
# ---------------------------------------------------------------------------

class RateLimiter:
    def __init__(
        self,
        default_limit: int = 60,
        window_seconds: int = 60,
        per_endpoint: Optional[Dict[str, int]] = None,
    ):
        self.default_limit = default_limit
        self.window_seconds = window_seconds
        self.per_endpoint = per_endpoint or {}
        self._hits: Dict[str, List[float]] = defaultdict(list)

    def _client_ip(self, request: Request) -> str:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
        if request.client:
            return request.client.host
        return "unknown"

    def is_rate_limited(self, request: Request) -> Optional[int]:
        ip = self._client_ip(request)
        route = request.url.path
        limit = self.per_endpoint.get(route, self.default_limit)
        now = time.time()
        window_start = now - self.window_seconds

        key = f"{ip}:{route}"
        self._hits[key] = [t for t in self._hits[key] if t > window_start]

        if len(self._hits[key]) >= limit:
            oldest = self._hits[key][0]
            retry_after = int(oldest + self.window_seconds - now) + 1
            return max(retry_after, 1)

        self._hits[key].append(now)
        return None


_rate_limiter = RateLimiter()


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        if request.url.path.startswith("/ws"):
            return await call_next(request)

        retry_after = _rate_limiter.is_rate_limited(request)
        if retry_after is not None:
            return JSONResponse(
                status_code=429,
                content={"error": "Rate limit exceeded"},
                headers={"Retry-After": str(retry_after)},
            )
        return await call_next(request)


# ---------------------------------------------------------------------------
# 2. Input Sanitization
# ---------------------------------------------------------------------------

_TAG_RE = re.compile(r"<[^>]+>")

def sanitize_input(text: str) -> str:
    text = _TAG_RE.sub("", text)
    text = html.escape(text)
    return text


def validate_path(path: str) -> bool:
    if ".." in path:
        return False
    if path.startswith("/"):
        return False
    if path.startswith("\\"):
        return False
    if ":\\" in path or "://" in path:
        return False
    return True


def validate_json(body: dict) -> dict:
    sanitized = {}
    for key, value in body.items():
        if isinstance(value, str):
            sanitized[key] = sanitize_input(value)
        elif isinstance(value, dict):
            sanitized[key] = validate_json(value)
        elif isinstance(value, list):
            sanitized[key] = [
                validate_json(item) if isinstance(item, dict)
                else sanitize_input(item) if isinstance(item, str)
                else item
                for item in value
            ]
        else:
            sanitized[key] = value
    return sanitized


# ---------------------------------------------------------------------------
# 3. CSRF Protection
# ---------------------------------------------------------------------------

_csrf_tokens: Dict[str, float] = {}
_CSRF_TTL = 3600


def generate_csrf_token(session_id: Optional[str] = None) -> str:
    token = uuid.uuid4().hex
    _csrf_tokens[token] = time.time()
    return token


def validate_csrf_token(token: str) -> bool:
    if not token or token not in _csrf_tokens:
        return False
    if time.time() - _csrf_tokens[token] > _CSRF_TTL:
        del _csrf_tokens[token]
        return False
    return True


def _cleanup_csrf():
    now = time.time()
    expired = [t for t, ts in _csrf_tokens.items() if now - ts > _CSRF_TTL]
    for t in expired:
        del _csrf_tokens[t]


class CSRFMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        if request.method in ("POST", "PUT", "DELETE"):
            path = request.url.path
            if path.startswith("/ws"):
                return await call_next(request)

            token = request.headers.get("x-csrf-token", "")
            if not validate_csrf_token(token):
                return JSONResponse(
                    status_code=403,
                    content={"error": "Invalid or missing CSRF token"},
                )

        _cleanup_csrf()
        return await call_next(request)


# ---------------------------------------------------------------------------
# 4. Security Headers
# ---------------------------------------------------------------------------

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Content-Security-Policy"] = "default-src 'self'"
        return response


# ---------------------------------------------------------------------------
# 5. Request Logging
# ---------------------------------------------------------------------------

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        start = time.time()
        client_ip = "unknown"
        if request.client:
            client_ip = request.client.host

        response = await call_next(request)

        elapsed = (time.time() - start) * 1000
        log.info(
            "%s %s %d %.1fms %s",
            request.method,
            request.url.path,
            response.status_code,
            elapsed,
            client_ip,
        )
        return response
