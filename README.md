# TENter AI

### Enterprise Intelligence, Predictive Analytics & Autonomous AI Platform

**From Enterprise Data to Intelligent Decisions.**

\<p align="center">   \<strong>🚀 Live Application\</strong>\<br/>   \<a href="[https://tenter-ai-frontend.onrender.com](https://tenter-ai-frontend.onrender.com)">[https://tenter-ai-frontend.onrender.com](https://tenter-ai-frontend.onrender.com)\</a> \</p>

\<p align="center">   \<strong>📘 Backend API Documentation\</strong>\<br/>   \<a href="[https://tenter-ai-backend.onrender.com/docs](https://tenter-ai-backend.onrender.com/docs)">Explore API Documentation\</a> \</p>

TENter AI is an AI-powered enterprise intelligence platform designed to transform organizational data into actionable insights through predictive machine learning, document intelligence, semantic search, Retrieval-Augmented Generation (RAG), and controlled agentic workflows.

The platform brings together predictive analytics, enterprise knowledge discovery, and human-supervised AI automation in a unified application.

---

## Vision

Build an integrated enterprise AI system that can understand organizational information, identify patterns, retrieve relevant knowledge, predict potential risks, and assist decision-makers through explainable and evidence-based recommendations.

## Core Features

### 1. Predictive Analytics

- Machine learning-based incident resolution time prediction.
- Incident analytics using historical IT service management data.
- Trained regression models for estimating remaining resolution time.
- Prediction results with model and incident information.

### 2. Document Intelligence

- PDF and TXT document uploads.
- Document text extraction and processing.
- Private document management and retrieval.
- Extracted text viewing within the application.

### 3. Semantic Search & RAG

- Semantic retrieval using sentence embeddings.
- Context-grounded AI-generated responses.
- Source references and retrieved knowledge chunks.
- LLM-powered responses using Cloudflare Workers AI.

### 4. AI Agent Workflows

- Natural-language workflow generation.
- Structured action planning with explicit action types.
- Human-in-the-loop approval before execution.
- Role-based workflow management.
- Controlled mock execution with duplicate-execution protection.

**Safety note:** Agent execution currently operates in mock mode. It does not perform real ITSM operations, access live system logs, contact employees, or modify enterprise configurations.

### 5. Backend & Authentication

- REST APIs built using FastAPI.
- JWT-based authentication.
- Role-based access control.
- PostgreSQL database integration.
- Database migrations using Alembic.
- Request logging and error handling.

### 6. Testing & Evaluation

- Automated backend testing using Pytest.
- RAG retrieval and response evaluation.
- ML model evaluation.
- Agent workflow and execution safety tests.

---

## Technology Stack

| Layer               | Technologies                                       |
| ------------------- | -------------------------------------------------- |
| Programming         | Python, TypeScript                                 |
| Machine Learning    | Scikit-learn, CatBoost                             |
| Document Processing | PyMuPDF                                            |
| Embeddings          | Sentence Transformers                              |
| Language Models     | Cloudflare Workers AI                              |
| RAG                 | Retrieval-Augmented Generation, semantic retrieval |
| Backend             | FastAPI                                            |
| Database            | PostgreSQL, SQLAlchemy, Alembic                    |
| Frontend            | React, Vite, TypeScript                            |
| Authentication      | JWT, role-based access control                     |
| Testing             | Pytest                                             |
| Containerization    | Docker                                             |
| Frontend Hosting    | Render Static Sites                                |
| Backend Hosting     | Render Web Services                                |
| Database Hosting    | Neon PostgreSQL                                    |

---

## System Architecture

```text
                  USER
                   |
                   v
          React + Vite Frontend
                   |
                   v
             FastAPI Backend
                   |
        +----------+----------+
        |          |          |
        v          v          v
   Predictive    Document    Agent
   ML Engine   Intelligence  Workflows
        |          |          |
        |          v          v
        |       Embeddings  Human Approval
        |          |          |
        |          v          v
        |       RAG Engine  Mock Execution
        |          |
        |          v
        |    Cloudflare AI
        |
        +----------+----------+
                   |
                   v
             PostgreSQL
               (Neon)
```

## Deployment

TENter AI is deployed as a cloud-hosted application.

| Component      | Deployment                |
| -------------- | ------------------------- |
| Frontend       | Render Static Site        |
| Backend        | Render Docker Web Service |
| Database       | Neon PostgreSQL           |
| AI Inference   | Cloudflare Workers AI     |
| Source Control | GitHub                    |

**Live Links**

- Application: [https://tenter-ai-frontend.onrender.com](https://tenter-ai-frontend.onrender.com)
- Backend: [https://tenter-ai-backend.onrender.com](https://tenter-ai-backend.onrender.com)
- API Documentation: [https://tenter-ai-backend.onrender.com/docs](https://tenter-ai-backend.onrender.com/docs)

---

## Current Development Status

**Status: Deployed — Active Development**

The following capabilities have been implemented and functionally tested in the deployed application:

- [x] FastAPI backend deployment
- [x] React frontend deployment
- [x] PostgreSQL database integration
- [x] JWT authentication and role-based access
- [x] Predictive incident resolution time estimation
- [x] PDF and TXT document upload
- [x] PDF text extraction
- [x] Semantic retrieval and RAG responses
- [x] Cloudflare Workers AI integration
- [x] AI-generated agent workflow plans
- [x] Administrator approval workflow
- [x] Safe mock workflow execution
- [x] Automated backend tests

### Upcoming Improvements

- Persistent object storage for uploaded documents.
- OCR support for scanned PDFs.
- Expanded ML model evaluation and monitoring.
- Improved RAG evaluation and retrieval quality.
- Integration with real enterprise ITSM systems.
- More comprehensive security and performance testing.
- Enhanced observability and production reliability.

---

## Engineering Principles

- Modular and maintainable architecture.
- Evidence-grounded AI responses.
- Explainable predictive models.
- Secure data handling and authentication.
- Human approval for sensitive actions.
- Safe and controlled agent execution.
- Reproducible experiments and evaluations.
- Automated testing and continuous improvement.

## Important Deployment Notes

- The application currently uses free-tier hosting services. Initial requests may be delayed when services wake from inactivity.
- Uploaded documents currently use the backend's local filesystem. Render's free filesystem is ephemeral, so persistent document storage is planned.
- Scanned PDFs without an embedded text layer are not currently supported by the deployed extraction workflow.
- Agent workflows currently use simulated execution rather than real enterprise system integrations.
- ML predictions are estimates and should not be interpreted as guaranteed resolution times.

---

## Author

**Tenali Likhitha**

GitHub: [@tenali28](https://github.com/tenali28)

---

**TENter AI — From Enterprise Data to Intelligent Decisions.**
