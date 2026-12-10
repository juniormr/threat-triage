import { z } from "zod";

import {
  configSchema,
  configUpdateSchema,
  decisionRequestSchema,
  findingDetailSchema,
  findingSummarySchema,
  metricsSummarySchema,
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
const API_BASE_URL = `${(
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000"
).replace(/\/$/, "")}/api`;

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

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

export function uploadScan(file: File) {
  const form = new FormData();
  form.append("file", file);
  form.append("matcher", "aho_corasick");
  return apiRequest("/scan", scanSummarySchema, {
    method: "POST",
    body: form,
  });
}
