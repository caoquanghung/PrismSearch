import {
  ImagePlus,
  MinusCircle,
  Pencil,
  RotateCcw,
  Search,
  Settings2,
  Shuffle,
  Sliders,
  Sparkles,
  Type,
  X,
} from "lucide-react";
import { useState } from "react";
import type { ActiveTab } from "../../hooks/useSearchWorkspace";
import type {
  AspectBucket,
  CatalogStats,
  ColorFamily,
  FusionMethod,
  HybridFusionMode,
  ImageRecord,
  SearchRequest,
} from "../../types/api";
import { SketchPad } from "./SketchPad";

const COLOR_SWATCHES: { name: ColorFamily; hex: string }[] = [
  { name: "red", hex: "#ef4444" },
  { name: "orange", hex: "#f97316" },
  { name: "yellow", hex: "#eab308" },
  { name: "green", hex: "#22c55e" },
  { name: "cyan", hex: "#06b6d4" },
  { name: "blue", hex: "#3b82f6" },
  { name: "purple", hex: "#a855f7" },
  { name: "pink", hex: "#ec4899" },
  { name: "neutral", hex: "#94a3b8" },
];

const DEMO_PRESETS = [
  { label: "Sunset peak", text: "golden sunset mountain peak", negativeText: "" },
  { label: "Forest -snow", text: "green pine forest without snow", negativeText: "" },
  { label: "Night neon", text: "city street neon lights at night", negativeText: "" },
  { label: "Latte art", text: "coffee cup on wooden table", negativeText: "" },
];

interface QuerySidebarProps {
  stats: CatalogStats | null;
  activeTab: ActiveTab;
  setActiveTab: (tab: ActiveTab) => void;
  text: string;
  setText: (v: string) => void;
  negativeText: string;
  setNegativeText: (v: string) => void;
  sketchDataUrl: string | null;
  setSketchDataUrl: (v: string | null) => void;
  referenceImageDataUrl: string | null;
  setReferenceImageDataUrl: (v: string | null) => void;
  catalogAnchor: ImageRecord | null;
  setCatalogAnchor: (v: ImageRecord | null) => void;
  visualWeight: number;
  setVisualWeight: (v: number) => void;
  fusionMethod: FusionMethod;
  setFusionMethod: (v: FusionMethod) => void;
  hybridFusion: HybridFusionMode;
  setHybridFusion: (v: HybridFusionMode) => void;
  useEdgeBranch: boolean;
  setUseEdgeBranch: (v: boolean) => void;
  useSmartRewriter: boolean;
  setUseSmartRewriter: (v: boolean) => void;
  diversity: number;
  setDiversity: (v: number) => void;
  hasVisualSignal: boolean;
  hasTextSignal: boolean;
  positiveFeedbackIds: string[];
  negativeFeedbackIds: string[];
  selectedCategory: string | null;
  setSelectedCategory: (v: string | null) => void;
  selectedColor: ColorFamily | null;
  setSelectedColor: (v: ColorFamily | null) => void;
  selectedAspect: AspectBucket | null;
  setSelectedAspect: (v: AspectBucket | null) => void;
  loading: boolean;
  sampleImages: ImageRecord[];
  loadingSamples: boolean;
  onRefreshSamples: () => void;
  onPickDatasetSample: (image: ImageRecord) => void;
  runSearch: (overrides?: Partial<SearchRequest>) => Promise<void>;
  applyPreset: (preset: { text?: string; negativeText?: string; diversity?: number }) => void;
  resetAll: () => void;
}

