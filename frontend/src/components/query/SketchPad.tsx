import { Eraser, Paintbrush, RotateCcw, Trash2 } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";

interface SketchPadProps {
  value: string | null;
  onChange: (dataUrl: string | null) => void;
  onCommitStroke?: (dataUrl: string) => void;
}

const PALETTE = ["#0f172a", "#dc2626", "#ea580c", "#16a34a", "#0284c7", "#7c3aed"];

export function SketchPad({ value, onChange, onCommitStroke }: SketchPadProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const isDrawingRef = useRef(false);
  const [strokeColor, setStrokeColor] = useState("#0f172a");
  const [brushSize, setBrushSize] = useState(5);
  const [isEraser, setIsEraser] = useState(false);
  const [history, setHistory] = useState<ImageData[]>([]);

  const fillWhite = useCallback((ctx: CanvasRenderingContext2D, width: number, height: number) => {
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, width, height);
  }, []);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    fillWhite(ctx, canvas.width, canvas.height);
  }, [fillWhite]);

  // Reset canvas externally when workspace is cleared
  useEffect(() => {
    if (value !== null) return;
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (canvas && ctx) {
      fillWhite(ctx, canvas.width, canvas.height);
      setHistory([]);
    }
  }, [value, fillWhite]);

  const getCoords = (e: React.PointerEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current!;
    const rect = canvas.getBoundingClientRect();
    const scaleX = canvas.width / rect.width;
    const scaleY = canvas.height / rect.height;
    return {
      x: (e.clientX - rect.left) * scaleX,
      y: (e.clientY - rect.top) * scaleY,
    };
  };

  const handlePointerDown = (e: React.PointerEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;

    e.currentTarget.setPointerCapture(e.pointerId);
    const snapshot = ctx.getImageData(0, 0, canvas.width, canvas.height);
    setHistory((prev) => [...prev.slice(-14), snapshot]);

    const { x, y } = getCoords(e);
    isDrawingRef.current = true;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.lineWidth = isEraser ? brushSize * 3 : brushSize;
    ctx.strokeStyle = isEraser ? "#ffffff" : strokeColor;
  };

  const handlePointerMove = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (!isDrawingRef.current) return;
    const ctx = canvasRef.current?.getContext("2d");
    if (!ctx) return;
    const { x, y } = getCoords(e);
    ctx.lineTo(x, y);
    ctx.stroke();
  };

  const finishStroke = () => {
    if (!isDrawingRef.current) return;
    isDrawingRef.current = false;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const url = canvas.toDataURL("image/png");
    onChange(url);
    onCommitStroke?.(url);
  };

  const handleUndo = () => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx || history.length === 0) return;
    const prev = history[history.length - 1];
    ctx.putImageData(prev, 0, 0);
    const nextHist = history.slice(0, -1);
    setHistory(nextHist);
    onChange(nextHist.length === 0 ? null : canvas.toDataURL("image/png"));
  };

  const handleClear = () => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;
    fillWhite(ctx, canvas.width, canvas.height);
    setHistory([]);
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
              title={`Brush ${hex}`}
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
            title="Brush"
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
            disabled={history.length === 0}
            className="rounded-md bg-slate-800 p-1.5 text-slate-300 hover:bg-slate-700 disabled:opacity-40"
            title="Undo stroke"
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
          width={320}
          height={240}
          onPointerDown={handlePointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={finishStroke}
          onPointerCancel={finishStroke}
          className="h-52 w-full cursor-crosshair touch-none block"
        />
      </div>

      <div className="flex items-center justify-between text-[11px] text-slate-400">
        <span>Stroke size: {brushSize}px</span>
        <input
          type="range"
          min={2}
          max={16}
          value={brushSize}
          onChange={(e) => setBrushSize(Number(e.target.value))}
          className="w-28 accent-indigo-500"
        />
      </div>
    </div>
  );
}
