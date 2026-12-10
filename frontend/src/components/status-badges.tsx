import { ArrowUpRight, CheckCircle2, CircleDashed, ShieldX } from "lucide-react";

import type { Decision } from "@/api/schemas";
import { Badge } from "@/components/ui/badge";

export { SeverityBadge } from "@/components/findings/SeverityBadge";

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
