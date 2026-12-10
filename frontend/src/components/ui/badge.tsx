import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";

import { cn } from "@/lib/utils";

/*
 * Status badges use a translucent tint plus a matching hairline border. Text
 * stays bright in dark mode and deepens in light mode, so the same variant
 * reads correctly on both surfaces.
 */
const badgeVariants = cva(
  "inline-flex items-center gap-1 whitespace-nowrap rounded-full border px-2 py-0.5 text-[11px] font-medium uppercase tracking-wide transition-colors",
  {
    variants: {
      variant: {
        default:
          "border-border bg-muted/60 text-muted-foreground hover:bg-muted",
        success:
          "border-emerald-500/20 bg-emerald-500/10 text-emerald-600 hover:bg-emerald-500/20 dark:text-emerald-400",
        danger:
          "border-red-500/20 bg-red-500/10 text-red-600 hover:bg-red-500/20 dark:text-red-400",
        critical:
          "border-red-500/20 bg-red-500/10 text-red-600 hover:bg-red-500/20 dark:text-red-400",
        high:
          "border-orange-500/20 bg-orange-500/10 text-orange-600 hover:bg-orange-500/20 dark:text-orange-400",
        warning:
          "border-amber-500/20 bg-amber-500/10 text-amber-600 hover:bg-amber-500/20 dark:text-amber-400",
        info:
          "border-cyan-500/20 bg-cyan-500/10 text-cyan-700 hover:bg-cyan-500/20 dark:text-cyan-400",
        muted:
          "border-border bg-muted/50 text-muted-foreground hover:bg-muted/80",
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
