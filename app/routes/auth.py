from fastapi import APIRouter, Depends, HTTPException

from app.config import Settings, get_settings
from app.dependencies import auth_client
from app.rate_limit import rate_limit
from app.schemas import MessageOut, SignupIn
from app.supabase_client import (
    InvalidEmail,
    SupabaseClient,
    SupabaseError,
    UpstreamRateLimited,
    WeakPassword,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])

# Mismo mensaje exista o no la cuenta (anti-enumeración).
OK_MESSAGE = (
    "Cuenta creada. Revisa tu correo para confirmar tu dirección; "
    "si no lo ves, mira en spam (ningún perro lo tocó)."
)


@router.post(
    "/signup",
    response_model=MessageOut,
    summary="Crear cuenta (Supabase Auth)",
    responses={
        422: {"description": "Datos no válidos"},
        429: {"description": "Demasiados intentos"},
        502: {"description": "Error al hablar con Supabase"},
        503: {"description": "Supabase no configurado"},
    },
)
async def signup(
    payload: SignupIn,
    _: None = Depends(rate_limit("signup")),
    client: SupabaseClient = Depends(auth_client),
    settings: Settings = Depends(get_settings),
) -> MessageOut:
    try:
        await client.sign_up(
            email=str(payload.email),
            password=payload.password,
            name=payload.name or None,
            redirect_to=settings.app_base_url,
        )
    except WeakPassword:
        raise HTTPException(status_code=422, detail="La contraseña es demasiado débil. Prueba con una más larga o variada.")
    except InvalidEmail:
        raise HTTPException(status_code=422, detail="Ese correo no parece válido. Revisa que tenga el formato nombre@dominio.com.")
    except UpstreamRateLimited:
        raise HTTPException(status_code=429, detail="Demasiados intentos seguidos. Espera un momento y vuelve a intentarlo.")
    except SupabaseError:
        raise HTTPException(status_code=502, detail="No pudimos crear tu cuenta. Revisa los datos e inténtalo de nuevo.")
    return MessageOut(message=OK_MESSAGE)
