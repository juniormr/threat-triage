import { useEffect, useState, type FormEvent } from "react";
import { CheckCircle2, KeyRound, Save, SlidersHorizontal, XCircle } from "lucide-react";

import { useConfig, useModels, useUpdateConfig } from "@/api/queries";
import type { Config, ConfigUpdate } from "@/api/schemas";
import { ErrorState, LoadingState } from "@/components/feedback";
import { ModelCombobox } from "@/components/ModelCombobox";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { cn } from "@/lib/utils";

type Preset = "openai" | "groq" | "openrouter" | "mock";

const PRESETS: Record<Preset, { provider: string; baseUrl: string; model: string }> = {
  openai: {
    provider: "openai_compat",
    baseUrl: "https://api.openai.com/v1",
    model: "gpt-4o-mini",
  },
  groq: {
    provider: "openai_compat",
    baseUrl: "https://api.groq.com/openai/v1",
    model: "llama-3.3-70b-versatile",
  },
  openrouter: {
    provider: "openai_compat",
    baseUrl: "https://openrouter.ai/api/v1",
    model: "openrouter/free",
  },
  mock: {
    provider: "mock",
    baseUrl: "",
    model: "mock",
  },
};

const PRESET_OPTIONS: Array<{ value: Preset; label: string }> = [
  { value: "openai", label: "OpenAI" },
  { value: "groq", label: "Groq" },
  { value: "openrouter", label: "OpenRouter" },
  { value: "mock", label: "Mock" },
];

const inputClassName =
  "h-10 w-full rounded-md border border-input bg-background px-3 text-sm text-foreground outline-none transition-colors placeholder:text-muted-foreground/70 focus:border-cyan-500/70 focus:ring-2 focus:ring-cyan-500/20 disabled:cursor-not-allowed disabled:opacity-50 dark:bg-slate-900/60 dark:placeholder:text-slate-500";

function presetFromConfig(config: Config): Preset {
  if (config.provider === "mock") {
    return "mock";
  }
  if (config.base_url.includes("openrouter")) {
    return "openrouter";
  }
  if (config.base_url.includes("groq")) {
    return "groq";
  }
  return "openai";
}

type Feedback = { type: "success" | "error"; message: string };

