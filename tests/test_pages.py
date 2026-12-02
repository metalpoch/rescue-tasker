def test_index_200(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert '<html lang="es">' in r.text


def test_health_200(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_cabeceras_de_seguridad(client):
    h = client.get("/").headers
    assert h["x-content-type-options"] == "nosniff"
    assert h["x-frame-options"] == "DENY"
    assert "frame-ancestors 'none'" in h["content-security-policy"]


def test_css_estatico(client):
    assert client.get("/static/css/styles.css").status_code == 200


def test_no_se_expone_service_role(client):
    from tests.conftest import make_settings

    body = client.get("/").text + client.get("/static/css/styles.css").text
    assert make_settings().supabase_service_role_key not in body
