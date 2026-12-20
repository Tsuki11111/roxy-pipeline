export type EpisodeStatus =
  | "DRAFT"
  | "TOPIC_CONFIRMED"
  | "SCRIPTING"
  | "SCRIPT_REVIEW"
  | "STORYBOARDING"
  | "VOICING"
  | "ALIGNING"
  | "RENDERING"
  | "READY"
  | "PUBLISHED"
  | "CANCELLED";

export interface Series {
  id: string;
  name: string;
  voice_profile: Record<string, unknown>;
  section_labels: string[];
  character_pack_id: string;
  watermark: string;
  template_version: string;
  non_commercial: boolean;
  created_at: string;
  episode_count: number;
}

export interface RenderProgress {
  phase: string;
  total: number;
  completed: number;
  failed: number;
  skipped: number;
  percent: number | null;
  current_seq: number | null;
  current_shot_id: string | null;
  current_text: string;
  started_at?: string | null;
  updated_at?: string | null;
}

export interface EpisodeBgm {
  filename: string;
  path: string;
  mime: string;
  duration_ms: number;
  timeline_start_ms: number;
  source_in_ms: number;
  source_out_ms: number;
  volume: number;
}

export interface Episode {
  id: string;
  series_id: string | null;
  title: string;
  topic: string;
  style_ids: string[];
  group_styles: Record<string, string>;
  target_duration_s: number;
  estimated_duration_s: number | null;
  duration_source: string;
  status: EpisodeStatus;
  health: string;
  current_node: string | null;
  output_path: string | null;
  render_spec: Record<string, unknown> | null;
  script_meta: Record<string, any> | null;
  storyboard_meta: Record<string, any> | null;
  audio_path: string | null;
  audio_meta: Record<string, any> | null;
  bgm: EpisodeBgm | null;
  output_meta: Record<string, any> | null;
  remotion_meta: Record<string, any> | null;
  render_progress?: RenderProgress | null;
  version: number;
  created_at: string;
  updated_at: string;
}

export interface ScriptLine {
  id: string;
  episode_id: string;
  seq: number;
  speaker: string;
  section: string;
  text: string;
  char_count: number;
  version: number;
}

export interface ValidationResult {
  valid: boolean;
  errors: string[];
  warnings?: string[];
  stats?: Record<string, unknown>;
}

export interface ScriptRead {
  episode_id: string;
  status: EpisodeStatus;
  meta: Record<string, any> | null;
  lines: ScriptLine[];
  validation: ValidationResult;
}

export interface ScriptOptimizeResponse {
  episode_id: string;
  applied: boolean;
  changed_count: number;
  lines: Array<Record<string, any>>;
  validation: ValidationResult;
}

export interface ArticleImportResponse {
  episode_id: string;
  status: EpisodeStatus;
  summary: string;
  outline: Array<Record<string, any>>;
  validation: ValidationResult;
  optimized: boolean;
  optimization_error: string | null;
  lines: ScriptLine[];
}

export interface Shot {
  id: string;
  episode_id: string;
  script_line_id: string;
  seq: number;
  duration_ms: number;
  card_type: string;
  card_payload: Record<string, any>;
  character_image: string | null;
  character_position: string;
  bg: string;
  transition: string;
  cache_key: string | null;
  template_version: string;
  continuity_group: string | null;
  scene_meta: Record<string, any> | null;
  line_ids: string[];
  line_seqs: number[];
  line_count: number;
}

export interface RhythmReport {
  valid: boolean;
  errors: string[];
  shot_count: number;
  avg_duration_ms: number;
  card_distribution: Record<string, number>;
  character_ratio: number;
  section_last_cards: Record<string, string>;
}

export interface StoryboardRead {
  episode_id: string;
  status: EpisodeStatus;
  meta: Record<string, any> | null;
  shots: Shot[];
  rhythm: RhythmReport;
}

export interface LineAudio {
  id: string;
  script_line_id: string;
  line_version: number;
  speaker: string;
  provider: string;
  model: string;
  path: string;
  duration_ms: number;
  sample_rate: number;
  checksum: string;
  created_at: string;
  seq: number | null;
}

