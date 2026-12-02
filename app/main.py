"""Landing «Rescatadores de Tareas»: FastAPI + Jinja2 + Supabase."""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import Settings, get_settings
from app.routes import auth, leads

BASE_DIR = Path(__file__).resolve().parent

CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com; "
    "img-src 'self' data:; "
    "connect-src 'self'; "
    "base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
)

settings = get_settings()

@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.log_config_warnings()  # solo nombres de variables, nunca valores
    yield


app = FastAPI(title="Rescatadores de Tareas", version="0.1.0", lifespan=lifespan)
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def static_v(path: str) -> int:
    """mtime del estático: cache-busting (?v=) para CSS/JS tras cada cambio."""
    try:
        return int((BASE_DIR / "static" / path).stat().st_mtime)
    except OSError:
        return 0


templates.env.globals["static_v"] = static_v

# La web y la API comparten origen; CORS solo admite APP_BASE_URL.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.app_base_url],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    h = response.headers
    h.setdefault("X-Content-Type-Options", "nosniff")
    h.setdefault("X-Frame-Options", "DENY")
    h.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    h.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    # La documentación interactiva (/docs) carga recursos externos: CSP solo al resto.
    if not request.url.path.startswith(("/docs", "/redoc", "/openapi.json")):
        h.setdefault("Content-Security-Policy", CSP)
    if get_settings().is_production:
        h.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


_MESSAGES = {
    "missing": "Este campo es obligatorio.",
    "string_too_short": "El valor es demasiado corto.",
    "string_too_long": "El valor es demasiado largo.",
    "string_pattern_mismatch": "El formato no es válido.",
    "bool_parsing": "Valor no válido.",
    "bool_type": "Valor no válido.",
}


def _spanish(error: dict) -> str:
    field = str(error["loc"][-1]) if error["loc"] else ""
    if field == "email" and error["type"] in {"value_error", "string_type"}:
        return "Ese correo no parece válido. Revisa que tenga el formato nombre@dominio.com."
    if field == "name" and error["type"] in {"string_too_short", "missing", "string_type"}:
        return "Escribe tu nombre para que sepamos cómo llamarte."
    if field == "email" and error["type"] == "string_too_long":
        return "El correo es demasiado largo."
    if field == "password" and error["type"] == "string_too_short":
        return "La contraseña debe tener al menos 8 caracteres."
    if field == "password" and error["type"] == "string_too_long":
        return "La contraseña no puede superar los 72 caracteres."
    if error["type"] == "value_error":  # mensajes propios (p. ej. consentimiento)
        return str(error.get("msg", "")).removeprefix("Value error, ")
    return _MESSAGES.get(error["type"], "Valor no válido.")


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    """422 sin eco del valor enviado (podría ser una contraseña)."""
    errors = [
        {"field": ".".join(str(p) for p in e["loc"][1:]) or None, "message": _spanish(e)}
        for e in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={"detail": "Revisa los datos del formulario.", "errors": errors},
    )


app.include_router(leads.router)
app.include_router(auth.router)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


def _page(request: Request, template: str, path: str, settings: Settings):
    return templates.TemplateResponse(
        request,
        template,
        {"public_base_url": settings.public_base_url, "canonical_path": path},
    )


@app.get("/", include_in_schema=False)
async def index(request: Request, settings: Settings = Depends(get_settings)):
    return _page(request, "index.html", "/", settings)


@app.get("/privacidad", include_in_schema=False)
async def privacidad(request: Request, settings: Settings = Depends(get_settings)):
    return _page(request, "privacidad.html", "/privacidad", settings)


@app.get("/terminos", include_in_schema=False)
async def terminos(request: Request, settings: Settings = Depends(get_settings)):
    return _page(request, "terminos.html", "/terminos", settings)


@app.get("/health", tags=["meta"])
async def health():
    return {"status": "ok"}
