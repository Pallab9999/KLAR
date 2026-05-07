"""Security and logging middleware for FastAPI."""

import logging
import time
import uuid
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("klar.access")


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add standard security headers to all responses."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline';"
        return response


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Inject a unique request ID into every request/response and log access."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = request_id

        start_time = time.time()
        
        try:
            response = await call_next(request)
        except Exception as e:
            process_time = (time.time() - start_time) * 1000
            logger.error(
                f"req_id={request_id} method={request.method} path={request.url.path} "
                f"status=500 time={process_time:.2f}ms err={str(e)}"
            )
            raise
            
        process_time = (time.time() - start_time) * 1000
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = f"{process_time:.2f}ms"

        # Structured access log
        logger.info(
            f"req_id={request_id} method={request.method} path={request.url.path} "
            f"status={response.status_code} time={process_time:.2f}ms"
        )
        
        return response


# Rate limiting would typically be implemented using a Redis-backed solution like fastapi-limiter.
# For this phase, we add a simple stub to represent the pattern.
class RateLimitMiddleware(BaseHTTPMiddleware):
    """Basic rate limiting stub (production should use Redis)."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # e.g., check Redis for request.client.host
        # if exceeded, return 429 Too Many Requests
        return await call_next(request)
