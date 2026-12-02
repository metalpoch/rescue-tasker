"""Cliente mínimo de Supabase sobre httpx (PostgREST + GoTrue).

- Leads: PostgREST con la clave service_role (SOLO servidor, salta RLS).
- Signup: GoTrue con la clave anon.

No se registran emails, nombres, contraseñas ni claves en logs.
"""
import logging
from datetime import datetime, timezone

import httpx

log = logging.getLogger("app.supabase")
logging.getLogger("httpx").setLevel(logging.WARNING)  # evita loguear URLs/peticiones


class SupabaseError(Exception):
    """Fallo inesperado de Supabase o de red (→ 502)."""


class DuplicateLead(Exception):
    """El email ya existe en `leads` (→ 409)."""


class LeadsTableMissing(Exception):
    """PostgREST no encuentra public.leads: falta aplicar la migración (→ 503)."""


class WeakPassword(Exception):
    """GoTrue rechazó la contraseña (→ 422)."""


class InvalidEmail(Exception):
    """GoTrue rechazó el email (→ 422)."""


class UpstreamRateLimited(Exception):
    """Supabase limitó la petición (→ 429)."""


class SupabaseClient:
    def __init__(
        self,
        url: str,
        anon_key: str | None = None,
        service_role_key: str | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        timeout: float = 10.0,
    ) -> None:
        self._url = url.rstrip("/")
        self._anon_key = anon_key
        self._service_key = service_role_key
        self._transport = transport
        self._timeout = timeout

    async def _post(self, path: str, *, headers: dict, json: dict, params: dict | None = None) -> httpx.Response:
        try:
            async with httpx.AsyncClient(transport=self._transport, timeout=self._timeout) as client:
                return await client.post(f"{self._url}{path}", headers=headers, json=json, params=params)
        except httpx.HTTPError as exc:
            log.error("Error de red con Supabase: %s", type(exc).__name__)
            raise SupabaseError("network") from exc

    @staticmethod
    def _error_code(resp: httpx.Response) -> str:
        try:
            body = resp.json()
        except ValueError:
            return ""
        if isinstance(body, dict):
            return str(body.get("error_code") or body.get("code") or "")
        return ""

    async def insert_lead(self, *, name: str, email: str, source: str | None) -> None:
        """Inserta un lead. Lanza DuplicateLead si el email ya existe."""
        if not self._service_key:
            raise SupabaseError("service_role no configurada")
        now = datetime.now(timezone.utc).isoformat()
        resp = await self._post(
            "/rest/v1/leads",
            headers={
                "apikey": self._service_key,
                "Authorization": f"Bearer {self._service_key}",
                "Content-Type": "application/json",
                "Prefer": "return=minimal",
            },
            json={
                "name": name,
                "email": email,
                "consent": True,
                "consent_at": now,
                "source": source or "landing",
            },
        )
        if resp.status_code in (200, 201, 204):
            return
        if resp.status_code == 409 or self._error_code(resp) == "23505":
            raise DuplicateLead()
        if resp.status_code == 404 and self._error_code(resp) in {"PGRST205", "42P01"}:
            log.error(
                "tabla public.leads no encontrada: aplica la migración "
                "supabase/migrations/20261201200000_create_leads.sql (ver README)"
            )
            raise LeadsTableMissing()
        log.error("PostgREST devolvió %s al insertar lead (code=%s)", resp.status_code, self._error_code(resp))
        raise SupabaseError(f"postgrest {resp.status_code}")

    async def sign_up(self, *, email: str, password: str, name: str | None, redirect_to: str) -> None:
        """Crea el usuario en Supabase Auth.

        Si el email ya existía, termina igual que un alta correcta
        (anti-enumeración). No devuelve tokens ni datos del usuario.
        """
        if not self._anon_key:
            raise SupabaseError("anon key no configurada")
        data: dict = {"consent": True}
        if name:
            data["name"] = name
        resp = await self._post(
            "/auth/v1/signup",
            headers={
                "apikey": self._anon_key,
                "Authorization": f"Bearer {self._anon_key}",
                "Content-Type": "application/json",
            },
            params={"redirect_to": redirect_to},
            json={"email": email, "password": password, "data": data},
        )
        if resp.status_code in (200, 201):
            return
        code = self._error_code(resp)
        if code == "user_already_exists":
            return
        if code == "weak_password":
            raise WeakPassword()
        if code in {"email_address_invalid", "validation_failed"} and resp.status_code == 422:
            raise InvalidEmail()
        if resp.status_code == 429 or code in {"over_email_send_rate_limit", "over_request_rate_limit"}:
            raise UpstreamRateLimited()
        log.error("GoTrue devolvió %s en signup (code=%s)", resp.status_code, code)
        raise SupabaseError(f"gotrue {resp.status_code}")
