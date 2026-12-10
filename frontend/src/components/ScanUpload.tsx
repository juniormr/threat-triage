import { useRef, type ChangeEvent } from "react";
import { Upload } from "lucide-react";

import { ApiError } from "@/api/client";
import { useScan } from "@/api/queries";
import { Button } from "@/components/ui/button";

/** Traduce el error de la mutación a un mensaje claro para el usuario. */
function describeScanError(error: unknown): string | null {
  if (!error) {
    return null;
  }
  if (error instanceof ApiError) {
    if (error.status >= 500) {
      return `El servidor no pudo completar el escaneo (error ${error.status}). ${error.message}`;
    }
    return error.message;
  }
  if (error instanceof Error) {
    if (error.name === "AbortError" || error.name === "TimeoutError") {
      return "El análisis excedió el tiempo límite. Revisa tu conexión o la disponibilidad del modelo.";
    }
    return error.message;
  }
  return "Error al analizar el log.";
}

export function ScanUpload() {
  const inputRef = useRef<HTMLInputElement>(null);
  const scan = useScan();
  const errorMessage = describeScanError(scan.error);

  function handleFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) {
      return;
    }
    scan.mutate(file, {
      onSettled: () => {
        if (inputRef.current) {
          inputRef.current.value = "";
        }
      },
    });
  }

  return (
    <div className="flex flex-col items-end gap-2">
      <input
        ref={inputRef}
        type="file"
        accept=".log,.txt,text/plain"
        className="hidden"
        onChange={handleFile}
      />
      <Button
        variant="secondary"
        size="sm"
        onClick={() => inputRef.current?.click()}
        disabled={scan.isPending}
      >
        <Upload className="h-4 w-4" />
        {scan.isPending ? "Analizando…" : "Analizar log"}
      </Button>
      {scan.data ? (
        <div className="max-w-sm space-y-1 text-right text-xs leading-5">
          <p className="text-emerald-700 dark:text-emerald-300">
            {scan.data.filename}: {scan.data.events_processed} eventos,{" "}
            {scan.data.findings_detected} hallazgos, {scan.data.claims_verified}{" "}
            claims verificados y {scan.data.claims_rejected} rechazados.
          </p>
          {scan.data.warning ? (
            <p className="text-amber-700 dark:text-amber-300">{scan.data.warning}</p>
          ) : null}
        </div>
      ) : null}
      {errorMessage ? (
        <p className="max-w-sm text-right text-xs leading-5 text-red-600 dark:text-red-300">
          {errorMessage}
        </p>
      ) : null}
    </div>
  );
}
