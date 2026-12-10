import { BarChart3 } from "lucide-react";

import type { Severity } from "@/api/schemas";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { cn } from "@/lib/utils";

const order: Severity[] = ["critical", "high", "medium", "low"];

const labels: Record<Severity, string> = {
  critical: "Crítica",
  high: "Alta",
  medium: "Media",
  low: "Baja",
};

const barColors: Record<Severity, string> = {
  critical: "bg-red-500",
  high: "bg-orange-500",
  medium: "bg-amber-400",
  low: "bg-emerald-500",
};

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
          <BarChart3 className="h-4 w-4 text-cyan-400" />
          <CardTitle>Distribución por severidad</CardTitle>
        </div>
        <CardDescription>
          Severidad base asignada por las reglas deterministas.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {values.map(({ severity, count }) => (
          <div key={severity} className="space-y-1.5">
            <div className="flex items-center justify-between text-xs">
              <span className="font-medium text-slate-300">{labels[severity]}</span>
              <span className="tabular-nums text-slate-400">
                {count} {total > 0 ? `(${Math.round((count / total) * 100)}%)` : ""}
              </span>
            </div>
            <div className="h-2 overflow-hidden rounded-full bg-slate-800">
              <div
                className={cn("h-full rounded-full transition-all", barColors[severity])}
                style={{ width: `${(count / max) * 100}%` }}
              />
            </div>
          </div>
        ))}
        <div className="flex items-center justify-between border-t border-slate-800 pt-3 text-xs text-slate-500">
          <span>Total clasificado</span>
          <span className="font-semibold text-slate-300">{total}</span>
        </div>
      </CardContent>
    </Card>
  );
}
