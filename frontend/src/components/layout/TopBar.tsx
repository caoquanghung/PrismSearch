import { Cpu, Database, Sparkles, Zap } from "lucide-react";
import type { HealthResponse, QueryDiagnostics } from "../../types/api";

interface TopBarProps {
  health: HealthResponse | null;
  diagnostics: QueryDiagnostics | null;
}

export function TopBar({ health, diagnostics }: TopBarProps) {
  return (
    <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-slate-950/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-[1600px] items-center justify-between px-4 py-3 sm:px-6">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 shadow-lg shadow-indigo-500/20">
            <Sparkles className="h-5 w-5 text-white" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-base font-semibold tracking-tight text-white">PrismSearch</h1>
              <span className="rounded-full border border-indigo-500/30 bg-indigo-500/10 px-2 py-0.5 text-[11px] font-medium text-indigo-300">
                Multimodal IR
              </span>
            </div>
            <p className="text-xs text-slate-400">
              Text · Freehand Sketch · Composed Image Retrieval · Relevance Feedback
            </p>
          </div>
        </div>

        <div className="hidden items-center gap-2.5 text-xs md:flex">
          {diagnostics && (
            <span className="inline-flex items-center gap-1.5 rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1.5 text-slate-300">
              <Zap className="h-3.5 w-3.5 text-amber-400" />
              <strong className="font-medium text-white uppercase">
                {diagnostics.resolved_mode}
              </strong>
              <span className="text-slate-500">·</span>
              <span>{diagnostics.total_ms.toFixed(1)} ms</span>
            </span>
          )}

          <span className="inline-flex items-center gap-1.5 rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1.5 text-slate-300">
            <Cpu className="h-3.5 w-3.5 text-emerald-400" />
            <span>{health?.encoder_id ?? "connecting..."}</span>
            <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] uppercase text-emerald-300">
              {health?.device ?? "—"}
            </span>
          </span>

          <span className="inline-flex items-center gap-1.5 rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1.5 text-slate-300">
            <Database className="h-3.5 w-3.5 text-sky-400" />
            <span>{health?.indexed_images ?? 0} images</span>
          </span>
        </div>
      </div>
    </header>
  );
}
