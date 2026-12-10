import { useState } from "react";
import { Clock3, ChevronRight, History, X } from "lucide-react";

import { useHistory } from "@/api/queries";
import { SeverityBadge } from "@/components/findings/SeverityBadge";
import { formatDate } from "@/lib/format";
import { SEVERITY_ORDER } from "@/lib/severity";
import { cn } from "@/lib/utils";

/**
 * Historial de escaneos del menú lateral.
 *
 * Al seleccionar un escaneo se muestra su resumen agregado. Los hallazgos
 * completos se consultan en la vista de Hallazgos del lote vigente.
 */
export function RecentScans() {
  const history = useHistory();
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const scans = history.data ?? [];
  const selected = scans.find((scan) => scan.id === selectedId) ?? null;

  return (
    <section aria-label="Historial reciente de escaneos">
      <div className="mb-2 flex items-center gap-2 px-3">
        <History className="h-3.5 w-3.5 text-muted-foreground" aria-hidden="true" />
        <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-muted-foreground">
          Historial reciente
        </p>
      </div>

      {history.isPending ? (
        <p className="px-3 text-xs text-muted-foreground">Cargando historial…</p>
      ) : history.isError ? (
        <p className="px-3 text-xs leading-5 text-red-600 dark:text-red-400">
          No se pudo cargar el historial.
        </p>
      ) : scans.length === 0 ? (
        <p className="px-3 text-xs leading-5 text-muted-foreground">
          Aún no hay escaneos. Sube un log para empezar.
        </p>
      ) : (
        <ul className="space-y-1">
          {scans.map((scan) => {
            const isSelected = selectedId === scan.id;
            return (
              <li key={scan.id}>
                <button
                  type="button"
                  onClick={() =>
                    setSelectedId(isSelected ? null : scan.id)
                  }
                  aria-expanded={isSelected}
                  className={cn(
                    "w-full rounded-md border px-3 py-2 text-left transition-colors",
                    isSelected
                      ? "border-border bg-muted/70 text-foreground"
                      : "border-transparent text-foreground/80 hover:bg-muted/50",
                  )}
                >
                  <span className="flex items-center justify-between gap-2">
                    <span className="truncate text-xs font-medium">
                      {scan.filename}
                    </span>
                    <ChevronRight
                      className={cn(
                        "h-3.5 w-3.5 shrink-0 text-muted-foreground transition-transform",
                        isSelected && "rotate-90",
                      )}
                      aria-hidden="true"
                    />
                  </span>
                  <span className="mt-0.5 flex items-center gap-1.5 text-[11px] text-muted-foreground">
                    <Clock3 className="h-3 w-3" aria-hidden="true" />
                    {formatDate(scan.timestamp)}
                  </span>
                  <span className="mt-0.5 block text-[11px] text-muted-foreground">
                    {scan.events_count} eventos · {scan.findings_count} hallazgos
                  </span>
                </button>
              </li>
            );
          })}
        </ul>
      )}

      {selected ? (
        <div className="mt-2 rounded-lg border border-border bg-card/70 p-3">
          <div className="flex items-start justify-between gap-2">
            <p className="truncate text-xs font-semibold text-foreground">
              {selected.filename}
            </p>
            <button
              type="button"
              onClick={() => setSelectedId(null)}
              aria-label="Cerrar resumen del escaneo"
              className="text-muted-foreground transition-colors hover:text-foreground focus-visible:ring-2 focus-visible:ring-primary"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>

          <dl className="mt-2 grid grid-cols-2 gap-2 text-[11px]">
            <div>
              <dt className="uppercase tracking-wide text-muted-foreground">Eventos</dt>
              <dd className="font-semibold tabular-nums text-foreground">
                {selected.events_count}
              </dd>
            </div>
            <div>
              <dt className="uppercase tracking-wide text-muted-foreground">Hallazgos</dt>
              <dd className="font-semibold tabular-nums text-foreground">
                {selected.findings_count}
              </dd>
            </div>
            <div>
              <dt className="uppercase tracking-wide text-muted-foreground">Claims OK</dt>
              <dd className="font-semibold tabular-nums text-emerald-600 dark:text-emerald-400">
                {selected.claims_verified}
              </dd>
            </div>
            <div>
              <dt className="uppercase tracking-wide text-muted-foreground">Rechazados</dt>
              <dd className="font-semibold tabular-nums text-red-600 dark:text-red-400">
                {selected.claims_rejected}
              </dd>
            </div>
          </dl>

          <div className="mt-2 flex flex-wrap gap-1">
            {SEVERITY_ORDER.map((severity) =>
              selected.by_severity[severity] ? (
                <SeverityBadge
                  key={severity}
                  severity={severity}
                  count={selected.by_severity[severity]}
                />
              ) : null,
            )}
          </div>

          {selected.warning ? (
            <p className="mt-2 text-[11px] leading-5 text-amber-600 dark:text-amber-400">
              {selected.warning}
            </p>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
