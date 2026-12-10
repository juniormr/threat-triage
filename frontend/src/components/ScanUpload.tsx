import { useRef, type ChangeEvent } from "react";
import { Upload } from "lucide-react";

import { useScan } from "@/api/queries";
import { Button } from "@/components/ui/button";

export function ScanUpload() {
  const inputRef = useRef<HTMLInputElement>(null);
  const scan = useScan();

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
        <p className="max-w-sm text-right text-[11px] leading-4 text-emerald-300">
          {scan.data.filename}: {scan.data.events_processed} eventos,{" "}
          {scan.data.findings_detected} hallazgos, {scan.data.claims_verified}{" "}
          claims verificados y {scan.data.claims_rejected} rechazados.
        </p>
      ) : null}
      {scan.error ? (
        <p className="max-w-sm text-right text-[11px] leading-4 text-red-300">
          {scan.error instanceof Error ? scan.error.message : "Error al analizar el log."}
        </p>
      ) : null}
    </div>
  );
}
