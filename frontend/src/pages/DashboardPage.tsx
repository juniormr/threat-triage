export function DashboardPage() {
  return (
    <main className="min-h-screen bg-slate-950 text-slate-100">
      <div className="mx-auto flex min-h-screen max-w-5xl flex-col justify-center px-6 py-16">
        <div className="mb-8 inline-flex w-fit items-center gap-2 rounded-full border border-amber-400/30 bg-amber-400/10 px-3 py-1 text-xs font-medium uppercase tracking-wider text-amber-300">
          <span className="h-1.5 w-1.5 rounded-full bg-amber-300" />
          En desarrollo · Fase 1
        </div>

        <p className="mb-3 text-sm font-medium uppercase tracking-[0.25em] text-cyan-400">
          Threat Triage
        </p>
        <h1 className="max-w-3xl text-4xl font-semibold leading-tight tracking-tight sm:text-6xl">
          El LLM propone.
          <br />
          <span className="text-slate-400">El verificador decide.</span>
        </h1>
        <p className="mt-6 max-w-2xl text-base leading-7 text-slate-400 sm:text-lg">
          Motor de triaje de amenazas con detección determinista, búsqueda de
          patrones KMP y Rabin-Karp, y un flujo de IA auditable donde cada cita
          debe existir literalmente en el log.
        </p>

        <div className="mt-12 grid gap-4 sm:grid-cols-3">
          {[
            ["Detección", "Reglas YAML sobre eventos normalizados."],
            ["Triaje", "Propuestas estructuradas del proveedor LLM."],
            ["Auditoría", "Verificación literal y decisión reproducible."],
          ].map(([title, description]) => (
            <div
              key={title}
              className="rounded-xl border border-slate-800 bg-slate-900/60 p-5"
            >
              <h2 className="text-sm font-semibold text-slate-100">{title}</h2>
              <p className="mt-2 text-sm leading-6 text-slate-400">{description}</p>
            </div>
          ))}
        </div>

        <p className="mt-12 text-xs text-slate-500">
          Placeholder de interfaz. El dashboard real se implementará en la Fase 4.
        </p>
      </div>
    </main>
  );
}
