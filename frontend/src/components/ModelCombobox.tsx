import { useState } from "react";
import { Check, ChevronsUpDown, Loader2, Plus } from "lucide-react";

import type { LLMModel } from "@/api/schemas";
import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
} from "@/components/ui/command";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import { cn } from "@/lib/utils";

const triggerClassName =
  "flex h-10 w-full items-center justify-between gap-2 rounded-md border border-slate-700 bg-slate-950/70 px-3 text-left text-sm outline-none transition-colors focus-visible:border-cyan-400/70 focus-visible:ring-2 focus-visible:ring-cyan-400/20 disabled:cursor-not-allowed disabled:opacity-50";

interface ModelComboboxProps {
  value: string;
  onChange: (value: string) => void;
  options: LLMModel[];
  disabled?: boolean;
  isLoading?: boolean;
  placeholder?: string;
}

/**
 * Combobox de modelos de OpenRouter.
 *
 * Permite buscar en el catálogo dinámico, seleccionar una opción con el ratón o
 * el teclado y, si el identificador no está en la lista, usarlo tal cual.
 */
export function ModelCombobox({
  value,
  onChange,
  options,
  disabled = false,
  isLoading = false,
  placeholder = "Selecciona o escribe un modelo",
}: ModelComboboxProps) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");

  const trimmedQuery = query.trim();
  const hasExactMatch = options.some(
    (option) =>
      option.id.toLowerCase() === trimmedQuery.toLowerCase() ||
      option.name.toLowerCase() === trimmedQuery.toLowerCase(),
  );
  const showCustomOption = trimmedQuery.length > 0 && !hasExactMatch;

  function handleOpenChange(nextOpen: boolean) {
    setOpen(nextOpen);
    if (!nextOpen) {
      setQuery("");
    }
  }

  function selectModel(nextModel: string) {
    onChange(nextModel);
    setOpen(false);
    setQuery("");
  }

  return (
    <Popover open={open} onOpenChange={handleOpenChange}>
      <PopoverTrigger asChild>
        <button
          type="button"
          role="combobox"
          aria-expanded={open}
          aria-label="Seleccionar modelo"
          disabled={disabled}
          className={triggerClassName}
        >
          <span
            className={cn(
              "truncate font-mono text-xs",
              value ? "text-slate-100" : "text-slate-600",
            )}
          >
            {value || placeholder}
          </span>
          {isLoading ? (
            <Loader2 className="h-4 w-4 shrink-0 animate-spin text-cyan-400" />
          ) : (
            <ChevronsUpDown className="h-4 w-4 shrink-0 text-slate-500" />
          )}
        </button>
      </PopoverTrigger>
      <PopoverContent
        align="start"
        className="w-[var(--radix-popover-trigger-width)] border-slate-700 bg-slate-900 p-0 text-slate-100 shadow-xl"
      >
        <Command className="bg-slate-900 text-slate-100 [&_[cmdk-input-wrapper]]:border-slate-700">
          <CommandInput
            value={query}
            onValueChange={setQuery}
            placeholder="Buscar modelo o escribir un ID…"
            className="text-slate-100 placeholder:text-slate-500"
          />
          <CommandList className="max-h-72">
            <CommandEmpty className="px-3 py-6 text-center text-xs text-slate-500">
              {isLoading
                ? "Cargando catálogo de modelos…"
                : "Sin coincidencias. Escribe un ID y presiona Enter."}
            </CommandEmpty>

            <CommandGroup
              heading={`Modelos gratuitos (${options.length})`}
              className="[&_[cmdk-group-heading]]:text-slate-500"
            >
              {options.map((option) => (
                <CommandItem
                  key={option.id}
                  value={option.id}
                  keywords={[option.name]}
                  onSelect={() => selectModel(option.id)}
                  className="data-[selected=true]:bg-slate-800 data-[selected=true]:text-slate-100"
                >
                  <Check
                    className={cn(
                      "h-4 w-4 shrink-0 text-cyan-400",
                      value === option.id ? "opacity-100" : "opacity-0",
                    )}
                  />
                  <span className="min-w-0 flex-1">
                    <span className="block truncate text-xs text-slate-200">
                      {option.name}
                    </span>
                    <span className="block truncate font-mono text-[10px] text-slate-500">
                      {option.id}
                    </span>
                  </span>
                </CommandItem>
              ))}
            </CommandGroup>

            {showCustomOption ? (
              <CommandGroup
                forceMount
                heading="ID personalizado"
                className="[&_[cmdk-group-heading]]:text-slate-500"
              >
                <CommandItem
                  forceMount
                  value="__custom_model_id__"
                  onSelect={() => selectModel(trimmedQuery)}
                  className="data-[selected=true]:bg-slate-800 data-[selected=true]:text-slate-100"
                >
                  <Plus className="h-4 w-4 text-cyan-400" />
                  <span className="truncate">
                    Usar{" "}
                    <span className="font-mono text-cyan-300">{trimmedQuery}</span>
                  </span>
                </CommandItem>
              </CommandGroup>
            ) : null}
          </CommandList>
        </Command>
      </PopoverContent>
    </Popover>
  );
}
