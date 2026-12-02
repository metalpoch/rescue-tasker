"""El cliente real contra un transporte httpx simulado (sin red)."""
import json

import httpx
import pytest

from app.supabase_client import (
    DuplicateLead,
    LeadsTableMissing,
    SupabaseClient,
    SupabaseError,
    UpstreamRateLimited,
    WeakPassword,
)

URL = "https://example.supabase.co"


def client_with(handler, **kw):
    return SupabaseClient(URL, anon_key="anon-fake", service_role_key="service-fake",
                          transport=httpx.MockTransport(handler), **kw)


async def test_insert_lead_envia_service_role_y_payload():
    seen = {}

    def handler(request: httpx.Request):
        seen["url"] = str(request.url)
        seen["headers"] = request.headers
        seen["body"] = json.loads(request.content)
        return httpx.Response(201)

    await client_with(handler).insert_lead(name="Ana", email="a@example.com", source=None)
    assert seen["url"] == f"{URL}/rest/v1/leads"
    assert seen["headers"]["apikey"] == "service-fake"
    assert seen["headers"]["authorization"] == "Bearer service-fake"
    assert seen["body"]["consent"] is True
    assert seen["body"]["email"] == "a@example.com"
    assert seen["body"]["source"] == "landing"
    assert seen["body"]["consent_at"]


async def test_insert_lead_duplicado():
    c = client_with(lambda r: httpx.Response(409, json={"code": "23505"}))
    with pytest.raises(DuplicateLead):
        await c.insert_lead(name="Ana", email="a@example.com", source=None)


async def test_insert_lead_error_5xx():
    c = client_with(lambda r: httpx.Response(500, json={}))
    with pytest.raises(SupabaseError):
        await c.insert_lead(name="Ana", email="a@example.com", source=None)


async def test_insert_lead_error_de_red():
    def handler(request):
        raise httpx.ConnectError("boom")

    with pytest.raises(SupabaseError):
        await client_with(handler).insert_lead(name="Ana", email="a@example.com", source=None)


async def test_signup_usa_anon_y_metadata():
    seen = {}

    def handler(request: httpx.Request):
        seen["headers"] = request.headers
        seen["body"] = json.loads(request.content)
        seen["url"] = str(request.url)
        return httpx.Response(200, json={"id": "x"})

    await client_with(handler).sign_up(email="a@example.com", password="clave-larga", name="Ana",
                                       redirect_to="http://localhost:8000")
    assert seen["url"].startswith(f"{URL}/auth/v1/signup")
    assert seen["headers"]["apikey"] == "anon-fake"
    assert "service-fake" not in str(seen["headers"])
    assert seen["body"]["data"]["name"] == "Ana"


async def test_signup_usuario_existente_no_revela_nada():
    c = client_with(lambda r: httpx.Response(422, json={"error_code": "user_already_exists"}))
    assert await c.sign_up(email="a@example.com", password="clave-larga", name=None, redirect_to="x") is None


async def test_signup_weak_password():
    c = client_with(lambda r: httpx.Response(422, json={"error_code": "weak_password"}))
    with pytest.raises(WeakPassword):
        await c.sign_up(email="a@example.com", password="clave-larga", name=None, redirect_to="x")


async def test_signup_429():
    c = client_with(lambda r: httpx.Response(429, json={"error_code": "over_email_send_rate_limit"}))
    with pytest.raises(UpstreamRateLimited):
        await c.sign_up(email="a@example.com", password="clave-larga", name=None, redirect_to="x")


@pytest.mark.parametrize("code", ["PGRST205", "42P01"])
async def test_insert_lead_tabla_ausente_avisa_sin_pii(code, caplog):
    body = {"code": code, "message": "Could not find the table 'public.leads' in the schema cache"}
    c = client_with(lambda r: httpx.Response(404, json=body))
    with caplog.at_level("ERROR", logger="app.supabase"):
        with pytest.raises(LeadsTableMissing):
            await c.insert_lead(name="Ana Secreta", email="secreta@example.com", source=None)
    assert "tabla public.leads no encontrada: aplica la migración" in caplog.text
    assert "secreta" not in caplog.text.lower()


async def test_insert_lead_404_otro_codigo_sigue_siendo_502():
    c = client_with(lambda r: httpx.Response(404, json={"code": "PGRST999"}))
    with pytest.raises(SupabaseError):
        await c.insert_lead(name="Ana", email="a@example.com", source=None)
