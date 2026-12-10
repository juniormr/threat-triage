import { z } from "zod";

/**
 * Esquemas de respuesta compartidos por la API y el frontend.
 *
 * Los modelos de dominio (Event, Finding, Rule) se incorporarán cuando los
 * endpoints de la Fase 4 estén implementados.
 */
export const stubResponseSchema = z.object({
  status: z.string(),
});

export type StubResponse = z.infer<typeof stubResponseSchema>;

export const healthResponseSchema = z.object({
  status: z.literal("ok"),
});

export type HealthResponse = z.infer<typeof healthResponseSchema>;
