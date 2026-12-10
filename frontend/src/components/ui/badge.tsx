import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";

import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wide",
  {
    variants: {
      variant: {
        default: "border-slate-700 bg-slate-800/70 text-slate-200",
        success: "border-emerald-500/40 bg-emerald-500/15 text-emerald-300",
        danger: "border-red-500/40 bg-red-500/15 text-red-300",
        critical: "border-red-500/50 bg-red-500/15 text-red-300",
        high: "border-orange-500/50 bg-orange-500/15 text-orange-300",
        warning: "border-amber-500/40 bg-amber-500/15 text-amber-300",
        info: "border-cyan-500/40 bg-cyan-500/15 text-cyan-300",
        muted: "border-slate-700 bg-slate-800/40 text-slate-400",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  },
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}

export { badgeVariants };
