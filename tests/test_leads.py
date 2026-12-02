from app.supabase_client import DuplicateLead, LeadsTableMissing, SupabaseError

VALID = {"name": "  Ana  ", "email": "Ana@Example.com", "consent": True}


def test_lead_valido(client, fake):
    r = client.post("/api/leads", json=VALID)
    assert r.status_code == 200
    assert r.json()["ok"] is True
    assert r.json()["message"].startswith("¡Recibido! Guardamos tu nombre y tu correo")
    assert "Ningún perro fue consultado." in r.json()["message"]
    assert fake.leads == [{"name": "Ana", "email": "ana@example.com", "source": None}]


def test_lead_con_source(client, fake):
    r = client.post("/api/leads", json={**VALID, "source": "hero-cta"})
    assert r.status_code == 200
    assert fake.leads[0]["source"] == "hero-cta"


def test_lead_duplicado_409(client, fake):
    fake.lead_error = DuplicateLead()
    r = client.post("/api/leads", json=VALID)
    assert r.status_code == 409
    assert r.json()["detail"] == "Este correo ya está en la lista. Nuestros rescatistas ya lo olfatearon; no hace falta repetir."


def test_lead_error_upstream_502(client, fake):
    fake.lead_error = SupabaseError("x")
    r = client.post("/api/leads", json=VALID)
    assert r.status_code == 502
    assert r.json()["detail"] == "Algo falló de nuestro lado y no pudimos guardar tus datos. Inténtalo de nuevo en unos minutos."


def test_consentimiento_falso_422(client, fake):
    r = client.post("/api/leads", json={**VALID, "consent": False})
    assert r.status_code == 422
    assert fake.leads == []


def test_consentimiento_ausente_422(client):
    r = client.post("/api/leads", json={"name": "Ana", "email": "a@example.com"})
    assert r.status_code == 422


def test_honeypot_responde_200_sin_guardar(client, fake):
    r = client.post("/api/leads", json={**VALID, "website": "http://spam.example"})
    assert r.status_code == 200
    assert fake.leads == []


def test_honeypot_vacio_guarda(client, fake):
    r = client.post("/api/leads", json={**VALID, "website": ""})
    assert r.status_code == 200
    assert len(fake.leads) == 1


def test_email_invalido_422(client, fake):
    r = client.post("/api/leads", json={**VALID, "email": "no-es-un-email"})
    assert r.status_code == 422
    assert r.json()["errors"][0]["field"] == "email"
    assert r.json()["errors"][0]["message"] == "Ese correo no parece válido. Revisa que tenga el formato nombre@dominio.com."
    assert fake.leads == []


def test_email_demasiado_largo_422(client):
    email = "a" * 250 + "@example.com"
    assert client.post("/api/leads", json={**VALID, "email": email}).status_code == 422


def test_nombre_vacio_mensaje_en_espanol(client):
    r = client.post("/api/leads", json={**VALID, "name": "   "})
    assert r.json()["errors"][0] == {"field": "name", "message": "Escribe tu nombre para que sepamos cómo llamarte."}


def test_consentimiento_falso_mensaje(client):
    r = client.post("/api/leads", json={**VALID, "consent": False})
    assert r.json()["errors"][0] == {
        "field": "consent",
        "message": "Necesitamos tu consentimiento para guardar tus datos; sin él no podemos registrarte.",
    }


def test_nombre_vacio_o_largo_422(client):
    assert client.post("/api/leads", json={**VALID, "name": "   "}).status_code == 422
    assert client.post("/api/leads", json={**VALID, "name": "x" * 101}).status_code == 422


def test_422_no_devuelve_el_valor_enviado(client):
    r = client.post("/api/leads", json={**VALID, "email": "secreto-raro"})
    assert "secreto-raro" not in r.text


def test_503_sin_supabase(unconfigured_client):
    r = unconfigured_client.post("/api/leads", json=VALID)
    assert r.status_code == 503
    assert r.json()["detail"] == "Supabase no configurado"


def test_rate_limit(fake):
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.dependencies import leads_client
    from app.main import app
    from tests.conftest import make_settings

    app.dependency_overrides[get_settings] = lambda: make_settings(rate_limit_per_minute=3)
    app.dependency_overrides[leads_client] = lambda: fake
    c = TestClient(app)
    codes = [c.post("/api/leads", json=VALID).status_code for _ in range(5)]
    assert codes == [200, 200, 200, 429, 429]
    r = c.post("/api/leads", json=VALID)
    assert int(r.headers["Retry-After"]) >= 1
    assert r.json()["detail"] == "Demasiados intentos seguidos. Espera un momento y vuelve a intentarlo."


def test_tabla_leads_ausente_503_generico(client, fake):
    fake.lead_error = LeadsTableMissing()
    r = client.post("/api/leads", json=VALID)
    assert r.status_code == 503
    assert r.json()["detail"] == "El servicio no está disponible por ahora. Inténtalo más tarde; tus datos no se guardaron."
    assert "PGRST" not in r.text and "leads" not in r.json()["detail"].lower()
