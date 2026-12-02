"""Configuración leída de variables de entorno (y de `.env` en local).

Importar este módulo NUNCA falla si faltan variables de Supabase: los
endpoints que las necesitan responden 503 (ver `app/dependencies.py`).
"""
import logging
from functools import lru_cache
from urllib.parse import urlparse

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


log = logging.getLogger("app.config")

# Valores de ejemplo (.env.example y similares). Se compara en minúsculas.
PLACEHOLDER_PREFIXES = ("eyj-ejemplo", "ejemplo", "your-", "changeme", "<", "replace")
LOCAL_HOSTS = {"localhost", "127.0.0.1"}


def is_placeholder(value: str | None) -> bool:
    """True si el valor está vacío o parece un ejemplo (no un valor real)."""
    if value is None or not value.strip():
        return True
    return value.strip().lower().startswith(PLACEHOLDER_PREFIXES)


def is_valid_supabase_url(url: str | None) -> bool:
    """https://<ref>.supabase.co (o localhost/127.0.0.1 para Supabase local); sin ref ficticio."""
    if is_placeholder(url):
        return False
    if "xxxxxxxx" in url.lower():
        return False
    try:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
    except ValueError:
        return False
    if host in LOCAL_HOSTS:
        return parsed.scheme in {"http", "https"}
    return parsed.scheme == "https" and host.endswith(".supabase.co") and len(host) > len(".supabase.co")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",  # el .env puede traer variables que esta app no usa
    )

    supabase_url: str | None = None
    supabase_anon_key: str | None = None
    # SOLO SERVIDOR. Nunca se envía al navegador ni se escribe en logs.
    supabase_service_role_key: str | None = None
    supabase_jwt_secret: str | None = None  # opcional, no se usa todavía

    app_base_url: str = "http://localhost:8000"
    app_env: str = "development"
    rate_limit_per_minute: int = 5  # <= 0 desactiva el límite
    # Solo activar detrás de un proxy de confianza (usa X-Forwarded-For).
    trust_proxy_headers: bool = False

    @field_validator(
        "supabase_url",
        "supabase_anon_key",
        "supabase_service_role_key",
        "supabase_jwt_secret",
        mode="before",
    )
    @classmethod
    def _empty_to_none(cls, v):
        if isinstance(v, str):
            v = v.strip()
            return v or None
        return v

    @field_validator("supabase_url", "app_base_url")
    @classmethod
    def _strip_trailing_slash(cls, v):
        return v.rstrip("/") if isinstance(v, str) else v

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() in {"production", "prod"}

    @property
    def public_base_url(self) -> str | None:
        """URL pública para canonical/og:url; None si apunta a localhost (desarrollo)."""
        from urllib.parse import urlparse

        host = (urlparse(self.app_base_url).hostname or "").lower()
        if host in {"", "localhost", "127.0.0.1", "0.0.0.0", "::1"}:
            return None
        return self.app_base_url

    @property
    def leads_configured(self) -> bool:
        """URL válida y service_role real (no vacía ni de ejemplo)."""
        return is_valid_supabase_url(self.supabase_url) and not is_placeholder(self.supabase_service_role_key)

    @property
    def auth_configured(self) -> bool:
        """URL válida y anon key real (no vacía ni de ejemplo)."""
        return is_valid_supabase_url(self.supabase_url) and not is_placeholder(self.supabase_anon_key)

    def config_problems(self) -> list[str]:
        """Nombres (nunca valores) de las variables ausentes, de ejemplo o inválidas."""
        problems = []
        if not is_valid_supabase_url(self.supabase_url):
            problems.append("SUPABASE_URL")
        if is_placeholder(self.supabase_anon_key):
            problems.append("SUPABASE_ANON_KEY")
        if is_placeholder(self.supabase_service_role_key):
            problems.append("SUPABASE_SERVICE_ROLE_KEY")
        return problems

    def log_config_warnings(self) -> None:
        problems = self.config_problems()
        if problems:
            log.warning(
                "Supabase no configurado: faltan, son de ejemplo o no son válidas estas variables: %s. "
                "Los endpoints /api/leads y /api/auth/signup devolverán 503.",
                ", ".join(problems),
            )


@lru_cache
def get_settings() -> Settings:
    return Settings()
