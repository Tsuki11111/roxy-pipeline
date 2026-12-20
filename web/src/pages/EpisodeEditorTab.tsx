import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Alert,
  App,
  Button,
  Card,
  Empty,
  Form,
  Input,
  InputNumber,
  Modal,
  Progress,
  Select,
  Slider,
  Space,
  Table,
  Tag,
  Typography,
  Upload,
} from "antd";
import {
  CustomerServiceOutlined,
  DeleteOutlined,
  PictureOutlined,
  ReloadOutlined,
  RobotOutlined,
  SaveOutlined,
  ThunderboltOutlined,
  UploadOutlined,
} from "@ant-design/icons";
import { api } from "../api";
import { clampBgmWindow } from "../bgm";
import ShotTimeline from "../components/ShotTimeline";
import type { BgmPatch } from "../components/ShotTimeline";
import type {
  Asset,
  Episode,
  EpisodeBgm,
  RemotionEpisode,
  ScriptRead,
  Shot,
  StoryboardRead,
} from "../types";
import { formatDuration, RENDER_PHASE_LABELS } from "../ui";

const POSITION_OPTIONS = [
  { value: "left", label: "左侧" },
  { value: "right", label: "右侧" },
  { value: "center", label: "居中" },
];
const OVERLAY_POSITIONS = [
  { value: "left", label: "左侧" },
  { value: "center", label: "居中" },
  { value: "right", label: "右侧" },
];
const OVERLAY_BLENDS = [
  { value: "normal", label: "正常" },
  { value: "multiply", label: "白底融合" },
];
const OVERLAY_SIZES = [
  { value: "1024x1024", label: "方形 1024×1024" },
  { value: "1080x1920", label: "竖图 1080×1920" },
  { value: "1920x1080", label: "横图 1920×1080" },
];
const EDITABLE_STATUSES = ["READY", "PUBLISHED"];
const BGM_ACCEPT =
  ".mp3,.wav,.m4a,.aac,.ogg,.oga,.opus,.flac,.wma,.aif,.aiff,.webm,audio/*";
const BGM_SUFFIXES = [
  ".mp3",
  ".wav",
  ".m4a",
  ".aac",
  ".ogg",
  ".oga",
  ".opus",
  ".flac",
  ".wma",
  ".aif",
  ".aiff",
  ".webm",
];
const BGM_MAX_BYTES = 50 * 1024 * 1024;
const REMOTION_PHASE_LABELS: Record<string, string> = {
  generating: "生成镜头代码",
  writing: "写入结果",
  validating: "Docker 沙箱校验",
  done: "完成",
};

interface Props {
  episode: Episode;
  refreshKey: number;
  onChanged: () => void;
  styleName?: string;
}

