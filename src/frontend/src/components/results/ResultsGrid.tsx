import { ChevronDown, Compass, Sparkles, ThumbsDown, ThumbsUp, Wand2 } from "lucide-react";
import type { ImageRecord, QueryDiagnostics, SearchHit } from "../../types/api";

interface ResultsGridProps {
  hits: SearchHit[];
  totalMatches: number;
  diagnostics: QueryDiagnostics | null;
  loading: boolean;
  loadingMore: boolean;
  error: string | null;
  positiveFeedbackIds: string[];
  negativeFeedbackIds: string[];
  onInspectIndex: (idx: number) => void;
  onUseAsAnchor: (image: ImageRecord, focusModifyText?: boolean) => void;
  onTogglePositive: (id: string) => void;
  onToggleNegative: (id: string) => void;
  onLoadMore: () => void;
}

export function ResultsGrid({
  hits,
  totalMatches,
  diagnostics,
  loading,
  loadingMore,
  error,
  positiveFeedbackIds,
  negativeFeedbackIds,
  onInspectIndex,
  onUseAsAnchor,
  onTogglePositive,
  onToggleNegative,
  onLoadMore,
}: ResultsGridProps) {
  if (error) {
    return (
      <div className="flex-1 rounded-2xl border border-rose-500/30 bg-rose-950/20 p-6 text-sm text-rose-200">
        <p className="font-semibold">Retrieval Error</p>
        <p className="mt-1 text-rose-300/90">{error}</p>
      </div>
    );
  }

  return (
    <section className="min-w-0 flex-1 space-y-4">
      <div className="space-y-2 rounded-2xl border border-slate-800 bg-slate-900/60 px-4 py-3 text-xs text-slate-300">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-semibold text-white">
              Showing {hits.length} of {totalMatches}
            </span>
            {diagnostics && (
              <div className="flex flex-wrap items-center gap-1">
                {diagnostics.active_modalities.map((mod) => (
                  <span
                    key={mod}
                    className="rounded-md border border-indigo-500/30 bg-indigo-500/10 px-1.5 py-0.5 text-[10px] font-medium text-indigo-300"
                  >
                    {mod}
                  </span>
                ))}
              </div>
            )}
          </div>
          {diagnostics && (
            <div className="text-slate-400">
              {diagnostics.rewriter_ms > 0 && `VLM ${diagnostics.rewriter_ms.toFixed(0)} ms · `}
              Encode {diagnostics.encode_ms.toFixed(1)} ms · Qdrant {diagnostics.search_ms.toFixed(1)} ms
            </div>
          )}
        </div>

        {diagnostics && (diagnostics.rewritten_prompt || diagnostics.extracted_negatives.length > 0) && (
          <div className="flex flex-wrap items-center gap-2 border-t border-slate-800/70 pt-2 text-[11px]">
            {diagnostics.rewritten_prompt && (
              <span className="text-amber-300">
                Rewritten: <strong>&ldquo;{diagnostics.rewritten_prompt}&rdquo;</strong>
              </span>
            )}
            {diagnostics.extracted_negatives.length > 0 && (
              <span className="text-rose-300">
                Rejected: {diagnostics.extracted_negatives.map((n) => `-${n}`).join(", ")}
              </span>
            )}
          </div>
        )}
      </div>

      {hits.length === 0 && !loading ? (
        <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-slate-800 bg-slate-900/30 py-20 text-center">
          <Compass className="mb-3 h-10 w-10 text-slate-600" />
          <p className="text-sm font-medium text-slate-300">No matching images found</p>
          <p className="mt-1 max-w-md text-xs text-slate-500">
            Try loosening facet filters or run <code>make dataset-local && make index</code> to build your Qdrant collection.
          </p>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4">
            {hits.map((hit, idx) => {
              const liked = positiveFeedbackIds.includes(hit.image.id);
              const disliked = negativeFeedbackIds.includes(hit.image.id);
              return (
                <article
                  key={`${hit.image.id}-${hit.rank}`}
                  className="group relative flex flex-col overflow-hidden rounded-2xl border border-slate-800 bg-slate-900/80 shadow-md transition hover:-translate-y-0.5 hover:border-indigo-500/50 hover:shadow-indigo-500/10"
                >
                  <div
                    onClick={() => onInspectIndex(idx)}
                    className="relative aspect-[4/3] w-full cursor-pointer overflow-hidden bg-slate-950"
                  >
                    <img
                      src={hit.image.thumbnail_url || hit.image.image_url}
                      alt={hit.image.title}
                      loading="lazy"
                      onError={(e) => {
                        if (e.currentTarget.dataset.fallbackApplied) return;
                        e.currentTarget.dataset.fallbackApplied = "1";
                        if (hit.image.image_url) e.currentTarget.src = hit.image.image_url;
                      }}
                      className="h-full w-full object-cover transition duration-300 group-hover:scale-105"
                    />
                    {diagnostics?.resolved_mode !== "browse" && (
                      <span className="absolute top-2.5 left-2.5 rounded-lg bg-slate-950/80 px-2 py-0.5 text-[11px] font-medium text-emerald-300 backdrop-blur">
                        #{hit.rank} · {hit.score.toFixed(3)}
                      </span>
                    )}
                    <span className="absolute top-2.5 right-2.5 rounded-lg bg-slate-950/75 px-2 py-0.5 text-[10px] capitalize text-slate-300 backdrop-blur">
                      {hit.image.category}
                    </span>
                  </div>

                  <div className="flex flex-1 flex-col justify-between p-3">
                    <div>
                      <h3 className="truncate text-sm font-medium text-slate-100" title={hit.image.title}>
                        {hit.image.title}
                      </h3>
                      {hit.image.tags.length > 0 && (
                        <div className="mt-1.5 flex flex-wrap gap-1">
                          {hit.image.tags.slice(0, 4).map((tag) => (
                            <span
                              key={tag}
                              className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-400"
                            >
                              #{tag}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>

                    <div className="mt-3 flex items-center justify-between border-t border-slate-800/80 pt-2.5 text-xs">
                      <div className="flex items-center gap-1">
                        <button
                          type="button"
                          onClick={() => onUseAsAnchor(hit.image, false)}
                          className="inline-flex items-center gap-1 rounded-lg bg-slate-800 px-2 py-1 text-[11px] text-slate-200 hover:bg-indigo-600 hover:text-white"
                          title="Find visually similar images"
                        >
                          <Sparkles className="h-3 w-3" />
                          Similar
                        </button>
                        <button
                          type="button"
                          onClick={() => onUseAsAnchor(hit.image, true)}
                          className="inline-flex items-center gap-1 rounded-lg bg-slate-800 px-2 py-1 text-[11px] text-indigo-300 hover:bg-indigo-600 hover:text-white"
                          title="Use as Composed Image Retrieval anchor + text modification"
                        >
                          <Wand2 className="h-3 w-3" />
                          Modify
                        </button>
                      </div>

                      <div className="flex items-center gap-1">
                        <button
                          type="button"
                          onClick={() => onTogglePositive(hit.image.id)}
                          className={`rounded-lg p-1 ${
                            liked
                              ? "bg-emerald-600 text-white"
                              : "bg-slate-800 text-slate-400 hover:text-emerald-300"
                          }`}
                          title="Like (Positive Relevance Feedback)"
                        >
                          <ThumbsUp className="h-3.5 w-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => onToggleNegative(hit.image.id)}
                          className={`rounded-lg p-1 ${
                            disliked
                              ? "bg-rose-600 text-white"
                              : "bg-slate-800 text-slate-400 hover:text-rose-300"
                          }`}
                          title="Dislike (Negative Relevance Feedback)"
                        >
                          <ThumbsDown className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>

          {hits.length < totalMatches && (
            <div className="flex justify-center pt-2">
              <button
                type="button"
                onClick={onLoadMore}
                disabled={loadingMore}
                className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900 px-5 py-2.5 text-xs font-medium text-slate-200 transition hover:border-indigo-500 hover:bg-slate-800 disabled:opacity-50"
              >
                <ChevronDown className="h-4 w-4" />
                {loadingMore
                  ? "Loading more..."
                  : `Load More (${totalMatches - hits.length} remaining)`}
              </button>
            </div>
          )}
        </>
      )}
    </section>
  );
}
