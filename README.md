# TaskFlow — Full-Stack Task Management Application

A full-stack Task Management workspace built with **React + Vite + TypeScript + Tailwind CSS** on the frontend and **Python + Django + Django REST Framework + SQLite** on the backend.

> **Scope Note:** Tasks and Team Members are modeled and managed independently in this version—there is no task assignment relationship, API, or UI.

## Project Structure

```text
ai-task-manager/
├── backend/
│   ├── config/          # Django project settings, root URLs, exception handling
│   ├── tasks/           # Task models, services, DRF serializers, viewsets, data migrations, tests
│   ├── team/            # TeamMember models, services, DRF serializers, viewsets, data migrations, tests
│   ├── manage.py
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── api/         # Typed REST client
    │   ├── components/  # Layout, badges, create/edit/delete modals
    │   ├── pages/       # Dashboard, Tasks, Task Detail, Team Members
    │   ├── types/       # TypeScript domain & API interfaces
    │   └── utils/       # Styling and date formatting helpers
    ├── package.json
    └── vite.config.ts
```

## SQLite Database Setup & Backend Startup

1. Navigate to the `backend` directory:
   ```powershell
   cd backend
   ```
2. Create and activate a virtual environment (or use the existing `.venv`), then install dependencies:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
3. Run database migrations (creates `backend/db.sqlite3` and seeds 12 sample tasks + 5 sample team members automatically via Django data migrations without duplicates):
   ```powershell
   python manage.py migrate
   ```
   *(Optional)* You can also re-run the idempotent seeder command anytime:
   ```powershell
   python manage.py seed_data
   ```
4. Start the Django development server:
   ```powershell
   python manage.py runserver
   ```
   The API will be available at `http://127.0.0.1:8000/api/`.

## Frontend Startup

1. Ensure Node.js (LTS, e.g. v20+) and npm are installed.
2. Navigate to the `frontend` directory and install packages:
   ```powershell
   cd frontend
   npm install
   ```
3. Start the Vite development server:
   ```powershell
   npm run dev
   ```
   Open `http://localhost:5173`. Vite proxies `/api` requests to `http://127.0.0.1:8000`.
4. To produce a production build:
   ```powershell
   npm run build
   ```

## REST API Endpoints

- `GET /api/health/` — Health check
- `GET /api/tasks/` — List tasks (supports `?status=`, `?priority=`, `?search=`, `?ordering=`)
- `POST /api/tasks/` — Create a task
- `GET /api/tasks/{id}/` — Retrieve task details
- `PATCH /api/tasks/{id}/` — Update a task
- `DELETE /api/tasks/{id}/` — Delete a task
- `GET /api/tasks/stats/` — Dashboard statistics
- `GET /api/team-members/` — List team members (supports `?department=`, `?availability=`, `?search=`)
- `GET /api/team-members/{id}/` — Retrieve a team member

## AI Assistant (Ollama + LangChain)

A separate `backend/ai_assistant` Django app provides local LLM integration via
Ollama and langchain-ollama. It is configurable through environment variables
(`OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `OLLAMA_TEMPERATURE`, `OLLAMA_TIMEOUT`)
and includes a `test_ollama` management command plus mocked unit tests. See
`backend/ai_assistant/README.md` for details. Phase 1 includes no chatbot API,
RAG, vector database, AI agents, or frontend changes.
