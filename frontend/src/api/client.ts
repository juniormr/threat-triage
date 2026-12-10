import { z } from "zod";

import {
  configSchema,
  configUpdateSchema,
  dataResetSchema,
  decisionRequestSchema,
  findingDetailSchema,
  findingSummarySchema,
  llmModelSchema,
  metricsSummarySchema,
  scanHistoryItemSchema,
  scanSummarySchema,
  type ConfigUpdate,
  type DecisionAction,
} from "./schemas";

/**
 * Cliente HTTP de la API.
 *
 * Centraliza la URL base, la validación de respuestas con Zod y el manejo de
 * errores. Las consultas concretas viven en `queries.ts`.
 */
const API_ROOT = (
  import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000"
)
  .trim()
  .replace(/\/+$/, "");
const API_BASE_URL = API_ROOT.endsWith("/api")
  ? API_ROOT
  : `${API_ROOT}/api`;

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

/** Error de plazo agotado en el navegador; nunca deja la UI esperando. */
export class RequestTimeoutError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "TimeoutError";
  }
}

/** Límite duro para el escaneo: cubre los timeouts internos del backend. */
const SCAN_TIMEOUT_MS = 60_000;

/** Límite duro para reintentar el triaje de un hallazgo concreto. */
const TRIAGE_TIMEOUT_MS = 60_000;

async function apiRequest<T>(
  path: string,
  schema: z.ZodType<T>,
  init: RequestInit = {},
): Promise<T> {
  const headers = new Headers(init.headers);

  if (
    init.body !== undefined &&
    !(init.body instanceof FormData) &&
    !headers.has("Content-Type")
  ) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers,
  });

  if (!response.ok) {
    throw new ApiError(await readError(response), response.status);
  }

  return schema.parse(await response.json());
}

async function readError(response: Response): Promise<string> {
  try {
    const payload: unknown = await response.json();
    if (
      typeof payload === "object" &&
      payload !== null &&
      "detail" in payload &&
      typeof payload.detail === "string"
    ) {
      return payload.detail;
    }
  } catch {
    // La respuesta no era JSON; se usa el mensaje genérico.
  }
  return `La API respondió con estado ${response.status}`;
}

export function fetchFindings(filters?: {
  severity?: string;
  decision?: string;
}): Promise<z.infer<typeof findingSummarySchema>[]> {
  const search = new URLSearchParams();
  if (filters?.severity) {
    search.set("severity", filters.severity);
  }
  if (filters?.decision) {
    search.set("decision", filters.decision);
  }
  const query = search.toString();
  const suffix = query ? `?${query}` : "";
  return apiRequest(`/findings${suffix}`, z.array(findingSummarySchema));
}

export function fetchFinding(findingId: string) {
  return apiRequest(
    `/findings/${encodeURIComponent(findingId)}`,
    findingDetailSchema,
  );
}

export function fetchMetrics() {
  return apiRequest("/metrics/summary", metricsSummarySchema);
}

export function submitDecision(
  findingId: string,
  payload: { action: DecisionAction; note: string },
) {
  const body = decisionRequestSchema.parse(payload);
  return apiRequest(
    `/findings/${encodeURIComponent(findingId)}/decision`,
    findingDetailSchema,
    {
      method: "POST",
      body: JSON.stringify(body),
    },
  );
}

/** Reintenta el triaje con IA de un hallazgo usando la configuración actual. */
export async function retryTriage(findingId: string) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), TRIAGE_TIMEOUT_MS);

  try {
    return await apiRequest(
      `/findings/${encodeURIComponent(findingId)}/triage`,
      findingDetailSchema,
      { method: "POST", signal: controller.signal },
    );
  } catch (error) {
    if (controller.signal.aborted) {
      throw new RequestTimeoutError(
        "El triaje excedió el tiempo límite. Revisa la disponibilidad del modelo.",
      );
    }
    throw error;
  } finally {
    clearTimeout(timeoutId);
  }
}

export function fetchConfig() {
  return apiRequest("/config", configSchema);
}

export function updateConfig(payload: ConfigUpdate) {
  const body = configUpdateSchema.parse(payload);
  return apiRequest("/config", configSchema, {
    method: "PUT",
    body: JSON.stringify(body),
  });
}

/** Elimina eventos y hallazgos en memoria para reiniciar el dashboard. */
export function clearData() {
  return apiRequest("/data", dataResetSchema, { method: "DELETE" });
}

/** Descubre los modelos gratuitos disponibles en OpenRouter. */
export function fetchModels() {
  return apiRequest("/models", z.array(llmModelSchema));
}

/** Recupera los últimos escaneos registrados por el backend. */
export function fetchHistory() {
  return apiRequest("/history", z.array(scanHistoryItemSchema));
}

export async function uploadScan(file: File) {
  const form = new FormData();
  form.append("file", file);
  form.append("matcher", "aho_corasick");

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), SCAN_TIMEOUT_MS);

  try {
    return await apiRequest("/scan", scanSummarySchema, {
      method: "POST",
      body: form,
      signal: controller.signal,
    });
  } catch (error) {
    if (controller.signal.aborted) {
      throw new RequestTimeoutError(
        "El análisis excedió el tiempo límite. Revisa tu conexión o la disponibilidad del modelo.",
      );
    }
    throw error;
  } finally {
    clearTimeout(timeoutId);
  }
}
