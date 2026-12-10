import { Link } from "react-router-dom";
import {
  AlarmClock,
  CheckCircle2,
  FileSearch,
  ShieldAlert,
  ShieldX,
  Trash2,
  UploadCloud,
} from "lucide-react";

import { useClearData, useFindings, useMetrics } from "@/api/queries";
import { EmptyState as OnboardingEmptyState } from "@/components/common/EmptyState";
import { WorkflowStepper } from "@/components/dashboard/WorkflowStepper";
import { EmptyState, ErrorState, LoadingState } from "@/components/feedback";
import { MetricCard } from "@/components/MetricCard";
import { ScanUpload } from "@/components/ScanUpload";
import { SeverityChart } from "@/components/SeverityChart";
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
import { formatDate, formatRatio } from "@/lib/format";

export function DashboardPage() {
  const metrics = useMetrics();
  const findings = useFindings();
  const clearData = useClearData();

  if (metrics.isPending) {
    return <LoadingState label="Cargando métricas del motor…" />;
  }

  if (metrics.isError) {
    return <ErrorState message={metrics.error.message} />;
  }

  const data = metrics.data;
  const totalClaims = data.claims_verified + data.claims_rejected;
  const recent = findings.data?.slice(0, 6) ?? [];
  const hasData = data.total_events > 0 || data.total_findings > 0;

  const pageHeader = (
    <header className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
      <div>
        <p className="text-xs font-medium uppercase tracking-[0.24em] text-primary">
          Threat Triage
        </p>
        <h1 className="mt-1 text-2xl font-semibold tracking-tight text-foreground sm:text-3xl">
          Panel de control
        </h1>
        <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">
          Detección determinista, propuestas del LLM y verificación literal de
          cada cita. Lo que no está en el log no cuenta como evidencia.
        </p>
      </div>
      <div className="flex flex-col items-end gap-2">
        <div className="flex flex-wrap items-center justify-end gap-2">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => clearData.mutate()}
            disabled={clearData.isPending || !hasData}
          >
            <Trash2 className="h-4 w-4" />
            {clearData.isPending ? "Limpiando…" : "Limpiar datos"}
          </Button>
          <ScanUpload />
        </div>
        {clearData.error ? (
          <p className="max-w-sm text-right text-xs leading-4 text-red-600 dark:text-red-400">
            {clearData.error instanceof Error
              ? clearData.error.message
              : "No se pudieron limpiar los datos."}
          </p>
        ) : null}
      </div>
    </header>
  );

  if (!hasData) {
    return (
      <div className="space-y-6">
        {pageHeader}
        <WorkflowStepper />
        <OnboardingEmptyState
          icon={UploadCloud}
          title="Sube un log para comenzar a analizar"
          description="Carga un access.log nginx y el motor ejecutará la detección determinista, el triaje con IA y la verificación de cada cita."
          action={<ScanUpload />}
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {pageHeader}
      <WorkflowStepper />

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          label="Eventos ingeridos"
          value={data.total_events}
          hint="Líneas nginx normalizadas"
          icon={FileSearch}
          accent="cyan"
        />
        <MetricCard
          label="Hallazgos"
          value={data.total_findings}
          hint="Coincidencias de reglas"
          icon={ShieldAlert}
          accent="amber"
        />
        <MetricCard
          label="Claims verificados"
          value={data.claims_verified}
          hint="Citas literales comprobadas"
          icon={CheckCircle2}
          accent="emerald"
        />
        <MetricCard
          label="Claims rechazados"
          value={data.claims_rejected}
          hint="Citas inventadas o inválidas"
          icon={ShieldX}
          accent="red"
        />
      </section>

      <section className="grid gap-6 xl:grid-cols-2">
        <SeverityChart bySeverity={data.by_severity} />

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <AlarmClock className="h-4 w-4 text-muted-foreground" aria-hidden="true" />
              <CardTitle>Integridad de la evidencia</CardTitle>
            </div>
            <CardDescription>
              Proporción de claims que superaron la verificación determinista.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-5">
            <div>
              <div className="flex items-end justify-between">
                <span className="text-3xl font-semibold tabular-nums text-foreground">
                  {formatRatio(data.claims_verified, totalClaims)}
                </span>
                <span className="text-sm text-muted-foreground">
                  {data.claims_verified} de {totalClaims} claims
                </span>
              </div>
              <div className="mt-3 flex h-1.5 overflow-hidden rounded-full bg-muted">
                <div
                  className="bg-emerald-500"
                  style={{
                    width: `${totalClaims === 0 ? 0 : (data.claims_verified / totalClaims) * 100}%`,
                  }}
                />
                <div
                  className="bg-red-500"
                  style={{
                    width: `${totalClaims === 0 ? 0 : (data.claims_rejected / totalClaims) * 100}%`,
                  }}
                />
              </div>
            </div>

            <div className="grid grid-cols-3 gap-3 border-t border-dashed border-border pt-4">
              <div>
                <p className="text-[11px] uppercase tracking-wide text-muted-foreground">
                  Escalados
                </p>
                <p className="mt-1 text-lg font-semibold tabular-nums text-red-600 dark:text-red-400">
                  {data.by_decision.escalated ?? 0}
                </p>
              </div>
              <div>
                <p className="text-[11px] uppercase tracking-wide text-muted-foreground">
                  Pendientes
                </p>
                <p className="mt-1 text-lg font-semibold tabular-nums text-amber-600 dark:text-amber-400">
                  {data.by_decision.pending ?? 0}
                </p>
              </div>
              <div>
                <p className="text-[11px] uppercase tracking-wide text-muted-foreground">
                  Falsos positivos
                </p>
                <p className="mt-1 text-lg font-semibold tabular-nums text-emerald-600 dark:text-emerald-400">
                  {data.by_decision.false_positive ?? 0}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      </section>

      <Card>
        <CardHeader className="flex-row items-center justify-between">
          <div>
            <CardTitle>Hallazgos recientes</CardTitle>
            <CardDescription>
              Los primeros hallazgos del lote cargado por el motor.
            </CardDescription>
          </div>
          <Link
            to="/findings"
            className="text-xs font-medium text-primary hover:text-primary/80"
          >
            Ver todos →
          </Link>
        </CardHeader>
        <CardContent>
          {findings.isPending ? (
            <LoadingState label="Cargando hallazgos…" />
          ) : findings.isError ? (
            <ErrorState message={findings.error.message} />
          ) : recent.length === 0 ? (
            <EmptyState
              title="Todavía no hay hallazgos"
              description="Ejecuta `scan` o sube un log nginx desde el botón Analizar log para poblar el dashboard."
            />
          ) : (
            <div className="divide-y divide-border">
              {recent.map((finding) => (
                <Link
                  key={finding.id}
                  to={`/findings/${encodeURIComponent(finding.id)}`}
                  className="flex flex-col gap-2 py-3 transition-colors hover:bg-muted/50 sm:flex-row sm:items-center sm:justify-between sm:px-2"
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-foreground">
                      {finding.rule_name}
                    </p>
                    <p className="truncate font-mono text-xs text-muted-foreground">
                      {finding.id} · {finding.event_ip} · {finding.event_path}
                    </p>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <ClaimCountBadge
                      verified={finding.claims_verified}
                      rejected={finding.claims_rejected}
                    />
                    <SeverityBadge severity={finding.severity_base} />
                    <DecisionBadge decision={finding.decision} />
                    <span className="hidden text-xs text-muted-foreground sm:inline">
                      {formatDate(finding.event_timestamp)}
                    </span>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
