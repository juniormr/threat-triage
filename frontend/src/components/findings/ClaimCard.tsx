import { CheckCircle2, Quote, XCircle } from "lucide-react";

import type { Claim } from "@/api/schemas";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

interface ClaimCardProps {
  claim: Claim;
  index: number;
}

/** Cita del LLM con su veredicto determinista y el motivo. */
export function ClaimCard({ claim, index }: ClaimCardProps) {
  return (
    <article
      className={cn(
        "rounded-lg border p-4",
        claim.verified
          ? "border-emerald-500/20 bg-emerald-500/[0.04]"
          : "border-red-500/20 bg-red-500/[0.04]",
      )}
    >
      <header className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Badge variant={claim.verified ? "success" : "danger"}>
            {claim.verified ? (
              <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
            ) : (
              <XCircle className="h-3 w-3" aria-hidden="true" />
            )}
            {claim.verified ? "Verificado" : "Rechazado"}
          </Badge>
          <span className="text-xs font-medium text-muted-foreground">Claim {index + 1}</span>
        </div>
        <span className="max-w-[55%] truncate font-mono text-[11px] text-muted-foreground">
          {claim.id}
        </span>
      </header>

      <blockquote className="mt-3 flex gap-2 rounded-md border border-border bg-muted/40 p-3">
        <Quote className="mt-0.5 h-3.5 w-3.5 shrink-0 text-muted-foreground" aria-hidden="true" />
        <code className="break-all font-mono text-xs leading-5 text-foreground/90">
          {claim.quote}
        </code>
      </blockquote>

      <p
        className={cn(
          "mt-2.5 flex items-start gap-1.5 text-xs leading-5",
          claim.verified
            ? "text-emerald-600 dark:text-emerald-400"
            : "text-red-600 dark:text-red-400",
        )}
      >
        {claim.verified ? (
          <CheckCircle2 className="mt-0.5 h-3 w-3 shrink-0" aria-hidden="true" />
        ) : (
          <XCircle className="mt-0.5 h-3 w-3 shrink-0" aria-hidden="true" />
        )}
        {claim.reason}
      </p>
    </article>
  );
}
