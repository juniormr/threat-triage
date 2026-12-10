import { Badge } from "@/components/ui/badge";
import type { Severity } from "@/api/schemas";
import { severityMeta } from "@/lib/severity";
import { cn } from "@/lib/utils";

export function SeverityBadge({
  severity,
  count,
}: {
  severity: Severity;
  count?: number;
}) {
  const meta = severityMeta[severity];
  return (
    <Badge variant={meta.badge}>
      <span className={cn("h-1.5 w-1.5 rounded-full", meta.dot)} aria-hidden="true" />
      {meta.label}
      {count !== undefined ? (
        <span className="font-mono tabular-nums">{count}</span>
      ) : null}
    </Badge>
  );
}
