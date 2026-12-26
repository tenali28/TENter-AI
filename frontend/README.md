# TENter AI — Frontend

The frontend for **TENter AI**, an AI-powered application for document processing, retrieval-augmented generation (RAG), incident analytics, and agent workflow management.

Built with React, TypeScript, and Vite.

## Tech Stack

- React
- TypeScript
- Vite
- ESLint

## Project Structure

```text
frontend/
├── public/
├── src/
│   ├── components/
│   ├── App.tsx
│   ├── config.ts
│   └── ...
├── .env.example
├── index.html
├── package.json
└── README.md
```

The source tree may contain additional pages, components, styles, and utilities.

## Prerequisites

- Node.js (a current supported LTS release is recommended)
- npm
- Access to a running TENter AI backend

## Getting Started

### 1. Navigate to the frontend directory

```bash
cd frontend
```

### 2. Install dependencies

```bash
npm install
```

### 3. Configure the backend URL

The frontend supports an optional `VITE_API_BASE_URL` environment variable.

Create a local environment file by copying the example:

**PowerShell:**

```powershell
Copy-Item .env.example .env.local
```

The example configuration is:

```env
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

Change the value if your backend runs at a different address.

Do not commit `.env.local` or place secrets in frontend environment variables. Vite exposes `VITE_` variables to browser-side code.

### 4. Start the development server

```bash
npm run dev
```

Open the local URL printed by Vite in your browser.

## Backend API Configuration

The API base URL is centralized in `src/config.ts`.

Default behavior:

| Environment | Default API URL |
|---|---|
| Development | `http://localhost:8000/api/v1` |
| Production | `https://tenter-ai-backend.onrender.com/api/v1` |

You can override either default using `VITE_API_BASE_URL`.

The backend must be running and configured to allow requests from the frontend origin through its CORS settings.

## Available Scripts

Run these commands from the `frontend/` directory.

| Command | Description |
|---|---|
| `npm install` | Install project dependencies |
| `npm run dev` | Start the development server |
| `npm run lint` | Run ESLint |
| `npm run build` | Build the production frontend |

## Production Build

To create a production build:

```bash
npm run build
```

Vite generates the production output in the `dist/` directory.

The generated files can be deployed using a compatible static hosting service.

## Development Notes

- Keep API configuration centralized in `src/config.ts`.
- Use environment variables for environment-specific configuration.
- Never expose backend secrets or private credentials in frontend code.
- Keep frontend API contracts aligned with the backend.
- Run linting and production builds before submitting changes.

## Related Repository

Backend and complete project source:

[ TENter AI — GitHub ](https://github.com/tenali28/TENter-AI)

## Project Status

This frontend is under active development. Features, documentation, and deployment configuration may evolve as the project is improved.