export default function EpisodeEditorTab({
  episode,
  refreshKey,
  onChanged,
  styleName,
}: Props) {
  const { message, modal } = App.useApp();
  const [form] = Form.useForm();
  const videoRef = useRef<HTMLVideoElement>(null);
  const [storyboard, setStoryboard] = useState<StoryboardRead | null>(null);
  const [script, setScript] = useState<ScriptRead | null>(null);
  const [characterAssets, setCharacterAssets] = useState<Asset[]>([]);
  const [propAssets, setPropAssets] = useState<Asset[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [playheadMs, setPlayheadMs] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [saving, setSaving] = useState(false);
  const [waiting, setWaiting] = useState(false);
  const [sawRendering, setSawRendering] = useState(false);
  const [dirty, setDirty] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [aiOpen, setAiOpen] = useState(false);
  const [aiDescription, setAiDescription] = useState("");
  const [aiPrompt, setAiPrompt] = useState("");
  const [aiSize, setAiSize] = useState("1024x1024");
  const [aiCount, setAiCount] = useState(1);
  const [aiBusy, setAiBusy] = useState<"prompt" | "image" | null>(null);
  const [aiCandidates, setAiCandidates] = useState<Asset[]>([]);
  const [remotion, setRemotion] = useState<RemotionEpisode | null>(null);
  const [remotionBusy, setRemotionBusy] = useState(false);
  const [agentInstruction, setAgentInstruction] = useState("");
  const [agentBusy, setAgentBusy] = useState(false);
  const [codeModal, setCodeModal] = useState<{ title: string; code: string } | null>(
    null,
  );
  const [bgm, setBgm] = useState<EpisodeBgm | null>(episode.bgm ?? null);
  const [bgmSelected, setBgmSelected] = useState(false);
  const [bgmBusy, setBgmBusy] = useState(false);
  const [bgmSaving, setBgmSaving] = useState(false);
  const bgmRef = useRef<EpisodeBgm | null>(episode.bgm ?? null);
  const bgmAudioRef = useRef<HTMLAudioElement>(null);
  const bgmSaveSeq = useRef(0);
  const playheadRef = useRef(0);
  playheadRef.current = playheadMs;
  const overlayImage = Form.useWatch("overlay_image", form) as string | undefined;
  const characterImage = Form.useWatch("character_image", form) as
    | string
    | undefined;

  const canEdit =
    EDITABLE_STATUSES.includes(episode.status) ||
    (episode.status === "RENDERING" && !episode.current_node);
  const shots = storyboard?.shots ?? [];
  const selected = shots.find((shot) => shot.id === selectedId) ?? null;
  const selectedRemotion = remotion?.shots.find(
    (shot) => shot.shot_id === selected?.id,
  );
  const remotionProgress =
    remotion?.meta?.status === "generating"
      ? (remotion.meta.progress as
          | {
              phase?: string;
              total?: number;
              completed?: number;
              failed?: number;
              skipped?: number;
            }
          | undefined)
      : undefined;
  const remotionTotal = remotionProgress?.total ?? 0;
  const remotionCompleted = remotionProgress?.completed ?? 0;
  const remotionPercent =
    remotionTotal > 0
      ? Math.min(100, Math.round((remotionCompleted * 100) / remotionTotal))
      : 0;
  const renderProgress =
    episode.status === "RENDERING" &&
    episode.current_node === "render.episode" &&
    episode.render_progress
      ? episode.render_progress
      : null;

  const lineByShot = useMemo(() => {
    const map = new Map<string, string>();
    (script?.lines ?? []).forEach((line) => map.set(line.id, line.text));
    return map;
  }, [script]);

  const starts = useMemo(() => {
    let cursor = 0;
    const result: Record<string, number> = {};
    shots.forEach((shot) => {
      result[shot.id] = cursor;
      cursor += shot.duration_ms;
    });
    return result;
  }, [shots]);

  const totalTimelineMs = useMemo(
    () => shots.reduce((sum, shot) => sum + shot.duration_ms, 0),
    [shots],
  );
  const fps =
    Number((episode.render_spec as Record<string, unknown> | null)?.fps) || 25;
  const bgmWindow = useMemo(
    () => (bgm ? clampBgmWindow(bgm, totalTimelineMs) : null),
    [bgm, totalTimelineMs],
  );
  const bgmWindowRef = useRef(bgmWindow);
  bgmWindowRef.current = bgmWindow;
  const specBgm = (episode.render_spec as Record<string, any> | null)?.bgm;
  const bgmBaked = Boolean(
    bgm &&
      bgmWindow &&
      bgmWindow.lengthMs > 0 &&
      EDITABLE_STATUSES.includes(episode.status) &&
      episode.output_path &&
      specBgm &&
      specBgm.path === bgm.path &&
      Number(specBgm.timeline_start_ms) === bgm.timeline_start_ms &&
      Number(specBgm.source_in_ms) === bgm.source_in_ms &&
      Number(specBgm.source_out_ms) === bgm.source_out_ms &&
      Math.abs(Number(specBgm.volume) - bgm.volume) < 0.0001,
  );
  const bgmBakedRef = useRef(bgmBaked);
  bgmBakedRef.current = bgmBaked;

  const syncBgmPreview = useCallback((ms: number, playing: boolean) => {
    const audio = bgmAudioRef.current;
    const current = bgmRef.current;
    const win = bgmWindowRef.current;
    if (!audio || !current || !win || win.lengthMs <= 0 || bgmBakedRef.current) {
      if (audio && !audio.paused) audio.pause();
      return;
    }
    const clipEnd = win.startMs + win.lengthMs;
    const inside = ms >= win.startMs && ms < clipEnd;
    audio.volume = Math.min(1, Math.max(0, current.volume));
    if (!inside) {
      if (!audio.paused) audio.pause();
      return;
    }
    const targetSec = (win.sourceInMs + (ms - win.startMs)) / 1000;
    if (!playing) {
      if (!audio.paused) audio.pause();
      try {
        if (Math.abs(audio.currentTime - targetSec) > 0.05) {
          audio.currentTime = targetSec;
        }
      } catch {
        // 音频元数据尚未就绪时忽略，下一次播放会重新对齐
      }
      return;
    }
    if (audio.paused) {
      try {
        audio.currentTime = targetSec;
      } catch {
        // 忽略尚未就绪的 seek
      }
      void audio.play().catch(() => undefined);
    } else if (Math.abs(audio.currentTime - targetSec) > 0.22) {
      try {
        audio.currentTime = targetSec;
      } catch {
        // 忽略尚未就绪的 seek
      }
    }
  }, []);
  const narrationByShotId = useMemo(() => {
    const texts = new Map((script?.lines ?? []).map((line) => [line.id, line.text]));
    const result: Record<string, string> = {};
    shots.forEach((shot) => {
      const ids = shot.line_ids?.length
        ? shot.line_ids
        : [shot.script_line_id];
      result[shot.id] = ids
        .map((lineId) => texts.get(lineId) ?? "")
        .filter(Boolean)
        .join(" ");
    });
    return result;
  }, [shots, script]);

  const load = async () => {
    if (!episode.id) return;
    setLoading(true);
    try {
      const [nextStoryboard, nextScript, assets, props] = await Promise.all([
        api.getStoryboard(episode.id),
        api.getScript(episode.id),
        api.listAssets({ type: "character", status: "APPROVED" }),
        api.listAssets({ type: "prop", status: "APPROVED" }),
      ]);
      setStoryboard(nextStoryboard);
      setScript(nextScript);
      setCharacterAssets(assets);
      setPropAssets(props);
      setSelectedId((current) =>
        current && nextStoryboard.shots.some((shot) => shot.id === current)
          ? current
          : nextStoryboard.shots[0]?.id ?? null,
      );
    } catch (error) {
      message.error(String(error));
    } finally {
      setLoading(false);
    }
  };

  const loadRemotion = async () => {
    try {
      setRemotion(await api.getRemotion(episode.id));
    } catch {
      setRemotion(null);
    }
  };

  useEffect(() => {
    load();
    void loadRemotion();
  }, [episode.id, refreshKey, episode.status === "READY" ? episode.version : 0]);

  useEffect(() => {
    const next = episode.bgm ?? null;
    bgmRef.current = next;
    setBgm(next);
    if (!next) setBgmSelected(false);
  }, [episode.id, refreshKey]);

  useEffect(() => {
    bgmSaveSeq.current += 1;
    setBgmSelected(false);
    setBgmSaving(false);
    setBgmBusy(false);
  }, [episode.id]);

  useEffect(() => {
    syncBgmPreview(playheadRef.current, isPlaying);
  }, [bgm, bgmBaked, isPlaying, totalTimelineMs, syncBgmPreview]);

  useEffect(() => {
    if (!remotion?.meta || remotion.meta.status !== "generating") return;
    const timer = window.setInterval(async () => {
      try {
        const next = await api.getRemotion(episode.id);
        setRemotion(next);
        if (next.meta?.status !== "generating") {
          await load();
          onChanged();
        }
      } catch {
        // Keep polling until the task reaches a terminal state.
      }
    }, 3000);
    return () => window.clearInterval(timer);
  }, [remotion?.meta?.status, episode.id]);

  useEffect(() => {
    setPlayheadMs(0);
    setIsPlaying(false);
    syncBgmPreview(0, false);
  }, [episode.output_path, episode.version, syncBgmPreview]);

  useEffect(() => {
    if (!isPlaying) return;
    let frame = 0;
    let last = 0;
    const tick = (timestamp: number) => {
      if (timestamp - last >= 66) {
        last = timestamp;
        const video = videoRef.current;
        if (video) {
          const ms = video.currentTime * 1000;
          playheadRef.current = ms;
          setPlayheadMs(ms);
          syncBgmPreview(ms, true);
        }
      }
      frame = window.requestAnimationFrame(tick);
    };
    frame = window.requestAnimationFrame(tick);
    return () => window.cancelAnimationFrame(frame);
  }, [isPlaying, syncBgmPreview]);

  useEffect(() => {
    if (!selected) return;
    const overlay = (selected.card_payload?.overlay ?? {}) as Record<string, any>;
    form.setFieldsValue({
      card_text:
        selected.card_payload?.text ??
        lineByShot.get(selected.script_line_id) ??
        "",
      character_image: selected.character_image ?? undefined,
      character_position:
        selected.character_position === "none"
          ? undefined
          : selected.character_position,
      character_height: selected.card_payload?.character_height ?? 1000,
      character_scale: selected.card_payload?.character_scale ?? 1,
      character_bottom: selected.card_payload?.character_bottom ?? 52,
      overlay_image: overlay.image ?? undefined,
      overlay_position: overlay.position ?? "center",
      overlay_width_px: overlay.width_px ?? 420,
      overlay_bottom: overlay.bottom ?? 120,
      overlay_opacity: overlay.opacity ?? 1,
      overlay_blend: overlay.blend ?? "normal",
    });
    setDirty(false);
  }, [selected?.id, storyboard, script]);

  useEffect(() => {
    if (!waiting) return;
    if (episode.status === "RENDERING") {
      setSawRendering(true);
    }
    if (sawRendering && ["READY", "PUBLISHED"].includes(episode.status)) {
      setWaiting(false);
      setSawRendering(false);
      void load();
    }
  }, [episode.status, waiting, sawRendering]);

  const characterOptions = useMemo(() => {
    const options = characterAssets.map((asset) => ({
      value: asset.path,
      label: asset.name || asset.path.split(/[\\/]/).pop() || asset.path,
    }));
    if (
      selected?.character_image &&
      !options.some((option) => option.value === selected.character_image)
    ) {
      options.unshift({
        value: selected.character_image,
        label: `${selected.character_image.split(/[\\/]/).pop() ?? selected.character_image}（当前）`,
      });
    }
    return options;
  }, [characterAssets, selected?.character_image]);

  const propOptions = useMemo(() => {
    const options = propAssets.map((asset) => ({
      value: asset.path,
      label: asset.name || asset.path.split(/[\\/]/).pop() || asset.path,
    }));
    if (overlayImage && !options.some((option) => option.value === overlayImage)) {
      options.unshift({
        value: overlayImage,
        label: `${overlayImage.split(/[\\/]/).pop() ?? overlayImage}（当前）`,
      });
    }
    return options;
  }, [propAssets, overlayImage]);

  const uploadOverlay = (file: File) => {
    const reader = new FileReader();
    reader.onload = async () => {
      setUploading(true);
      try {
        const data = String(reader.result ?? "").replace(
          /^data:[^;]+;base64,/,
          "",
        );
        const asset = await api.uploadAsset({
          filename: file.name,
          data_base64: data,
          asset_type: "prop",
        });
        form.setFieldValue("overlay_image", asset.path);
        setPropAssets((current) => [
          asset,
          ...current.filter((item) => item.id !== asset.id),
        ]);
        setDirty(true);
        message.success("图片已上传并应用到贴图层");
      } catch (error) {
        message.error(String(error));
      } finally {
        setUploading(false);
      }
    };
    reader.readAsDataURL(file);
  };

  const bgmPayloadFrom = (candidate: EpisodeBgm) => {
    const win = clampBgmWindow(candidate, totalTimelineMs);
    return {
      timeline_start_ms: win.startMs,
      source_in_ms: win.sourceInMs,
      source_out_ms: win.sourceOutMs,
      volume: Math.min(1, Math.max(0, candidate.volume)),
    };
  };

  const persistBgm = (candidate: EpisodeBgm) => {
    if (totalTimelineMs <= 0) return;
    const payload = bgmPayloadFrom(candidate);
    const optimistic = { ...candidate, ...payload };
    bgmRef.current = optimistic;
    setBgm(optimistic);
    const seq = ++bgmSaveSeq.current;
    setBgmSaving(true);
    api
      .updateBgm(episode.id, payload)
      .then((saved) => {
        if (seq !== bgmSaveSeq.current) return;
        if (bgmRef.current?.path === saved.path) {
          bgmRef.current = saved;
          setBgm(saved);
        }
      })
      .catch((error) => {
        if (seq !== bgmSaveSeq.current) return;
        message.error(String(error));
        onChanged();
      })
      .finally(() => {
        if (seq === bgmSaveSeq.current) setBgmSaving(false);
      });
  };

  const handleBgmUpdate = (patch: BgmPatch, commit: boolean) => {
    const current = bgmRef.current;
    if (!current) return;
    const next = { ...current, ...patch };
    bgmRef.current = next;
    setBgm(next);
    if (commit) persistBgm(next);
  };

  const handleBgmVolume = (percent: number, commit: boolean) => {
    const current = bgmRef.current;
    if (!current) return;
    const next = {
      ...current,
      volume: Math.min(1, Math.max(0, percent / 100)),
    };
    bgmRef.current = next;
    setBgm(next);
    if (commit) persistBgm(next);
  };

  const uploadBgm = (file: File) => {
    const filename = file.name || "background-music";
    const suffix = filename.includes(".")
      ? filename.slice(filename.lastIndexOf(".")).toLowerCase()
      : "";
    if (!BGM_SUFFIXES.includes(suffix)) {
      message.error(
        "不支持的音频格式，支持 MP3 / WAV / M4A / AAC / OGG / FLAC / WMA 等",
      );
      return;
    }
    if (file.size > BGM_MAX_BYTES) {
      message.error("音频文件不能超过 50MB");
      return;
    }
    const reader = new FileReader();
    reader.onload = async () => {
      setBgmBusy(true);
      try {
        const data = String(reader.result ?? "").replace(
          /^data:[^;]+;base64,/,
          "",
        );
        const saved = await api.uploadBgm(episode.id, {
          filename,
          data_base64: data,
        });
        bgmSaveSeq.current += 1;
        bgmRef.current = saved;
        setBgm(saved);
        setBgmSelected(true);
        setBgmSaving(false);
        message.success("背景音乐已添加，可在时间线上拖动裁剪");
        onChanged();
      } catch (error) {
        message.error(String(error));
      } finally {
        setBgmBusy(false);
      }
    };
    reader.onerror = () => message.error("读取音频文件失败");
    reader.readAsDataURL(file);
  };

  const removeBgm = () => {
    if (!bgm) return;
    modal.confirm({
      title: "移除背景音乐？",
      content: "移除后需要重渲染成片才会更新。",
      okText: "移除",
      okButtonProps: { danger: true },
      cancelText: "取消",
      onOk: async () => {
        setBgmBusy(true);
        try {
          await api.deleteBgm(episode.id);
          bgmSaveSeq.current += 1;
          bgmRef.current = null;
          setBgm(null);
          setBgmSelected(false);
          setBgmSaving(false);
          message.success("背景音乐已移除");
          onChanged();
        } catch (error) {
          message.error(String(error));
        } finally {
          setBgmBusy(false);
        }
      },
    });
  };

  const rerenderWithBgm = async () => {
    if (!bgm) return;
    setWaiting(true);
    setSawRendering(false);
    try {
      await api.rerender(episode.id);
      message.success("已提交重渲染，成片会按当前背景音乐裁剪与音量混音");
      onChanged();
    } catch (error) {
      setWaiting(false);
      message.error(String(error));
    }
  };

  const openAi = () => {
    setAiOpen(true);
    setAiDescription("");
    setAiPrompt("");
    setAiCandidates([]);
  };

  const createPrompt = async () => {
    if (!aiDescription.trim()) {
      message.warning("先写一句你想生成的画面描述");
      return;
    }
    setAiBusy("prompt");
    try {
      const result = await api.generateImagePrompt(aiDescription.trim());
      setAiPrompt(result.prompt);
    } catch (error) {
      message.error(String(error));
    } finally {
      setAiBusy(null);
    }
  };

  const createImages = async () => {
    if (!aiPrompt.trim()) {
      message.warning("先生成或填写生图提示词");
      return;
    }
    setAiBusy("image");
    try {
      const result = await api.generateSeedream({
        prompt: aiPrompt.trim(),
        size: aiSize,
        count: aiCount,
      });
      setAiCandidates(result.assets);
      message.success(`生成了 ${result.assets.length} 张候选图，点击应用`);
    } catch (error) {
      message.error(String(error));
    } finally {
      setAiBusy(null);
    }
  };

  const applyCandidate = (asset: Asset) => {
    form.setFieldValue("overlay_image", asset.path);
    if (!form.getFieldValue("overlay_position")) {
      form.setFieldValue("overlay_position", "center");
    }
    form.setFieldValue("overlay_blend", "multiply");
    setPropAssets((current) => [
      asset,
      ...current.filter((item) => item.id !== asset.id),
    ]);
    setDirty(true);
    setAiOpen(false);
    message.success("已应用到当前镜头的贴图层");
  };

  const seekToMs = (ms: number) => {
    const clamped = Math.max(0, Math.min(totalTimelineMs, ms));
    playheadRef.current = clamped;
    setPlayheadMs(clamped);
    const video = videoRef.current;
    if (!video) {
      syncBgmPreview(clamped, false);
      return;
    }
    const targetSeconds = clamped / 1000;
    const maxSeconds =
      Number.isFinite(video.duration) && video.duration > 0
        ? Math.max(0, video.duration - 0.05)
        : targetSeconds;
    const nextSeconds = Math.min(targetSeconds, maxSeconds);
    video.currentTime = nextSeconds;
    syncBgmPreview(nextSeconds * 1000, !video.paused);
  };

  const seekToShot = (shot: Shot) => {
    const start = starts[shot.id] ?? 0;
    const video = videoRef.current;
    if (!video) {
      playheadRef.current = start;
      setPlayheadMs(start);
      syncBgmPreview(start, false);
      return;
    }
    const target = start / 1000 + 0.05;
    const maxSeconds =
      Number.isFinite(video.duration) && video.duration > 0
        ? Math.max(0, video.duration - 0.05)
        : target;
    const next = Math.min(target, maxSeconds);
    video.currentTime = next;
    playheadRef.current = next * 1000;
    setPlayheadMs(next * 1000);
    syncBgmPreview(next * 1000, !video.paused);
  };

  const togglePlayback = () => {
    const video = videoRef.current;
    if (!video) return;
    if (video.paused) {
      void video.play().catch(() => setIsPlaying(false));
    } else {
      video.pause();
    }
  };

  const stepShot = (direction: -1 | 1) => {
    if (!shots.length) return;
    if (direction > 0) {
      const next = shots.find(
        (shot) => (starts[shot.id] ?? 0) > playheadMs + 60,
      );
      seekToMs(next ? starts[next.id] : totalTimelineMs);
      return;
    }
    const previous = [...shots]
      .reverse()
      .find((shot) => (starts[shot.id] ?? 0) < playheadMs - 60);
    seekToMs(previous ? starts[previous.id] : 0);
  };

  const jumpTimeline = (position: "start" | "end") => {
    seekToMs(position === "start" ? 0 : totalTimelineMs);
  };

  const selectShot = (shot: Shot) => {
    setBgmSelected(false);
    if (shot.id === selectedId) {
      seekToShot(shot);
      return;
    }
    const apply = () => {
      setSelectedId(shot.id);
      setDirty(false);
      seekToShot(shot);
    };
    if (dirty) {
      modal.confirm({
        title: "放弃未保存的修改？",
        okText: "放弃并切换",
        cancelText: "继续编辑",
        onOk: apply,
      });
      return;
    }
    apply();
  };

  const save = async (): Promise<boolean> => {
    if (!selected) return false;
    const values = await form.validateFields();
    setSaving(true);
    try {
      await api.updateShot(selected.id, {
        card_text: values.card_text,
        character_image: values.character_image || null,
        character_position: values.character_image
          ? values.character_position
          : "none",
        character_height: values.character_height,
        character_scale: values.character_scale,
        character_bottom: values.character_bottom,
        overlay_image: values.overlay_image || null,
        overlay_position: values.overlay_position || "center",
        overlay_width_px: values.overlay_width_px ?? 420,
        overlay_bottom: values.overlay_bottom ?? 120,
        overlay_opacity: values.overlay_opacity ?? 1,
        overlay_blend: values.overlay_blend || "normal",
      });
      message.success("镜头已保存");
      setDirty(false);
      await load();
      onChanged();
      return true;
    } catch (error) {
      message.error(String(error));
      return false;
    } finally {
      setSaving(false);
    }
  };

  const applyAndRerender = async () => {
    if (!selected) return;
    if (dirty) {
      const saved = await save();
      if (!saved) return;
    }
    setWaiting(true);
    setSawRendering(false);
    try {
      await api.rerender(episode.id);
      message.success("已提交重渲染，未变化的镜头会复用缓存");
      onChanged();
    } catch (error) {
      setWaiting(false);
      message.error(String(error));
    }
  };

  const generateRemotion = async (shotIds?: string[]) => {
    setRemotionBusy(true);
    try {
      await api.generateRemotion(episode.id, shotIds);
      message.success(shotIds ? "已提交单镜头重生成" : "已提交 Remotion 代码生成");
      setRemotion(await api.getRemotion(episode.id));
      onChanged();
    } catch (error) {
      message.error(String(error));
    } finally {
      setRemotionBusy(false);
    }
  };

  const reviseWithAgent = async () => {
    if (!selected) return;
    const instruction = agentInstruction.trim();
    if (!instruction) {
      message.warning("请先写下要修改的内容");
      return;
    }
    if (selectedRemotion?.status !== "READY") {
      message.error("当前镜头还没有可修改的 Remotion 代码，请先生成");
      return;
    }
    if (dirty) {
      const saved = await save();
      if (!saved) return;
    }
    setAgentBusy(true);
    try {
      await api.reviseRemotion(episode.id, selected.id, instruction);
      message.success("已提交给 Remotion Agent，完成后会自动重渲染");
      setAgentInstruction("");
      setRemotion(await api.getRemotion(episode.id));
      onChanged();
    } catch (error) {
      message.error(String(error));
    } finally {
      setAgentBusy(false);
    }
  };

  const renderWithRemotion = async () => {
    if (!remotion?.meta?.enabled) {
      message.error("Remotion 代码还没有全部就绪，不能渲染（Playwright 已禁用）");
      return;
    }
    setWaiting(true);
    setSawRendering(false);
    try {
      await api.rerender(episode.id);
      message.success("已提交 Remotion 重渲染");
      onChanged();
    } catch (error) {
      setWaiting(false);
      message.error(String(error));
    }
  };

  const cancelRemotion = async () => {
    setRemotionBusy(true);
    try {
      await api.cancelRemotion(episode.id);
      message.success("已请求取消 Remotion 代码生成");
      setRemotion(await api.getRemotion(episode.id));
      onChanged();
    } catch (error) {
      message.error(String(error));
    } finally {
      setRemotionBusy(false);
    }
  };

  const showRemotionCode = async (shot: { shot_id: string; seq: number; composition_id: string }) => {
    try {
      const data = await api.getRemotionCode(episode.id, shot.shot_id);
      setCodeModal({
        title: `#${shot.seq} ${shot.composition_id}`,
        code: data.code || "代码文件不存在",
      });
    } catch (error) {
      message.error(String(error));
    }
  };

  if (!loading && shots.length === 0) {
    return <Empty description="这一期还没有分镜，先生成分镜再编辑" />;
  }

  return (
    <Space direction="vertical" size={16} style={{ width: "100%" }}>
      {!canEdit && (
        <Alert
          type="info"
          showIcon
          message={`当前状态 ${episode.status}，完成渲染后才能编辑和重渲染`}
        />
      )}
      {waiting && (
        <Alert
          type="info"
          showIcon
          message="重渲染中"
          description="未修改的镜头会复用缓存；完成后预览会自动刷新。"
        />
      )}

      <Card
        title="成片预览"
        extra={<Typography.Text type="secondary">基于上一次渲染</Typography.Text>}
      >
        {episode.output_path ? (
          <video
            key={`${episode.output_path}-${episode.version}`}
            ref={videoRef}
            src={api.videoUrl(episode.id, episode.version)}
            controls
            style={{ width: "100%", maxHeight: 560, background: "#111", borderRadius: 8 }}
            onTimeUpdate={(event) => {
              const ms = event.currentTarget.currentTime * 1000;
              playheadRef.current = ms;
              setPlayheadMs(ms);
            }}
            onSeeked={(event) => {
              const ms = event.currentTarget.currentTime * 1000;
              playheadRef.current = ms;
              setPlayheadMs(ms);
              syncBgmPreview(ms, !event.currentTarget.paused);
            }}
            onPlay={(event) => {
              setIsPlaying(true);
              syncBgmPreview(event.currentTarget.currentTime * 1000, true);
            }}
            onPause={(event) => {
              setIsPlaying(false);
              syncBgmPreview(event.currentTarget.currentTime * 1000, false);
            }}
            onEnded={() => {
              setIsPlaying(false);
              syncBgmPreview(totalTimelineMs, false);
            }}
          />
        ) : (
          <Empty description="还没有成片，完成一次渲染后才能预览" />
        )}
        {bgm && (
          <audio
            key={bgm.path}
            ref={bgmAudioRef}
            src={api.bgmAudioUrl(episode.id, bgm.path)}
            preload="auto"
            style={{ display: "none" }}
          />
        )}
      </Card>

      <Card
        className="timeline-card"
        title="镜头时间线"
        extra={
          <Typography.Text type="secondary">
            {shots.length} 个镜头 · {formatDuration(totalTimelineMs)}
          </Typography.Text>
        }
      >
        <ShotTimeline
          shots={shots}
          selectedId={selectedId}
          narrationByShotId={narrationByShotId}
          currentMs={playheadMs}
          isPlaying={isPlaying}
          hasVideo={Boolean(episode.output_path)}
          fps={fps}
          bgm={bgm}
          bgmSelected={bgmSelected}
          bgmEditable={canEdit && !waiting && !bgmBusy}
          bgmAudioUrl={bgm ? api.bgmAudioUrl(episode.id, bgm.path) : ""}
          onSelect={selectShot}
          onSeek={seekToMs}
          onTogglePlay={togglePlayback}
          onStep={stepShot}
          onJump={jumpTimeline}
          onBgmSelect={() => setBgmSelected(true)}
          onBgmUpdate={handleBgmUpdate}
          footer={
            <div className="timeline-bgm-bar">
              <div className="timeline-bgm-info">
                <span className="timeline-bgm-bar-title">背景音乐</span>
                {bgm && bgmWindow && bgmWindow.lengthMs > 0 ? (
                  <>
                    <span
                      className="timeline-bgm-bar-name"
                      title={bgm.filename}
                    >
                      {bgm.filename}
                    </span>
                    <span className="timeline-bgm-bar-meta">
                      裁剪 {(bgmWindow.lengthMs / 1000).toFixed(1)}s · 原曲{" "}
                      {(bgmWindow.sourceInMs / 1000).toFixed(1)}–
                      {(bgmWindow.sourceOutMs / 1000).toFixed(1)}s /{" "}
                      {(bgm.duration_ms / 1000).toFixed(1)}s
                    </span>
                    <span className="timeline-bgm-bar-meta">
                      {bgmBaked
                        ? "已混入成片"
                        : "预览叠加 · 重渲染后写入成片"}
                    </span>
                  </>
                ) : (
                  <span className="timeline-bgm-bar-hint">
                    未添加 · 支持 MP3 / WAV / M4A / AAC / OGG / FLAC / WMA
                    等，添加后可拖动边缘裁剪
                  </span>
                )}
              </div>
              <div className="timeline-bgm-actions">
                {bgm && (
                  <>
                    <span className="timeline-bgm-volume-label">音量</span>
                    <Slider
                      className="timeline-bgm-volume-slider"
                      min={0}
                      max={100}
                      step={1}
                      value={Math.round(bgm.volume * 100)}
                      disabled={!canEdit || waiting || bgmBusy}
                      onChange={(value) =>
                        handleBgmVolume(
                          Array.isArray(value) ? value[0] : value,
                          false,
                        )
                      }
                      onChangeComplete={(value) =>
                        handleBgmVolume(
                          Array.isArray(value) ? value[0] : value,
                          true,
                        )
                      }
                      tooltip={{ formatter: (value) => `${value ?? 0}%` }}
                    />
                    <span className="timeline-bgm-volume-value">
                      {Math.round(bgm.volume * 100)}%
                    </span>
                  </>
                )}
                <Upload
                  className="timeline-bgm-upload"
                  accept={BGM_ACCEPT}
                  showUploadList={false}
                  disabled={!canEdit || waiting || bgmBusy}
                  beforeUpload={(file) => {
                    uploadBgm(file as File);
                    return false;
                  }}
                >
                  <Button
                    size="small"
                    icon={<CustomerServiceOutlined />}
                    loading={bgmBusy}
                    disabled={!canEdit || waiting}
                  >
                    {bgm ? "更换音乐" : "添加背景音乐"}
                  </Button>
                </Upload>
                {bgm && (
                  <>
                    <Button
                      size="small"
                      danger
                      icon={<DeleteOutlined />}
                      onClick={removeBgm}
                      disabled={!canEdit || waiting || bgmBusy}
                    >
                      移除
                    </Button>
                    <Button
                      size="small"
                      type="primary"
                      icon={<ThunderboltOutlined />}
                      onClick={rerenderWithBgm}
                      loading={waiting}
                      disabled={
                        !canEdit ||
                        waiting ||
                        bgmBusy ||
                        bgmSaving ||
                        !remotion?.meta?.enabled ||
                        remotion?.meta?.status === "generating"
                      }
                    >
                      {bgmBaked ? "重渲染成片" : "应用并重渲染"}
                    </Button>
                  </>
                )}
              </div>
            </div>
          }
        />
      </Card>

      <Card
        title="Remotion 渲染"
        extra={
          <Space size={8}>
            <Tag color="purple">风格：{styleName ?? "Claude 暖纸（默认）"}</Tag>
            {remotion?.meta?.status === "generating" ? (
              <Tag color="processing">生成中</Tag>
            ) : remotion?.meta?.enabled ? (
              <Tag color="green">Remotion 默认</Tag>
            ) : (
              <Tag color="gold">Remotion 未就绪</Tag>
            )}
          </Space>
        }
      >
        <Space direction="vertical" size={12} style={{ width: "100%" }}>
          <Alert
            type={remotion?.meta?.enabled ? "success" : "info"}
            showIcon
            message={
              remotion?.meta?.enabled
                ? "每个镜头已有 Remotion Composition；保存并重渲染会走 Remotion。"
                : "Remotion 代码需要全部镜头就绪才能渲染；当前只使用 Remotion，不会回退 Playwright。"
            }
          />
          {remotion?.meta?.status === "generating" && (
            <div>
              <Progress
                percent={remotionTotal > 0 ? remotionPercent : 0}
                status="active"
                format={() =>
                  remotionTotal > 0
                    ? `${remotionCompleted} / ${remotionTotal}`
                    : "准备中"
                }
              />
              <Typography.Text type="secondary">
                {remotionTotal > 0
                  ? `${REMOTION_PHASE_LABELS[remotionProgress?.phase ?? ""] ?? "生成镜头代码"} · 完成 ${remotionCompleted}/${remotionTotal} 个镜头${
                      remotionProgress?.failed
                        ? ` · 失败 ${remotionProgress.failed}`
                        : ""
                    }${
                      remotionProgress?.skipped
                        ? ` · 缓存复用 ${remotionProgress.skipped}`
                        : ""
                    }`
                  : "正在准备镜头数据，页面每 3 秒自动刷新"}
              </Typography.Text>
            </div>
          )}
          {renderProgress && (
            <div>
              <Progress
                percent={renderProgress.percent ?? 0}
                status={renderProgress.phase === "failed" ? "exception" : "active"}
                format={() =>
                  `${renderProgress.completed} / ${renderProgress.total}`
                }
              />
              <Typography.Text type="secondary">
                {RENDER_PHASE_LABELS[renderProgress.phase] ?? "渲染"} · 镜头{" "}
                {renderProgress.completed}/{renderProgress.total}
                {renderProgress.failed ? ` · 失败 ${renderProgress.failed}` : ""}
                {renderProgress.skipped
                  ? ` · 缓存复用 ${renderProgress.skipped}`
                  : ""}
                {renderProgress.phase === "rendering" && renderProgress.current_seq
                  ? ` · 正在渲染镜头 #${renderProgress.current_seq}${
                      renderProgress.current_text
                        ? `：${renderProgress.current_text}`
                        : ""
                    }`
                  : ""}
              </Typography.Text>
            </div>
          )}
          <Space wrap>
            <Button
              type="primary"
              onClick={() => generateRemotion()}
              loading={remotionBusy}
              disabled={!canEdit || waiting || remotion?.meta?.status === "generating"}
            >
              生成 Remotion 代码
            </Button>
            {remotion?.meta?.status === "generating" && (
              <Button danger onClick={cancelRemotion} loading={remotionBusy}>
                取消生成
              </Button>
            )}
            <Button
              onClick={renderWithRemotion}
              disabled={!canEdit || !remotion?.meta?.enabled || waiting}
              loading={waiting}
            >
              用 Remotion 重渲染
            </Button>
            <Button onClick={loadRemotion} disabled={remotionBusy}>
              刷新状态
            </Button>
            <Typography.Text type="secondary">
              每镜头单独调用 DeepSeek；只在 Docker 沙箱中编译和渲染。
            </Typography.Text>
          </Space>
          <Table
            size="small"
            rowKey="id"
            pagination={{ pageSize: 8 }}
            dataSource={remotion?.shots ?? []}
            columns={[
              { title: "#", dataIndex: "seq", width: 56 },
              { title: "Composition", dataIndex: "composition_id", width: 130 },
              {
                title: "状态",
                dataIndex: "status",
                width: 100,
                render: (value) => (
                  <Tag color={value === "READY" ? "green" : value === "FAILED" ? "red" : "processing"}>
                    {value}
                  </Tag>
                ),
              },
              {
                title: "代码",
                dataIndex: "code_hash",
                width: 100,
                render: (value) => (value ? value.slice(0, 8) : "—"),
              },
              {
                title: "错误",
                dataIndex: "error",
                ellipsis: true,
                render: (value) => value || "—",
              },
              {
                title: "操作",
                width: 160,
                render: (_, row) => (
                  <Space>
                    <Button size="small" onClick={() => showRemotionCode(row)}>
                      查看代码
                    </Button>
                    <Button
                      size="small"
                      onClick={() => generateRemotion([row.shot_id])}
                      disabled={remotionBusy || waiting}
                    >
                      重生成
                    </Button>
                  </Space>
                ),
              },
            ]}
          />
        </Space>
      </Card>

      <Card
        title="镜头属性"
        extra={
          dirty ? <Tag color="gold">有未保存修改</Tag> : <Tag color="green">已保存</Tag>
        }
      >
        {selected ? (
          <>
            <Card
              size="small"
              title={
                <Space>
                  <RobotOutlined />
                  让 Agent 修改这个镜头
                </Space>
              }
              extra={
                selectedRemotion?.status === "READY" ? (
                  <Tag color="green">代码已就绪</Tag>
                ) : (
                  <Tag color="gold">尚未生成代码</Tag>
                )
              }
              style={{ marginBottom: 16 }}
            >
              <Space direction="vertical" size={12} style={{ width: "100%" }}>
                <Typography.Text type="secondary">
                  直接描述画面要怎么改，Agent 会在当前镜头 TSX 上修改；提交后自动重渲染这一镜。
                </Typography.Text>
                <Input.TextArea
                  rows={4}
                  maxLength={4000}
                  showCount
                  value={agentInstruction}
                  onChange={(event) => setAgentInstruction(event.target.value)}
                  placeholder="例如：右上角的星形装饰挡住了“抓包分析”，请把它移到卡片外，其他布局不变。"
                  disabled={!canEdit || waiting || agentBusy}
                />
                <Space wrap>
                  <Button
                    type="primary"
                    icon={<RobotOutlined />}
                    onClick={reviseWithAgent}
                    loading={agentBusy}
                    disabled={
                      !canEdit ||
                      waiting ||
                      remotion?.meta?.status === "generating" ||
                      selectedRemotion?.status !== "READY" ||
                      !agentInstruction.trim()
                    }
                  >
                    提交修改并重渲染
                  </Button>
                  <Button
                    onClick={() => setAgentInstruction("")}
                    disabled={agentBusy}
                  >
                    清空
                  </Button>
                  <Typography.Text type="secondary">
                    只重建当前镜头代码，其他镜头继续复用缓存。
                  </Typography.Text>
                </Space>
              </Space>
            </Card>
            <Form
              form={form}
              layout="vertical"
              disabled={!canEdit || saving || waiting}
              onValuesChange={() => setDirty(true)}
            >
              <Space size={16} style={{ width: "100%" }} align="start" wrap>
                <Form.Item label="镜头时长" style={{ width: 180 }}>
                  <Input
                    value={`${(selected.duration_ms / 1000).toFixed(2)} 秒`}
                    disabled
                  />
                </Form.Item>
              </Space>

              <Form.Item
                name="card_text"
                label="画面文案"
                extra="只影响画面中的文字内容，不改旁白和配音。"
              >
                <Input.TextArea rows={2} maxLength={500} showCount />
              </Form.Item>

              <Space size={16} style={{ width: "100%" }} align="start" wrap>
                <Form.Item
                  name="character_image"
                  label="角色立绘"
                  style={{ minWidth: 360, flex: 1 }}
                >
                  <Select
                    allowClear
                    showSearch
                    optionFilterProp="label"
                    placeholder="不显示角色"
                    options={characterOptions}
                  />
                </Form.Item>
                <Form.Item name="character_position" label="角色位置" style={{ width: 160 }}>
                  <Select
                    options={POSITION_OPTIONS}
                    disabled={!characterImage}
                  />
                </Form.Item>
                <Form.Item name="character_height" label="高度" style={{ width: 120 }}>
                  <InputNumber min={500} max={1200} step={20} disabled={!characterImage} />
                </Form.Item>
                <Form.Item name="character_scale" label="缩放" style={{ width: 120 }}>
                  <InputNumber min={0.5} max={1.5} step={0.05} disabled={!characterImage} />
                </Form.Item>
                <Form.Item name="character_bottom" label="底部距离" style={{ width: 130 }}>
                  <InputNumber min={0} max={300} step={10} disabled={!characterImage} />
                </Form.Item>
              </Space>

              <Card size="small" title="贴图层（可选）" style={{ marginTop: 16 }}>
                <Space wrap align="start">
                  <Form.Item
                    name="overlay_image"
                    label="贴图"
                    style={{ minWidth: 320 }}
                  >
                    <Select
                      allowClear
                      showSearch
                      optionFilterProp="label"
                      placeholder="无贴图"
                      options={propOptions}
                    />
                  </Form.Item>
                  <Upload
                    accept="image/png,image/jpeg,image/webp"
                    showUploadList={false}
                    disabled={!canEdit || saving || waiting || uploading}
                    beforeUpload={(file) => {
                      uploadOverlay(file as File);
                      return false;
                    }}
                  >
                    <Button
                      icon={<UploadOutlined />}
                      loading={uploading}
                      disabled={!canEdit || saving || waiting}
                    >
                      上传图片
                    </Button>
                  </Upload>
                  <Button
                    icon={<PictureOutlined />}
                    onClick={openAi}
                    disabled={!canEdit || saving || waiting}
                  >
                    Seedream 生成
                  </Button>
                </Space>
                {overlayImage && (
                  <div className="editor-overlay-preview">
                    <img src={api.assetPathUrl(overlayImage)} alt="贴图预览" />
                  </div>
                )}
                <Space wrap>
                  <Form.Item
                    name="overlay_position"
                    label="贴图位置"
                    style={{ width: 140 }}
                  >
                    <Select
                      options={OVERLAY_POSITIONS}
                      disabled={!overlayImage}
                    />
                  </Form.Item>
                  <Form.Item
                    name="overlay_width_px"
                    label="宽度(px)"
                    style={{ width: 150 }}
                  >
                    <InputNumber
                      min={40}
                      max={1900}
                      style={{ width: "100%" }}
                      disabled={!overlayImage}
                    />
                  </Form.Item>
                  <Form.Item
                    name="overlay_bottom"
                    label="底部(px)"
                    style={{ width: 140 }}
                  >
                    <InputNumber
                      min={0}
                      max={1080}
                      style={{ width: "100%" }}
                      disabled={!overlayImage}
                    />
                  </Form.Item>
                  <Form.Item
                    name="overlay_opacity"
                    label="不透明度"
                    style={{ width: 140 }}
                  >
                    <InputNumber
                      min={0}
                      max={1}
                      step={0.1}
                      style={{ width: "100%" }}
                      disabled={!overlayImage}
                    />
                  </Form.Item>
                  <Form.Item
                    name="overlay_blend"
                    label="混合模式"
                    style={{ width: 140 }}
                  >
                    <Select
                      options={OVERLAY_BLENDS}
                      disabled={!overlayImage}
                    />
                  </Form.Item>
                </Space>
              </Card>
            </Form>

            <Space style={{ marginTop: 8 }} wrap>
              <Button
                icon={<SaveOutlined />}
                onClick={save}
                loading={saving}
                disabled={!canEdit || waiting}
              >
                保存镜头
              </Button>
              <Button
                type="primary"
                icon={<ThunderboltOutlined />}
                onClick={applyAndRerender}
                loading={waiting}
                disabled={!canEdit || saving}
              >
                保存并重渲染
              </Button>
              <Button
                icon={<ReloadOutlined />}
                onClick={load}
                disabled={saving || waiting}
              >
                刷新数据
              </Button>
              <Typography.Text type="secondary">
                时长由配音决定；需要改时长请先在脚本里改台词并重新配音。
              </Typography.Text>
            </Space>
          </>
        ) : (
          <Empty description="选择一个镜头开始编辑" />
        )}
      </Card>

      <Modal
        title="Seedream 生成贴图"
        open={aiOpen}
        onCancel={() => setAiOpen(false)}
        footer={null}
        width={760}
      >
        <Space direction="vertical" size={12} style={{ width: "100%" }}>
          <Typography.Text type="secondary">
            先写画面描述，让 DeepSeek 生成生图提示词；可以手动修改后再生成。
          </Typography.Text>
          <Input.TextArea
            rows={3}
            value={aiDescription}
            onChange={(event) => setAiDescription(event.target.value)}
            placeholder="例如：一个发光的蓝色三棱镜，透明背景，扁平插画风格"
          />
          <Button
            onClick={createPrompt}
            loading={aiBusy === "prompt"}
            disabled={aiBusy === "image"}
          >
            用 DeepSeek 生成提示词
          </Button>
          <Input.TextArea
            rows={4}
            value={aiPrompt}
            onChange={(event) => setAiPrompt(event.target.value)}
            placeholder="Seedream 提示词"
          />
          <Space wrap>
            <Select
              value={aiSize}
              onChange={setAiSize}
              options={OVERLAY_SIZES}
              style={{ width: 190 }}
            />
            <Select
              value={aiCount}
              onChange={setAiCount}
              options={[
                { value: 1, label: "1 张" },
                { value: 2, label: "2 张" },
              ]}
              style={{ width: 100 }}
            />
            <Button
              type="primary"
              onClick={createImages}
              loading={aiBusy === "image"}
              disabled={aiBusy === "prompt"}
            >
              生成图片
            </Button>
          </Space>
          {aiCandidates.length > 0 && (
            <div className="editor-ai-candidates">
              {aiCandidates.map((asset) => (
                <button
                  type="button"
                  key={asset.id}
                  className="editor-ai-candidate"
                  onClick={() => applyCandidate(asset)}
                >
                  <img src={api.assetPathUrl(asset.path)} alt={asset.name} />
                  <span>应用到镜头</span>
                </button>
              ))}
            </div>
          )}
        </Space>
      </Modal>

      <Modal
        title={codeModal?.title ?? "Remotion 代码"}
        open={!!codeModal}
        onCancel={() => setCodeModal(null)}
        footer={null}
        width={1000}
      >
        <pre className="remotion-code">{codeModal?.code}</pre>
      </Modal>
    </Space>
  );
}
