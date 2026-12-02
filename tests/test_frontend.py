import re

import pytest

from tests.conftest import make_settings


@pytest.fixture
def html(client):
    r = client.get("/")
    assert r.status_code == 200
    return r.text


def test_h1_unico_con_el_texto_clave(html):
    assert len(re.findall(r"<h1[\s>]", html)) == 1
    h1 = re.search(r"<h1.*?</h1>", html, re.S).group(0)
    text = re.sub(r"<[^>]+>", "", h1)
    assert "Tu perro se la comió." in text and "Nosotros la recuperamos." in text


@pytest.mark.parametrize(
    "texto",
    [
        "Recuperación forense de papel masticado",
        "Reservar mi rescate",
        "Ver el protocolo",
        "Solicitar rescate",
        "Metodología",
        "Tarifas",
        "El equipo",
        "1.204",
        "tareas rescatadas de las fauces",
        "de cumplimiento del SLA de babas",
        "Protocolo de rescate en 3 pasos",
        "Reporta el incidente",
        "Despliegue de rescatistas",
        "Recuperación forense",
        "Por qué confiar en nosotros",
        "SLA de babas",
        "Rescatistas certificados",
        "Cadena de custodia",
        "Tarifas transparentes",
        "Plan Cachorro:",
        "Plan Mordisco:",
        "Plan Corporativo:",
        "Lo que dicen nuestros rescatados",
        "Testimonios ficticios, como todo lo demás.",
        "Entra en la lista de rescate",
        "Enviar solicitud de rescate",
        "Tu nombre, o el de tu perro",
        "nombre@ejemplo.com",
        "Crea tu cuenta de rescatista",
        "Crear mi cuenta",
        "Mínimo 8 caracteres",
        "¿Esto es real?",
        "¿Qué hacen con mis datos?",
        "¿Qué mascotas atienden?",
        "¿Sirve para justificar una entrega ante un profesor?",
        "¿Cuánto cuesta?",
        "Rescatando lo irrecuperable, un mordisco a la vez.",
        "Parodia.",
        "Ningún perro, tarea ni papel fue dañado en la realización de este sitio.",
        "© 2026 Rescatadores de Tareas. Una parodia.",
    ],
)
def test_textos_clave(html, texto):
    assert texto in html


def test_formularios_y_anclas(html):
    for id_ in ["form-lead", "form-signup", "registro", "como-funciona", "precios", "acerca", "testimonios", "faq", "nav-toggle", "nav-menu"]:
        assert f'id="{id_}"' in html, id_
    for href in ["#registro", "#como-funciona", "#precios", "#acerca"]:
        assert f'href="{href}"' in html
    assert 'data-endpoint="/api/leads"' in html
    assert 'data-endpoint="/api/auth/signup"' in html


def test_honeypot_oculto_y_no_enfocable(html):
    m = re.search(r'<input[^>]*name="website"[^>]*>', html)
    assert m and 'tabindex="-1"' in m.group(0) and 'autocomplete="off"' in m.group(0)
    assert re.search(r'aria-hidden="true">\s*<label for="lead-website"', html)


def test_cada_input_tiene_label(html):
    ids = re.findall(r'<input[^>]*\sid="([^"]+)"', html)
    assert ids
    for i in ids:
        assert f'for="{i}"' in html, f"input {i} sin label"


def test_a11y_basica(html):
    assert '<html lang="es">' in html
    assert "<main" in html and "<header" in html and "<footer" in html
    assert 'aria-expanded="false"' in html and 'aria-controls="nav-menu"' in html
    assert len(re.findall(r"<details", html)) == 5
    assert 'aria-live="polite"' in html and 'role="alert"' in html


def test_seo(html):
    assert "<title>Rescatadores de Tareas: el perro se la comió (parodia)</title>" in html
    assert 'name="description" content="Parodia: la startup que rescata tareas devoradas por perros.' in html
    assert 'property="og:title" content="Rescatadores de Tareas — Tu perro se la comió. Nosotros la recuperamos."' in html
    assert 'property="og:description" content="Una parodia deadpan sobre startups, perros y deberes masticados.' in html
    assert 'rel="icon"' in html
    assert "application/ld+json" not in html  # parodia: sin datos estructurados de organización


def test_canonical_solo_con_url_publica(client):
    # APP_BASE_URL por defecto es localhost: no se emite canonical
    assert 'rel="canonical"' not in client.get("/").text


def test_canonical_con_app_base_url_publica():
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.main import app

    app.dependency_overrides[get_settings] = lambda: make_settings(app_base_url="https://rescatadores.example/")
    try:
        t = TestClient(app).get("/").text
    finally:
        app.dependency_overrides.clear()
    assert '<link rel="canonical" href="https://rescatadores.example/">' in t


def test_sin_scripts_ni_estilos_inline_compatibles_con_csp(html):
    # Los únicos <script> sin src permitidos son bloques de datos JSON-LD
    for tag in re.findall(r"<script\b[^>]*>", html):
        assert "src=" in tag or "application/ld+json" in tag, tag
    assert not re.search(r"<style\b", html)
    assert not re.search(r'\sstyle="', html)
    assert not re.search(r"\son(click|load|submit|change|error|input)\s*=", html, re.I)
    assert "/static/js/main.js" in html


