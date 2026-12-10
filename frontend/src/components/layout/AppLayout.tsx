import {
  Activity,
  LayoutDashboard,
  ListChecks,
  Settings2,
  ShieldCheck,
} from "lucide-react";
import { NavLink, Outlet } from "react-router-dom";

import { RecentScans } from "@/components/layout/RecentScans";
import { ThemeToggle } from "@/components/layout/ThemeToggle";
import { cn } from "@/lib/utils";

const navigation = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/findings", label: "Hallazgos", icon: ListChecks, end: false },
  { to: "/settings", label: "Configuración", icon: Settings2, end: false },
];

function NavigationLinks({ compact = false }: { compact?: boolean }) {
  return (
    <nav className={cn("flex gap-1", compact ? "flex-row" : "flex-col")}>
      {navigation.map((item) => (
        <NavLink
          key={item.to}
          to={item.to}
          end={item.end}
          className={({ isActive }) =>
            cn(
              "flex items-center gap-2 rounded-md px-3 py-2 text-sm font-medium transition-colors",
              isActive
                ? "bg-cyan-500/10 text-cyan-700 dark:text-cyan-300"
                : "text-muted-foreground hover:bg-muted hover:text-foreground",
            )
          }
        >
          <item.icon className="h-4 w-4" aria-hidden="true" />
          <span className={compact ? "hidden sm:inline" : undefined}>{item.label}</span>
        </NavLink>
      ))}
    </nav>
  );
}

function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <div className="flex items-center gap-3">
      <span
        className={cn(
          "flex items-center justify-center rounded-lg bg-gradient-to-br from-cyan-400 to-emerald-400 text-slate-950",
          compact ? "h-8 w-8" : "h-9 w-9",
        )}
      >
        <ShieldCheck
          className={compact ? "h-4 w-4" : "h-5 w-5"}
          aria-hidden="true"
        />
      </span>
      <div>
        <p
          className={cn(
            "font-semibold tracking-tight text-foreground",
            compact ? "text-sm" : "text-sm",
          )}
        >
          Threat Triage
        </p>
        {compact ? null : (
          <p className="text-xs text-muted-foreground">Verificación auditable</p>
        )}
      </div>
    </div>
  );
}

export function AppLayout() {
  return (
    <div className="min-h-screen bg-background text-foreground">
      <div className="mx-auto flex min-h-screen w-full max-w-[1500px]">
        <aside className="hidden w-64 shrink-0 flex-col overflow-y-auto border-r border-border bg-card/40 px-4 py-6 lg:flex">
          <Brand />

          <div className="mt-8">
            <p className="mb-2 px-3 text-[11px] font-semibold uppercase tracking-[0.2em] text-muted-foreground">
              Operaciones
            </p>
            <NavigationLinks />
          </div>

          <div className="mt-8">
            <RecentScans />
          </div>

          <div className="mt-auto rounded-lg border border-border bg-muted/40 p-4">
            <div className="flex items-center gap-2 text-sm font-medium text-emerald-700 dark:text-emerald-300">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
              Evidencia literal
            </div>
            <p className="mt-2 text-xs leading-5 text-muted-foreground">
              El LLM propone. El verificador comprueba cada cita contra el log.
            </p>
            <div className="mt-3 flex items-center gap-1.5 text-xs text-muted-foreground">
              <Activity className="h-3 w-3" aria-hidden="true" />
              API local · :8000
            </div>
          </div>
        </aside>

        <div className="flex min-w-0 flex-1 flex-col">
          <header className="sticky top-0 z-30 border-b border-border bg-background/85 px-4 py-3 backdrop-blur sm:px-6 lg:px-10">
            <div className="flex items-center justify-between gap-4">
              <div className="lg:hidden">
                <Brand compact />
              </div>
              <p className="hidden text-[11px] font-semibold uppercase tracking-[0.22em] text-muted-foreground lg:block">
                Centro de operaciones
              </p>
              <div className="flex items-center gap-2">
                <div className="lg:hidden">
                  <NavigationLinks compact />
                </div>
                <ThemeToggle />
              </div>
            </div>
          </header>

          <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6 lg:px-10 lg:py-8">
            <Outlet />
          </main>

          <footer className="border-t border-border px-6 py-4 text-center text-xs text-muted-foreground">
            Threat Triage · Detección determinista + triaje verificado
          </footer>
        </div>
      </div>
    </div>
  );
}
