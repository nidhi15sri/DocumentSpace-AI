# DocumentSpace AI - Knowledge Discovery & Management Platform

A generalized, full-stack, modular Document Management and Semantic Knowledge Discovery platform. Features semantic search, RAG Question Answering, metadata parsing, automatic classification against customizable departments, checksum duplication guards, and version-by-version side-by-side diff summaries.

Designed with **Clean Architecture**, **SOLID Principles**, and premium glassmorphic aesthetics.

---

## Technical Stack

* **Backend**: FastAPI, SQLAlchemy (SQLite compatibility), Python
* **Frontend**: React.js, Tailwind CSS (v3 Class-based Dark Mode), Lucide Icons, Custom SVG Charts
* **Vector DB**: Qdrant client running persistent local on-disk storage (`qdrant_db/`)
* **LLM Engine**: LangChain integration using live Google Gemini API (`gemini-flash-latest` model and `gemini-embedding-001` embeddings) + resilient Mock engine fallback
* **Text Parsers**: PyMuPDF, pdfplumber, python-docx, python-pptx, pandas

---

## Project Structure

```text
DocumentSpace AI/
├── backend/
│   ├── app/
│   │   ├── api/             # API Endpoints (Auth, Docs, Search, QA, Dashboard)
│   │   ├── core/            # System config, databases, JWT utilities, logging
│   │   ├── models/          # SQLAlchemy schemas (User, Document, Version, Audit, Department)
│   │   ├── schemas/         # Pydantic validation structures
│   │   └── services/        # Business logic services (RAG, LLM, Vector, Parser)
│   ├── tests/               # Pytest integration tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── assets/          # SVG Logos and media
│   │   ├── components/      # UI Elements (Sidebar, Header, DocumentList, Upload)
│   │   ├── context/         # React state managers (AuthContext, ThemeContext)
│   │   ├── pages/           # Pages (Dashboard, Documents, RAGChat, Login, Register)
│   │   └── services/        # Fetch endpoints client
│   ├── index.html
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.js
└── docker-compose.yml
```

---

## Seed Accounts (RBAC)

Seed accounts are automatically created in the database when the backend starts up for the first time.

| Role | Username | Password | Privileges |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin@enterprise.ai` | `admin123` | Upload, Dynamic Department Editing, Category Update, Soft Delete, Permanent Purge, View Audit |
| **User** | `user@enterprise.ai` | `user123` | Upload, Search, RAG Chat, Summaries, Compare Versions |

---

## Setup & Running Locally

### 1. Run the Backend API

1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Create a virtual environment and activate it:
   ```bash
   python -m venv venv
   # On Windows:
   .\venv\Scripts\activate
   # On Linux/macOS:
   source venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Configure your `.env` file (e.g., set `GEMINI_API_KEY` for live capabilities).
5. Start the FastAPI development server:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
   * The interactive API docs will be active at: [http://localhost:8000/docs](http://localhost:8000/docs)

### 2. Run the Frontend React Dashboard

1. Navigate to the frontend directory:
   ```bash
   cd ../frontend
   ```
2. Install Node packages:
   ```bash
   npm install
   ```
3. Launch the development server:
   ```bash
   npm run dev
   ```
   * Open the dashboard in your browser: [http://localhost:3000](http://localhost:3000)

---

## Run with Docker Compose

To launch the entire platform synchronized (Frontend on port 3000, Backend API on port 8000) inside containers:

1. Run the compose command from the root workspace directory:
   ```bash
   docker-compose up --build
   ```
2. Access the dashboard: [http://localhost:3000](http://localhost:3000)

---

## Core Feature Operations

1. **Secure Ingestion**: Drag & drop files. Checks SHA-256 for exact match. Checks vector coordinate distance for near-duplicates.
2. **Customizable Departments**: Admins can add or edit departments directly. Uploaded documents are automatically classified using live Gemini LLM semantic zero-shot inference against the dynamic list.
3. **Structured Q&A (RAG)**: Retrieves Top-K context, compiles cited page numbers, and assesses confidence.
4. **AI Version Differentials**: Uploading a document with an identical name registers a new version. Choose two versions in the history modal to view unified text diffs and AI changelogs.
