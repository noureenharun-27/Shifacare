# Implementation decisions

1. The Student Challenge Pack wins for clinic identity, clinic hours, demo accounts, exact three seed bookings, fixed clinic date and four judge scenarios.
2. The PRD's later explicit decision for Python 3.12 + FastAPI + Pydantic + SQLite is followed over its superseded early Node/Fastify/better-sqlite3 assumptions. The user-specified Python backend and built-in sqlite3 are used.
3. SQLite stores Karachi-local ISO strings because the clinic has one fixed time zone and no DST. The unique partial index protects BOOKED doctor/start pairs.
4. The UI contains no login quick-fill chips, following the user's explicit instruction, even though an earlier PRD screen sketch mentions demo chips.
5. AI_PROVIDER defaults to `auto`. The deterministic local intent parser supports the supplied judge flows and Roman Urdu date words without consuming API quota. OpenRouter-first/Groq-fallback OpenAI-compatible tool calling is implemented for `AI_PROVIDER=auto`; real provider calls were not testable in this environment. The default is `auto`, which falls back to deterministic local mode when no keys are configured.
6. Progress is represented in the chat UI and returned by the API as a progress field. It is not a true Server-Sent Events stream in this build.
7. The PRD calls for eight accounts; the challenge pack specifies one reception, four patients and three doctors. Exactly those eight accounts are seeded.
8. Doctor screen is read-only. The doctor sees their own appointments for a selected day.
9. Reception reset is a confirmed UI action and clears appointments, pending actions, chat and change history before restoring exactly the seed appointments.
10. `docs/PRD.md` is the extracted text copy of the supplied 19-page PRD; `docs/PRD.txt` is retained as an additional plain text extraction for convenient reference.
