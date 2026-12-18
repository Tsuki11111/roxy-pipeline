import { useEffect, useMemo, useRef, useState } from "react";
import type { CSSProperties, PointerEvent as ReactPointerEvent } from "react";
import { Button, Slider } from "antd";
import {
  CaretRightOutlined,
  FastBackwardOutlined,
  FastForwardOutlined,
  PauseOutlined,
  StepBackwardOutlined,
  StepForwardOutlined,
  ZoomInOutlined,
  ZoomOutOutlined,
} from "@ant-design/icons";
import type { Shot } from "../types";
import { CARD_LABELS } from "../ui";

const BASE_PX_PER_SECOND = 12;
const MIN_ZOOM = 0.25;
const MAX_ZOOM = 4;

const CLIP_COLORS: Record<string, string> = {
  chat_bubble: "#8b7bff",
  terminal: "#3fbfa8",
  browser: "#4c9be8",
  icon: "#e0a24c",
  pure_text: "#d47aa8",
};
const DEFAULT_CLIP_COLOR = "#7f8aa3";

interface Props {
  shots: Shot[];
  selectedId: string | null;
  narrationByShotId: Record<string, string>;
  currentMs: number;
  isPlaying: boolean;
  hasVideo: boolean;
  fps: number;
  onSelect: (shot: Shot) => void;
  onSeek: (ms: number) => void;
  onTogglePlay: () => void;
  onStep: (direction: -1 | 1) => void;
  onJump: (position: "start" | "end") => void;
}

function pad2(value: number): string {
  return String(value).padStart(2, "0");
}

export function formatTimecode(ms: number, fps: number): string {
  const safeFps = Math.max(1, Math.round(fps || 25));
  const totalFrames = Math.max(0, Math.floor((ms / 1000) * safeFps));
  const frames = totalFrames % safeFps;
  const totalSeconds = Math.floor(totalFrames / safeFps);
  const seconds = totalSeconds % 60;
  const minutes = Math.floor(totalSeconds / 60) % 60;
  const hours = Math.floor(totalSeconds / 3600);
  return `${pad2(hours)}:${pad2(minutes)}:${pad2(seconds)}:${pad2(frames)}`;
}

function formatRulerTime(seconds: number): string {
  const rounded = Math.max(0, Math.round(seconds));
  const minutes = Math.floor(rounded / 60);
  const secs = rounded % 60;
  if (minutes >= 60) {
    const hours = Math.floor(minutes / 60);
    return `${hours}:${pad2(minutes % 60)}:${pad2(secs)}`;
  }
  return `${pad2(minutes)}:${pad2(secs)}`;
}

function formatShotDuration(ms: number): string {
  return `${(ms / 1000).toFixed(1)}s`;
}

