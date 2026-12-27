import { Sparkles, Wand2, X } from "lucide-react";
import type { ImageRecord, SearchHit } from "../../types/api";

interface ImageDetailModalProps {
  hit: SearchHit | null;
  onClose: () => void;
  onUseAsAnchor: (image: ImageRecord, focusModifyText?: boolean) => void;
}

export function ImageDetailModal({ hit, onClose, onUseAsAnchor }: ImageDetailModalProps) {
  if (!hit) return null;
  const { image } = hit;

  return (
    <div
      onClick={onClose}
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/85 p-4 backdrop-blur-sm"
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="relative flex max-h-[90vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl border border-slate-800 bg-slate-900 shadow-2xl md:flex-row"
      >
        <button
          type="button"
          onClick={onClose}
          className="absolute top-3 right-3 z-10 rounded-full bg-slate-950/80 p-2 text-slate-300 hover:bg-slate-800 hover:text-white"
        >
          <X className="h-4 w-4" />
        </button>

        <div className="flex flex-1 items-center justify-center bg-slate-950 p-4">
          <img
            src={image.image_url}
            alt={image.title}
            className="max-h-[70vh] w-auto rounded-lg object-contain"
          />
        </div>

        <div className="flex w-full flex-col justify-between border-t border-slate-800 p-5 md:w-80 md:border-t-0 md:border-l">
          <div className="space-y-3">
            <div>
              <span className="rounded-md bg-indigo-500/15 px-2 py-0.5 text-[11px] font-medium capitalize text-indigo-300">
                {image.category}
              </span>
              <h3 className="mt-2 text-base font-semibold text-white">{image.title}</h3>
              {image.caption && <p className="mt-1 text-xs text-slate-400">{image.caption}</p>}
            </div>

            <div className="grid grid-cols-2 gap-2 rounded-xl bg-slate-950 p-3 text-xs">
              <div>
                <p className="text-slate-500">Similarity</p>
                <p className="font-mono font-semibold text-emerald-400">{hit.score.toFixed(4)}</p>
              </div>
              <div>
                <p className="text-slate-500">Resolution</p>
                <p className="font-mono text-slate-200">
                  {image.width} × {image.height}
                </p>
              </div>
              <div>
                <p className="text-slate-500">Orientation</p>
                <p className="capitalize text-slate-200">{image.aspect_bucket}</p>
              </div>
              <div className="flex items-center gap-1.5">
                <span
                  className="h-3.5 w-3.5 rounded-full border border-slate-700"
                  style={{ backgroundColor: image.dominant_hex }}
                />
                <span className="capitalize text-slate-200">{image.dominant_color}</span>
              </div>
            </div>

            {image.tags.length > 0 && (
              <div className="flex flex-wrap gap-1.5">
                {image.tags.map((t) => (
                  <span
                    key={t}
                    className="rounded-md bg-slate-800 px-2 py-0.5 text-xs text-slate-300"
                  >
                    #{t}
                  </span>
                ))}
              </div>
            )}
          </div>

          <div className="mt-6 flex flex-col gap-2">
            <button
              type="button"
              onClick={() => {
                onUseAsAnchor(image, false);
                onClose();
              }}
              className="flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-500"
            >
              <Sparkles className="h-3.5 w-3.5" />
              Find Visually Similar
            </button>
            <button
              type="button"
              onClick={() => {
                onUseAsAnchor(image, true);
                onClose();
              }}
              className="flex items-center justify-center gap-2 rounded-xl border border-indigo-500/40 bg-indigo-500/10 px-4 py-2 text-xs font-semibold text-indigo-300 hover:bg-indigo-500/20"
            >
              <Wand2 className="h-3.5 w-3.5" />
              Use as CIR Anchor (+ Text)
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
