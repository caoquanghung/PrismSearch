import { Check, Cloud, Cpu, Database, Flame, Globe, Sparkles, Zap } from "lucide-react";
import { useState } from "react";
import type { HealthResponse, QueryDiagnostics } from "../../types/api";

interface TopBarProps {
  health: HealthResponse | null;
  diagnostics: QueryDiagnostics | null;
  apiEndpoint: string;
  onChangeEndpoint: (url: string | null) => Promise<void>;
}

export function TopBar({ health, diagnostics, apiEndpoint, onChangeEndpoint }: TopBarProps) {
  const [showConn, setShowConn] = useState(false);
  const [draftUrl, setDraftUrl] = useState(apiEndpoint);
  const [saving, setSaving] = useState(false);

  const isKaggle = health?.profile === "kaggle";

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await onChangeEndpoint(draftUrl.trim() || null);
      setShowConn(false);
    } finally {
      setSaving(false);
    }
  };

  return (
    <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-slate-950/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-[1600px] items-center justify-between gap-4 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 shadow-lg shadow-indigo-500/20">
            <Sparkles className="h-5 w-5 text-white" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-base font-semibold tracking-tight text-white">PrismSearch</h1>
              <span
                className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold uppercase ${
                  isKaggle
                    ? "border-amber-500/40 bg-amber-500/15 text-amber-300"
                    : "border-indigo-500/30 bg-indigo-500/10 text-indigo-300"
                }`}
              >
                {health?.profile ?? "local"}
              </span>
            </div>
            <p className="hidden text-xs text-slate-400 sm:block">
              SigLIP + Embedded Qdrant Hybrid (DBSF/RRF · Dual-Edge SBIR · SLERP · MMR)
            </p>
          </div>
        </div>

        <div className="relative flex items-center gap-2 text-xs">
          {diagnostics && (
            <span className="hidden items-center gap-1.5 rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1.5 text-slate-300 md:inline-flex">
              {diagnostics.cache_hit ? (
                <Flame className="h-3.5 w-3.5 text-emerald-400" />
              ) : (
                <Zap className="h-3.5 w-3.5 text-amber-400" />
              )}
              <strong className="font-medium text-white uppercase">
                {diagnostics.resolved_mode}
              </strong>
              <span className="text-slate-500">·</span>
              <span>{diagnostics.total_ms.toFixed(1)} ms</span>
              {diagnostics.cache_hit && (
                <span className="rounded bg-emerald-500/15 px-1 text-[10px] text-emerald-300">
                  cache
                </span>
              )}
            </span>
          )}

          <span className="hidden items-center gap-1.5 rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1.5 text-slate-300 lg:inline-flex">
            <Cpu className="h-3.5 w-3.5 text-emerald-400" />
            <span className="max-w-[190px] truncate">{health?.encoder_id ?? "connecting..."}</span>
            <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] uppercase text-emerald-300">
              {health?.device ?? "—"}
            </span>
          </span>

          <span className="hidden items-center gap-1.5 rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1.5 text-slate-300 sm:inline-flex">
            <Database className="h-3.5 w-3.5 text-sky-400" />
            <span>{health?.indexed_images ?? 0}</span>
          </span>

          <button
            type="button"
            onClick={() => {
              setDraftUrl(apiEndpoint);
              setShowConn((v) => !v);
            }}
            className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 transition ${
              apiEndpoint
                ? "border-amber-500/40 bg-amber-500/10 text-amber-200 hover:bg-amber-500/20"
                : "border-slate-800 bg-slate-900 text-slate-300 hover:bg-slate-800"
            }`}
            title="Switch between Local Backend and Kaggle Cloudflare Tunnel"
          >
            {apiEndpoint ? <Cloud className="h-3.5 w-3.5" /> : <Globe className="h-3.5 w-3.5" />}
            <span>{apiEndpoint ? "Kaggle Tunnel" : "Local API"}</span>
          </button>

          {showConn && (
            <form
              onSubmit={handleSave}
              className="absolute top-11 right-0 z-40 w-80 space-y-2.5 rounded-xl border border-slate-700 bg-slate-900 p-3.5 shadow-2xl"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-white">Backend Connection</span>
                <button
                  type="button"
                  onClick={() => {
                    setDraftUrl("");
                    void onChangeEndpoint(null).then(() => setShowConn(false));
                  }}
                  className="text-[11px] text-indigo-400 hover:underline"
                >
                  Use Local Proxy
                </button>
              </div>
              <input
                type="url"
                value={draftUrl}
                onChange={(e) => setDraftUrl(e.target.value)}
                placeholder="https://xxxx.trycloudflare.com"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
              />
              <p className="text-[11px] text-slate-400">
                Paste your Kaggle Cloudflare Tunnel URL or leave empty for local FastAPI (`127.0.0.1:8000`).
              </p>
              <button
                type="submit"
                disabled={saving}
                className="flex w-full items-center justify-center gap-1.5 rounded-lg bg-indigo-600 py-1.5 text-xs font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
              >
                <Check className="h-3.5 w-3.5" />
                {saving ? "Connecting..." : "Apply Endpoint"}
              </button>
            </form>
          )}
        </div>
      </div>
    </header>
  );
}
