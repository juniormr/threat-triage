import {
  ArrowLeft,
  CalendarClock,
  FileSearch,
  Fingerprint,
  Globe2,
  Loader2,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  Terminal,
} from "lucide-react";
import { Link, useParams } from "react-router-dom";

import { useFinding, useRetryTriage } from "@/api/queries";
import { ErrorState } from "@/components/common/ErrorState";
import { DetailSkeleton } from "@/components/common/LoadingStates";
import { ClaimCard } from "@/components/findings/ClaimCard";
import { DecisionBadge } from "@/components/findings/DecisionBadge";
import { DecisionPanel } from "@/components/findings/DecisionPanel";
import { SeverityBadge } from "@/components/findings/SeverityBadge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { formatDate } from "@/lib/format";
import { severityMeta } from "@/lib/severity";

function MetaItem({
  icon: Icon,
  label,
  value,
}: {
  icon: typeof Globe2;
  label: string;
  value: string;
}) {
  return (
    <div className="flex items-center gap-2 rounded-md border border-border/70 bg-muted/40 px-2.5 py-1.5">
      <Icon className="h-3.5 w-3.5 shrink-0 text-muted-foreground" aria-hidden="true" />
      <span className="text-[11px] uppercase tracking-wider text-muted-foreground">{label}</span>
      <span className="truncate font-mono text-xs text-foreground">{value}</span>
    </div>
  );
}

