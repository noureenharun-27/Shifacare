# ShifaCare AI Clinic Booking Assistant

A local MVP for ShifaCare Family Clinic, Islamabad. React + TypeScript + Vite frontend, Python 3.12+ FastAPI/Pydantic backend, SQLite database.

## Features
- Eight fixed demo logins; hashed demo passwords and server-side HttpOnly sessions.
- Patient chat in English/Roman Urdu with a fixed clinic clock, appointment list and confirmation proposals.
- Backend validation for working hours, 30-minute slots, past dates and booked slots; SQLite partial unique index prevents double booking.
- Confirmation-only booking/rescheduling, appointment history, reception filters/reset and doctor read-only day schedule.
- OpenRouter-first/Groq-fallback tool-calling orchestration when `AI_PROVIDER=auto` and provider credentials/model IDs are configured; deterministic fake mode remains available.
- Emergency phrase pre-check and privacy-safe patient-scoped queries.
- Black/grey responsive interface with reduced-motion support and motion presets.

## Run
On Windows 10/11 install Python 3.12+, Node.js 20+ and pnpm, unzip, then double-click `run.bat`. Open http://localhost:5173. Stop with `stop.bat`.

## Environment
See `.env.example`: `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`, `GROQ_API_KEY`, `GROQ_MODEL`, `CLINIC_TODAY`, `SESSION_SECRET`, `AI_PROVIDER`, `DATABASE_PATH`.

## Demo accounts
Password for every account: `Demo123!`

| Role | Email |
|---|---|
| Reception | reception@shifacare.example |
| Patient | bilal@shifacare.example |
| Patient | usama@shifacare.example |
| Patient | rabia@shifacare.example |
| Patient | hira@shifacare.example |
| Doctor | nadia@shifacare.example |
| Doctor | kashif@shifacare.example |
| Doctor | amna@shifacare.example |

## Tests
Backend: `cd apps/api && .venv\Scripts\python -m pytest`. Frontend: `cd apps/web && pnpm test`. Build: `pnpm --dir apps/web build`. Live prompt checklist: `apps/api/scripts/smoke_ai.py`.

## Known limitations
- This is local-only; no public deployment, hosted database or submission links.
- `AI_PROVIDER=fake` uses a deterministic local parser for repeatable judge-style testing. `AI_PROVIDER=auto` enables OpenRouter-first then Groq-fallback tool calling. Live provider behavior was not verified in this build environment.
- Chat progress is shown in the UI and returned in the API response; a true SSE event stream is not implemented.
- The frontend currently uses a small set of intent heuristics; broad natural-language coverage is not equivalent to a production LLM.
- Playwright desktop/mobile judge-flow tests are included but were not executed in this build environment. Vitest coverage is currently a small motion-token test rather than full confirmation-card/slot/banner component coverage. Windows batch execution cannot be run on the Linux build environment.
- Rate limiting is in-memory (not shared across processes); passwords are Argon2 hashed, session cookies are HttpOnly/SameSite=Lax, and state-changing API calls require the custom header.
