import { z } from "zod";

/** Severidad normalizada por el motor. */
export const severitySchema = z.enum(["low", "medium", "high", "critical"]);
export type Severity = z.infer<typeof severitySchema>;

/** Decisión determinista o humana sobre un hallazgo. */
export const decisionSchema = z.enum([
  "pending",
  "escalated",
  "dismissed",
  "false_positive",
]);
export type Decision = z.infer<typeof decisionSchema>;

/** Cita textual extraída del evento y su resultado de verificación. */
export const claimSchema = z.object({
  id: z.string(),
  event_id: z.string(),
  quote: z.string(),
  verified: z.boolean(),
  reason: z.string(),
});
export type Claim = z.infer<typeof claimSchema>;

/** Propuesta estructurada del proveedor LLM. */
export const llmTriageSchema = z.object({
  severity: severitySchema,
  rationale: z.string(),
  claims: z.array(claimSchema),
});
export type LLMTriage = z.infer<typeof llmTriageSchema>;

/** Evento normalizado tal como lo devuelve la API. */
export const eventSchema = z.object({
  id: z.string(),
  timestamp: z.string(),
  ip: z.string(),
  method: z.string(),
  path: z.string(),
  query: z.union([z.record(z.string(), z.string()), z.string()]),
  body: z.string().nullable(),
  headers: z.record(z.string(), z.string()),
  raw: z.string(),
  source: z.string(),
});
export type Event = z.infer<typeof eventSchema>;

/** Regla del catálogo de firmas. */
export const ruleSchema = z.object({
  id: z.string(),
  name: z.string(),
  category: z.string(),
  severity: severitySchema,
  patterns: z.array(z.string()),
  enabled: z.boolean(),
  description: z.string(),
});
export type Rule = z.infer<typeof ruleSchema>;

/** Fila de la tabla de hallazgos. */
export const findingSummarySchema = z.object({
  id: z.string(),
  event_id: z.string(),
  rule_id: z.string(),
  rule_name: z.string(),
  category: z.string(),
  matcher: z.string(),
  evidence: z.string(),
  severity_base: severitySchema,
  severity_llm: severitySchema.nullable(),
  decision: decisionSchema,
  claims_verified: z.number(),
  claims_rejected: z.number(),
  event_ip: z.string(),
  event_method: z.string(),
  event_path: z.string(),
  event_timestamp: z.string(),
});
export type FindingSummary = z.infer<typeof findingSummarySchema>;

/** Detalle auditable con evento crudo, regla y claims. */
export const findingDetailSchema = findingSummarySchema.extend({
  event: eventSchema,
  rule: ruleSchema.nullable(),
  llm_triage: llmTriageSchema.nullable(),
  decision_note: z.string(),
});
export type FindingDetail = z.infer<typeof findingDetailSchema>;

/** Conteos agregados del dashboard. */
export const metricsSummarySchema = z.object({
  total_events: z.number(),
  total_findings: z.number(),
  claims_verified: z.number(),
  claims_rejected: z.number(),
  by_severity: z.record(z.string(), z.number()),
  by_decision: z.record(z.string(), z.number()),
});
export type MetricsSummary = z.infer<typeof metricsSummarySchema>;

export const decisionActionSchema = z.enum([
  "escalated",
  "dismissed",
  "false_positive",
]);
export type DecisionAction = z.infer<typeof decisionActionSchema>;

export const decisionRequestSchema = z.object({
  action: decisionActionSchema,
  note: z.string().max(2000),
});
export type DecisionRequest = z.infer<typeof decisionRequestSchema>;

/** Configuración efectiva del proveedor LLM (API Key enmascarada). */
export const configSchema = z.object({
  provider: z.string(),
  model: z.string(),
  base_url: z.string(),
  api_key: z.string(),
  has_api_key: z.boolean(),
});
export type Config = z.infer<typeof configSchema>;

/** Cambios enviados a `PUT /api/config`; la API Key es opcional. */
export const configUpdateSchema = z.object({
  llm_provider: z.string().min(1),
  llm_base_url: z.string(),
  llm_model: z.string(),
  llm_api_key: z.string().optional(),
});
export type ConfigUpdate = z.infer<typeof configUpdateSchema>;

/** Resumen devuelto por la subida de un log. */
export const scanSummarySchema = z.object({
  filename: z.string(),
  source: z.string(),
  events_processed: z.number(),
  findings_detected: z.number(),
  claims_verified: z.number(),
  claims_rejected: z.number(),
  by_severity: z.record(z.string(), z.number()),
  by_decision: z.record(z.string(), z.number()),
  warning: z.string().nullable().optional(),
});
export type ScanSummary = z.infer<typeof scanSummarySchema>;

/** Conteos eliminados por el reset manual del estado en memoria. */
export const dataResetSchema = z.object({
  cleared_events: z.number(),
  cleared_findings: z.number(),
});
export type DataReset = z.infer<typeof dataResetSchema>;

/** Modelo gratuito descubierto dinámicamente en OpenRouter. */
export const llmModelSchema = z.object({
  id: z.string(),
  name: z.string(),
});
export type LLMModel = z.infer<typeof llmModelSchema>;

/** Resumen de un escaneo conservado en el historial del backend. */
export const scanHistoryItemSchema = z.object({
  id: z.string(),
  filename: z.string(),
  timestamp: z.string(),
  source: z.string(),
  events_count: z.number(),
  findings_count: z.number(),
  claims_verified: z.number(),
  claims_rejected: z.number(),
  by_severity: z.record(z.string(), z.number()),
  by_decision: z.record(z.string(), z.number()),
  warning: z.string().nullable().optional(),
});
export type ScanHistoryItem = z.infer<typeof scanHistoryItemSchema>;
