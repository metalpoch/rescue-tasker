"""Detección de valores ficticios: nunca se llama a Supabase con datos de ejemplo."""
import logging
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings, is_placeholder, is_valid_supabase_url
from app.main import app

ROOT = Path(__file__).resolve().parent.parent

# Formato NUEVO de Supabase (valores inventados, bien formados)
GOOD_URL = "https://abcdefghij.supabase.co"
GOOD_ANON = "sb_publishable_AbCdEf123456_inventada"
GOOD_SERVICE = "sb_secret_AbCdEf123456_inventada"


def make(**kw) -> Settings:
    base = dict(supabase_url=GOOD_URL, supabase_anon_key=GOOD_ANON, supabase_service_role_key=GOOD_SERVICE)
    base.update(kw)
    return Settings(_env_file=None, **base)


@pytest.fixture
def example_env_settings(monkeypatch) -> Settings:
    """Settings cargados desde .env.example (nunca desde .env)."""
    for name in ("SUPABASE_URL", "SUPABASE_ANON_KEY", "SUPABASE_SERVICE_ROLE_KEY"):
        monkeypatch.delenv(name, raising=False)
    return Settings(_env_file=ROOT / ".env.example")


def test_env_example_no_cuenta_como_configurado(example_env_settings):
    s = example_env_settings
    assert s.supabase_url and s.supabase_anon_key and s.supabase_service_role_key  # no están vacíos...
    assert not s.leads_configured and not s.auth_configured  # ...pero son ficticios
    assert s.config_problems() == ["SUPABASE_URL", "SUPABASE_ANON_KEY", "SUPABASE_SERVICE_ROLE_KEY"]


def test_formato_nuevo_de_claves_es_valido():
    s = make()
    assert s.leads_configured and s.auth_configured
    assert s.config_problems() == []


def test_leads_y_auth_son_independientes():
    assert make(supabase_anon_key=None).leads_configured
    assert not make(supabase_anon_key=None).auth_configured
    assert make(supabase_service_role_key=None).auth_configured
    assert not make(supabase_service_role_key=None).leads_configured


@pytest.mark.parametrize(
    "url",
    [
        None,
        "",
        "https://xxxxxxxxxxxxxxxxxxxx.supabase.co",
        "https://xxxxxxxx.supabase.co",
        "http://abcdefghij.supabase.co",  # sin https
        "https://abcdefghij.example.com",  # otro dominio
        "https://supabase.co.evil.com",
        "https://.supabase.co",
        "ejemplo.supabase.co",
        "<tu-url>",
        "your-project-url",
        "not a url",
    ],
)
def test_urls_invalidas_o_ficticias(url):
    assert not is_valid_supabase_url(url)
    assert not make(supabase_url=url).leads_configured
    assert not make(supabase_url=url).auth_configured


@pytest.mark.parametrize(
    "url",
    [GOOD_URL, "https://zzyyxxwwvv.supabase.co", "http://127.0.0.1:54321", "http://localhost:54321", "https://localhost:54321"],
)
def test_urls_validas(url):
    assert is_valid_supabase_url(url)


@pytest.mark.parametrize(
    "value",
    [None, "", "   ", "eyJ-ejemplo-anon-key-ficticia", "EYJ-EJEMPLO-x", "ejemplo-clave", "your-anon-key", "changeme",
     "<pega-aqui-la-clave>", "replace-me"],
)
def test_claves_ficticias(value):
    assert is_placeholder(value)
    assert not make(supabase_anon_key=value).auth_configured
    assert not make(supabase_service_role_key=value).leads_configured


@pytest.mark.parametrize(
    "value",
    [GOOD_ANON, GOOD_SERVICE, "sb_publishable_xxx", "sb_secret_xxx", "eyJhbGciOiJIUzI1NiJ9.inventado.firma"],
)
def test_claves_reales_no_son_ficticias(value):
    assert not is_placeholder(value)


def test_endpoints_503_con_valores_del_ejemplo(example_env_settings):
    app.dependency_overrides[get_settings] = lambda: example_env_settings
    try:
        c = TestClient(app)
        r1 = c.post("/api/leads", json={"name": "Ana", "email": "a@example.com", "consent": True})
        r2 = c.post("/api/auth/signup", json={"email": "a@example.com", "password": "clave-larga-1", "consent": True})
    finally:
        app.dependency_overrides.clear()
    assert r1.status_code == 503 and r1.json()["detail"] == "Supabase no configurado"
    assert r2.status_code == 503 and r2.json()["detail"] == "Supabase no configurado"


def test_dependencias_no_lanzan_503_con_formato_nuevo():
    from app.dependencies import auth_client, leads_client

    assert leads_client(make()) is not None
    assert auth_client(make()) is not None


def test_aviso_de_arranque_solo_nombres_de_variables(example_env_settings, caplog):
    with caplog.at_level(logging.WARNING, logger="app.config"):
        example_env_settings.log_config_warnings()
    text = caplog.text
    for name in ("SUPABASE_URL", "SUPABASE_ANON_KEY", "SUPABASE_SERVICE_ROLE_KEY"):
        assert name in text
    # ningún valor (ni del ejemplo) aparece en el log
    assert "eyJ-ejemplo" not in text and "xxxxxxxx" not in text and ".supabase.co" not in text


def test_sin_aviso_si_todo_esta_bien(caplog):
    with caplog.at_level(logging.WARNING, logger="app.config"):
        make().log_config_warnings()
    assert caplog.text == ""
