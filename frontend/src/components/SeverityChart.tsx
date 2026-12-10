import { BarChart3 } from "lucide-react";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { SEVERITY_ORDER, severityMeta } from "@/lib/severity";
import { cn } from "@/lib/utils";

const order = SEVERITY_ORDER;

export function SeverityChart({
  bySeverity,
}: {
  bySeverity: Record<string, number>;
}) {
  const values = order.map((severity) => ({
    severity,
    count: bySeverity[severity] ?? 0,
  }));
  const total = values.reduce((sum, item) => sum + item.count, 0);
  const max = Math.max(1, ...values.map((item) => item.count));

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <BarChart3 className="h-4 w-4 text-muted-foreground" aria-hidden="true" />
          <CardTitle>Distribución por severidad</CardTitle>
        </div>
        <CardDescription>
          Severidad base asignada por las reglas deterministas.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {values.map(({ severity, count }) => (
          <div key={severity} className="space-y-1.5">
            <div className="flex items-center justify-between text-sm">
              <span className="font-medium text-foreground/90">
                {severityMeta[severity].label}
              </span>
              <span className="tabular-nums text-muted-foreground">
                {count} {total > 0 ? `(${Math.round((count / total) * 100)}%)` : ""}
              </span>
            </div>
            <div className="h-1.5 overflow-hidden rounded-full bg-muted">
              <div
                className={cn(
                  "h-full rounded-full transition-all",
                  severityMeta[severity].bar,
                )}
                style={{ width: `${(count / max) * 100}%` }}
              />
            </div>
          </div>
        ))}
        <div className="flex items-center justify-between border-t border-dashed border-border pt-3 text-sm text-muted-foreground">
          <span>Total clasificado</span>
          <span className="font-semibold tabular-nums text-foreground">{total}</span>
        </div>
      </CardContent>
    </Card>
  );
}
