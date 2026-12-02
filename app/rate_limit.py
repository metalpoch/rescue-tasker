"""Rate limiting simple en memoria (ventana deslizante por IP y ámbito).

Suficiente para una instancia única. Con varias réplicas, cada proceso lleva
su propio contador: usar Redis o el límite del proxy/CDN en ese caso.
"""
import time
from collections import deque

from fastapi import Depends, HTTPException, Request

from app.config import Settings, get_settings

WINDOW_SECONDS = 60


class RateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = {}

    def reset(self) -> None:
        self._hits.clear()

    def hit(self, key: str, limit: int, now: float | None = None) -> int:
        """Registra una petición. Devuelve 0 si pasa, o segundos de espera si excede."""
        if limit <= 0:
            return 0
        now = time.monotonic() if now is None else now
        q = self._hits.setdefault(key, deque())
        while q and q[0] <= now - WINDOW_SECONDS:
            q.popleft()
        if len(q) >= limit:
            return max(1, int(q[0] + WINDOW_SECONDS - now) + 1)
        q.append(now)
        if len(self._hits) > 10_000:  # evita crecimiento sin límite
            self._sweep(now)
        return 0

    def _sweep(self, now: float) -> None:
        for k in [k for k, q in self._hits.items() if not q or q[-1] <= now - WINDOW_SECONDS]:
            del self._hits[k]


limiter = RateLimiter()


def client_ip(request: Request, settings: Settings) -> str:
    if settings.trust_proxy_headers:
        fwd = request.headers.get("x-forwarded-for")
        if fwd:
            return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def rate_limit(scope: str):
    async def dependency(request: Request, settings: Settings = Depends(get_settings)) -> None:
        wait = limiter.hit(f"{scope}:{client_ip(request, settings)}", settings.rate_limit_per_minute)
        if wait:
            raise HTTPException(
                status_code=429,
                detail="Demasiados intentos seguidos. Espera un momento y vuelve a intentarlo.",
                headers={"Retry-After": str(wait)},
            )

    return dependency
