import { Badge } from "@/components/ui/badge";
import type { Decision } from "@/api/schemas";
import { decisionMeta } from "@/lib/severity";

export function DecisionBadge({ decision }: { decision: Decision }) {
  const meta = decisionMeta[decision];
  return <Badge variant={meta.badge}>{meta.label}</Badge>;
}