export default function ShotTimeline({
  shots,
  selectedId,
  narrationByShotId,
  currentMs,
  isPlaying,
  hasVideo,
  fps,
  onSelect,
  onSeek,
  onTogglePlay,
  onStep,
  onJump,
}: Props) {
  const viewportRef = useRef<HTMLDivElement>(null);
  const contentRef = useRef<HTMLDivElement>(null);
  const scrubbingRef = useRef(false);
  const [viewportWidth, setViewportWidth] = useState(0);
  const [zoom, setZoom] = useState(1);

  const totalMs = useMemo(
    () => shots.reduce((sum, shot) => sum + shot.duration_ms, 0),
    [shots],
  );
  const totalSeconds = totalMs / 1000;
  const pxPerSecond = BASE_PX_PER_SECOND * zoom;
  const contentWidth = Math.max(viewportWidth, totalSeconds * pxPerSecond);

  const startsMs = useMemo(() => {
    let cursor = 0;
    const result: Record<string, number> = {};
    shots.forEach((shot) => {
      result[shot.id] = cursor;
      cursor += shot.duration_ms;
    });
    return result;
  }, [shots]);

  const ticks = useMemo(() => {
    if (totalSeconds <= 0) return [];
    const candidates = [1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 900];
    const majorStep =
      candidates.find((step) => step * pxPerSecond >= 68) ?? 1200;
    const minorStep = majorStep / 5;
    const count = Math.max(1, Math.ceil(totalSeconds / minorStep));
    const items: { seconds: number; major: boolean }[] = [];
    for (let index = 0; index <= count; index += 1) {
      const seconds = index * minorStep;
      if (seconds > totalSeconds + 0.001) break;
      items.push({ seconds, major: index % 5 === 0 });
    }
    return items;
  }, [pxPerSecond, totalSeconds]);

  useEffect(() => {
    const element = viewportRef.current;
    if (!element) return;
    const updateWidth = () => setViewportWidth(element.clientWidth);
    updateWidth();
    const observer = new ResizeObserver(updateWidth);
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  const seekFromClientX = (clientX: number) => {
    const element = contentRef.current;
    if (!element) return;
    const rect = element.getBoundingClientRect();
    const offsetX = Math.max(0, Math.min(rect.width, clientX - rect.left));
    const ms = Math.max(
      0,
      Math.min(totalMs, (offsetX / Math.max(pxPerSecond, 0.001)) * 1000),
    );
    onSeek(ms);
  };

  const handleScrubStart = (event: ReactPointerEvent<HTMLDivElement>) => {
    if (event.button !== 0) return;
    scrubbingRef.current = true;
    event.currentTarget.setPointerCapture(event.pointerId);
    seekFromClientX(event.clientX);
  };

  const handleScrubMove = (event: ReactPointerEvent<HTMLDivElement>) => {
    if (!scrubbingRef.current) return;
    seekFromClientX(event.clientX);
  };

  const handleScrubEnd = (event: ReactPointerEvent<HTMLDivElement>) => {
    if (!scrubbingRef.current) return;
    scrubbingRef.current = false;
    if (event.currentTarget.hasPointerCapture(event.pointerId)) {
      event.currentTarget.releasePointerCapture(event.pointerId);
    }
  };

  const changeZoom = (factor: number) => {
    setZoom((value) =>
      Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, Number((value * factor).toFixed(2)))),
    );
  };

  const fitTimeline = () => {
    if (totalSeconds <= 0 || viewportWidth <= 0) {
      setZoom(1);
      return;
    }
    const next = (viewportWidth - 2) / (totalSeconds * BASE_PX_PER_SECOND);
    setZoom(Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, Number(next.toFixed(2)))));
  };

  return (
    <div className="timeline-shell">
      <div className="timeline-toolbar">
        <div className="timeline-transport">
          <Button
            type="text"
            size="small"
            icon={<FastBackwardOutlined />}
            onClick={() => onJump("start")}
            disabled={!hasVideo}
            aria-label="回到开头"
          />
          <Button
            type="text"
            size="small"
            icon={<StepBackwardOutlined />}
            onClick={() => onStep(-1)}
            disabled={!hasVideo || shots.length === 0}
            aria-label="上一个镜头"
          />
          <Button
            className="timeline-play-button"
            type="primary"
            shape="circle"
            size="small"
            icon={isPlaying ? <PauseOutlined /> : <CaretRightOutlined />}
            onClick={onTogglePlay}
            disabled={!hasVideo}
            aria-label={isPlaying ? "暂停" : "播放"}
          />
          <Button
            type="text"
            size="small"
            icon={<StepForwardOutlined />}
            onClick={() => onStep(1)}
            disabled={!hasVideo || shots.length === 0}
            aria-label="下一个镜头"
          />
          <Button
            type="text"
            size="small"
            icon={<FastForwardOutlined />}
            onClick={() => onJump("end")}
            disabled={!hasVideo}
            aria-label="跳到结尾"
          />
        </div>

        <div className="timeline-timecode" aria-live="off">
          <span className="timeline-timecode-current">
            {formatTimecode(currentMs, fps)}
          </span>
          <span className="timeline-timecode-sep">/</span>
          <span className="timeline-timecode-total">
            {formatTimecode(totalMs, fps)}
          </span>
        </div>

        <div className="timeline-toolbar-right">
          <span className="timeline-summary">
            {shots.length} 个镜头 · {formatRulerTime(totalSeconds)}
          </span>
          <Button
            type="text"
            size="small"
            icon={<ZoomOutOutlined />}
            onClick={() => changeZoom(0.8)}
            disabled={zoom <= MIN_ZOOM}
            aria-label="缩小时间线"
          />
          <Slider
            className="timeline-zoom-slider"
            min={MIN_ZOOM}
            max={MAX_ZOOM}
            step={0.05}
            value={zoom}
            onChange={(value) =>
              setZoom(Array.isArray(value) ? value[0] : value)
            }
            tooltip={{ formatter: (value) => `${Math.round((value ?? 1) * 100)}%` }}
          />
          <Button
            type="text"
            size="small"
            icon={<ZoomInOutlined />}
            onClick={() => changeZoom(1.25)}
            disabled={zoom >= MAX_ZOOM}
            aria-label="放大时间线"
          />
          <Button
            className="timeline-fit-button"
            type="text"
            size="small"
            onClick={fitTimeline}
          >
            适应
          </Button>
        </div>
      </div>

      <div className="timeline-editor">
        <div className="timeline-track-labels">
          <div className="timeline-track-label-head">轨道</div>
          <div className="timeline-track-label video">
            <span className="timeline-track-kind">V1</span>
            <span>画面</span>
          </div>
          <div className="timeline-track-label audio">
            <span className="timeline-track-kind">A1</span>
            <span>台词</span>
          </div>
        </div>

        <div className="timeline-viewport" ref={viewportRef}>
          <div
            className="timeline-content"
            ref={contentRef}
            style={{ width: contentWidth }}
            onPointerDown={handleScrubStart}
            onPointerMove={handleScrubMove}
            onPointerUp={handleScrubEnd}
            onPointerCancel={handleScrubEnd}
          >
            <div className="timeline-ruler">
              {ticks.map((tick) => (
                <span
                  key={tick.seconds}
                  className={`timeline-tick ${tick.major ? "major" : "minor"}`}
                  style={{ left: tick.seconds * pxPerSecond }}
                >
                  {tick.major && (
                    <span className="timeline-tick-label">
                      {formatRulerTime(tick.seconds)}
                    </span>
                  )}
                </span>
              ))}
            </div>

            <div className="timeline-track timeline-video-track">
              {shots.map((shot) => {
                const label = CARD_LABELS[shot.card_type] ?? shot.card_type;
                const narration = narrationByShotId[shot.id] ?? "";
                const left = ((startsMs[shot.id] ?? 0) / 1000) * pxPerSecond;
                const width = Math.max(
                  2,
                  (shot.duration_ms / 1000) * pxPerSecond - 2,
                );
                const style = {
                  left,
                  width,
                  "--clip-accent":
                    CLIP_COLORS[shot.card_type] ?? DEFAULT_CLIP_COLOR,
                } as CSSProperties;
                const densityClass =
                  width < 30 ? "compact tiny" : width < 76 ? "compact" : "";
                return (
                  <button
                    type="button"
                    key={shot.id}
                    className={`timeline-clip ${densityClass} ${shot.id === selectedId ? "selected" : ""}`}
                    style={style}
                    title={`#${shot.seq} ${label} · ${formatShotDuration(shot.duration_ms)}${
                      narration ? `\n${narration}` : ""
                    }`}
                    onPointerDown={(event) => event.stopPropagation()}
                    onClick={(event) => {
                      event.stopPropagation();
                      onSelect(shot);
                    }}
                  >
                    <span className="timeline-clip-top">
                      <span className="timeline-clip-seq">#{shot.seq}</span>
                      <span className="timeline-clip-duration">
                        {formatShotDuration(shot.duration_ms)}
                      </span>
                    </span>
                    <span className="timeline-clip-label">{label}</span>
                  </button>
                );
              })}
            </div>

            <div className="timeline-track timeline-audio-track">
              {shots.map((shot) => {
                const narration = narrationByShotId[shot.id] ?? "";
                const left = ((startsMs[shot.id] ?? 0) / 1000) * pxPerSecond;
                const width = Math.max(
                  2,
                  (shot.duration_ms / 1000) * pxPerSecond - 2,
                );
                const densityClass =
                  width < 30 ? "compact tiny" : width < 76 ? "compact" : "";
                return (
                  <button
                    type="button"
                    key={shot.id}
                    className={`timeline-audio-clip ${densityClass} ${shot.id === selectedId ? "selected" : ""}`}
                    style={{ left, width }}
                    title={narration || "（无台词）"}
                    onPointerDown={(event) => event.stopPropagation()}
                    onClick={(event) => {
                      event.stopPropagation();
                      onSelect(shot);
                    }}
                  >
                    <span className="timeline-audio-text">
                      {narration || "（无台词）"}
                    </span>
                  </button>
                );
              })}
            </div>

            <div
              className="timeline-playhead"
              style={{ left: (currentMs / 1000) * pxPerSecond }}
            >
              <span className="timeline-playhead-handle" />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
