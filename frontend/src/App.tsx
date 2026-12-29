import { ImagePlus } from "lucide-react";
import { useState } from "react";
import { TopBar } from "./components/layout/TopBar";
import { QuerySidebar } from "./components/query/QuerySidebar";
import { ImageDetailModal } from "./components/results/ImageDetailModal";
import { ResultsGrid } from "./components/results/ResultsGrid";
import { useSearchWorkspace } from "./hooks/useSearchWorkspace";

export function App() {
  const ws = useSearchWorkspace();
  const [draggingFile, setDraggingFile] = useState(false);

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDraggingFile(false);
    const file = e.dataTransfer.files?.[0];
    if (file && file.type.startsWith("image/")) {
      ws.handleGlobalImageFile(file);
    }
  };

  return (
    <div
      onDragOver={(e) => {
        if (e.dataTransfer.types.includes("Files")) {
          e.preventDefault();
          setDraggingFile(true);
        }
      }}
      onDragLeave={(e) => {
        if (e.currentTarget === e.target) setDraggingFile(false);
      }}
      onDrop={handleDrop}
      className="relative min-h-screen bg-slate-950 text-slate-100"
    >
      {draggingFile && (
        <div className="pointer-events-none fixed inset-0 z-50 flex flex-col items-center justify-center border-4 border-dashed border-indigo-400 bg-slate-950/85 backdrop-blur-sm">
          <ImagePlus className="mb-3 h-12 w-12 text-indigo-400" />
          <p className="text-base font-semibold text-white">Drop image to search visually</p>
        </div>
      )}

      <TopBar
        health={ws.health}
        diagnostics={ws.diagnostics}
        apiEndpoint={ws.apiEndpoint}
        onChangeEndpoint={ws.updateApiEndpoint}
      />

      <main className="mx-auto flex max-w-[1600px] flex-col gap-6 px-4 py-6 sm:px-6 lg:flex-row">
        <QuerySidebar
          stats={ws.stats}
          activeTab={ws.activeTab}
          setActiveTab={ws.setActiveTab}
          text={ws.text}
          setText={ws.setText}
          negativeText={ws.negativeText}
          setNegativeText={ws.setNegativeText}
          sketchDataUrl={ws.sketchDataUrl}
          setSketchDataUrl={ws.setSketchDataUrl}
          referenceImageDataUrl={ws.referenceImageDataUrl}
          setReferenceImageDataUrl={ws.setReferenceImageDataUrl}
          catalogAnchor={ws.catalogAnchor}
          setCatalogAnchor={ws.setCatalogAnchor}
          visualWeight={ws.visualWeight}
          setVisualWeight={ws.setVisualWeight}
          fusionMethod={ws.fusionMethod}
          setFusionMethod={ws.setFusionMethod}
          hybridFusion={ws.hybridFusion}
          setHybridFusion={ws.setHybridFusion}
          useEdgeBranch={ws.useEdgeBranch}
          setUseEdgeBranch={ws.setUseEdgeBranch}
          useSmartRewriter={ws.useSmartRewriter}
          setUseSmartRewriter={ws.setUseSmartRewriter}
          diversity={ws.diversity}
          setDiversity={ws.setDiversity}
          hasVisualSignal={ws.hasVisualSignal}
          hasTextSignal={ws.hasTextSignal}
          positiveFeedbackIds={ws.positiveFeedbackIds}
          negativeFeedbackIds={ws.negativeFeedbackIds}
          selectedCategory={ws.selectedCategory}
          setSelectedCategory={ws.setSelectedCategory}
          selectedColor={ws.selectedColor}
          setSelectedColor={ws.setSelectedColor}
          selectedAspect={ws.selectedAspect}
          setSelectedAspect={ws.setSelectedAspect}
          loading={ws.loading}
          sampleImages={ws.sampleImages}
          loadingSamples={ws.loadingSamples}
          onRefreshSamples={ws.refreshSamples}
          onPickDatasetSample={(img) => ws.useAsAnchor(img, false)}
          runSearch={ws.runSearch}
          applyPreset={ws.applyPreset}
          resetAll={ws.resetAll}
        />

        <ResultsGrid
          hits={ws.hits}
          totalMatches={ws.totalMatches}
          diagnostics={ws.diagnostics}
          loading={ws.loading}
          loadingMore={ws.loadingMore}
          error={ws.error}
          positiveFeedbackIds={ws.positiveFeedbackIds}
          negativeFeedbackIds={ws.negativeFeedbackIds}
          onInspectIndex={ws.setInspectedIndex}
          onUseAsAnchor={ws.useAsAnchor}
          onTogglePositive={ws.togglePositiveFeedback}
          onToggleNegative={ws.toggleNegativeFeedback}
          onLoadMore={ws.loadMore}
        />
      </main>

      <ImageDetailModal
        hit={ws.inspectedHit}
        hasPrev={ws.inspectedIndex !== null && ws.inspectedIndex > 0}
        hasNext={ws.inspectedIndex !== null && ws.inspectedIndex < ws.hits.length - 1}
        onPrev={() =>
          ws.setInspectedIndex((i) => (i !== null && i > 0 ? i - 1 : i))
        }
        onNext={() =>
          ws.setInspectedIndex((i) => (i !== null && i < ws.hits.length - 1 ? i + 1 : i))
        }
        onClose={() => ws.setInspectedIndex(null)}
        onUseAsAnchor={ws.useAsAnchor}
      />
    </div>
  );
}

export default App;
