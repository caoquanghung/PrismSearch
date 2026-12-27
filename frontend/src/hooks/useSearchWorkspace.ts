import { useCallback, useEffect, useRef, useState } from "react";
import { apiClient } from "../services/apiClient";
import type {
  AspectBucket,
  CatalogStats,
  ColorFamily,
  HealthResponse,
  ImageRecord,
  QueryDiagnostics,
  SearchHit,
  SearchRequest,
} from "../types/api";

export type ActiveTab = "text" | "sketch" | "image";

export function useSearchWorkspace() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [stats, setStats] = useState<CatalogStats | null>(null);

  const [activeTab, setActiveTab] = useState<ActiveTab>("text");
  const [text, setText] = useState("");
  const [negativeText, setNegativeText] = useState("");
  const [sketchDataUrl, setSketchDataUrl] = useState<string | null>(null);
  const [referenceImageDataUrl, setReferenceImageDataUrl] = useState<string | null>(null);
  const [catalogAnchor, setCatalogAnchor] = useState<ImageRecord | null>(null);

  const [visualWeight, setVisualWeight] = useState(0.55);
  const [negativeWeight, setNegativeWeight] = useState(0.35);
  const [positiveFeedbackIds, setPositiveFeedbackIds] = useState<string[]>([]);
  const [negativeFeedbackIds, setNegativeFeedbackIds] = useState<string[]>([]);

  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);
  const [selectedColor, setSelectedColor] = useState<ColorFamily | null>(null);
  const [selectedAspect, setSelectedAspect] = useState<AspectBucket | null>(null);

  const [hits, setHits] = useState<SearchHit[]>([]);
  const [totalMatches, setTotalMatches] = useState(0);
  const [diagnostics, setDiagnostics] = useState<QueryDiagnostics | null>(null);
  const [inspectedImage, setInspectedImage] = useState<SearchHit | null>(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const abortRef = useRef<AbortController | null>(null);

  const buildPayload = useCallback(
    (overrides?: Partial<SearchRequest>): SearchRequest => ({
      text: text.trim() || null,
      negative_text: negativeText.trim() || null,
      sketch_data_url: sketchDataUrl,
      reference_image_data_url: catalogAnchor ? null : referenceImageDataUrl,
      reference_image_id: catalogAnchor?.id ?? null,
      visual_weight: visualWeight,
      negative_weight: negativeWeight,
      positive_feedback_ids: positiveFeedbackIds,
      negative_feedback_ids: negativeFeedbackIds,
      filters: {
        categories: selectedCategory ? [selectedCategory] : [],
        colors: selectedColor ? [selectedColor] : [],
        aspect_bucket: selectedAspect,
        tags: [],
      },
      top_k: 36,
      offset: 0,
      ...overrides,
    }),
    [
      text,
      negativeText,
      sketchDataUrl,
      referenceImageDataUrl,
      catalogAnchor,
      visualWeight,
      negativeWeight,
      positiveFeedbackIds,
      negativeFeedbackIds,
      selectedCategory,
      selectedColor,
      selectedAspect,
    ],
  );

  const runSearch = useCallback(
    async (overrides?: Partial<SearchRequest>) => {
      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;

      setLoading(true);
      setError(null);
      try {
        const res = await apiClient.search(buildPayload(overrides), controller.signal);
        setHits(res.hits);
        setTotalMatches(res.total_matches);
        setDiagnostics(res.diagnostics);
      } catch (err) {
        if ((err as Error).name === "AbortError") return;
        setError((err as Error).message || "Failed to execute search");
      } finally {
        if (abortRef.current === controller) {
          setLoading(false);
        }
      }
    },
    [buildPayload],
  );

  // Initial boot: fetch system health, catalog facets, and default browse gallery
  useEffect(() => {
    const ctrl = new AbortController();
    Promise.all([
      apiClient.getHealth(ctrl.signal).catch(() => null),
      apiClient.getCatalogStats(ctrl.signal).catch(() => null),
    ]).then(([h, s]) => {
      if (h) setHealth(h);
      if (s) setStats(s);
    });
    void runSearch();
    return () => ctrl.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Re-run automatically when facet filters or Rocchio feedback change
  useEffect(() => {
    void runSearch();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [
    selectedCategory,
    selectedColor,
    selectedAspect,
    positiveFeedbackIds,
    negativeFeedbackIds,
  ]);

  const resetAll = useCallback(() => {
    setText("");
    setNegativeText("");
    setSketchDataUrl(null);
    setReferenceImageDataUrl(null);
    setCatalogAnchor(null);
    setPositiveFeedbackIds([]);
    setNegativeFeedbackIds([]);
    setSelectedCategory(null);
    setSelectedColor(null);
    setSelectedAspect(null);
    void runSearch({
      text: null,
      negative_text: null,
      sketch_data_url: null,
      reference_image_data_url: null,
      reference_image_id: null,
      positive_feedback_ids: [],
      negative_feedback_ids: [],
      filters: { categories: [], colors: [], aspect_bucket: null, tags: [] },
    });
  }, [runSearch]);

  const useAsAnchor = useCallback(
    (image: ImageRecord, focusModifyText = false) => {
      setCatalogAnchor(image);
      setReferenceImageDataUrl(null);
      setActiveTab("image");
      if (!focusModifyText) {
        void runSearch({
          reference_image_id: image.id,
          reference_image_data_url: null,
        });
      }
    },
    [runSearch],
  );

  const togglePositiveFeedback = useCallback((id: string) => {
    setNegativeFeedbackIds((prev) => prev.filter((x) => x !== id));
    setPositiveFeedbackIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id],
    );
  }, []);

  const toggleNegativeFeedback = useCallback((id: string) => {
    setPositiveFeedbackIds((prev) => prev.filter((x) => x !== id));
    setNegativeFeedbackIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id],
    );
  }, []);

  const hasVisualSignal = Boolean(sketchDataUrl || referenceImageDataUrl || catalogAnchor);
  const hasTextSignal = Boolean(text.trim());

  return {
    health,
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
    negativeWeight,
    setNegativeWeight,
    positiveFeedbackIds,
    negativeFeedbackIds,
    togglePositiveFeedback,
    toggleNegativeFeedback,
    selectedCategory,
    setSelectedCategory,
    selectedColor,
    setSelectedColor,
    selectedAspect,
    setSelectedAspect,
    hasVisualSignal,
    hasTextSignal,
    hits,
    totalMatches,
    diagnostics,
    inspectedImage,
    setInspectedImage,
    loading,
    error,
    runSearch,
    resetAll,
    useAsAnchor,
  };
}
