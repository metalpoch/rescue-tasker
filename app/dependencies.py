from fastapi import Depends, HTTPException

from app.config import Settings, get_settings
from app.supabase_client import SupabaseClient

NOT_CONFIGURED = "Supabase no configurado"


def leads_client(settings: Settings = Depends(get_settings)) -> SupabaseClient:
    if not settings.leads_configured:
        raise HTTPException(status_code=503, detail=NOT_CONFIGURED)
    return SupabaseClient(settings.supabase_url, service_role_key=settings.supabase_service_role_key)


def auth_client(settings: Settings = Depends(get_settings)) -> SupabaseClient:
    if not settings.auth_configured:
        raise HTTPException(status_code=503, detail=NOT_CONFIGURED)
    return SupabaseClient(settings.supabase_url, anon_key=settings.supabase_anon_key)
