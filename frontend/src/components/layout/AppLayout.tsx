import {
  Activity,
  LayoutDashboard,
  ListChecks,
  Settings2,
  ShieldCheck,
} from "lucide-react";
import { NavLink, Outlet } from "react-router-dom";

import { RecentScans } from "@/components/layout/RecentScans";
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
                ? "bg-cyan-500/10 text-cyan-300"
                : "text-slate-400 hover:bg-slate-800/60 hover:text-slate-200",
            )
          }
        >
          <item.icon className="h-4 w-4" aria-hidden="true" />
          {item.label}
        </NavLink>
      ))}
    </nav>
  );
}

export function AppLayout() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <div className="mx-auto flex min-h-screen w-full max-w-[1500px]">
        <aside className="hidden w-64 shrink-0 flex-col overflow-y-auto border-r border-slate-800/80 bg-slate-950/80 px-4 py-6 lg:flex">
          <div className="flex items-center gap-3 px-2">
            <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-cyan-400 to-emerald-400 text-slate-950">
              <ShieldCheck className="h-5 w-5" aria-hidden="true" />
            </span>
            <div>
              <p className="text-sm font-semibold tracking-tight text-slate-100">Threat Triage</p>
              <p className="text-[11px] text-slate-500">Verificación auditable</p>
            </div>
          </div>

          <div className="mt-8">
            <p className="mb-2 px-3 text-[10px] font-semibold uppercase tracking-[0.2em] text-slate-600">
              Operaciones
            </p>
            <NavigationLinks />
          </div>

          <div className="mt-8">
            <RecentScans />
          </div>

          <div className="mt-auto rounded-lg border border-slate-800 bg-slate-900/50 p-4">
            <div className="flex items-center gap-2 text-xs font-medium text-emerald-300">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
              Evidencia literal
            </div>
            <p className="mt-2 text-xs leading-5 text-slate-400">
              El LLM propone. El verificador comprueba cada cita contra el log.
            </p>
            <div className="mt-3 flex items-center gap-1.5 text-[11px] text-slate-500">
              <Activity className="h-3 w-3" aria-hidden="true" />
              API local · :8000
            </div>
          </div>
        </aside>

        <div className="flex min-w-0 flex-1 flex-col">
          <header className="border-b border-slate-800/80 bg-slate-950/80 px-4 py-3 backdrop-blur lg:hidden">
            <div className="flex items-center justify-between gap-4">
              <div className="flex items-center gap-2">
                <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-cyan-400 to-emerald-400 text-slate-950">
                  <ShieldCheck className="h-4 w-4" aria-hidden="true" />
                </span>
                <span className="text-sm font-semibold">Threat Triage</span>
              </div>
              <NavigationLinks compact />
            </div>
          </header>

          <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6 lg:px-10 lg:py-8">
            <Outlet />
          </main>

          <footer className="border-t border-slate-800/60 px-6 py-4 text-center text-[11px] text-slate-600">
            Threat Triage · Detección determinista + triaje verificado
          </footer>
        </div>
      </div>
    </div>
  );
}