def test_sin_secretos_ni_service_role(client):
    textos = [client.get(p).text for p in ["/", "/privacidad", "/terminos", "/static/js/main.js"]]
    junto = "\n".join(textos).lower()
    assert "service_role" not in junto
    assert make_settings().supabase_service_role_key not in junto
    # la portada y el JS no conocen Supabase: el navegador solo habla con /api/*
    assert "supabase" not in (textos[0] + textos[3]).lower()


def test_paginas_legales(client):
    for ruta in ["/privacidad", "/terminos"]:
        r = client.get(ruta)
        assert r.status_code == 200
        assert "Borrador: pendiente de revisión legal." in r.text
        assert 'name="robots" content="noindex"' in r.text
        assert "parodia" in r.text.lower()


def test_privacidad_contenido_sin_inventar_contacto(client):
    t = client.get("/privacidad").text
    assert "[pendiente: correo de contacto]" in t
    assert "Supabase" in t and "Google Fonts" in t and "hash" in t
    main = re.search(r"<main.*?</main>", t, re.S).group(0)
    assert not re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", main)  # ningún correo inventado


def test_terminos_parodia_sin_cobros(client):
    t = client.get("/terminos").text
    assert "parodia" in t.lower() and "ningún cobro" in t


def test_js_estatico_y_endpoints(client):
    js = client.get("/static/js/main.js")
    assert js.status_code == 200
    assert "console." not in js.text  # no se loguean datos personales


def test_fuentes_con_display_swap(html):
    assert "display=swap" in html


def test_testimonios_semantica_y_contenido(html):
    sec = re.search(r'<section id="testimonios".*?</section>', html, re.S).group(0)
    assert sec.count("<figure") == 3
    assert sec.count("<blockquote") == 3
    assert sec.count("<figcaption") == 3
    assert "aria-labelledby=\"testimonios-title\"" in sec
    assert "Testimonios ficticios, como todo lo demás." in sec
    for nombre in ["Don Croquetas Valdivieso", "Dra. Pelusa Mendiolaza-Ladrido", "Capitán Ñoño Salpicón"]:
        assert nombre in sec
    for rol in ["propietario de un beagle con criterio propio", "coleccionista de calcetines desparejados",
                "presidente del Club del Perro Travieso"]:
        assert rol in sec
    # cada <blockquote> está dentro de su <figure> junto a un <figcaption>
    for fig in re.findall(r"<figure.*?</figure>", sec, re.S):
        assert "<blockquote" in fig and "<figcaption" in fig


def test_testimonios_entre_precios_y_registro(html):
    assert html.index('id="precios"') < html.index('id="testimonios"') < html.index('id="registro"')


def test_ilustracion_accesible_y_tarjetas(html):
    assert 'role="img" aria-label="Ilustración de un perro con una tarea mordida"' in html
    for t in ["Mate 3.º:", "recuperada", "Ensayo de historia:", "masticada", "Lectura de biología:",
              "en cuarentena", "SLA de babas:", "cumplido", "SALA DE RECUPERACIÓN · CASO N.º 1.204", "RESCATADA"]:
        assert t in html, t
    assert "motion-reduce:animate-none" in html


def test_nota_de_parodia_visible_en_footer(html):
    foot = re.search(r"<footer.*?</footer>", html, re.S).group(0)
    assert 'role="note"' in foot and "es ficticio" in foot


def test_consentimientos_exactos(html):
    assert "Acepto que se guarden mi nombre y mi correo solo para avisarme de novedades de esta parodia, según la" in html
    assert "Puedo pedir que los borren cuando quiera." in html
    assert "Acepto la" in html and "que se guarden mis datos para gestionar mi cuenta y avisarme de novedades de esta parodia." in html


def test_js_con_los_textos_nuevos(client):
    js = client.get("/static/js/main.js").text
    for t in [
        "Escribe tu nombre para que sepamos cómo llamarte.",
        "Ese correo no parece válido. Revisa que tenga el formato nombre@dominio.com.",
        "Necesitamos tu consentimiento para guardar tus datos; sin él no podemos registrarte.",
        "Demasiados intentos seguidos. Espera un momento y vuelve a intentarlo.",
        "El servicio no está disponible por ahora. Inténtalo más tarde; tus datos no se guardaron.",
        "¡Recibido! Guardamos tu nombre y tu correo solo para avisarte de novedades de esta parodia. Ningún perro fue consultado.",
        "Este correo ya está en la lista. Nuestros rescatistas ya lo olfatearon; no hace falta repetir.",
        "Cuenta creada. Revisa tu correo para confirmar tu dirección; si no lo ves, mira en spam (ningún perro lo tocó).",
        "No pudimos crear tu cuenta. Revisa los datos e inténtalo de nuevo.",
        "La contraseña debe tener al menos 8 caracteres.",
        "Algo falló de nuestro lado y no pudimos guardar tus datos. Inténtalo de nuevo en unos minutos.",
    ]:
        assert t in js, t
