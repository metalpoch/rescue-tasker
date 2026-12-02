import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.dependencies import auth_client, leads_client
from app.main import app
from app.rate_limit import limiter
from app.supabase_client import SupabaseClient


class FakeSupabase(SupabaseClient):
    """Sustituye al cliente real: registra llamadas y puede lanzar una excepción."""

    def __init__(self):
        self.leads: list[dict] = []
        self.signups: list[dict] = []
        self.lead_error: Exception | None = None
        self.signup_error: Exception | None = None

    async def insert_lead(self, *, name, email, source):
        if self.lead_error:
            raise self.lead_error
        self.leads.append({"name": name, "email": email, "source": source})

    async def sign_up(self, *, email, password, name, redirect_to):
        if self.signup_error:
            raise self.signup_error
        self.signups.append({"email": email, "password": password, "name": name, "redirect_to": redirect_to})


def make_settings(**kw) -> Settings:
    base = dict(
        supabase_url="https://example.supabase.co",
        supabase_anon_key="anon-fake",
        supabase_service_role_key="service-fake",
        rate_limit_per_minute=100,
    )
    base.update(kw)
    return Settings(_env_file=None, **base)  # ignora cualquier .env real


@pytest.fixture(autouse=True)
def _reset():
    limiter.reset()
    yield
    app.dependency_overrides.clear()
    limiter.reset()


@pytest.fixture
def fake() -> FakeSupabase:
    return FakeSupabase()


@pytest.fixture
def client(fake) -> TestClient:
    """App configurada, con Supabase simulado."""
    app.dependency_overrides[get_settings] = lambda: make_settings()
    app.dependency_overrides[leads_client] = lambda: fake
    app.dependency_overrides[auth_client] = lambda: fake
    return TestClient(app)


@pytest.fixture
def unconfigured_client() -> TestClient:
    """App sin variables de Supabase (sin override de los clientes)."""
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, rate_limit_per_minute=100)
    return TestClient(app)
