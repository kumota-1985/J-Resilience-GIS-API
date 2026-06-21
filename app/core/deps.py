from slowapi import Limiter
from slowapi.util import get_remote_address
import httpx
from typing import AsyncGenerator, Optional

# Setup slowapi rate limiter helper
limiter = Limiter(key_func=get_remote_address)

# Reusable shared HTTPX AsyncClient for optimal connection pooling and performance
_http_client: Optional[httpx.AsyncClient] = None

async def get_http_client() -> httpx.AsyncClient:
    """
    Dependency that returns a shared/reusable HTTPX AsyncClient.
    Ensures connection pooling and reuse across requests.
    """
    global _http_client
    if _http_client is None or _http_client.is_closed:
        _http_client = httpx.AsyncClient(
            timeout=httpx.Timeout(10.0, connect=5.0),
            limits=httpx.Limits(max_connections=100, max_keepalive_connections=20)
        )
    return _http_client

async def close_http_client() -> None:
    """
    Closes the shared HTTPX client. Call this during application shutdown.
    """
    global _http_client
    if _http_client is not None and not _http_client.is_closed:
        await _http_client.aclose()
