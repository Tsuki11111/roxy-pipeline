import type { EpisodeBgm } from "./types";

export const MIN_BGM_CLIP_MS = 300;

export interface BgmWindow {
  startMs: number;
  sourceInMs: number;
  sourceOutMs: number;
  lengthMs: number;
}

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}

/** 把 BGM 裁剪窗口限制在音频时长与视频总时长内，前后端保存时保持一致。 */
export function clampBgmWindow(bgm: EpisodeBgm, totalMs: number): BgmWindow {
  const duration = Math.max(1, Math.round(bgm.duration_ms));
  const available = Math.max(0, Math.round(totalMs));
  if (available <= 0) {
    return { startMs: 0, sourceInMs: 0, sourceOutMs: 0, lengthMs: 0 };
  }
  const minLen = Math.min(MIN_BGM_CLIP_MS, duration, available);
  const sourceIn = clamp(
    Math.round(bgm.source_in_ms),
    0,
    Math.max(0, duration - minLen),
  );
  const startMs = clamp(
    Math.round(bgm.timeline_start_ms),
    0,
    Math.max(0, available - minLen),
  );
  const maxLen = Math.min(duration - sourceIn, available - startMs);
  const sourceOut = clamp(
    Math.round(bgm.source_out_ms),
    sourceIn + minLen,
    sourceIn + maxLen,
  );
  return {
    startMs,
    sourceInMs: sourceIn,
    sourceOutMs: sourceOut,
    lengthMs: sourceOut - sourceIn,
  };
}