export function QuerySidebar({
  stats,
  activeTab,
  setActiveTab,
  text,
  setText,
  negativeText,
  setNegativeText,
  sketchDataUrl,
  setSketchDataUrl,
  referenceImageDataUrl,
  setReferenceImageDataUrl,
  catalogAnchor,
  setCatalogAnchor,
  visualWeight,
  setVisualWeight,
  fusionMethod,
  setFusionMethod,
  hybridFusion,
  setHybridFusion,
  useEdgeBranch,
  setUseEdgeBranch,
  useSmartRewriter,
  setUseSmartRewriter,
  diversity,
  setDiversity,
  hasVisualSignal,
  hasTextSignal,
  positiveFeedbackIds,
  negativeFeedbackIds,
  selectedCategory,
  setSelectedCategory,
  selectedColor,
  setSelectedColor,
  selectedAspect,
  setSelectedAspect,
  loading,
  sampleImages,
  loadingSamples,
  onRefreshSamples,
  onPickDatasetSample,
  runSearch,
  applyPreset,
  resetAll,
}: QuerySidebarProps) {
  const [showAdvanced, setShowAdvanced] = useState(false);

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const result = typeof reader.result === "string" ? reader.result : null;
      setCatalogAnchor(null);
      setReferenceImageDataUrl(result);
    };
    reader.readAsDataURL(file);
  };

  const categories = Object.entries(stats?.categories ?? {});
  const vlmAvailable = Boolean(stats?.vlm_rewriter_available);

  return (
    <aside className="w-full shrink-0 space-y-4 lg:w-[368px]">
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void runSearch();
        }}
        className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900/70 p-4 shadow-xl"
      >
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold text-white">Multimodal Query Studio</h2>
          <button
            type="button"
            onClick={resetAll}
            className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs text-slate-400 hover:bg-slate-800 hover:text-slate-200"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Reset
          </button>
        </div>

        <div className="grid grid-cols-3 gap-1 rounded-xl bg-slate-950 p-1 text-xs">
          <button
            type="button"
            onClick={() => setActiveTab("text")}
            className={`flex items-center justify-center gap-1.5 rounded-lg py-2 font-medium transition ${
              activeTab === "text"
                ? "bg-indigo-600 text-white shadow"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            <Type className="h-3.5 w-3.5" />
            Text
            {hasTextSignal && <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />}
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("sketch")}
            className={`flex items-center justify-center gap-1.5 rounded-lg py-2 font-medium transition ${
              activeTab === "sketch"
                ? "bg-indigo-600 text-white shadow"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            <Pencil className="h-3.5 w-3.5" />
            Sketch
            {sketchDataUrl && <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />}
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("image")}
            className={`flex items-center justify-center gap-1.5 rounded-lg py-2 font-medium transition ${
              activeTab === "image"
                ? "bg-indigo-600 text-white shadow"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            <ImagePlus className="h-3.5 w-3.5" />
            Image
            {(referenceImageDataUrl || catalogAnchor) && (
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
            )}
          </button>
        </div>

        {/* Text / Modification Input + 1-Click Demo Presets */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <label className="block text-xs font-medium text-slate-300">
              {hasVisualSignal ? "Modification / Composed Prompt (CIR)" : "Semantic Text Query"}
            </label>
            {vlmAvailable && (
              <button
                type="button"
                onClick={() => setUseSmartRewriter(!useSmartRewriter)}
                className={`inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[10px] font-medium transition ${
                  useSmartRewriter
                    ? "bg-amber-500/20 text-amber-300 ring-1 ring-amber-500/40"
                    : "bg-slate-800 text-slate-400"
                }`}
                title="Use Kaggle Qwen2.5-VL-3B to rewrite complex/Vietnamese CIR prompts"
              >
                <Sparkles className="h-3 w-3" />
                VLM Rewrite
              </button>
            )}
          </div>
          <input
            type="text"
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder={
              hasVisualSignal
                ? "e.g., at sunset without cars..."
                : "e.g., mountain lake without snow -people..."
            }
            className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
          />
          <div className="flex flex-wrap gap-1.5">
            {DEMO_PRESETS.map((p) => (
              <button
                key={p.label}
                type="button"
                onClick={() => applyPreset(p)}
                className="rounded-md border border-slate-800 bg-slate-950/80 px-2 py-0.5 text-[11px] text-slate-400 hover:border-indigo-500/40 hover:text-indigo-300"
              >
                {p.label}
              </button>
            ))}
          </div>
        </div>

        {activeTab === "sketch" && (
          <SketchPad
            value={sketchDataUrl}
            onChange={setSketchDataUrl}
            onCommitStroke={(url) => {
              void runSearch({ sketch_data_url: url });
            }}
          />
        )}

        {activeTab === "image" && (
          <div className="space-y-2">
            {catalogAnchor ? (
              <div className="relative overflow-hidden rounded-xl border border-indigo-500/40 bg-slate-950 p-2">
                <div className="flex items-center gap-3">
                  <img
                    src={catalogAnchor.thumbnail_url || catalogAnchor.image_url}
                    alt={catalogAnchor.title}
                    className="h-16 w-16 rounded-lg object-cover"
                  />
                  <div className="min-w-0 flex-1">
                    <p className="text-[11px] font-medium uppercase text-indigo-400">
                      Catalog Visual Anchor
                    </p>
                    <p className="truncate text-xs font-semibold text-white">
                      {catalogAnchor.title}
                    </p>
                    <p className="text-[11px] text-slate-400">
                      Add prompt above to compose modified query
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => setCatalogAnchor(null)}
                    className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>
              </div>
            ) : referenceImageDataUrl ? (
              <div className="relative overflow-hidden rounded-xl border border-slate-700 bg-slate-950 p-2">
                <img
                  src={referenceImageDataUrl}
                  alt="Uploaded reference"
                  className="max-h-44 w-full rounded-lg object-contain"
                />
                <button
                  type="button"
                  onClick={() => setReferenceImageDataUrl(null)}
                  className="absolute top-3 right-3 rounded-full bg-slate-900/90 p-1.5 text-slate-200 hover:bg-rose-600"
                >
                  <X className="h-3.5 w-3.5" />
                </button>
              </div>
            ) : (
              <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed border-slate-700 bg-slate-950/60 px-4 py-5 text-center transition hover:border-indigo-500">
                <ImagePlus className="mb-1.5 h-5 w-5 text-indigo-400" />
                <span className="text-xs font-medium text-slate-200">
                  Upload or drop any image anywhere
                </span>
                <span className="mt-0.5 text-[11px] text-slate-500">PNG, JPG, WebP</span>
                <input
                  type="file"
                  accept="image/*"
                  onChange={handleFileUpload}
                  className="hidden"
                />
              </label>
            )}

            {/* Quick 1-click Dataset Sample Picker for instant Image Retrieval & CIR */}
            {sampleImages.length > 0 && (
              <div className="space-y-1.5 rounded-xl border border-slate-800 bg-slate-950/70 p-2.5">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-medium text-slate-300">
                    Pick from Dataset (1-click search)
                  </span>
                  <button
                    type="button"
                    onClick={onRefreshSamples}
                    disabled={loadingSamples}
                    className="inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[10px] text-indigo-300 hover:bg-slate-800 disabled:opacity-50"
                    title="Shuffle random dataset samples"
                  >
                    <Shuffle className="h-3 w-3" />
                    Shuffle
                  </button>
                </div>
                <div className="grid grid-cols-3 gap-1.5">
                  {sampleImages.map((img) => {
                    const isSelected = catalogAnchor?.id === img.id;
                    return (
                      <button
                        key={img.id}
                        type="button"
                        onClick={() => onPickDatasetSample(img)}
                        className={`group relative aspect-[4/3] overflow-hidden rounded-lg border transition ${
                          isSelected
                            ? "border-indigo-400 ring-2 ring-indigo-500/60"
                            : "border-slate-800 hover:border-indigo-500/60"
                        }`}
                        title={img.title}
                      >
                        <img
                          src={img.thumbnail_url || img.image_url}
                          alt={img.title}
                          loading="lazy"
                          onError={(e) => {
                            if (e.currentTarget.dataset.fallbackApplied) return;
                            e.currentTarget.dataset.fallbackApplied = "1";
                            if (img.image_url) e.currentTarget.src = img.image_url;
                          }}
                          className="h-full w-full object-cover transition group-hover:scale-105"
                        />
                      </button>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Negative concept subtraction */}
        <div className="space-y-1.5">
          <label className="flex items-center gap-1.5 text-xs font-medium text-slate-400">
            <MinusCircle className="h-3.5 w-3.5 text-rose-400" />
            Exclude Concept (Orthogonal Rejection)
          </label>
          <input
            type="text"
            value={negativeText}
            onChange={(e) => setNegativeText(e.target.value)}
            placeholder="e.g., snow, cars, people..."
            className="w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-1.5 text-xs text-slate-200 placeholder-slate-600 focus:border-rose-500/60 focus:outline-none"
          />
        </div>

        {/* Composed Fusion Balance Slider */}
        {hasVisualSignal && hasTextSignal && (
          <div className="space-y-1.5 rounded-xl border border-indigo-500/30 bg-indigo-950/20 p-3">
            <div className="flex items-center justify-between text-xs">
              <span className="flex items-center gap-1 font-medium text-indigo-300">
                <Sliders className="h-3.5 w-3.5" />
                {fusionMethod.toUpperCase()} Balance (α)
              </span>
              <span className="text-[11px] text-slate-300">
                {Math.round(visualWeight * 100)}% Visual · {Math.round((1 - visualWeight) * 100)}% Text
              </span>
            </div>
            <input
              type="range"
              min={0.05}
              max={0.95}
              step={0.05}
              value={visualWeight}
              onChange={(e) => setVisualWeight(Number(e.target.value))}
              className="w-full accent-indigo-500"
            />
          </div>
        )}

        {/* Diversity (MMR) Slider */}
        <div className="space-y-1.5 rounded-xl border border-slate-800 bg-slate-950/70 px-3 py-2">
          <div className="flex items-center justify-between text-[11px]">
            <span className="font-medium text-slate-300">Result Diversity (Qdrant MMR)</span>
            <span className="text-indigo-300">
              {diversity === 0 ? "Off (Pure Rank)" : `${Math.round(diversity * 100)}% Diverse`}
            </span>
          </div>
          <input
            type="range"
            min={0}
            max={0.75}
            step={0.15}
            value={diversity}
            onChange={(e) => setDiversity(Number(e.target.value))}
            className="w-full accent-indigo-500"
          />
        </div>

        {/* Advanced Engine Ablation Controls */}
        <div>
          <button
            type="button"
            onClick={() => setShowAdvanced((v) => !v)}
            className="flex w-full items-center justify-between text-[11px] text-slate-400 hover:text-slate-200"
          >
            <span className="inline-flex items-center gap-1">
              <Settings2 className="h-3.5 w-3.5" />
              Retrieval Engine Controls
            </span>
            <span>{showAdvanced ? "Hide" : "Show"}</span>
          </button>

          {showAdvanced && (
            <div className="mt-2 space-y-2.5 rounded-xl border border-slate-800 bg-slate-950 p-3 text-xs">
              <div className="flex items-center justify-between">
                <span className="text-slate-400">Hybrid Fusion</span>
                <div className="flex gap-1">
                  {(["dbsf", "rrf", "dense"] as const).map((m) => (
                    <button
                      key={m}
                      type="button"
                      onClick={() => setHybridFusion(m)}
                      className={`rounded px-2 py-0.5 text-[11px] uppercase ${
                        hybridFusion === m
                          ? "bg-indigo-600 text-white"
                          : "bg-slate-800 text-slate-400"
                      }`}
                    >
                      {m}
                    </button>
                  ))}
                </div>
              </div>

              <div className="flex items-center justify-between">
                <span className="text-slate-400">CIR Geometry</span>
                <div className="flex gap-1">
                  {(["slerp", "lerp"] as const).map((g) => (
                    <button
                      key={g}
                      type="button"
                      onClick={() => setFusionMethod(g)}
                      className={`rounded px-2 py-0.5 text-[11px] uppercase ${
                        fusionMethod === g
                          ? "bg-indigo-600 text-white"
                          : "bg-slate-800 text-slate-400"
                      }`}
                    >
                      {g}
                    </button>
                  ))}
                </div>
              </div>

              <label className="flex cursor-pointer items-center justify-between">
                <span className="text-slate-400">Dual Edge-SBIR Branch</span>
                <input
                  type="checkbox"
                  checked={useEdgeBranch}
                  onChange={(e) => setUseEdgeBranch(e.target.checked)}
                  className="accent-indigo-500"
                />
              </label>
            </div>
          )}
        </div>

        {(positiveFeedbackIds.length > 0 || negativeFeedbackIds.length > 0) && (
          <div className="rounded-xl border border-slate-800 bg-slate-950/80 px-3 py-2 text-xs text-slate-300">
            Relevance Feedback:{" "}
            <span className="text-emerald-400">+{positiveFeedbackIds.length} liked</span> ·{" "}
            <span className="text-rose-400">-{negativeFeedbackIds.length} disliked</span>
          </div>
        )}

        <button
          type="submit"
          disabled={loading}
          className="flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-lg shadow-indigo-600/25 transition hover:bg-indigo-500 disabled:opacity-50"
        >
          <Search className="h-4 w-4" />
          {loading
            ? "Searching..."
            : hasVisualSignal && hasTextSignal
              ? "Run Composed Search"
              : "Search Images"}
        </button>
      </form>

      {/* Interactive Facets */}
      <div className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900/70 p-4">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
          Interactive Facet Filters
        </h3>

        {categories.length > 0 && (
          <div className="space-y-1.5">
            <p className="text-xs text-slate-400">Category</p>
            <div className="flex flex-wrap gap-1.5">
              <button
                type="button"
                onClick={() => setSelectedCategory(null)}
                className={`rounded-lg px-2.5 py-1 text-xs ${
                  selectedCategory === null
                    ? "bg-indigo-600 text-white"
                    : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                }`}
              >
                All
              </button>
              {categories.map(([cat, count]) => (
                <button
                  key={cat}
                  type="button"
                  onClick={() => setSelectedCategory(selectedCategory === cat ? null : cat)}
                  className={`rounded-lg px-2.5 py-1 text-xs capitalize ${
                    selectedCategory === cat
                      ? "bg-indigo-600 text-white"
                      : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                  }`}
                >
                  {cat} ({count})
                </button>
              ))}
            </div>
          </div>
        )}

        <div className="space-y-1.5">
          <p className="text-xs text-slate-400">Dominant Color</p>
          <div className="flex flex-wrap items-center gap-2">
            {COLOR_SWATCHES.map((c) => (
              <button
                key={c.name}
                type="button"
                onClick={() => setSelectedColor(selectedColor === c.name ? null : c.name)}
                className={`h-6 w-6 rounded-full border transition ${
                  selectedColor === c.name
                    ? "scale-110 border-white ring-2 ring-indigo-500"
                    : "border-slate-700 opacity-80 hover:opacity-100"
                }`}
                style={{ backgroundColor: c.hex }}
                title={c.name}
              />
            ))}
          </div>
        </div>

        <div className="space-y-1.5">
          <p className="text-xs text-slate-400">Orientation</p>
          <div className="grid grid-cols-4 gap-1.5 text-xs">
            {(["all", "landscape", "portrait", "square"] as const).map((opt) => {
              const active = opt === "all" ? selectedAspect === null : selectedAspect === opt;
              return (
                <button
                  key={opt}
                  type="button"
                  onClick={() => setSelectedAspect(opt === "all" ? null : opt)}
                  className={`rounded-lg py-1.5 capitalize ${
                    active
                      ? "bg-indigo-600 text-white"
                      : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                  }`}
                >
                  {opt}
                </button>
              );
            })}
          </div>
        </div>
      </div>
    </aside>
  );
}