export function SettingsPage() {
  const config = useConfig();
  const updateConfig = useUpdateConfig();

  const [preset, setPreset] = useState<Preset>("openai");
  const [baseUrl, setBaseUrl] = useState("");
  const [model, setModel] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [feedback, setFeedback] = useState<Feedback | null>(null);

  const isOpenRouter = preset === "openrouter";
  const models = useModels(isOpenRouter);

  useEffect(() => {
    if (!config.data) {
      return;
    }
    setPreset(presetFromConfig(config.data));
    setBaseUrl(config.data.base_url);
    setModel(config.data.model);
    setApiKey("");
  }, [config.data]);

  function handlePresetChange(next: Preset) {
    const defaults = PRESETS[next];
    setPreset(next);
    setBaseUrl(defaults.baseUrl);
    setModel(defaults.model);
    setFeedback(null);
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFeedback(null);

    const payload: ConfigUpdate = {
      llm_provider: PRESETS[preset].provider,
      llm_base_url: baseUrl.trim(),
      llm_model: model.trim(),
    };

    if (apiKey.trim()) {
      payload.llm_api_key = apiKey.trim();
    }

    updateConfig.mutate(payload, {
      onSuccess: () => {
        setApiKey("");
        setFeedback({
          type: "success",
          message: "Configuración guardada. El próximo escaneo usará estos valores.",
        });
      },
      onError: (error) => {
        setFeedback({
          type: "error",
          message:
            error instanceof Error
              ? error.message
              : "No se pudo guardar la configuración.",
        });
      },
    });
  }

  if (config.isPending) {
    return <LoadingState label="Cargando configuración del proveedor…" />;
  }

  if (config.isError) {
    return <ErrorState message={config.error.message} />;
  }

  const isMock = preset === "mock";
  const current = config.data;

  return (
    <div className="space-y-6">
      <header>
        <p className="text-xs font-medium uppercase tracking-[0.24em] text-cyan-600 dark:text-cyan-400">
          Threat Triage
        </p>
        <h1 className="mt-1 text-2xl font-semibold tracking-tight text-foreground sm:text-3xl">
          Configuración
        </h1>
        <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">
          Elige el proveedor del triaje y guarda sus credenciales. Los cambios se
          aplican en memoria al instante, sin reiniciar el servidor.
        </p>
      </header>

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_320px]">
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <SlidersHorizontal className="h-4 w-4 text-cyan-600 dark:text-cyan-400" />
              <CardTitle>Proveedor LLM</CardTitle>
            </div>
            <CardDescription>
              OpenAI, Groq y OpenRouter usan el adaptador compatible con OpenAI.
              OpenRouter muestra los modelos gratuitos disponibles. Mock permite
              probar el flujo sin red ni credenciales.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form className="space-y-5" onSubmit={handleSubmit}>
              <div className="grid gap-5 sm:grid-cols-2">
                <label className="space-y-2 sm:col-span-2">
                  <span className="text-xs font-medium text-foreground/80">
                    Proveedor
                  </span>
                  <select
                    className={inputClassName}
                    value={preset}
                    onChange={(event) =>
                      handlePresetChange(event.target.value as Preset)
                    }
                  >
                    {PRESET_OPTIONS.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                  {isMock ? (
                    <span className="block text-[11px] leading-4 text-cyan-700 dark:text-cyan-300/80">
                      Simula un LLM para probar el flujo sin gastar tokens ni
                      requerir API Key.
                    </span>
                  ) : null}
                </label>

                <label className="space-y-2">
                  <span className="text-xs font-medium text-foreground/80">
                    URL Base
                  </span>
                  <input
                    className={inputClassName}
                    type="text"
                    value={baseUrl}
                    onChange={(event) => setBaseUrl(event.target.value)}
                    placeholder="https://api.openai.com/v1"
                    disabled={isMock}
                    spellCheck={false}
                    autoComplete="off"
                  />
                </label>

                <label className="space-y-2">
                  <span className="text-xs font-medium text-foreground/80">
                    Modelo
                  </span>
                  {isOpenRouter ? (
                    <ModelCombobox
                      value={model}
                      onChange={setModel}
                      options={models.data ?? []}
                      isLoading={models.isPending}
                      disabled={isMock}
                      placeholder="vendor/modelo:free o ID personalizado"
                    />
                  ) : (
                    <input
                      className={inputClassName}
                      type="text"
                      value={model}
                      onChange={(event) => setModel(event.target.value)}
                      placeholder={isMock ? "mock" : "gpt-4o-mini"}
                      disabled={isMock}
                      spellCheck={false}
                      autoComplete="off"
                    />
                  )}
                  {isOpenRouter ? (
                    <span className="block text-[11px] leading-4 text-muted-foreground">
                      {models.isPending
                        ? "Consultando los modelos gratuitos de OpenRouter… También puedes escribir un ID manualmente."
                        : models.isError ||
                            (models.data && models.data.length === 0)
                          ? "No se pudo obtener el catálogo; escribe el identificador manualmente."
                          : `${models.data?.length ?? 0} modelos gratuitos disponibles. Elige uno o pega un ID personalizado.`}
                    </span>
                  ) : null}
                </label>

                <label className="space-y-2 sm:col-span-2">
                  <span className="flex items-center gap-2 text-xs font-medium text-foreground/80">
                    <KeyRound className="h-3.5 w-3.5 text-muted-foreground" />
                    API Key
                  </span>
                  <input
                    className={inputClassName}
                    type="password"
                    value={apiKey}
                    onChange={(event) => setApiKey(event.target.value)}
                    placeholder={
                      current.has_api_key
                        ? `Configurada (${current.api_key})`
                        : "sk-..."
                    }
                    disabled={isMock}
                    autoComplete="new-password"
                  />
                  <span className="block text-[11px] leading-4 text-muted-foreground">
                    {current.has_api_key
                      ? "Déjala en blanco para conservar la clave actual."
                      : "La clave se guarda solo en la memoria del backend."}
                  </span>
                </label>
              </div>

              {feedback ? (
                <div
                  role={feedback.type === "error" ? "alert" : "status"}
                  aria-live="polite"
                  className={cn(
                    "flex items-start gap-2 rounded-md border px-3 py-2.5 text-sm",
                    feedback.type === "success"
                      ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-200"
                      : "border-red-500/30 bg-red-500/10 text-red-700 dark:text-red-200",
                  )}
                >
                  {feedback.type === "success" ? (
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
                  ) : (
                    <XCircle className="mt-0.5 h-4 w-4 shrink-0" />
                  )}
                  {feedback.message}
                </div>
              ) : null}

              <div className="flex items-center justify-end gap-3 border-t border-border pt-4">
                <Button type="submit" disabled={updateConfig.isPending}>
                  <Save className="h-4 w-4" />
                  {updateConfig.isPending ? "Guardando…" : "Guardar configuración"}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>

        <Card className="h-fit">
          <CardHeader>
            <CardTitle>Estado actual</CardTitle>
            <CardDescription>
              Valores que usará el backend en el próximo escaneo.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <dl className="space-y-3 text-sm">
              <div className="grid grid-cols-[auto_minmax(0,1fr)] items-center gap-3">
                <dt className="text-sm text-muted-foreground">Proveedor</dt>
                <dd className="break-all text-right font-mono text-sm text-foreground">
                  {current.provider || "—"}
                </dd>
              </div>
              <div className="grid grid-cols-[auto_minmax(0,1fr)] items-center gap-3">
                <dt className="text-sm text-muted-foreground">Modelo</dt>
                <dd className="break-all text-right font-mono text-sm text-foreground">
                  {current.model || "—"}
                </dd>
              </div>
              <div className="grid grid-cols-[auto_minmax(0,1fr)] items-start gap-3">
                <dt className="pt-0.5 text-sm text-muted-foreground">URL Base</dt>
                <dd className="break-all text-right font-mono text-sm leading-5 text-foreground">
                  {current.base_url || "—"}
                </dd>
              </div>
              <div className="grid grid-cols-[auto_minmax(0,1fr)] items-center gap-3 border-t border-border pt-3">
                <dt className="text-sm text-muted-foreground">API Key</dt>
                <dd className="break-all text-right font-mono text-sm text-foreground">
                  {current.has_api_key ? current.api_key : "No configurada"}
                </dd>
              </div>
            </dl>
            <p className="mt-3 text-xs leading-5 text-muted-foreground">
              Si la API Key está vacía y eliges OpenAI, Groq u OpenRouter, el
              escaneo responderá 400 hasta que configures una clave.
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
