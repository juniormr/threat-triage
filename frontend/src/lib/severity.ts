import type { BadgeProps } from "@/components/ui/badge";
import type { Decision, Severity } from "@/api/schemas";

export const SEVERITY_ORDER: Severity[] = ["critical", "high", "medium", "low"];

interface SeverityMeta {
  label: string;
  shortLabel: string;
  badge: BadgeProps["variant"];
  bar: string;
  text: string;
}

export const severityMeta: Record<Severity, SeverityMeta> = {
  critical: {
    label: "Crítica",
    shortLabel: "Crítica",
    badge: "danger",
    bar: "bg-fuchsia-500",
    text: "text-fuchsia-300",
  },
  high: {
    label: "Alta",
    shortLabel: "Alta",
    badge: "danger",
    bar: "bg-red-500",
    text: "text-red-300",
  },
  medium: {
    label: "Media",
    shortLabel: "Media",
    badge: "warning",
    bar: "bg-amber-500",
    text: "text-amber-300",
  },
  low: {
    label: "Baja",
    shortLabel: "Baja",
    badge: "info",
    bar: "bg-cyan-500",
    text: "text-cyan-300",
  },
};

interface DecisionMeta {
  label: string;
  badge: BadgeProps["variant"];
  description: string;
}

export const decisionMeta: Record<Decision, DecisionMeta> = {
  pending: {
    label: "Pendiente",
    badge: "muted",
    description: "Esperando revisión humana.",
  },
  escalated: {
    label: "Escalado",
    badge: "danger",
    description: "Requiere respuesta del equipo de seguridad.",
  },
  dismissed: {
    label: "Descartado",
    badge: "muted",
    description: "Revisado y descartado por el analista.",
  },
  false_positive: {
    label: "Falso positivo",
    badge: "success",
    description: "Evidencia no accionable; se excluye del seguimiento.",
  },
};

export const decisionOrder: Decision[] = [
  "escalated",
  "dismissed",
  "false_positive",
  "pending",
];
