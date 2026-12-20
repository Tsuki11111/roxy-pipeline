import { useEffect, useMemo, useState } from "react";

const BUCKETS = 320;
const BARS = 120;

interface Props {
  url: string;
  durationMs: number;
  sourceInMs: number;
  sourceOutMs: number;
}

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}

export default function BgmWaveform({
  url,
  durationMs,
  sourceInMs,
  sourceOutMs,
}: Props) {
  const [peaks, setPeaks] = useState<number[] | null>(null);

  useEffect(() => {
    let cancelled = false;
    setPeaks(null);
    if (!url) return;
    (async () => {
      try {
        const response = await fetch(url);
        if (!response.ok) return;
        const buffer = await response.arrayBuffer();
        if (typeof OfflineAudioContext === "undefined") return;
        const context = new OfflineAudioContext(1, 1, 44100);
        const audio = await context.decodeAudioData(buffer);
        if (cancelled) return;
        const channel = audio.getChannelData(0);
        const step = Math.max(1, Math.floor(audio.length / BUCKETS));
        const stride = Math.max(1, Math.floor(step / 64));
        const values: number[] = [];
        let max = 0.0001;
        for (let bucket = 0; bucket < BUCKETS; bucket += 1) {
          const from = bucket * step;
          const to = Math.min(audio.length, from + step);
          let peak = 0;
          for (let index = from; index < to; index += stride) {
            const sample = Math.abs(channel[index] ?? 0);
            if (sample > peak) peak = sample;
          }
          values.push(peak);
          if (peak > max) max = peak;
        }
        if (!cancelled) {
          setPeaks(values.map((value) => Math.max(0.08, value / max)));
        }
      } catch {
        // 浏览器无法解码该格式时保留占位纹理，不影响裁剪与渲染。
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [url]);

  const bars = useMemo(() => {
    if (!peaks) return [];
    const total = Math.max(1, durationMs);
    const first = clamp(
      Math.floor((sourceInMs / total) * peaks.length),
      0,
      peaks.length - 1,
    );
    const last = clamp(
      Math.ceil((sourceOutMs / total) * peaks.length),
      first + 1,
      peaks.length,
    );
    const span = last - first;
    const result: number[] = [];
    for (let index = 0; index < BARS; index += 1) {
      const start = first + Math.floor((index / BARS) * span);
      const end = Math.max(
        start + 1,
        first + Math.floor(((index + 1) / BARS) * span),
      );
      let peak = 0;
      for (let cursor = start; cursor < end && cursor < last; cursor += 1) {
        if (peaks[cursor] > peak) peak = peaks[cursor];
      }
      result.push(peak);
    }
    return result;
  }, [peaks, durationMs, sourceInMs, sourceOutMs]);

  if (bars.length === 0) {
    return <div className="timeline-bgm-wave placeholder" aria-hidden="true" />;
  }
  return (
    <svg
      className="timeline-bgm-wave"
      viewBox={`0 0 ${BARS * 3} 40`}
      preserveAspectRatio="none"
      aria-hidden="true"
    >
      {bars.map((peak, index) => {
        const height = Math.max(2, peak * 36);
        return (
          <rect
            key={index}
            x={index * 3 + 0.5}
            y={20 - height / 2}
            width={2}
            height={height}
          />
        );
      })}
    </svg>
  );
}