export interface EpisodeAudioRead {
  episode_id: string;
  status: EpisodeStatus;
  audio_path: string | null;
  meta: Record<string, any> | null;
  lines: LineAudio[];
}

export interface Asset {
  id: string;
  type: string;
  name: string;
  reuse_key: string;
  path: string;
  checksum: string;
  width: number;
  height: number;
  mime: string;
  source: string;
  provider: string | null;
  model: string | null;
  prompt: string | null;
  seed: string | null;
  reference: string | null;
  tags: string[];
  meta: Record<string, any>;
  status: "CANDIDATE" | "APPROVED" | "REJECTED";
  created_at: string;
}

export interface AssetImportResult {
  total: number;
  imported: number;
  skipped: number;
  failed: number;
  errors: string[];
}

export interface ProviderProfile {
  id: string;
  name: string;
  kind: string;
  base_url: string;
  model: string;
  api_key_set: boolean;
  api_key_hint: string;
  active: boolean;
}

export interface ModelConfig {
  llm_provider: string;
  image_provider: string;
  tts_provider: string;
  web_search_available: boolean;
  llm_profiles: ProviderProfile[];
  image_profiles: ProviderProfile[];
}

export interface ProfilePayload {
  name: string;
  kind: string;
  base_url: string;
  model: string;
  api_key?: string | null;
}

export interface ProviderProbePayload {
  profile_id?: string | null;
  kind: string;
  base_url: string;
  model: string;
  api_key?: string | null;
}

export interface ProviderTestResult {
  ok: boolean;
  message: string;
}

export interface ModelListResult {
  models: string[];
}

export interface AssetAgentItem {
  status: "reused" | "existing_candidate" | "generated";
  asset: Asset;
}

export interface AssetGenerateResponse {
  text: string;
  episode_id?: string | null;
  items: AssetAgentItem[];
  plans: Record<string, any>[];
}

export interface EpisodeActionAccepted {
  episode_id: string;
  status: EpisodeStatus;
  node_key: string;
  operation_id: string;
}

export interface LlmCacheCall {
  created_at: string;
  kind: string;
  model: string;
  prompt_tokens: number;
  completion_tokens: number;
  cache_hit_tokens: number;
  cache_miss_tokens: number;
  cache_hit_rate: number | null;
  latency_ms: number;
  episode_id?: string | null;
}

export interface LlmCacheStats {
  available: boolean;
  calls: number;
  prompt_tokens: number;
  completion_tokens: number;
  cache_hit_tokens: number;
  cache_miss_tokens: number;
  cache_hit_rate: number | null;
  recent_calls: number;
  recent_hit_rate: number | null;
  updated_at: string | null;
  recent: LlmCacheCall[];
}

export interface EpisodeCacheMetrics {
  episode_id: string;
  episode: LlmCacheStats;
  overall: LlmCacheStats;
}


export interface RemotionShot {
  id: string;
  episode_id: string;
  shot_id: string;
  seq: number;
  composition_id: string;
  code_hash: string;
  code_path: string;
  status: string;
  error: string | null;
  attempts: number;
  prompt_hash: string | null;
  model: string | null;
  image_digest: string | null;
}

export interface RemotionEpisode {
  episode_id: string;
  status: EpisodeStatus;
  health: string;
  style_ids: string[];
  group_styles: Record<string, string>;
  meta: Record<string, any> | null;
  visual_plan?: Record<string, any> | null;
  shots: RemotionShot[];
}

export interface VideoStyle {
  id: string;
  name: string;
  name_en: string;
  tagline: string;
  description: string;
  palette: string[];
  highlights: string[];
  preview: string | null;
}

export interface StyleList {
  default_style_id: string;
  styles: VideoStyle[];
}

export interface StyleGroup {
  key: string;
  label: string;
  shot_ids: string[];
  shot_seqs: number[];
  style_id: string;
}

export interface EpisodeStyleState {
  episode_id: string;
  style_ids: string[];
  groups: StyleGroup[];
}

export interface RemotionCode {
  shot: RemotionShot;
  code: string;
}
