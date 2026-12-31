import type {
  CatalogStats,
  HealthResponse,
  ImageRecord,
  SearchRequest,
  SearchResponse,
} from "../types/api";

const STORAGE_KEY = "prism_api_base_url";

export function getApiBaseUrl(): string {
  if (typeof window !== "undefined") {
    const saved = window.localStorage.getItem(STORAGE_KEY)?.trim();
    if (saved) return saved.replace(/\/+$/, "");
  }
  const envUrl = import.meta.env.VITE_API_BASE_URL?.trim();
  return envUrl ? envUrl.replace(/\/+$/, "") : "";
}

export function setApiBaseUrl(url: string | null): void {
  if (typeof window === "undefined") return;
  if (!url || !url.trim()) {
    window.localStorage.removeItem(STORAGE_KEY);
  } else {
    window.localStorage.setItem(STORAGE_KEY, url.trim().replace(/\/+$/, ""));
  }
}

export function resolveMediaUrl(pathOrUrl: string | null | undefined): string {
  if (!pathOrUrl) return "";
  if (pathOrUrl.startsWith("http://") || pathOrUrl.startsWith("https://") || pathOrUrl.startsWith("data:")) {
    return pathOrUrl;
  }
  const base = getApiBaseUrl();
  return base ? `${base}${pathOrUrl}` : pathOrUrl;
}

function hydrateRecordUrls(rec: ImageRecord): ImageRecord {
  return {
    ...rec,
    image_url: resolveMediaUrl(rec.image_url),
    thumbnail_url: rec.thumbnail_url ? resolveMediaUrl(rec.thumbnail_url) : rec.thumbnail_url,
  };
}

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
    const res = await fetch(`${getApiBaseUrl()}/api/health`, { signal });
    return parseJsonOrThrow<HealthResponse>(res);
  },

  async getCatalogStats(signal?: AbortSignal): Promise<CatalogStats> {
    const res = await fetch(`${getApiBaseUrl()}/api/catalog/stats`, { signal });
    return parseJsonOrThrow<CatalogStats>(res);
  },

  async getImageDetail(imageId: string, signal?: AbortSignal): Promise<ImageRecord> {
    const res = await fetch(
      `${getApiBaseUrl()}/api/catalog/images/${encodeURIComponent(imageId)}`,
      { signal },
    );
    const rec = await parseJsonOrThrow<ImageRecord>(res);
    return hydrateRecordUrls(rec);
  },

  async search(payload: SearchRequest, signal?: AbortSignal): Promise<SearchResponse> {
    const res = await fetch(`${getApiBaseUrl()}/api/search`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      signal,
    });
    const data = await parseJsonOrThrow<SearchResponse>(res);
    return {
      ...data,
      hits: data.hits.map((h) => ({ ...h, image: hydrateRecordUrls(h.image) })),
    };
  },

  async findSimilar(imageId: string, topK = 24, signal?: AbortSignal): Promise<SearchResponse> {
    const res = await fetch(
      `${getApiBaseUrl()}/api/search/similar/${encodeURIComponent(imageId)}?top_k=${topK}`,
      { signal },
    );
    const data = await parseJsonOrThrow<SearchResponse>(res);
    return {
      ...data,
      hits: data.hits.map((h) => ({ ...h, image: hydrateRecordUrls(h.image) })),
    };
  },
};
