import { Eraser, Paintbrush, RotateCcw, Trash2 } from "lucide-react";
import { getStroke } from "perfect-freehand";
import { useCallback, useEffect, useRef, useState } from "react";

interface SketchPadProps {
  value: string | null;
  onChange: (dataUrl: string | null) => void;
  onCommitStroke?: (dataUrl: string) => void;
}

interface StrokeRecord {
  points: number[][];
  color: string;
  size: number;
}

const PALETTE = ["#0f172a", "#dc2626", "#ea580c", "#16a34a", "#0284c7", "#7c3aed"];

function getSvgPathFromStroke(stroke: number[][]): string {
  if (!stroke.length) return "";
  const d = stroke.reduce<Array<string | number>>(
    (acc, [x0, y0], i, arr) => {
      const [x1, y1] = arr[(i + 1) % arr.length];
      acc.push(x0, y0, (x0 + x1) / 2, (y0 + y1) / 2);
      return acc;
    },
    ["M", ...stroke[0], "Q"],
  );
  d.push("Z");
  return d.join(" ");
}

export function SketchPad({ value, onChange, onCommitStroke }: SketchPadProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const activeStrokeRef = useRef<StrokeRecord | null>(null);

  const [strokes, setStrokes] = useState<StrokeRecord[]>([]);
  const [strokeColor, setStrokeColor] = useState("#0f172a");
  const [brushSize, setBrushSize] = useState(8);
  const [isEraser, setIsEraser] = useState(false);

  const renderAllStrokes = useCallback((list: StrokeRecord[], liveStroke?: StrokeRecord | null) => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;

    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    const all = liveStroke ? [...list, liveStroke] : list;
    for (const st of all) {
      const outline = getStroke(st.points, {
        size: st.size,
        thinning: 0.45,
        smoothing: 0.55,
        streamline: 0.45,
        simulatePressure: true,
      });
      const pathStr = getSvgPathFromStroke(outline);
      if (!pathStr) continue;
      ctx.fillStyle = st.color;
      ctx.fill(new Path2D(pathStr));
    }
  }, []);

  useEffect(() => {
    renderAllStrokes(strokes);
  }, [strokes, renderAllStrokes]);

  // Clear local vector strokes when workspace resets externally
  useEffect(() => {
    if (value === null && strokes.length > 0) {
      setStrokes([]);
      activeStrokeRef.current = null;
      renderAllStrokes([]);
    }
  }, [value, strokes.length, renderAllStrokes]);

  const exportCompactDataUrl = (): string | null => {
    const canvas = canvasRef.current;
    if (!canvas) return null;
    // Prefer compact WebP (~8-15KB) for fast Kaggle tunnel transport; fallback to PNG
    const webp = canvas.toDataURL("image/webp", 0.85);
    if (webp.startsWith("data:image/webp")) return webp;
    return canvas.toDataURL("image/png");
  };

  const getPoint = (e: React.PointerEvent<HTMLCanvasElement>): number[] => {
    const canvas = canvasRef.current!;
    const rect = canvas.getBoundingClientRect();
    const x = ((e.clientX - rect.left) / rect.width) * canvas.width;
    const y = ((e.clientY - rect.top) / rect.height) * canvas.height;
    const pressure = e.pressure > 0 ? e.pressure : 0.5;
    return [x, y, pressure];
  };

  const handlePointerDown = (e: React.PointerEvent<HTMLCanvasElement>) => {
    e.currentTarget.setPointerCapture(e.pointerId);
    const live: StrokeRecord = {
      points: [getPoint(e)],
      color: isEraser ? "#ffffff" : strokeColor,
      size: isEraser ? brushSize * 2.4 : brushSize,
    };
    activeStrokeRef.current = live;
    renderAllStrokes(strokes, live);
  };

  const handlePointerMove = (e: React.PointerEvent<HTMLCanvasElement>) => {
    const live = activeStrokeRef.current;
    if (!live) return;
    live.points.push(getPoint(e));
    renderAllStrokes(strokes, live);
  };

  const finishStroke = () => {
    const live = activeStrokeRef.current;
    if (!live) return;
    activeStrokeRef.current = null;

    const nextStrokes = [...strokes, live];
    setStrokes(nextStrokes);
    renderAllStrokes(nextStrokes);

    const url = exportCompactDataUrl();
    if (url) {
      onChange(url);
      onCommitStroke?.(url);
    }
  };

  const handleUndo = () => {
    if (strokes.length === 0) return;
    const nextStrokes = strokes.slice(0, -1);
    setStrokes(nextStrokes);
    renderAllStrokes(nextStrokes);
    if (nextStrokes.length === 0) {
      onChange(null);
    } else {
      const url = exportCompactDataUrl();
      onChange(url);
      if (url) onCommitStroke?.(url);
    }
  };

  const handleClear = () => {
    setStrokes([]);
    activeStrokeRef.current = null;
    renderAllStrokes([]);
    onChange(null);
  };

  return (
    <div className="space-y-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1.5">
          {PALETTE.map((hex) => (
            <button
              key={hex}
              type="button"
              onClick={() => {
                setStrokeColor(hex);
                setIsEraser(false);
              }}
              className={`h-5 w-5 rounded-full border transition ${
                !isEraser && strokeColor === hex
                  ? "scale-110 border-white ring-2 ring-indigo-500"
                  : "border-slate-600 opacity-80 hover:opacity-100"
              }`}
              style={{ backgroundColor: hex }}
              title={`Ink ${hex}`}
            />
          ))}
        </div>

        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => setIsEraser(false)}
            className={`rounded-md p-1.5 text-xs ${
              !isEraser ? "bg-indigo-600 text-white" : "bg-slate-800 text-slate-300"
            }`}
            title="Ink Brush (perfect-freehand)"
          >
            <Paintbrush className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={() => setIsEraser(true)}
            className={`rounded-md p-1.5 text-xs ${
              isEraser ? "bg-indigo-600 text-white" : "bg-slate-800 text-slate-300"
            }`}
            title="Eraser"
          >
            <Eraser className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={handleUndo}
            disabled={strokes.length === 0}
            className="rounded-md bg-slate-800 p-1.5 text-slate-300 hover:bg-slate-700 disabled:opacity-40"
            title="Undo last stroke"
          >
            <RotateCcw className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={handleClear}
            className="rounded-md bg-slate-800 p-1.5 text-rose-300 hover:bg-slate-700"
            title="Clear canvas"
          >
            <Trash2 className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      <div className="overflow-hidden rounded-xl border border-slate-700 bg-white shadow-inner">
        <canvas
          ref={canvasRef}
          width={360}
          height={260}
          onPointerDown={handlePointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={finishStroke}
          onPointerCancel={finishStroke}
          className="block h-52 w-full cursor-crosshair touch-none"
        />
      </div>

      <div className="flex items-center justify-between text-[11px] text-slate-400">
        <span>Stroke: {brushSize}px (smooth ink)</span>
        <input
          type="range"
          min={3}
          max={20}
          value={brushSize}
          onChange={(e) => setBrushSize(Number(e.target.value))}
          className="w-28 accent-indigo-500"
        />
      </div>
    </div>
  );
}
