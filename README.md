# ChatPilot — AI Research Workspace

ChatPilot is an AI-powered research workspace for asking questions about PDF documents, generating document summaries, managing chat history, and researching the web.

## Features

- User registration, login, JWT access/refresh tokens, and password-reset OTP flow.
- PDF upload, text extraction, chunking, and embedding generation.
- Document question answering with vector/hybrid retrieval and reranking.
- Streaming AI responses and PDF summaries.
- Web search with source references.
- PostgreSQL with pgvector for document and embedding storage.
- Redis-backed caching and request/token rate limiting.
- Vanilla HTML, CSS, and JavaScript frontend; no frontend build tool is required.

## Tech stack

**Backend:** Python, FastAPI, SQLAlchemy, Alembic, LangChain, Groq, Hugging Face, Tavily  
**Frontend:** HTML, CSS, JavaScript  
**Data/services:** PostgreSQL, pgvector, Redis/RedisVL

## Repository structure

```text
ChatPilot/
├── backend/
│   ├── alembic/                 # Database migrations
│   ├── app/
│   │   ├── core/                # Settings, security, Redis client
│   │   ├── db/                  # SQLAlchemy database setup
│   │   ├── models/              # Database models
│   │   ├── schemas/             # Request/response schemas
│   │   ├── services/            # AI, PDF, retrieval, cache services
│   │   ├── v1/                  # API routes
│   │   └── main.py              # FastAPI application
│   ├── uploads/                 # Runtime PDF uploads (not committed)
│   ├── requirements.txt
│   └── alembic.ini
├── frontend/
│   ├── index.html
│   └── static/
│       ├── app.js
│       ├── config.js
│       └── styles.css
├── .env.example
└── .gitignore
```

## Local setup

### 1. Prerequisites

- Python 3.11+ (Python 3.13 was used in the development environment)
- PostgreSQL with the `vector` extension available
- Redis with the Redis Search module required by RedisVL semantic caching
- Groq and Tavily API keys
- Google Apps Script endpoint/secret if using the email OTP flow

### 2. Configure environment

From the repository root:

```powershell
Copy-Item .env.example .env
```

Fill in every required value in `.env`. Do not commit `.env` or share API keys.

`DATABASE_URL` should use the SQLAlchemy psycopg format:

```text
postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE
```

`REDIS_URL` should point to a Redis instance compatible with RedisVL/RediSearch, not only a basic Redis server if semantic caching is enabled.

### 3. Install backend dependencies

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 4. Run database migrations

From the `backend` directory:

```powershell
alembic upgrade head
```

The document migration creates the PostgreSQL `vector` extension before creating vector columns. The database user must have permission to create the extension, or an administrator must enable it first.

### 5. Start the API

From the `backend` directory:

```powershell
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000`. API docs are available at `http://127.0.0.1:8000/docs` and the health endpoint at `http://127.0.0.1:8000/health`.

The FastAPI app serves the frontend locally from the repository's `frontend/` directory.

## Separate frontend/backend deployment on Render

Deploy two services:

### Backend — Render Web Service

- Root directory: `backend`
- Runtime: Python
- Build command: `pip install -r requirements.txt`
- Start command: `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Add the variables from `.env.example` in the Render environment settings.
- Set `DATABASE_URL` to the Render PostgreSQL connection string, using `postgresql+psycopg://` as the SQLAlchemy driver prefix if required.
- Set `REDIS_URL` to a Redis service that supports the Redis Search features required by RedisVL.
- Set `FRONTEND_ORIGINS` to the deployed frontend URL (for example, `https://your-frontend.onrender.com`).

### Frontend — Render Static Site

- Root directory: `frontend`
- Build command: leave empty or use `echo "No build required"`
- Publish directory: `.`
- After the backend is deployed, edit `frontend/static/config.js` and set:

```javascript
window.CHATPILOT_API_BASE_URL = "https://YOUR-BACKEND.onrender.com";
```

Commit and push that change to trigger a static-site redeploy. The frontend URL must exactly match one of the origins in the backend's `FRONTEND_ORIGINS` variable.

## Deployment notes / known limitations

- The application uses local filesystem storage for uploaded PDFs. Ephemeral hosting filesystems can lose uploaded files after restarts/redeploys; persistent disk or object storage is needed for durable production uploads.
- The Hugging Face embedding and Cross-Encoder models are downloaded at runtime/build time and can require substantial memory and disk. Check the chosen Render instance limits before deployment; a small free instance may not be sufficient.
- RedisVL semantic caching depends on Redis Search module support. Confirm the selected managed Redis provider supports it.
- Configure all secrets only in the hosting provider's environment settings. Never put Groq, Tavily, database, email, or JWT secrets in frontend files.
- The app should be smoke-tested after deployment: register/login, refresh/logout, PDF upload, document search/summary, chat streaming, and web search.

## Current project status

This repository is prepared for source control and deployment configuration. The production deployment and all remote service integrations still need to be verified after adding the environment variables and service URLs.
