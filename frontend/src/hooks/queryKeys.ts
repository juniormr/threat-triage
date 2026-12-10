/** Claves de caché de TanStack Query, centralizadas para invalidar con precisión. */
export const queryKeys = {
  findings: ["findings"] as const,
  findingsList: (severity?: string) => ["findings", "list", severity ?? "all"] as const,
  findingDetail: (id: string) => ["findings", "detail", id] as const,
  metrics: ["metrics", "summary"] as const,
  config: ["config"] as const,
  models: ["models"] as const,
  history: ["history"] as const,
};
