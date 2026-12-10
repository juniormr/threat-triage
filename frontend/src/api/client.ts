import { z } from "zod";

/**
 * Cliente HTTP mínimo de la API.
 *
 * Centraliza la URL base y la validación de respuestas con Zod. En la Fase 4 se
 * añadirán las consultas concretas de TanStack Query.
 */
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export async function apiRequest<T>(
  path: string,
  schema: z.ZodType<T>,
  init: RequestInit = {},
): Promise<T> {
  const headers = new Headers(init.headers);

  if (init.body !== undefined && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers,
  });

  if (!response.ok) {
    throw new ApiError(`La API respondió con estado ${response.status}`, response.status);
  }

  return schema.parse(await response.json());
}
