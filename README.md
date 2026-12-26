<div align="center">

# TENter AI

### Enterprise Intelligence · Predictive Analytics · AI-Powered Automation

**Turn enterprise information into grounded answers, predictive insights, and human-reviewed workflows.**

[![Live Application](https://img.shields.io/badge/Live%20Application-Visit%20TENter%20AI-0A7B63?style=for-the-badge)](https://tenter-ai-frontend.onrender.com)
[![API Docs](https://img.shields.io/badge/API%20Documentation-Swagger-2F6FEB?style=for-the-badge)](https://tenter-ai-backend.onrender.com/docs)
[![Source Code](https://img.shields.io/badge/Source-GitHub-181717?style=for-the-badge&logo=github)](https://github.com/tenali28/TENter-AI)

</div>

---

## At a glance

TENter AI is a full-stack enterprise intelligence application that brings several AI capabilities into one workspace:

- **Predictive analytics** to estimate remaining IT incident resolution time.
- **Document intelligence** to upload, process, and retrieve information from PDF and TXT files.
- **Retrieval-Augmented Generation (RAG)** to answer questions using retrieved enterprise knowledge and display supporting source references.
- **AI-assisted workflows** that turn natural-language requests into structured plans with human approval and controlled mock execution.

The project explores how predictive machine learning, semantic retrieval, language models, and human oversight can work together in an enterprise-oriented application.

> **Try the live demo:** [tenter-ai-frontend.onrender.com](https://tenter-ai-frontend.onrender.com)  
> The public demo uses fictional sample knowledge. Sign in to access account-based workspace features.

## Why this project?

Enterprise teams often work across disconnected documents, support records, incident data, and operational processes. TENter AI brings selected intelligence workflows into one interface so users can:

1. Ask questions and inspect the knowledge sources used to form an answer.
2. Estimate incident resolution time from incident attributes.
3. Manage documents in an authenticated workspace.
4. Review AI-generated workflow plans before simulated execution.

The goal is not to replace human decision-makers. The application emphasizes source visibility, access control, and approval before workflow actions.

## Product capabilities

### 1. Predictive incident analytics

- Accepts incident attributes such as state, impact, urgency, category, priority, and assignment information.
- Uses a trained machine-learning model to estimate remaining resolution time.
- Presents the prediction in hours and an approximate day equivalent.
- Identifies the model and prediction unit in the result.

Predictions are estimates, not service-level guarantees or certainty scores.

### 2. Document intelligence

- Supports PDF and TXT document upload in the authenticated workspace.
- Extracts text from supported documents for downstream retrieval.
- Provides document management and retrieval features.
- Keeps personal document access behind authentication.

**Current storage limitation:** uploaded files use the backend's local filesystem. On the current Render free-tier deployment, that filesystem is ephemeral; persistent object storage is a planned improvement. Scanned PDFs without an embedded text layer are not supported by the currently documented extraction workflow.

### 3. Knowledge assistant (RAG)

- Creates semantic representations of document content using sentence-transformer embeddings.
- Retrieves relevant knowledge chunks for a user query.
- Sends retrieved context to a language model through Cloudflare Workers AI.
- Displays source references and retrieved chunks alongside answers.
- Can refuse to answer when retrieved context is not sufficiently relevant.

The public demo uses fictional NovaTech Solutions documents. Answers should be checked against their cited source material.

### 4. AI agent workflows

- Accepts natural-language workflow requests.
- Generates structured workflow plans with explicit action types.
- Supports human review and approval before execution.
- Includes safeguards such as duplicate-execution protection.

**Execution boundary:** workflow execution currently runs in mock/simulation mode. It does not perform real ITSM operations, change enterprise configurations, contact employees, or execute actions in external business systems.

### 5. Application security and backend services

- FastAPI REST API.
- JWT-based authentication.
- Role-based access control.
- PostgreSQL persistence through SQLAlchemy.
- Schema migrations with Alembic.
- Configuration validation for production settings.
- Safe API error responses and request validation.

## Live application

| Resource | Link |
|---|---|
| Frontend | [TENter AI application](https://tenter-ai-frontend.onrender.com) |
| Backend health | [Health endpoint](https://tenter-ai-backend.onrender.com/api/v1/health) |
| Interactive API reference | [Swagger UI](https://tenter-ai-backend.onrender.com/docs) |
| OpenAPI schema | [OpenAPI JSON](https://tenter-ai-backend.onrender.com/openapi.json) |
| Source repository | [GitHub](https://github.com/tenali28/TENter-AI) |

The hosted services use free-tier infrastructure and may take additional time to respond after a period of inactivity.

## Architecture

The following diagram shows the main application components and their relationships.

\`\`\`mermaid
flowchart TB
    U[User] --> FE[React + TypeScript Frontend]
    FE --> API[FastAPI REST API]

    API --> AUTH[JWT Authentication & RBAC]
    API --> DB[(PostgreSQL)]
    API --> DOC[Document Processing]
    API --> RAG[Semantic Retrieval / RAG]
    API --> ML[Incident Prediction]
    API --> AG[Agent Workflow Service]

    DOC --> STORE[Local Document Storage]
    DOC --> EMB[Sentence-Transformer Embeddings]
    EMB --> RAG
    RAG --> LLM[Cloudflare Workers AI]

    AG --> REVIEW[Human Approval]
    REVIEW --> MOCK[Controlled Mock Execution]
\`\`\`

### Technology stack

| Area | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI, Uvicorn |
| Data layer | PostgreSQL, SQLAlchemy, Alembic |
| Machine learning | scikit-learn, CatBoost, pandas, NumPy |
| Document processing | PyMuPDF, python-docx |
| Semantic retrieval | Sentence Transformers, tokenizers |
| Language model inference | Cloudflare Workers AI |
| Authentication | JWT, password hashing, role-based access control |
| Testing | Pytest, HTTPX |
| Packaging and deployment | Docker, Render |
| Database hosting | Neon PostgreSQL |

## Repository layout

\`\`\`text
TENter-AI/
├── ai_engine/             # AI and machine-learning components
├── backend/               # FastAPI application and service modules
├── deployment_assets/     # Deployment-related assets
├── frontend/              # React + TypeScript application
├── tests/                 # Automated backend tests
├── .env.example           # Backend environment template
├── Dockerfile             # Backend container build
├── alembic.ini            # Database migration configuration
├── requirements.txt       # Backend Python dependencies
├── requirements-training.txt
└── README.md
\`\`\`

## Run locally

### Prerequisites

- Python 3.12
- Node.js and npm
- PostgreSQL database
- Cloudflare Workers AI credentials for live LLM-powered responses
- Git

### 1. Clone the repository

\`\`\`bash
git clone https://github.com/tenali28/TENter-AI.git
cd TENter-AI
\`\`\`

### 2. Configure the backend

Create and activate a virtual environment.

**Windows PowerShell**

\`\`\`powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
\`\`\`

**macOS / Linux**

\`\`\`bash
python3 -m venv .venv
source .venv/bin/activate
\`\`\`

Install dependencies:

\`\`\`bash
python -m pip install --upgrade pip
pip install -r requirements.txt
\`\`\`

Copy the environment template:

**Windows PowerShell**

\`\`\`powershell
Copy-Item .env.example .env
\`\`\`

**macOS / Linux**

\`\`\`bash
cp .env.example .env
\`\`\`

Edit the root .env file and provide valid values for your database connection, JWT secret, and any external AI provider credentials you intend to use. Use a strong, randomly generated JWT secret. Never commit .env or share real credentials.

The template documents the available settings, including:

- DATABASE_URL
- JWT_SECRET_KEY
- CORS_ORIGINS
- CLOUDFLARE_ACCOUNT_ID
- CLOUDFLARE_API_TOKEN
- CLOUDFLARE_AI_MODEL

Apply database migrations:

\`\`\`bash
alembic upgrade head
\`\`\`

Start the backend:

\`\`\`bash
uvicorn backend.api.main:app --reload --port 8000
\`\`\`

The API should be available at http://localhost:8000, with interactive documentation at http://localhost:8000/docs.

### 3. Configure and run the frontend

Open a second terminal:

\`\`\`bash
cd frontend
npm install
\`\`\`

Create the local frontend environment file:

**Windows PowerShell**

\`\`\`powershell
Copy-Item .env.example .env.local
\`\`\`

**macOS / Linux**

\`\`\`bash
cp .env.example .env.local
\`\`\`

The local API URL in frontend/.env.example is:

\`\`\`env
VITE_API_BASE_URL=http://localhost:8000/api/v1
\`\`\`

Start the frontend development server:

\`\`\`bash
npm run dev
\`\`\`

Vite prints the local frontend URL in the terminal. Ensure the backend CORS configuration allows that frontend origin.

### 4. Run checks

From the repository root, with the Python virtual environment active:

\`\`\`bash
python -m pytest
\`\`\`

From the frontend/ directory:

\`\`\`bash
npm run lint
npm run build
\`\`\`

## Deployment

The current hosted deployment is split into independently deployed services:

| Component | Platform |
|---|---|
| React frontend | Render Static Site |
| FastAPI backend | Render Docker Web Service |
| PostgreSQL | Neon |
| Language model inference | Cloudflare Workers AI |
| Source control | GitHub |

The production frontend is configured to use the hosted backend API. For a different deployment, configure VITE_API_BASE_URL at frontend build time and update the backend CORS allowlist to include the deployed frontend origin.

## Engineering considerations and current limitations

This section describes important boundaries of the current implementation rather than implying that every enterprise integration is already available.

- **Document persistence:** files currently use local backend storage; persistent object storage is not yet implemented.
- **Scanned documents:** the documented extraction path supports text-based documents; scanned PDFs without an embedded text layer are not supported by the current deployed workflow.
- **Agent actions:** execution is simulated and does not connect to live ITSM or enterprise systems.
- **Predictions:** model outputs are estimates and should be interpreted with domain context.
- **Hosting:** free-tier services may spin down after inactivity, causing cold-start delays.
- **External AI:** live LLM responses depend on valid provider configuration and service availability.

## Roadmap

- Add persistent object storage for uploaded documents.
- Expand OCR support for scanned documents.
- Strengthen RAG evaluation, retrieval quality, and observability.
- Add model monitoring and broader predictive-model evaluation.
- Expand security, performance, and integration testing.
- Explore carefully scoped integrations with real enterprise ITSM systems.

## Contributing and development workflow

Issues and improvement suggestions are welcome. For code changes:

1. Create a focused feature branch.
2. Keep changes scoped and documented.
3. Run the relevant backend tests and frontend checks.
4. Open a pull request describing the change and its verification.

Do not include secrets, private documents, or production credentials in issues, commits, or pull requests.

## Author

**Tenali Likhitha**  
GitHub: [@tenali28](https://github.com/tenali28)

---

<div align="center">

**TENter AI**  
*From enterprise information to informed action.*

[Live Application](https://tenter-ai-frontend.onrender.com) · [API Documentation](https://tenter-ai-backend.onrender.com/docs) · [GitHub Repository](https://github.com/tenali28/TENter-AI)

</div>
