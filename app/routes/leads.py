from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import leads_client
from app.rate_limit import rate_limit
from app.schemas import LeadIn, MessageOut
from app.supabase_client import DuplicateLead, LeadsTableMissing, SupabaseClient, SupabaseError

router = APIRouter(prefix="/api", tags=["leads"])

OK_MESSAGE = (
    "¡Recibido! Guardamos tu nombre y tu correo solo para avisarte de novedades de esta parodia. "
    "Ningún perro fue consultado."
)


@router.post(
    "/leads",
    response_model=MessageOut,
    summary="Registrar un lead",
    responses={
        409: {"description": "El correo ya está registrado"},
        422: {"description": "Datos no válidos"},
        429: {"description": "Demasiados intentos"},
        502: {"description": "Error al hablar con Supabase"},
        503: {"description": "Supabase no configurado o tabla leads sin crear"},
    },
)
async def create_lead(
    payload: LeadIn,
    _: None = Depends(rate_limit("leads")),
    client: SupabaseClient = Depends(leads_client),
) -> MessageOut:
    # Honeypot: un bot lo rellena. Respondemos igual que un éxito, sin guardar.
    if payload.website:
        return MessageOut(message=OK_MESSAGE)
    try:
        await client.insert_lead(name=payload.name, email=str(payload.email), source=payload.source)
    except DuplicateLead:
        raise HTTPException(status_code=409, detail="Este correo ya está en la lista. Nuestros rescatistas ya lo olfatearon; no hace falta repetir.")
    except LeadsTableMissing:
        raise HTTPException(status_code=503, detail="El servicio no está disponible por ahora. Inténtalo más tarde; tus datos no se guardaron.")
    except SupabaseError:
        raise HTTPException(status_code=502, detail="Algo falló de nuestro lado y no pudimos guardar tus datos. Inténtalo de nuevo en unos minutos.")
    return MessageOut(message=OK_MESSAGE)
