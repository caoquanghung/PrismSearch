export type AspectBucket = "landscape" | "portrait" | "square";

export type ColorFamily =
  | "red"
  | "orange"
  | "yellow"
  | "green"
  | "cyan"
  | "blue"
  | "purple"
  | "pink"
  | "neutral";

export type QueryMode = "text" | "sketch" | "image" | "composed" | "similar" | "browse";

export interface ImageRecord {
  id: string;
  filename: string;
  image_url: string;
  title: string;
  caption: string;
  category: string;
  tags: string[];
  width: number;
  height: number;
  aspect_bucket: AspectBucket;
  dominant_color: ColorFamily;
  dominant_hex: string;
  palette: string[];
  author: string;
  source_url: string;
}

export interface CatalogStats {
  total_images: number;
  categories: Record<string, number>;
  colors: Record<string, number>;
  aspect_buckets: Record<string, number>;
  encoder_id: string;
  embedding_dim: number;
  index_ready: boolean;
}

export interface MetadataFilter {
  categories: string[];
  colors: ColorFamily[];
  aspect_bucket: AspectBucket | null;
  tags: string[];
}

export interface SearchRequest {
  text?: string | null;
  negative_text?: string | null;
  sketch_data_url?: string | null;
  reference_image_data_url?: string | null;
  reference_image_id?: string | null;
  visual_weight?: number;
  negative_weight?: number;
  positive_feedback_ids?: string[];
  negative_feedback_ids?: string[];
  filters?: MetadataFilter;
  top_k?: number;
  offset?: number;
}

export interface SearchHit {
  rank: number;
  score: number;
  image: ImageRecord;
}

export interface QueryDiagnostics {
  resolved_mode: QueryMode;
  active_modalities: string[];
  encoder_id: string;
  device: string;
  encode_ms: number;
  search_ms: number;
  total_ms: number;
  total_candidates: number;
  filtered_candidates: number;
}

export interface SearchResponse {
  hits: SearchHit[];
  total_matches: number;
  diagnostics: QueryDiagnostics;
}

export interface HealthResponse {
  status: string;
  app_name: string;
  version: string;
  encoder_id: string;
  encoder_loaded: boolean;
  openclip_available: boolean;
  device: string;
  index_ready: boolean;
  indexed_images: number;
}
