import {
  keepPreviousData,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import {
  clearData,
  fetchConfig,
  fetchFinding,
  fetchFindings,
  fetchHistory,
  fetchMetrics,
  fetchModels,
  retryTriage,
  submitDecision,
  updateConfig,
  uploadScan,
} from "./client";
import type { ConfigUpdate, DecisionAction } from "./schemas";
import { queryKeys } from "@/hooks/queryKeys";

/** Obtiene las métricas agregadas del dashboard. */
export function useMetrics() {
  return useQuery({
    queryKey: queryKeys.metrics,
    queryFn: fetchMetrics,
  });
}

/** Lista los hallazgos, opcionalmente filtrados por severidad en el servidor. */
export function useFindings(filters?: { severity?: string }) {
  return useQuery({
    queryKey: queryKeys.findingsList(filters?.severity),
    queryFn: () => fetchFindings(filters),
    placeholderData: keepPreviousData,
  });
}

/** Obtiene el detalle auditable de un hallazgo. */
export function useFinding(findingId: string | undefined) {
  return useQuery({
    queryKey: queryKeys.findingDetail(findingId ?? ""),
    queryFn: () => fetchFinding(findingId as string),
    enabled: Boolean(findingId),
    placeholderData: keepPreviousData,
  });
}

/** Registra una decisión humana y refresca detalle, lista y métricas. */
export function useSubmitDecision(findingId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (payload: { action: DecisionAction; note: string }) =>
      submitDecision(findingId, payload),
    onSuccess: (data) => {
      queryClient.setQueryData(queryKeys.findingDetail(findingId), data);
      void queryClient.invalidateQueries({ queryKey: queryKeys.findings });
      void queryClient.invalidateQueries({ queryKey: queryKeys.metrics });
    },
  });
}

/** Reintenta el triaje con IA de un hallazgo y refresca su detalle. */
export function useRetryTriage(findingId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => retryTriage(findingId),
    onSuccess: () => {
      void queryClient.invalidateQueries({
        queryKey: queryKeys.findingDetail(findingId),
      });
      void queryClient.invalidateQueries({ queryKey: queryKeys.findings });
      void queryClient.invalidateQueries({ queryKey: queryKeys.metrics });
    },
  });
}

/** Sube un log y ejecuta ingesta, detección y triaje en el backend. */
export function useScan() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (file: File) => uploadScan(file),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.findings });
      void queryClient.invalidateQueries({ queryKey: queryKeys.metrics });
      void queryClient.invalidateQueries({ queryKey: queryKeys.history });
    },
  });
}

/** Reinicia el estado en memoria del backend y refresca el dashboard. */
export function useClearData() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: clearData,
    onSuccess: () => {
      queryClient.setQueryData(queryKeys.findings, []);
      void queryClient.invalidateQueries({ queryKey: queryKeys.findings });
      void queryClient.invalidateQueries({ queryKey: queryKeys.metrics });
      void queryClient.invalidateQueries({ queryKey: queryKeys.history });
    },
  });
}

/** Obtiene la configuración efectiva del proveedor LLM. */
export function useConfig() {
  return useQuery({
    queryKey: queryKeys.config,
    queryFn: fetchConfig,
  });
}

/** Obtiene el catálogo de modelos gratuitos de OpenRouter. */
export function useModels(enabled = true) {
  return useQuery({
    queryKey: queryKeys.models,
    queryFn: fetchModels,
    enabled,
    staleTime: 5 * 60_000,
    retry: false,
  });
}

/** Recupera los últimos escaneos para el historial del menú lateral. */
export function useHistory() {
  return useQuery({
    queryKey: queryKeys.history,
    queryFn: fetchHistory,
    staleTime: 30_000,
  });
}

/** Guarda la configuración en memoria del backend sin reiniciar el servidor. */
export function useUpdateConfig() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (payload: ConfigUpdate) => updateConfig(payload),
    onSuccess: (data) => {
      queryClient.setQueryData(queryKeys.config, data);
    },
  });
}
