import { AlertTriangle, Inbox, Loader2 } from "lucide-react";

import { Card, CardContent } from "@/components/ui/card";

export function LoadingState({ label = "Cargando…" }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-2 py-16 text-sm text-muted-foreground">
      <Loader2 className="h-4 w-4 animate-spin text-primary" aria-hidden="true" />
      {label}
    </div>
  );
}

export function ErrorState({
  title = "No se pudo cargar la información",
  message,
}: {
  title?: string;
  message: string;
}) {
  return (
    <Card className="border-red-500/20 bg-red-500/[0.03]">
      <CardContent className="flex items-start gap-3 p-5">
        <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-red-500" aria-hidden="true" />
        <div>
          <p className="text-sm font-semibold text-red-600 dark:text-red-400">{title}</p>
          <p className="mt-1 text-sm leading-6 text-red-600/90 dark:text-red-400/80">
            {message}
          </p>
        </div>
      </CardContent>
    </Card>
  );
}

export function EmptyState({
  title,
  description,
}: {
  title: string;
  description: string;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-border bg-muted/20 px-6 py-14 text-center">
      <Inbox className="h-8 w-8 text-muted-foreground" aria-hidden="true" />
      <p className="mt-3 text-sm font-medium text-foreground">{title}</p>
      <p className="mt-1 max-w-md text-sm leading-6 text-muted-foreground">{description}</p>
    </div>
  );
}
