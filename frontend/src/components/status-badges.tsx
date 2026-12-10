import { ArrowUpRight, CheckCircle2, CircleDashed, ShieldX } from "lucide-react";

import type { Decision, Severity } from "@/api/schemas";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

const severityStyles: Record<Severity, string> = {
  critical: "border-red-500/50 bg-red-500/15 text-red-300",
  high: "border-orange-500/50 bg-orange-500/15 text-orange-300",
  medium: "border-amber-500/50 bg-amber-500/15 text-amber-300",
  low: "border-emerald-500/50 bg-emerald-500/15 text-emerald-300",
};

const severityLabels: Record<Severity, string> = {
  critical: "Crítica",
  high: "Alta",
  medium: "Media",
  low: "Baja",
};

export function SeverityBadge({ severity }: { severity: Severity }) {
  return (
    <Badge className={cn("border", severityStyles[severity])}>
      <span
        className={cn(
          "h-1.5 w-1.5 rounded-full",
          severity === "critical" && "bg-red-400",
          severity === "high" && "bg-orange-400",
          severity === "medium" && "bg-amber-400",
          severity === "low" && "bg-emerald-400",
        )}
      />
      {severityLabels[severity]}
    </Badge>
  );
}

const decisionConfig: Record<
  Decision,
  { label: string; variant: "success" | "danger" | "warning" | "info" | "muted"; Icon: typeof ArrowUpRight }
> = {
  escalated: { label: "Escalado", variant: "danger", Icon: ArrowUpRight },
  dismissed: { label: "Descartado", variant: "muted", Icon: ShieldX },
  pending: { label: "Pendiente", variant: "warning", Icon: CircleDashed },
  false_positive: {
    label: "Falso positivo",
    variant: "success",
    Icon: CheckCircle2,
  },
};

export function DecisionBadge({ decision }: { decision: Decision }) {
  const config = decisionConfig[decision];
  const Icon = config.Icon;
  return (
    <Badge variant={config.variant}>
      <Icon className="h-3 w-3" />
      {config.label}
    </Badge>
  );
}

export function ClaimCountBadge({
  verified,
  rejected,
}: {
  verified: number;
  rejected: number;
}) {
  const total = verified + rejected;
  if (total === 0) {
    return <Badge variant="muted">Sin claims</Badge>;
  }
  return (
    <Badge variant={rejected > 0 ? "warning" : "success"}>
      {verified}/{total} verificados
    </Badge>
  );
}
