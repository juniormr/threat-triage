import { Archive, ArrowUpRight, CheckCircle2, Loader2, ShieldCheck } from "lucide-react";
import { useState } from "react";

import type { DecisionAction, FindingDetail } from "@/api/schemas";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useSubmitDecision } from "@/api/queries";
import { decisionMeta } from "@/lib/severity";
import { cn } from "@/lib/utils";

const actions: {
  value: DecisionAction;
  label: string;
  description: string;
  icon: typeof ArrowUpRight;
  selected: string;
  idle: string;
}[] = [
  {
    value: "escalated",
    label: "Escalar",
    description: "Requiere respuesta del equipo.",
    icon: ArrowUpRight,
    selected:
      "border-red-500/30 bg-red-500/10 text-red-600 dark:text-red-400",
    idle: "border-border hover:border-red-500/30 hover:bg-red-500/5",
  },
  {
    value: "dismissed",
    label: "Descartar",
    description: "Revisado, sin acción inmediata.",
    icon: Archive,
    selected: "border-border bg-muted/70 text-foreground",
    idle: "border-border hover:bg-muted/50",
  },
  {
    value: "false_positive",
    label: "Falso positivo",
    description: "La evidencia no es accionable.",
    icon: ShieldCheck,
    selected:
      "border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400",
    idle: "border-border hover:border-emerald-500/30 hover:bg-emerald-500/5",
  },
];

interface DecisionPanelProps {
  finding: FindingDetail;
}

export function DecisionPanel({ finding }: DecisionPanelProps) {
  const [action, setAction] = useState<DecisionAction | null>(
    finding.decision === "pending" ? null : finding.decision,
  );
  const [note, setNote] = useState(finding.decision_note);
  const mutation = useSubmitDecision(finding.id);

  function submit() {
    if (!action) {
      return;
    }
    mutation.mutate({ action, note: note.trim() });
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between gap-2">
          <CardTitle>Decisión humana</CardTitle>
          <Badge variant={decisionMeta[finding.decision].badge}>
            {decisionMeta[finding.decision].label}
          </Badge>
        </div>
        <CardDescription>{decisionMeta[finding.decision].description}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid gap-2" role="group" aria-label="Acción de decisión">
          {actions.map((item) => {
            const Icon = item.icon;
            const selected = action === item.value;
            return (
              <button
                key={item.value}
                type="button"
                onClick={() => setAction(item.value)}
                aria-pressed={selected}
                className={cn(
                  "flex items-start gap-3 rounded-lg border px-3 py-2.5 text-left transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary/60",
                  selected ? item.selected : item.idle,
                )}
              >
                <Icon className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                <span>
                  <span className="block text-sm font-medium">{item.label}</span>
                  <span className="mt-0.5 block text-xs leading-5 text-muted-foreground">
                    {item.description}
                  </span>
                </span>
              </button>
            );
          })}
        </div>

        <div className="space-y-1.5">
          <label htmlFor="decision-note" className="text-xs font-medium text-foreground">
            Nota de auditoría <span className="text-muted-foreground">(opcional)</span>
          </label>
          <textarea
            id="decision-note"
            value={note}
            onChange={(event) => setNote(event.target.value)}
            maxLength={2000}
            rows={3}
            placeholder="Contexto, referencias o justificación de la decisión…"
            className="w-full resize-y rounded-md border border-input bg-background px-3 py-2 text-sm text-foreground transition-colors placeholder:text-muted-foreground/70 focus-visible:border-primary/60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary/20"
          />
          <p className="text-right text-xs text-muted-foreground">{note.length}/2000</p>
        </div>

        {mutation.isError ? (
          <p className="rounded-md border border-red-500/20 bg-red-500/10 px-3 py-2 text-sm text-red-600 dark:text-red-400">
            {mutation.error.message}
          </p>
        ) : null}

        {mutation.isSuccess ? (
          <p className="flex items-center gap-1.5 rounded-md border border-emerald-500/20 bg-emerald-500/10 px-3 py-2 text-sm text-emerald-600 dark:text-emerald-400">
            <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
            Decisión registrada.
          </p>
        ) : null}

        <Button className="w-full" onClick={submit} disabled={!action || mutation.isPending}>
          {mutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> : null}
          Guardar decisión
        </Button>
      </CardContent>
    </Card>
  );
}
