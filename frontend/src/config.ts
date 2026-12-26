
const DEFAULT_API_BASE_URL = import.meta.env.DEV
  ? "http://localhost:8000/api/v1"
  : "https://tenter-ai-backend.onrender.com/api/v1";

const configuredApiBaseUrl = import.meta.env.VITE_API_BASE_URL?.trim();

export const API_BASE_URL = (
  configuredApiBaseUrl || DEFAULT_API_BASE_URL
).replace(/\/+$/, "");
