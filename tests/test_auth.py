from app.supabase_client import SupabaseError, UpstreamRateLimited, WeakPassword

VALID = {"email": "Ana@Example.com", "password": "una-clave-larga", "name": " Ana ", "consent": True}


def test_signup_valido(client, fake):
    r = client.post("/api/auth/signup", json=VALID)
    assert r.status_code == 200
    assert r.json()["message"] == (
        "Cuenta creada. Revisa tu correo para confirmar tu dirección; "
        "si no lo ves, mira en spam (ningún perro lo tocó)."
    )
    s = fake.signups[0]
    assert s["email"] == "ana@example.com"
    assert s["name"] == "Ana"
    assert s["redirect_to"] == "http://localhost:8000"
    # no se devuelve nada de la cuenta ni la contraseña
    assert "una-clave-larga" not in r.text


def test_signup_sin_nombre(client, fake):
    r = client.post("/api/auth/signup", json={k: v for k, v in VALID.items() if k != "name"})
    assert r.status_code == 200
    assert fake.signups[0]["name"] is None


def test_signup_password_corta_422(client, fake):
    r = client.post("/api/auth/signup", json={**VALID, "password": "corta"})
    assert r.status_code == 422
    assert fake.signups == []


def test_signup_password_larga_422(client):
    assert client.post("/api/auth/signup", json={**VALID, "password": "x" * 73}).status_code == 422


def test_signup_email_invalido_422(client):
    assert client.post("/api/auth/signup", json={**VALID, "email": "nope"}).status_code == 422


def test_signup_sin_consentimiento_422(client):
    assert client.post("/api/auth/signup", json={**VALID, "consent": False}).status_code == 422


def test_422_no_devuelve_la_contrasena(client):
    r = client.post("/api/auth/signup", json={**VALID, "password": "corta"})
    assert "corta" not in r.text


def test_signup_password_debil_upstream_422(client, fake):
    fake.signup_error = WeakPassword()
    assert client.post("/api/auth/signup", json=VALID).status_code == 422


def test_signup_rate_limit_upstream_429(client, fake):
    fake.signup_error = UpstreamRateLimited()
    r = client.post("/api/auth/signup", json=VALID)
    assert r.status_code == 429
    assert r.json()["detail"] == "Demasiados intentos seguidos. Espera un momento y vuelve a intentarlo."


def test_signup_error_upstream_502(client, fake):
    fake.signup_error = SupabaseError("x")
    r = client.post("/api/auth/signup", json=VALID)
    assert r.status_code == 502
    assert r.json()["detail"] == "No pudimos crear tu cuenta. Revisa los datos e inténtalo de nuevo."


def test_signup_503_sin_supabase(unconfigured_client):
    r = unconfigured_client.post("/api/auth/signup", json=VALID)
    assert r.status_code == 503
    assert r.json()["detail"] == "Supabase no configurado"
