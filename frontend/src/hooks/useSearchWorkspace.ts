import { useCallback, useEffect, useRef, useState } from "react";
import { apiClient, getApiBaseUrl, setApiBaseUrl } from "../services/apiClient";
import type {
  AspectBucket,
  CatalogStats,
  ColorFamily,
  FusionMethod,
  HealthResponse,
  HybridFusionMode,
  ImageRecord,
  QueryDiagnostics,
  SearchHit,
  SearchRequest,
} from "../types/api";

export type ActiveTab = "text" | "sketch" | "image";

const PAGE_SIZE = 24;

export function useSearchWorkspace() {
  const [apiEndpoint, setApiEndpointState] = useState<string>(() => getApiBaseUrl());
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [stats, setStats] = useState<CatalogStats | null>(null);

  const [activeTab, setActiveTab] = useState<ActiveTab>("text");
  const [text, setText] = useState("");
  const [negativeText, setNegativeText] = useState("");
  const [sketchDataUrl, setSketchDataUrl] = useState<string | null>(null);
  const [referenceImageDataUrl, setReferenceImageDataUrl] = useState<string | null>(null);
  const [catalogAnchor, setCatalogAnchor] = useState<ImageRecord | null>(null);

  const [visualWeight, setVisualWeight] = useState(0.55);
  const [negativeWeight, setNegativeWeight] = useState(0.2);
  const [fusionMethod, setFusionMethod] = useState<FusionMethod>("slerp");
  const [hybridFusion, setHybridFusion] = useState<HybridFusionMode>("dbsf");
  const [useEdgeBranch, setUseEdgeBranch] = useState(true);
  const [useSmartRewriter, setUseSmartRewriter] = useState(false);
  const [diversity, setDiversity] = useState(0.0);

  const [positiveFeedbackIds, setPositiveFeedbackIds] = useState<string[]>([]);
  const [negativeFeedbackIds, setNegativeFeedbackIds] = useState<string[]>([]);

  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);
  const [selectedColor, setSelectedColor] = useState<ColorFamily | null>(null);
  const [selectedAspect, setSelectedAspect] = useState<AspectBucket | null>(null);

  const [hits, setHits] = useState<SearchHit[]>([]);
  const [sampleImages, setSampleImages] = useState<ImageRecord[]>([]);
  const [loadingSamples, setLoadingSamples] = useState(false);
  const [totalMatches, setTotalMatches] = useState(0);
  const [diagnostics, setDiagnostics] = useState<QueryDiagnostics | null>(null);
  const [inspectedIndex, setInspectedIndex] = useState<number | null>(null);

  const [loading, setLoading] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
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
      fusion_method: fusionMethod,
      hybrid_fusion: hybridFusion,
      use_edge_branch: useEdgeBranch,
      use_smart_rewriter: useSmartRewriter,
      diversity,
      positive_feedback_ids: positiveFeedbackIds,
      negative_feedback_ids: negativeFeedbackIds,
      filters: {
        categories: selectedCategory ? [selectedCategory] : [],
        colors: selectedColor ? [selectedColor] : [],
        aspect_bucket: selectedAspect,
        tags: [],
      },
      top_k: PAGE_SIZE,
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
      fusionMethod,
      hybridFusion,
      useEdgeBranch,
      useSmartRewriter,
      diversity,
      positiveFeedbackIds,
      negativeFeedbackIds,
      selectedCategory,
      selectedColor,
      selectedAspect,
    ],
  );

  const runSearch = useCallback(
    async (overrides?: Partial<SearchRequest>, append = false) => {
      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;

      if (append) {
        setLoadingMore(true);
      } else {
        setLoading(true);
      }
      setError(null);
      try {
        const res = await apiClient.search(buildPayload(overrides), controller.signal);
        setHits((prev) => (append ? [...prev, ...res.hits] : res.hits));
        setTotalMatches(res.total_matches);
        setDiagnostics(res.diagnostics);
        if (!append) setInspectedIndex(null);
      } catch (err) {
        if ((err as Error).name === "AbortError") return;
        setError((err as Error).message || "Failed to execute search");
      } finally {
        if (abortRef.current === controller) {
          setLoading(false);
          setLoadingMore(false);
        }
      }
    },
    [buildPayload],
  );

  const loadSampleImages = useCallback(async (totalCount?: number) => {
    setLoadingSamples(true);
    try {
      const cap = Math.max(0, (totalCount ?? stats?.total_images ?? 24) - 6);
      const randOffset = cap > 0 ? Math.floor(Math.random() * Math.min(cap, 2000)) : 0;
      const res = await apiClient.search({ top_k: 6, offset: randOffset });
      setSampleImages(res.hits.map((h) => h.image));
    } catch {
      // ignore transient errors during sample refresh
    } finally {
      setLoadingSamples(false);
    }
  }, [stats?.total_images]);

  const loadMetadata = useCallback(async (signal?: AbortSignal) => {
    const [h, s] = await Promise.all([
      apiClient.getHealth(signal).catch(() => null),
      apiClient.getCatalogStats(signal).catch(() => null),
    ]);
    setHealth(h);
    setStats(s);
    // Keep VLM Rewrite opt-in so standard searches stay < 100ms
    if (!h?.vlm_rewriter_available) {
      setUseSmartRewriter(false);
    }
    if (h?.index_ready && h.indexed_images > 0) {
      void loadSampleImages(h.indexed_images);
    }
  }, [loadSampleImages]);

  useEffect(() => {
    const ctrl = new AbortController();
    void loadMetadata(ctrl.signal);
    void runSearch();
    return () => ctrl.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Auto re-query on facets, feedback, or engine mode switches immediately
  useEffect(() => {
    void runSearch();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [
    selectedCategory,
    selectedColor,
    selectedAspect,
    positiveFeedbackIds,
    negativeFeedbackIds,
    hybridFusion,
    fusionMethod,
    useEdgeBranch,
  ]);

  // Debounce slider-driven MMR diversity updates (120ms) for smooth dragging
  useEffect(() => {
    const timer = window.setTimeout(() => {
      void runSearch();
    }, 120);
    return () => window.clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [diversity]);

  const updateApiEndpoint = useCallback(
    async (newUrl: string | null) => {
      setApiBaseUrl(newUrl);
      const normalized = getApiBaseUrl();
      setApiEndpointState(normalized);
      setInspectedIndex(null);
      await loadMetadata();
      await runSearch({ offset: 0 });
    },
    [loadMetadata, runSearch],
  );

  const loadMore = useCallback(() => {
    if (loading || loadingMore || hits.length >= totalMatches) return;
    void runSearch({ offset: hits.length }, true);
  }, [loading, loadingMore, hits.length, totalMatches, runSearch]);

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
    setDiversity(0.0);
    setInspectedIndex(null);
    void runSearch({
      text: null,
      negative_text: null,
      sketch_data_url: null,
      reference_image_data_url: null,
      reference_image_id: null,
      positive_feedback_ids: [],
      negative_feedback_ids: [],
      diversity: 0.0,
      filters: { categories: [], colors: [], aspect_bucket: null, tags: [] },
      offset: 0,
    });
  }, [runSearch]);

  const applyPreset = useCallback(
    (preset: { text?: string; negativeText?: string; diversity?: number }) => {
      const nextText = preset.text ?? "";
      const nextNeg = preset.negativeText ?? "";
      const nextDiv = preset.diversity ?? diversity;
      setActiveTab("text");
      setCatalogAnchor(null);
      setReferenceImageDataUrl(null);
      setSketchDataUrl(null);
      setText(nextText);
      setNegativeText(nextNeg);
      setDiversity(nextDiv);
      void runSearch({
        text: nextText || null,
        negative_text: nextNeg || null,
        sketch_data_url: null,
        reference_image_data_url: null,
        reference_image_id: null,
        diversity: nextDiv,
        offset: 0,
      });
    },
    [diversity, runSearch],
  );

  const useAsAnchor = useCallback(
    (image: ImageRecord, focusModifyText = false) => {
      setCatalogAnchor(image);
      setReferenceImageDataUrl(null);
      setActiveTab("image");
      if (!focusModifyText) {
        void runSearch({
          reference_image_id: image.id,
          reference_image_data_url: null,
          offset: 0,
        });
      }
    },
    [runSearch],
  );

  const handleGlobalImageFile = useCallback(
    (file: File) => {
      const reader = new FileReader();
      reader.onload = () => {
        const result = typeof reader.result === "string" ? reader.result : null;
        if (!result) return;
        setCatalogAnchor(null);
        setReferenceImageDataUrl(result);
        setActiveTab("image");
        void runSearch({
          reference_image_id: null,
          reference_image_data_url: result,
          offset: 0,
        });
      };
      reader.readAsDataURL(file);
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
  const inspectedHit = inspectedIndex !== null ? hits[inspectedIndex] ?? null : null;

  return {
    apiEndpoint,
    updateApiEndpoint,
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
    sampleImages,
    loadingSamples,
    refreshSamples: () => void loadSampleImages(),
    totalMatches,
    diagnostics,
    inspectedHit,
    inspectedIndex,
    setInspectedIndex,
    loading,
    loadingMore,
    error,
    runSearch,
    loadMore,
    resetAll,
    applyPreset,
    useAsAnchor,
    handleGlobalImageFile,
  };
}
