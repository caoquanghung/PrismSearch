import { TopBar } from "./components/layout/TopBar";
import { QuerySidebar } from "./components/query/QuerySidebar";
import { ImageDetailModal } from "./components/results/ImageDetailModal";
import { ResultsGrid } from "./components/results/ResultsGrid";
import { useSearchWorkspace } from "./hooks/useSearchWorkspace";

export function App() {
  const ws = useSearchWorkspace();

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <TopBar health={ws.health} diagnostics={ws.diagnostics} />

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
          runSearch={ws.runSearch}
          resetAll={ws.resetAll}
        />

        <ResultsGrid
          hits={ws.hits}
          totalMatches={ws.totalMatches}
          diagnostics={ws.diagnostics}
          loading={ws.loading}
          error={ws.error}
          positiveFeedbackIds={ws.positiveFeedbackIds}
          negativeFeedbackIds={ws.negativeFeedbackIds}
          onInspect={ws.setInspectedImage}
          onUseAsAnchor={ws.useAsAnchor}
          onTogglePositive={ws.togglePositiveFeedback}
          onToggleNegative={ws.toggleNegativeFeedback}
        />
      </main>

      <ImageDetailModal
        hit={ws.inspectedImage}
        onClose={() => ws.setInspectedImage(null)}
        onUseAsAnchor={ws.useAsAnchor}
      />
    </div>
  );
}

export default App;
