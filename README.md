# N.O.I.R. 2.0

A cloud-first, multi-user personal AI assistant designed for independent mobile and desktop clients.

## Architecture principles
- One centrally managed backend; end users never configure provider API keys.
- Provider secrets remain in server-side environment variables or a secrets manager.
- Every account has a separate user identity. Future user-owned tables must carry a user foreign key and every query must be scoped to the authenticated user.
- Mobile-first PWA is the target client; native wrappers may be added without moving secrets onto devices.
- Integrations must report their real availability and permissions. Never show mock data as live data.

## Implemented so far

### Backend foundation
- FastAPI application and liveness endpoint.
- Validated environment settings; production mode rejects the development secret and SQLite.
- Server-side Gemini, ElevenLabs, and Google OAuth configuration presence checks (no secret values returned).
- Gemini chat endpoint using the owner-configured server-side key.
- User-approved memory CRUD, private to each account, supplied as context to chat.
- Responsive React/Vite PWA client with account screens, chat history, memory controls, and an offline app-shell fallback.
- SQLAlchemy database foundation and initial Alembic migration for accounts.
- Account registration and login.
- Argon2 password hashing.
- Short-lived signed bearer access tokens.
- Authenticated `GET /api/user/me`.
- Authentication regression tests and GitHub Actions test workflow.

### API endpoints
- `GET /health` — liveness only.
- `GET /api/status` — configured/not-configured indicators only.
- `POST /api/user/register` — create an account (password must be at least 12 characters).
- `POST /api/user/login` — issue a short-lived access token.
- `GET /api/user/me` — authenticated account profile.
- `POST /api/user/logout` — client-side token discard for this stateless-token milestone.
- `GET/POST /api/conversations` and message routes — account-scoped conversation history.
- `GET/POST/PATCH/DELETE /api/memory` — inspect, create, edit, and delete user-approved memory notes.
- `POST /api/chat` — send a message through the centrally configured Gemini API and persist both sides of the exchange.
- `POST /api/voice/speech` — authenticated ElevenLabs audio streaming proxy; the browser can play the returned audio. Speech recognition and wake-word listening are not included yet.

## Not implemented yet
- Server-side token revocation, refresh-token rotation, password reset, email verification, and production rate limiting.
- Streaming Gemini responses (current endpoint returns a completed response).
- ElevenLabs voice, speech recognition, Google OAuth, Calendar, YouTube, and morning briefing integrations.
- HttpOnly cookie/refresh-token sessions; current client keeps a short-lived access token in sessionStorage.
- Automated memory extraction; current memory is explicitly user-saved only.
- ElevenLabs voice streaming, speech recognition, and interruption handling.
- Per-user Google OAuth, Calendar, YouTube Data/Analytics, and briefing scheduler.
- Responsive PWA frontend, orb/visualizer, offline fallback, and install experience.
- Production hosting, managed PostgreSQL provisioning, monitoring, and end-to-end deployment tests.

Do not treat an API route or configuration flag as proof that an external integration works. Provider connectivity and end-to-end tests remain outstanding.

## Local development
1. Copy `.env.example` to `.env`.
2. Set a unique `NOIR_SECRET_KEY` (at least 40 characters is recommended).
3. Install dependencies: `pip install -r backend/requirements.txt`.
4. Apply schema migrations: `alembic upgrade head`.
5. Run: `uvicorn backend.app:app --reload`.
6. Open `/docs` in development mode.

Run tests with `pytest -q`.

## Production requirements
- Set `APP_ENV=production`.
- Use a strong random `NOIR_SECRET_KEY` and managed PostgreSQL `DATABASE_URL`.
- Configure exact HTTPS frontend origins in `CORS_ORIGINS`.
- Configure provider credentials only in the hosting platform's server-side secret manager.
- Run Alembic migrations as a deployment step.
- Terminate TLS at a trusted hosting platform and configure monitoring, backups, and rate limiting.

No production deployment or external provider connection is claimed yet. Free tiers have quotas and may sleep, throttle, or change; continuous availability and unlimited AI usage are not guaranteed.

## Security
Never commit real API keys, OAuth secrets, access/refresh tokens, database credentials, or production user data. Report vulnerabilities privately to the repository owner.

## Vercel multi-service deployment

The repository includes a root `vercel.json` with two services:
- `backend`: FastAPI, loaded from `backend.app:app` with the repository root as its service root so the existing `backend.*` package imports remain valid.
- `frontend`: Vite app rooted at `frontend/`.
- Public rewrites send `/api/*` and `/health` to FastAPI; all other paths go to the frontend. Rewrites preserve the original path, matching the existing FastAPI `/api/...` routes.
- No private service binding is configured: the Vite frontend is a static browser app and calls the backend over the shared public origin. Vercel service bindings are for server-side runtime-to-runtime calls, not browser code or Vite build-time variables.

The root `requirements.txt` includes `backend/requirements.txt` for the Python service build.

### Required Vercel project setup

1. Import this repository into Vercel with the project root set to the repository root (not `frontend/`).
2. In Project Settings → Build and Deployment, select **Services** as the project framework. Vercel requires both this project setting and the `services` key in `vercel.json`.
3. Configure production environment variables before expecting the API to work:
   - `APP_ENV=production`
   - `NOIR_SECRET_KEY`: a unique random secret of at least 40 characters
   - `DATABASE_URL`: a persistent managed PostgreSQL connection string
   - `CORS_ORIGINS`: the exact HTTPS origin for the deployed app
   - `GEMINI_API_KEY` and `GEMINI_MODEL` for AI chat
   - `ELEVENLABS_API_KEY` and `ELEVENLABS_VOICE_ID` for voice output
   - Google OAuth variables only when Google sign-in/integrations are implemented and configured
4. Apply the Alembic migrations to the managed PostgreSQL database before using account or memory endpoints.
5. Verify `/health`, account registration/login, `/api/chat`, and `/api/voice/speech` after deployment.

A Vercel project and deployment are not created automatically by this repository commit. Production operation also depends on configured secrets and a persistent database; the local SQLite development database is not suitable for production.
