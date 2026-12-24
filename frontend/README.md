# TENter AI Frontend

React + TypeScript frontend powered by Vite.

## Requirements

- Node.js compatible with the Vite version in `package.json`
- npm
- TENter AI backend running locally or a reachable deployed API

## Local development

1. Install dependencies:

   ```bash
   npm install
   ```

2. Create a local environment file:

   ```bash
   cp .env.example .env.local
   ```

   On Windows PowerShell, use:

   ```powershell
   Copy-Item .env.example .env.local
   ```

3. Set `VITE_API_BASE_URL` in `.env.local` to the backend API base URL. The example file uses `http://localhost:8000/api/v1`, which matches the usual local FastAPI development address.

4. Start the frontend:

   ```bash
   npm run dev
   ```

## Environment configuration

| Variable | Purpose |
| --- | --- |
| `VITE_API_BASE_URL` | Backend API base URL, including the `/api/v1` prefix |

If `VITE_API_BASE_URL` is not set, development uses `http://localhost:8000/api/v1` and production builds fall back to the existing TENter AI Render API URL.

For a production frontend host, set `VITE_API_BASE_URL` in that host's build-time environment variables. Vite embeds `VITE_*` values into the client bundle, so never put passwords, signing keys, private tokens or other secrets in this variable.

The backend must allow the deployed frontend origin through its CORS configuration.

## Quality checks

Run these from the `frontend` directory:

```bash
npm run lint
npm run build
```

## Available scripts

- `npm run dev` — start the Vite development server
- `npm run build` — run TypeScript project checks and create a production build
- `npm run lint` — run ESLint
- `npm run preview` — preview the production build locally
