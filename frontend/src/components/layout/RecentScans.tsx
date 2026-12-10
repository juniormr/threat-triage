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
        <History className="h-3.5 w-3.5 text-slate-600" aria-hidden="true" />
        <p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-slate-600">
          Historial reciente
        </p>
      </div>

      {history.isPending ? (
        <p className="px-3 text-[11px] text-slate-500">Cargando historial…</p>
      ) : history.isError ? (
        <p className="px-3 text-[11px] leading-4 text-red-300/80">
          No se pudo cargar el historial.
        </p>
      ) : scans.length === 0 ? (
        <p className="px-3 text-[11px] leading-4 text-slate-500">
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
                    "w-full rounded-md px-3 py-2 text-left transition-colors",
                    isSelected
                      ? "bg-slate-800/80 text-slate-100"
                      : "text-slate-300 hover:bg-slate-800/50",
                  )}
                >
                  <span className="flex items-center justify-between gap-2">
                    <span className="truncate text-xs font-medium">
                      {scan.filename}
                    </span>
                    <ChevronRight
                      className={cn(
                        "h-3.5 w-3.5 shrink-0 text-slate-600 transition-transform",
                        isSelected && "rotate-90",
                      )}
                      aria-hidden="true"
                    />
                  </span>
                  <span className="mt-0.5 flex items-center gap-1.5 text-[10px] text-slate-500">
                    <Clock3 className="h-3 w-3" aria-hidden="true" />
                    {formatDate(scan.timestamp)}
                  </span>
                  <span className="mt-0.5 block text-[10px] text-slate-500">
                    {scan.events_count} eventos · {scan.findings_count} hallazgos
                  </span>
                </button>
              </li>
            );
          })}
        </ul>
      )}

      {selected ? (
        <div className="mt-2 rounded-lg border border-slate-800 bg-slate-900/70 p-3">
          <div className="flex items-start justify-between gap-2">
            <p className="truncate text-xs font-semibold text-slate-100">
              {selected.filename}
            </p>
            <button
              type="button"
              onClick={() => setSelectedId(null)}
              aria-label="Cerrar resumen del escaneo"
              className="text-slate-500 transition-colors hover:text-slate-200"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>

          <dl className="mt-2 grid grid-cols-2 gap-2 text-[10px]">
            <div>
              <dt className="uppercase tracking-wide text-slate-500">Eventos</dt>
              <dd className="font-semibold text-slate-200">
                {selected.events_count}
              </dd>
            </div>
            <div>
              <dt className="uppercase tracking-wide text-slate-500">Hallazgos</dt>
              <dd className="font-semibold text-slate-200">
                {selected.findings_count}
              </dd>
            </div>
            <div>
              <dt className="uppercase tracking-wide text-slate-500">Claims OK</dt>
              <dd className="font-semibold text-emerald-300">
                {selected.claims_verified}
              </dd>
            </div>
            <div>
              <dt className="uppercase tracking-wide text-slate-500">Rechazados</dt>
              <dd className="font-semibold text-red-300">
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
            <p className="mt-2 text-[10px] leading-4 text-amber-300">
              {selected.warning}
            </p>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
