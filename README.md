# N.O.I.R. 2.0

A cloud-first, multi-user personal AI assistant designed for mobile and desktop.

## Product principles
- One centrally managed service; end users never configure provider API keys.
- Provider secrets remain server-side.
- Each user has private account data, conversations, tasks, memory, and Google connections.
- Mobile-first responsive web app/PWA; native wrappers can be added without moving secrets to devices.
- Integrations must report their real availability and permissions; never show mock data as live data.

## Current status
This repository is being initialized. The first milestone is a secure backend foundation. Calendar, YouTube, voice, persistent memory, scheduled briefings, and the production frontend are not yet implemented.

## Local development
1. Copy `.env.example` to `.env` and set a strong `NOIR_SECRET_KEY`.
2. Install Python dependencies from `backend/requirements.txt`.
3. Run: `uvicorn backend.app:app --reload`.
4. Open `/docs` for the development API schema.

Do not commit real credentials or production user data.

## Deployment
Deploy the backend to a managed HTTPS runtime and use managed PostgreSQL for production. SQLite is for local development only. Configure provider secrets in the hosting platform's secret manager/environment settings.

## Security
Report vulnerabilities privately to the repository owner. Never publish API keys, OAuth client secrets, access tokens, refresh tokens, or database credentials.
