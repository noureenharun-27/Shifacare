# Test report

Build environment: Linux container, Python 3.13.5, Node.js 22.16.0. This report records only commands actually executed.

## Executed

- `python -m compileall -q app` — passed.
- `pytest -q` in `apps/api` — **20 passed**.
  - Clinic date resolution: kal, parson, Friday, next Monday.
  - Emergency phrase detector (English and Roman Urdu).
  - Exactly three seeded BOOKED appointments and unique-index duplicate rejection.
  - Doctor slot generation and non-working weekday.
  - Patient reschedule proposal, no mutation before confirmation, confirmed update and reception visibility.
  - Patient-scoped appointment list, emergency response and privacy refusal.
  - Reception reset restores exactly three seed appointments.
  - CSRF custom-header enforcement.
  - Double-booking refusal and alternatives response.
  - Closed Saturday and dentist-on-Tuesday edge cases.
  - Cancellation proposal and confirm-only cancellation.
  - Typed yes confirmation and idempotent confirmation.
  - Two concurrent confirmations for one slot: exactly one wins.
  - Session cookie flags, role guard, generic login error and login rate limit.
  - Existing SQLite data remains intact across database initialization/restart.
  - Fake AI mode, mocked OpenRouter tool calling and mocked 429 failover to Groq.
- FastAPI/Uvicorn startup and `GET /api/health` — passed (`200`, clinic date returned).

## Not executed / unable to verify

- Frontend Vitest and TypeScript production build: not run. `pnpm` was not installed in the container and Corepack could not reach `registry.npmjs.org` (DNS/network unavailable), so dependencies could not be installed.
- Playwright desktop/mobile end-to-end tests: not run for the same dependency/browser-install limitation.
- `run.bat`, `stop.bat`, and `reset-db.bat`: not run; the available environment is Linux, not Windows 10/11.
- Fresh ZIP extraction to `/tmp/shifacare-verify` — passed; `python -m compileall -q app` and `pytest -q` in the extracted copy — **20 passed**. Uvicorn health check from the extracted copy — passed (`200`). Windows first-run sequence: not run.
- Live OpenRouter/Groq calls: not run; provider tool-calling is implemented but no real API credentials were available for verification.

## Interpretation

The backend test suite and local API health check passed. This is not a full acceptance sign-off: frontend tests, browser E2E, Windows launcher verification and real AI provider behavior remain unverified or incomplete. See `README.md` and `docs/DECISIONS.md` for known limitations.
