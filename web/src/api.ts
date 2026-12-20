import type {
  ArticleImportResponse,
  Asset,
  AssetGenerateResponse,
  AssetImportResult,
  Episode,
  EpisodeActionAccepted,
  EpisodeAudioRead,
  EpisodeBgm,
  EpisodeCacheMetrics,
  EpisodeStyleState,
  ModelConfig,
  ModelListResult,
  ProfilePayload,
  ProviderProbePayload,
  ProviderTestResult,
  ScriptRead,
  ScriptOptimizeResponse,
  Series,
  Shot,
  StoryboardRead,
  StyleList,
  ValidationResult,
} from "./types";

const BASE = import.meta.env.VITE_API_BASE ?? "";

export class ApiError extends Error {
  status: number;
  detail: unknown;

  constructor(status: number, detail: unknown) {
    super(typeof detail === "string" ? detail : JSON.stringify(detail));
    this.status = status;
    this.detail = detail;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });
  const text = await response.text();
  let body: unknown = null;
  if (text) {
    try {
      body = JSON.parse(text);
    } catch {
      body = text;
    }
  }
  if (!response.ok) {
    const detail =
      body && typeof body === "object" && "detail" in body
        ? (body as { detail: unknown }).detail
        : body;
    throw new ApiError(response.status, detail);
  }
  return body as T;
}

async function throwResponseError(response: Response): Promise<never> {
  const text = await response.text();
  let body: unknown = null;
  if (text) {
    try {
      body = JSON.parse(text);
    } catch {
      body = text;
    }
  }
  const detail =
    body && typeof body === "object" && "detail" in body
      ? (body as { detail: unknown }).detail
      : body;
  throw new ApiError(response.status, detail ?? response.statusText);
}

function filenameFromDisposition(value: string | null): string | null {
  if (!value) return null;
  const encoded = /filename\*\s*=\s*UTF-8''([^;]+)/i.exec(value);
  if (encoded) {
    try {
      return decodeURIComponent(encoded[1].trim().replace(/^"|"$/g, ""));
    } catch {
      // fall back to plain filename below
    }
  }
  const plain = /filename\s*=\s*"?([^";]+)"?/i.exec(value);
  return plain ? plain[1].trim() : null;
}

function saveBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function action(episodeId: string, name: string): Promise<EpisodeActionAccepted> {
  return request(`/api/v1/episodes/${episodeId}/actions/${name}`, {
    method: "POST",
  });
}