export function FindingDetailPage() {
  const { findingId } = useParams<{ findingId: string }>();
  const findingQuery = useFinding(findingId);
  const retryTriage = useRetryTriage(findingId ?? "");

  if (findingQuery.isPending && !findingQuery.data) {
    return <DetailSkeleton />;
  }

  if (findingQuery.isError || !findingQuery.data) {
    return (
      <div className="space-y-5">
        <Button variant="ghost" size="sm" asChild>
          <Link to="/findings">
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Volver a hallazgos
          </Link>
        </Button>
        <ErrorState
          message={
            findingQuery.error instanceof Error
              ? findingQuery.error.message
              : "No se encontró el hallazgo solicitado."
          }
          onRetry={() => void findingQuery.refetch()}
        />
      </div>
    );
  }

  const finding = findingQuery.data;
  const claims = finding.llm_triage?.claims ?? [];
  const verified = claims.filter((claim) => claim.verified).length;
  const rejected = claims.length - verified;

  return (
    <div className="space-y-5">
      <Button variant="ghost" size="sm" asChild className="-ml-2">
        <Link to="/findings">
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          Volver a hallazgos
        </Link>
      </Button>

      <Card className="border-border bg-gradient-to-br from-card to-card dark:from-slate-800 dark:to-slate-900">
        <CardHeader className="space-y-3 pb-4">
          <div className="flex flex-wrap items-center gap-2">
            <SeverityBadge severity={finding.severity_base} />
            <DecisionBadge decision={finding.decision} />
            <Badge variant="muted" className="font-mono text-[10px]">
              {finding.rule_id}
            </Badge>
            <Badge variant="muted">{finding.category}</Badge>
          </div>
          <div className="space-y-1">
            <h1 className="text-2xl font-semibold tracking-tight text-foreground sm:text-3xl">
              {finding.rule_name}
            </h1>
            <p className="font-mono text-xs text-muted-foreground">{finding.id}</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <MetaItem icon={Globe2} label="IP" value={finding.event_ip} />
            <MetaItem icon={Fingerprint} label="Evento" value={finding.event_id} />
            <MetaItem icon={CalendarClock} label="Fecha" value={formatDate(finding.event_timestamp)} />
            <MetaItem icon={Terminal} label="Matcher" value={finding.matcher} />
          </div>
        </CardHeader>
        <CardContent>
          <div className="rounded-lg border border-cyan-500/20 bg-cyan-500/[0.06] px-4 py-3">
            <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-cyan-600 dark:text-cyan-300">
              Evidencia determinista
            </p>
            <code className="mt-1 block break-all font-mono text-sm text-cyan-900 dark:text-cyan-100">
              {finding.evidence}
            </code>
          </div>
        </CardContent>
      </Card>

      <div className="grid gap-5 lg:grid-cols-3">
        <div className="space-y-5 lg:col-span-2">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between gap-3">
                <div className="space-y-1">
                  <CardTitle>Evento original</CardTitle>
                  <CardDescription>Línea de log cruda tal como llegó al ingestor.</CardDescription>
                </div>
                <Badge variant="muted">{finding.event.source}</Badge>
              </div>
            </CardHeader>
            <CardContent>
              <pre className="overflow-x-auto whitespace-pre-wrap break-all rounded-lg border border-border bg-muted/40 p-4 font-mono text-xs leading-6 text-foreground">
                {finding.event.raw}
              </pre>
              <p className="mt-2 text-xs text-muted-foreground">
                La verificación contrasta cada cita contra esta línea y contra la ruta del evento.
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <ShieldAlert className="h-4 w-4 text-cyan-600 dark:text-cyan-400" aria-hidden="true" />
                <CardTitle>Detección determinista</CardTitle>
              </div>
              <CardDescription>
                Coincidencia literal producida por las reglas del catálogo.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <dl className="grid gap-3 sm:grid-cols-2">
                <div className="rounded-lg border border-border/70 bg-muted/40 p-3">
                  <dt className="text-[11px] uppercase tracking-wider text-muted-foreground">Regla</dt>
                  <dd className="mt-1 text-sm font-medium text-foreground">
                    {finding.rule?.name ?? finding.rule_name}
                  </dd>
                  <dd className="font-mono text-xs text-muted-foreground">{finding.rule_id}</dd>
                </div>
                <div className="rounded-lg border border-border/70 bg-muted/40 p-3">
                  <dt className="text-[11px] uppercase tracking-wider text-muted-foreground">
                    Severidad base
                  </dt>
                  <dd className="mt-1">
                    <SeverityBadge severity={finding.severity_base} />
                  </dd>
                  <dd className="mt-1 text-xs text-muted-foreground">
                    Propuesta LLM:{" "}
                    {finding.severity_llm
                      ? severityMeta[finding.severity_llm].label
                      : "sin triaje"}
                  </dd>
                </div>
                <div className="rounded-lg border border-border/70 bg-muted/40 p-3">
                  <dt className="text-[11px] uppercase tracking-wider text-muted-foreground">
                    Algoritmo
                  </dt>
                  <dd className="mt-1 font-mono text-sm text-foreground">{finding.matcher}</dd>
                </div>
                <div className="rounded-lg border border-border/70 bg-muted/40 p-3">
                  <dt className="text-[11px] uppercase tracking-wider text-muted-foreground">
                    Ruta observada
                  </dt>
                  <dd className="mt-1 break-all font-mono text-xs text-foreground">
                    {finding.event_path}
                  </dd>
                </div>
              </dl>
              {finding.rule ? (
                <p className="text-sm leading-6 text-muted-foreground">{finding.rule.description}</p>
              ) : null}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Sparkles className="h-4 w-4 text-amber-600 dark:text-amber-300" aria-hidden="true" />
                  <CardTitle>Triaje del LLM</CardTitle>
                </div>
                {finding.llm_triage ? (
                  <Badge variant="warning">
                    Propuesta {severityMeta[finding.llm_triage.severity].label.toLowerCase()}
                  </Badge>
                ) : null}
              </div>
              <CardDescription>
                Razonamiento del modelo. No es vinculante: solo los claims verificados sostienen la
                decisión.
              </CardDescription>
            </CardHeader>
            <CardContent>
              {finding.llm_triage ? (
                <div className="space-y-3">
                  <p className="text-sm leading-6 text-foreground/90">{finding.llm_triage.rationale}</p>
                  <div className="flex items-center gap-2 text-xs text-muted-foreground">
                    <FileSearch className="h-3.5 w-3.5" aria-hidden="true" />
                    {finding.llm_triage.claims.length} claims emitidos · {verified} verificados ·{" "}
                    {rejected} rechazados
                  </div>
                </div>
              ) : (
                <div className="space-y-3 rounded-lg border border-dashed border-border p-4">
                  <p className="text-sm text-muted-foreground">
                    Este hallazgo aún no tiene triaje de LLM. Reintenta el análisis con el
                    proveedor configurado en Ajustes.
                  </p>
                  <Button
                    type="button"
                    variant="secondary"
                    size="sm"
                    onClick={() => retryTriage.mutate()}
                    disabled={retryTriage.isPending}
                  >
                    {retryTriage.isPending ? (
                      <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                    ) : (
                      <RefreshCw className="h-4 w-4" aria-hidden="true" />
                    )}
                    {retryTriage.isPending ? "Analizando..." : "Reintentar Triaje con IA"}
                  </Button>
                  {retryTriage.isError ? (
                    <p className="rounded-md border border-red-500/30 bg-red-500/10 px-3 py-2 text-xs text-red-700 dark:text-red-200">
                      {retryTriage.error.message}
                    </p>
                  ) : null}
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        <div className="space-y-5">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between gap-2">
                <CardTitle>Claims verificados</CardTitle>
                <Badge variant="muted">{claims.length}</Badge>
              </div>
              <CardDescription>
                Cada cita debe existir literalmente en el evento original.
              </CardDescription>
              <div className="flex flex-wrap gap-2 pt-1">
                <Badge variant="success">{verified} verificados</Badge>
                <Badge variant="danger">{rejected} rechazados</Badge>
              </div>
            </CardHeader>
            <CardContent className="space-y-3">
              {claims.length === 0 ? (
                <p className="rounded-lg border border-dashed border-border p-4 text-sm text-muted-foreground">
                  No hay claims para revisar en este hallazgo.
                </p>
              ) : (
                claims.map((claim, index) => (
                  <ClaimCard key={claim.id} claim={claim} index={index} />
                ))
              )}
              <p className="text-xs leading-5 text-muted-foreground">
                Un claim rechazado no puede sostener una escalada. El motivo indica si la cita no
                aparece en el evento o si referencia un evento distinto.
              </p>
            </CardContent>
          </Card>

          <DecisionPanel
            key={`${finding.id}-${finding.decision}-${finding.decision_note}`}
            finding={finding}
          />
        </div>
      </div>
    </div>
  );
}
