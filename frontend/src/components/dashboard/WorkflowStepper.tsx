import { ScanSearch, Sparkles, UploadCloud, UserCheck } from "lucide-react";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

const steps = [
  {
    title: "Subir log",
    description: "Carga un access.log nginx en formato combinado.",
    icon: UploadCloud,
  },
  {
    title: "Análisis determinista",
    description: "Las reglas y los matchers localizan la evidencia exacta.",
    icon: ScanSearch,
  },
  {
    title: "Triaje IA",
    description: "El LLM propone severidad y citas verificables.",
    icon: Sparkles,
  },
  {
    title: "Revisión humana",
    description: "El analista escala, descarta o marca falsos positivos.",
    icon: UserCheck,
  },
] as const;

/** Explica el recorrido completo de un log dentro del motor de triaje. */
export function WorkflowStepper() {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Flujo de análisis</CardTitle>
        <CardDescription>
          Cada escaneo recorre estas cuatro etapas antes de llegar a una decisión.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <ol className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {steps.map((step, index) => {
            const Icon = step.icon;
            return (
              <li
                key={step.title}
                className="relative flex gap-3 rounded-lg border border-border bg-muted/30 p-3"
              >
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-cyan-500/40 bg-cyan-500/10 text-cyan-700 dark:text-cyan-300">
                  <Icon className="h-4 w-4" aria-hidden="true" />
                </span>
                <div className="min-w-0">
                  <p className="text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground">
                    Paso {index + 1}
                  </p>
                  <p className="mt-0.5 text-sm font-medium text-foreground">
                    {step.title}
                  </p>
                  <p className="mt-1 text-xs leading-5 text-muted-foreground">
                    {step.description}
                  </p>
                </div>
              </li>
            );
          })}
        </ol>
      </CardContent>
    </Card>
  );
}
