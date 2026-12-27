import type {
  CatalogStats,
  HealthResponse,
  ImageRecord,
  SearchRequest,
  SearchResponse,
} from "../types/api";

async function parseJsonOrThrow<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const errBody = (await res.json()) as { detail?: string };
      if (errBody.detail) detail = errBody.detail;
    } catch {
      // keep fallback HTTP status string
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export const apiClient = {
  async getHealth(signal?: AbortSignal): Promise<HealthResponse> {
    const res = await fetch("/api/health", { signal });
    return parseJsonOrThrow<HealthResponse>(res);
  },

  async getCatalogStats(signal?: AbortSignal): Promise<CatalogStats> {
    const res = await fetch("/api/catalog/stats", { signal });
    return parseJsonOrThrow<CatalogStats>(res);
  },

  async getImageDetail(imageId: string, signal?: AbortSignal): Promise<ImageRecord> {
    const res = await fetch(`/api/catalog/images/${encodeURIComponent(imageId)}`, { signal });
    return parseJsonOrThrow<ImageRecord>(res);
  },

  async search(payload: SearchRequest, signal?: AbortSignal): Promise<SearchResponse> {
    const res = await fetch("/api/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      signal,
    });
    return parseJsonOrThrow<SearchResponse>(res);
  },

  async findSimilar(imageId: string, topK = 24, signal?: AbortSignal): Promise<SearchResponse> {
    const res = await fetch(
      `/api/search/similar/${encodeURIComponent(imageId)}?top_k=${topK}`,
      { signal },
    );
    return parseJsonOrThrow<SearchResponse>(res);
  },
};
