import { useState } from "react";
import { Link } from "react-router-dom";
import { Filter, Search } from "lucide-react";

import { useFindings } from "@/api/queries";
import type { Severity } from "@/api/schemas";
import { EmptyState, ErrorState, LoadingState } from "@/components/feedback";
import {
  ClaimCountBadge,
  DecisionBadge,
  SeverityBadge,
} from "@/components/status-badges";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { formatDate } from "@/lib/format";

const severityOptions: Array<{ value: Severity | "all"; label: string }> = [
  { value: "all", label: "Todas" },
  { value: "critical", label: "Crítica" },
  { value: "high", label: "Alta" },
  { value: "medium", label: "Media" },
  { value: "low", label: "Baja" },
];

export function FindingsPage() {
  const [severity, setSeverity] = useState<Severity | "all">("all");
  const findings = useFindings(
    severity === "all" ? undefined : { severity },
  );

  return (
    <div className="space-y-6">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <p className="text-xs font-medium uppercase tracking-[0.24em] text-primary">
            Threat Triage
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-foreground sm:text-3xl">
            Hallazgos
          </h1>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">
            Revisa la detección determinista, la propuesta del LLM y cuántas
            citas sobrevivieron a la verificación.
          </p>
        </div>
        <div className="rounded-lg border border-border bg-card/60 px-4 py-3 text-right">
          <p className="text-[11px] uppercase tracking-wide text-muted-foreground">
            Hallazgos mostrados
          </p>
          <p className="text-2xl font-semibold tabular-nums text-foreground">
            {findings.data?.length ?? "—"}
          </p>
        </div>
      </header>

      <Card>
        <CardHeader className="flex-row flex-wrap items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-2">
              <Filter className="h-4 w-4 text-muted-foreground" aria-hidden="true" />
              <CardTitle>Filtros</CardTitle>
            </div>
            <CardDescription>Filtra por la severidad base de la regla.</CardDescription>
          </div>
          <div className="flex flex-wrap gap-2">
            {severityOptions.map((option) => (
              <Button
                key={option.value}
                size="sm"
                variant={severity === option.value ? "default" : "outline"}
                onClick={() => setSeverity(option.value)}
              >
                {option.label}
              </Button>
            ))}
          </div>
        </CardHeader>
        <CardContent>
          {findings.isPending ? (
            <LoadingState label="Cargando hallazgos…" />
          ) : findings.isError ? (
            <ErrorState message={findings.error.message} />
          ) : findings.data.length === 0 ? (
            <EmptyState
              title="No hay hallazgos para este filtro"
              description="Prueba con otra severidad o analiza un log desde el dashboard."
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[900px] border-collapse text-left text-sm">
                <thead>
                  <tr className="border-b border-border text-[11px] uppercase tracking-wide text-muted-foreground">
                    <th className="pb-3 pr-4 font-medium">ID</th>
                    <th className="pb-3 pr-4 font-medium">Regla</th>
                    <th className="pb-3 pr-4 font-medium">IP</th>
                    <th className="pb-3 pr-4 font-medium">Severidad</th>
                    <th className="pb-3 pr-4 font-medium">Decisión</th>
                    <th className="pb-3 pr-4 font-medium">Claims</th>
                    <th className="pb-3 pr-4 font-medium">Evento</th>
                  </tr>
                </thead>
                <tbody>
                  {findings.data.map((finding) => (
                    <tr
                      key={finding.id}
                      className="border-b border-border transition-colors last:border-0 hover:bg-muted/50"
                    >
                      <td className="py-3 pr-4">
                        <Link
                          to={`/findings/${encodeURIComponent(finding.id)}`}
                          className="whitespace-nowrap font-mono text-sm text-primary transition-colors hover:text-primary/80"
                        >
                          {finding.id}
                        </Link>
                        <p className="mt-0.5 text-xs text-muted-foreground">
                          {formatDate(finding.event_timestamp)}
                        </p>
                      </td>
                      <td className="py-3 pr-4">
                        <p className="font-medium text-foreground">{finding.rule_name}</p>
                        <p className="text-xs text-muted-foreground">{finding.rule_id}</p>
                      </td>
                      <td className="py-3 pr-4 font-mono text-sm text-foreground/90">
                        {finding.event_ip}
                      </td>
                      <td className="py-3 pr-4">
                        <SeverityBadge severity={finding.severity_base} />
                      </td>
                      <td className="py-3 pr-4">
                        <DecisionBadge decision={finding.decision} />
                      </td>
                      <td className="py-3 pr-4">
                        <ClaimCountBadge
                          verified={finding.claims_verified}
                          rejected={finding.claims_rejected}
                        />
                      </td>
                      <td className="max-w-[240px] py-3 pr-4">
                        <p className="truncate font-mono text-xs text-muted-foreground">
                          {finding.event_method} {finding.event_path}
                        </p>
                        <p className="truncate font-mono text-xs text-muted-foreground/80">
                          {finding.evidence}
                        </p>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      <p className="flex items-center gap-1.5 text-xs text-muted-foreground">
        <Search className="h-3 w-3" aria-hidden="true" />
        Los detalles incluyen el evento crudo y el motivo de cada claim rechazado.
      </p>
    </div>
  );
}
