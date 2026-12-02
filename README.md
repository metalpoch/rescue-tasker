# Rescatadores de Tareas

Landing + API. Stack: **FastAPI** (Python) · **Supabase** (Postgres + Auth) · **Jinja2 + Tailwind CSS + JS vanilla**, todo servido por FastAPI.

## Arranque rápido

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env            # y rellena los valores reales de Supabase
npm install                     # solo para compilar Tailwind
npm run build:css               # genera app/static/css/styles.css (ya viene compilado)
uvicorn app.main:app --reload --port 8000
```

- Web: http://localhost:8000 · Salud: `/health` · Docs de la API: `/docs`
- Sin variables de Supabase la web arranca igualmente; `POST /api/leads` y `POST /api/auth/signup` responden **503 "Supabase no configurado"**.
- Durante el diseño: `npm run watch:css`.

## Endpoints

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/api/leads` | `{name, email, consent: true, website?: "", source?}` → guarda el lead (409 si el correo ya existe; `website` es un honeypot) |
| POST | `/api/auth/signup` | `{email, password (8–72), name?, consent: true}` → crea cuenta; siempre "Revisa tu correo para confirmar tu cuenta." |

Límite en memoria por IP: `RATE_LIMIT_PER_MINUTE` (por defecto 5) en estos dos endpoints.

## Base de datos (Supabase)

La migración `supabase/migrations/20261201200000_create_leads.sql` crea `public.leads` con RLS activada y **sin políticas** para `anon`/`authenticated`; solo el backend escribe con `service_role`.

**No está aplicada a ningún proyecto.** Para aplicarla, cualquiera de estas dos vías:

1. Dashboard de Supabase → SQL Editor → pega el contenido del archivo → Run.
2. CLI (con `SUPABASE_PROJECT_REF` y `SUPABASE_DB_PASSWORD`):
   ```bash
   npx supabase login
   npx supabase link --project-ref "$SUPABASE_PROJECT_REF"
   npx supabase db push
   ```

Después, en Authentication → URL Configuration añade `APP_BASE_URL` a *Redirect URLs*, y revisa que la confirmación por correo esté activada (Authentication → Providers → Email).

## Pruebas

```bash
pytest
```

Usan un cliente de Supabase simulado y no tocan la red ni tu `.env`.

## Seguridad

- `SUPABASE_SERVICE_ROLE_KEY` solo se lee en el servidor; nunca se renderiza en plantillas ni se envía al navegador.
- No se registran emails, nombres ni contraseñas.
- Cabeceras de seguridad y CSP (`script-src 'self'`: el JS va en `app/static/js/`, sin scripts inline).
