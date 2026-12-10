import { Badge } from "@/components/ui/badge";
import type { Severity } from "@/api/schemas";
import { severityMeta } from "@/lib/severity";

export function SeverityBadge({ severity }: { severity: Severity }) {
  const meta = severityMeta[severity];
  return <Badge variant={meta.badge}>{meta.label}</Badge>;
}