export const api = {
  health: () => request<{ status: string; env: string; database: string }>("/health"),
  listStyles: () => request<StyleList>("/api/v1/styles"),
  getEpisodeStyle: (id: string) =>
    request<EpisodeStyleState>(`/api/v1/episodes/${id}/style`),
  updateEpisodeStyles: (id: string, styleIds: string[]) =>
    request<Episode>(`/api/v1/episodes/${id}/style`, {
      method: "PUT",
      body: JSON.stringify({ style_ids: styleIds }),
    }),
  updateEpisodeGroupStyle: (id: string, groupKey: string, styleId: string) =>
    request<Episode>(`/api/v1/episodes/${id}/style/group`, {
      method: "PUT",
      body: JSON.stringify({ group_key: groupKey, style_id: styleId }),
    }),
  listSeries: () => request<Series[]>("/api/v1/series"),
  createSeries: (payload: {
    name: string;
    section_labels: string[];
    character_pack_id: string;
    watermark: string;
    episode_ids: string[];
  }) =>
    request<Series>("/api/v1/series", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  deleteSeries: (id: string) =>
    request<null>(`/api/v1/series/${id}`, { method: "DELETE" }),
  listEpisodes: (status?: string) =>
    request<Episode[]>(
      `/api/v1/episodes${status ? `?status=${encodeURIComponent(status)}` : ""}`,
    ),
  getEpisode: (id: string) => request<Episode>(`/api/v1/episodes/${id}`),
  getEpisodeCacheMetrics: (id: string) =>
    request<EpisodeCacheMetrics>(`/api/v1/episodes/${id}/cache-metrics`),
  createEpisode: (payload: {
    series_id?: string | null;
    title: string;
    topic?: string;
  }) =>
    request<Episode>("/api/v1/episodes", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateEpisode: (id: string, payload: { series_id: string | null }) =>
    request<Episode>(`/api/v1/episodes/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  deleteEpisode: (id: string) =>
    request<null>(`/api/v1/episodes/${id}`, { method: "DELETE" }),
  action,
  confirmScript: (id: string) =>
    request<Episode>(`/api/v1/episodes/${id}/actions/confirm-script`, {
      method: "POST",
    }),
  confirmStoryboard: (id: string) =>
    request<Episode>(`/api/v1/episodes/${id}/actions/confirm-storyboard`, {
      method: "POST",
    }),
  reviseLine: (id: string, lineId: string, text: string) =>
    request(`/api/v1/episodes/${id}/actions/revise-line`, {
      method: "POST",
      body: JSON.stringify({ line_id: lineId, text }),
    }),
  getScript: (id: string) => request<ScriptRead>(`/api/v1/episodes/${id}/script`),
  validateScript: (id: string) =>
    request<ValidationResult>(`/api/v1/episodes/${id}/script/validate`, {
      method: "POST",
    }),
  optimizeScript: (
    id: string,
    payload: { apply?: boolean; instructions?: string } = {},
  ) =>
    request<ScriptOptimizeResponse>(
      `/api/v1/episodes/${id}/actions/optimize-script`,
      { method: "POST", body: JSON.stringify(payload) },
    ),
  importArticle: (
    id: string,
    payload: { article: string; optimize?: boolean; instructions?: string },
  ) =>
    request<ArticleImportResponse>(
      `/api/v1/episodes/${id}/actions/import-script`,
      { method: "POST", body: JSON.stringify(payload) },
    ),
  updateScriptLine: (lineId: string, text: string) =>
    request<{ line: unknown; validation: ValidationResult }>(
      `/api/v1/script-lines/${lineId}`,
      { method: "PATCH", body: JSON.stringify({ text }) },
    ),
  getStoryboard: (id: string) =>
    request<StoryboardRead>(`/api/v1/episodes/${id}/storyboard`),
  getAudio: (id: string) =>
    request<EpisodeAudioRead>(`/api/v1/episodes/${id}/audio`),
  uploadBgm: (
    episodeId: string,
    payload: { filename: string; data_base64: string },
  ) =>
    request<EpisodeBgm>(`/api/v1/episodes/${episodeId}/bgm`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateBgm: (
    episodeId: string,
    payload: {
      timeline_start_ms: number;
      source_in_ms: number;
      source_out_ms: number;
      volume: number;
    },
  ) =>
    request<EpisodeBgm>(`/api/v1/episodes/${episodeId}/bgm`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  deleteBgm: (episodeId: string) =>
    request<null>(`/api/v1/episodes/${episodeId}/bgm`, { method: "DELETE" }),
  bgmAudioUrl: (episodeId: string, key = "") =>
    `${BASE}/api/v1/episodes/${episodeId}/bgm/audio?v=${encodeURIComponent(key)}`,
  getPackage: async (id: string) => {
    try {
      return await request<Record<string, any>>(
        `/api/v1/episodes/${id}/package`,
      );
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) return null;
      throw error;
    }
  },
  buildPackage: (id: string) =>
    request<Record<string, any>>(`/api/v1/episodes/${id}/actions/package`, {
      method: "POST",
    }),
  publish: (id: string) =>
    request<Episode>(`/api/v1/episodes/${id}/actions/publish`, {
      method: "POST",
    }),
  updateShot: (shotId: string, patch: Record<string, unknown>) =>
    request<{ shot: Shot }>(`/api/v1/shots/${shotId}`, {
      method: "PATCH",
      body: JSON.stringify(patch),
    }),
  rerender: (id: string) => action(id, "rerender"),
  generateRemotion: (id: string, shotIds?: string[]) =>
    request<EpisodeActionAccepted>(
      `/api/v1/episodes/${id}/actions/generate-remotion`,
      { method: "POST", body: JSON.stringify({ shot_ids: shotIds ?? null }) },
    ),
  cancelRemotion: (id: string) =>
    request<EpisodeActionAccepted>(
      `/api/v1/episodes/${id}/actions/cancel-remotion`,
      { method: "POST" },
    ),
  getRemotion: (id: string) =>
    request<import("./types").RemotionEpisode>(`/api/v1/episodes/${id}/remotion`),
  getRemotionCode: (id: string, shotId: string) =>
    request<import("./types").RemotionCode>(
      `/api/v1/episodes/${id}/remotion/shots/${shotId}`,
    ),
  reviseRemotion: (id: string, shotId: string, instruction: string) =>
    request<EpisodeActionAccepted>(
      `/api/v1/episodes/${id}/remotion/shots/${shotId}/revise`,
      { method: "POST", body: JSON.stringify({ instruction }) },
    ),
  videoUrl: (id: string, version = 0) =>
    `${BASE}/api/v1/episodes/${id}/video?v=${version}`,
  listAssets: (params?: {
    type?: string;
    status?: string;
    reuse_key?: string;
    tag?: string;
  }) => {
    const query = new URLSearchParams();
    Object.entries(params ?? {}).forEach(([key, value]) => {
      if (value) query.set(key, value);
    });
    const suffix = query.toString() ? `?${query.toString()}` : "";
    return request<Asset[]>(`/api/v1/assets${suffix}`);
  },
  approveAsset: (id: string) =>
    request<Asset>(`/api/v1/assets/${id}/approve`, { method: "POST" }),
  rejectAsset: (id: string) =>
    request<Asset>(`/api/v1/assets/${id}/reject`, { method: "POST" }),
  deleteAsset: (id: string) =>
    request<null>(`/api/v1/assets/${id}`, { method: "DELETE" }),
  downloadAsset: async (id: string) => {
    const response = await fetch(`${BASE}/api/v1/assets/${encodeURIComponent(id)}/download`);
    if (!response.ok) await throwResponseError(response);
    const filename =
      filenameFromDisposition(response.headers.get("Content-Disposition")) ??
      `asset-${id.slice(0, 8)}`;
    saveBlob(await response.blob(), filename);
  },
  exportAssets: async (ids: string[]) => {
    const response = await fetch(`${BASE}/api/v1/assets/export`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ids }),
    });
    if (!response.ok) await throwResponseError(response);
    const exported = Number(response.headers.get("X-Exported-Count") ?? 0);
    const missing = Number(response.headers.get("X-Missing-Count") ?? 0);
    const filename =
      filenameFromDisposition(response.headers.get("Content-Disposition")) ??
      "roxy-assets.zip";
    saveBlob(await response.blob(), filename);
    return { exported, missing };
  },
  importAssets: async (file: File) => {
    const response = await fetch(`${BASE}/api/v1/assets/import`, {
      method: "POST",
      headers: { "Content-Type": "application/zip" },
      body: file,
    });
    if (!response.ok) await throwResponseError(response);
    return (await response.json()) as AssetImportResult;
  },
  generateAssetsFromText: (payload: Record<string, unknown>) =>
    request<AssetGenerateResponse>("/api/v1/assets/generate", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  uploadAsset: (payload: {
    filename: string;
    data_base64: string;
    asset_type?: string;
    name?: string;
  }) =>
    request<Asset>("/api/v1/assets/upload", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  generateImagePrompt: (description: string) =>
    request<{ prompt: string }>("/api/v1/assets/image-prompt", {
      method: "POST",
      body: JSON.stringify({ description }),
    }),
  generateSeedream: (payload: {
    prompt: string;
    size?: string;
    count?: number;
  }) =>
    request<{ prompt: string; size: string; assets: Asset[] }>(
      "/api/v1/assets/seedream",
      { method: "POST", body: JSON.stringify(payload) },
    ),
  assetPathUrl: (path: string) =>
    `${BASE}/api/v1/assets/file?path=${encodeURIComponent(path)}`,
  generateAssetsForEpisode: (episodeId: string, payload: Record<string, unknown>) =>
    request<AssetGenerateResponse>(
      `/api/v1/episodes/${episodeId}/actions/generate-assets`,
      { method: "POST", body: JSON.stringify(payload) },
    ),
  getModelConfig: () => request<ModelConfig>("/api/v1/model-config"),
  createLlmProfile: (payload: ProfilePayload) =>
    request<ModelConfig>("/api/v1/model-config/llm/profiles", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateLlmProfile: (id: string, payload: ProfilePayload) =>
    request<ModelConfig>(
      `/api/v1/model-config/llm/profiles/${encodeURIComponent(id)}`,
      { method: "PUT", body: JSON.stringify(payload) },
    ),
  deleteLlmProfile: (id: string) =>
    request<ModelConfig>(
      `/api/v1/model-config/llm/profiles/${encodeURIComponent(id)}`,
      { method: "DELETE" },
    ),
  activateLlmProfile: (id: string) =>
    request<ModelConfig>(
      `/api/v1/model-config/llm/profiles/${encodeURIComponent(id)}/activate`,
      { method: "POST" },
    ),
  duplicateLlmProfile: (id: string) =>
    request<ModelConfig>(
      `/api/v1/model-config/llm/profiles/${encodeURIComponent(id)}/duplicate`,
      { method: "POST" },
    ),
  createImageProfile: (payload: ProfilePayload) =>
    request<ModelConfig>("/api/v1/model-config/image/profiles", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateImageProfile: (id: string, payload: ProfilePayload) =>
    request<ModelConfig>(
      `/api/v1/model-config/image/profiles/${encodeURIComponent(id)}`,
      { method: "PUT", body: JSON.stringify(payload) },
    ),
  deleteImageProfile: (id: string) =>
    request<ModelConfig>(
      `/api/v1/model-config/image/profiles/${encodeURIComponent(id)}`,
      { method: "DELETE" },
    ),
  activateImageProfile: (id: string) =>
    request<ModelConfig>(
      `/api/v1/model-config/image/profiles/${encodeURIComponent(id)}/activate`,
      { method: "POST" },
    ),
  duplicateImageProfile: (id: string) =>
    request<ModelConfig>(
      `/api/v1/model-config/image/profiles/${encodeURIComponent(id)}/duplicate`,
      { method: "POST" },
    ),
  testLlmProfile: (payload: ProviderProbePayload) =>
    request<ProviderTestResult>("/api/v1/model-config/llm/test", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  listLlmModels: (payload: ProviderProbePayload) =>
    request<ModelListResult>("/api/v1/model-config/llm/models", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  testImageProfile: (payload: ProviderProbePayload) =>
    request<ProviderTestResult>("/api/v1/model-config/image/test", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  listImageModels: (payload: ProviderProbePayload) =>
    request<ModelListResult>("/api/v1/model-config/image/models", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};
