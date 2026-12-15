# ShifaCare — AI-Powered Clinic Booking Assistant

ShifaCare is an AI-powered clinic appointment management and booking assistant designed to simplify patient interactions, streamline appointment scheduling, and support clinic reception staff.

The platform combines conversational AI with rule-based scheduling and appointment validation to provide a more accessible and efficient clinic booking experience.

## Features

- **AI-Powered Booking Assistant:** Understands natural-language appointment requests.
- **Appointment Scheduling:** Helps patients find and request available appointment slots.
- **Rescheduling and Cancellation:** Supports appointment changes with patient confirmation.
- **Conflict Prevention:** Validates appointment availability to prevent double bookings.
- **Patient Dashboard:** Provides patients with access to their appointment information.
- **Reception Dashboard:** Enables reception staff to manage appointments and view booking history.
- **Doctor Dashboard:** Provides doctors with a read-only view of their schedules.
- **Privacy Controls:** Restricts patient information according to user roles.
- **Emergency Detection:** Recognizes emergency-related requests and directs users to emergency services.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI |
| Data Validation | Pydantic |
| Database | SQLite |
| AI Integration | OpenRouter, Groq |
| Frontend Hosting | Vercel |
| Backend Hosting | Render |
| Version Control | Git, GitHub |

## Project Structure

```text
Shifacare/
│
├── apps/
│   ├── api/
│   │   ├── app/
│   │   ├── tests/
│   │   ├── requirements.txt
│   │   └── ...
│   │
│   └── web/
│       ├── src/
│       ├── public/
│       ├── package.json
│       └── ...
│
├── .env.example
├── .gitignore
├── pnpm-workspace.yaml
└── README.md
```

*The structure above illustrates the intended application layout.*

## Getting Started

### Prerequisites

Install the following before running the project:

- Python 3.12 or newer
- Node.js 20 or newer
- pnpm
- Git

### Installation

1. Clone the repository:

```bash
git clone https://github.com/noureenharun-27/Shifacare.git
cd Shifacare
```

2. Install frontend dependencies:

```bash
cd apps/web
pnpm install
```

3. Install backend dependencies:

```bash
cd ../api
python -m venv .venv
```

Activate the virtual environment:

**Windows:**
```powershell
.venv\Scripts\activate
```

**macOS/Linux:**
```bash
source .venv/bin/activate
```

Install requirements:

```bash
pip install -r requirements.txt
```

### Environment Configuration

Create a `.env` file using `.env.example` as a template.

Configure the following variables according to your environment:

```env
OPENROUTER_API_KEY=
OPENROUTER_MODEL=

GROQ_API_KEY=
GROQ_MODEL=

CLINIC_TODAY=2026-12-15
SESSION_SECRET=
AI_PROVIDER=auto
```

**Important:** Never commit your `.env` file, API keys, or other sensitive credentials to GitHub.

### Running the Application

Start the backend from `apps/api` using the project's configured FastAPI entry point.

For example:

```bash
uvicorn app.main:app --reload --port 8000
```

Start the frontend from `apps/web`:

```bash
pnpm dev
```

The frontend development server typically runs at:

```text
http://localhost:5173
```

The backend API typically runs at:

```text
http://localhost:8000
```

API documentation:

```text
http://localhost:8000/docs
```

## AI Integration

ShifaCare supports two AI providers:

- **OpenRouter:** Primary AI provider.
- **Groq:** Alternative AI provider.

The application can use automatic provider selection or a deterministic testing mode, depending on the configured environment.

AI assists with understanding conversational requests, while appointment availability and booking validation are handled by backend application logic.

## Deployment

The intended deployment architecture separates the frontend and backend:

- **Frontend:** Vercel
- **Backend:** Render
- **Database:** SQLite for local development; persistent managed database storage is recommended for production.

Environment variables must be configured separately in the hosting platforms.

## Security and Privacy

- Role-based access to application functionality.
- Backend-side appointment validation.
- Patient confirmation before appointment changes.
- Protection against unauthorized access to other patients' information.
- API credentials stored in environment variables.
- Emergency requests are handled through predefined safety rules.

ShifaCare is a demonstration project and is not intended to replace professional medical advice or emergency medical services.

## Future Improvements

- Migration to a production-ready managed database.
- Enhanced conversational AI capabilities.
- Appointment reminders and notifications.
- Improved analytics for clinic administration.
- Additional clinic and doctor management features.
- Expanded testing and deployment automation.

## Author

**Noureen Harun**

Electronics & Computing Undergraduate  
Interested in Artificial Intelligence, Intelligent Automation, and Software Development.

GitHub: [@noureenharun-27](https://github.com/noureenharun-27)

---

*ShifaCare — Making clinic appointment management smarter, simpler, and more accessible.*
