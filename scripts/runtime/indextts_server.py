"""IndexTTS2 常驻 HTTP 服务。"""

from __future__ import annotations

import argparse
import gc
import json
import math
import sys
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import soundfile as sf
import torch


def _patch_semantic_loader() -> None:
    """Wav2Vec2Bert 默认加载会在 CPU 同时保留随机权重和权重文件（约 4.4GB 峰值）。
    改为低内存 + bf16 加载（约 1.7GB），避免 Windows 小页面文件下 OSError 1455。"""
    import indextts.infer_v2 as infer_v2

    base = infer_v2.Wav2Vec2BertModel

    class _LowMemoryWav2Vec2BertModel(base):
        @classmethod
        def from_pretrained(cls, *args, **kwargs):
            kwargs.setdefault("local_files_only", True)
            kwargs.setdefault("low_cpu_mem_usage", True)
            kwargs.setdefault("torch_dtype", torch.bfloat16)
            return super().from_pretrained(*args, **kwargs)

    infer_v2.Wav2Vec2BertModel = _LowMemoryWav2Vec2BertModel


def _materialize_meta_buffers(model: torch.nn.Module) -> None:
    for module in model.modules():
        buffers = getattr(module, "_buffers", None)
        if not buffers:
            continue
        for name, buf in list(buffers.items()):
            if buf is None or buf.device.type != "meta":
                continue
            if name == "bias":
                n = buf.shape[-1]
                value = torch.tril(torch.ones((n, n), dtype=buf.dtype)).view(buf.shape)
            elif name == "masked_bias":
                value = torch.tensor(-1e4, dtype=torch.float32)
            elif name == "pe":
                max_len, d_model = buf.shape[-2], buf.shape[-1]
                pe = torch.zeros(max_len, d_model)
                position = torch.arange(0, max_len).unsqueeze(1)
                div_term = torch.exp(
                    torch.arange(0, d_model, 2) * -(math.log(10000.0) / d_model)
                )
                pe[:, 0::2] = torch.sin(position * div_term)
                pe[:, 1::2] = torch.cos(position * div_term)
                value = pe.unsqueeze(0).to(dtype=buf.dtype)
            else:
                raise RuntimeError(f"unexpected meta buffer: {name}")
            buffers[name] = value


def _patch_gpt_loader() -> None:
    """GPT 默认先在 CPU 随机初始化 3.3GB，再完整读入 3.3GB 权重，峰值超页面文件。
    改为 meta 初始化 + mmap 权重 assign 后再 .to(cuda)，CPU 峰值减半。"""
    import indextts.infer_v2 as infer_v2

    class _MetaUnifiedVoice(infer_v2.UnifiedVoice):
        def __init__(self, *args, **kwargs):
            with torch.device("meta"):
                super().__init__(*args, **kwargs)

    def _load_checkpoint_low_memory(model, model_pth):
        checkpoint = torch.load(model_pth, map_location="cpu", mmap=True)
        state = checkpoint["model"] if "model" in checkpoint else checkpoint
        model.load_state_dict(state, strict=False, assign=True)
        del checkpoint, state
        _materialize_meta_buffers(model)
        gc.collect()
        return {}

    infer_v2.UnifiedVoice = _MetaUnifiedVoice
    infer_v2.load_checkpoint = _load_checkpoint_low_memory


def _build_model(args: argparse.Namespace):
    sys.path.insert(0, str(Path(args.repo).resolve()))
    _patch_semantic_loader()
    _patch_gpt_loader()
    from indextts.infer_v2 import IndexTTS2
    from indextts.utils.model_download import ensure_models_available

    aux = ensure_models_available(args.model_dir)
    tts = IndexTTS2(
        cfg_path=str(Path(args.model_dir) / "config.yaml"),
        model_dir=args.model_dir,
        use_fp16=args.fp16,
        use_cuda_kernel=False,
        use_qwen_emo=args.qwen_emo,
        aux_paths=aux,
    )

    if args.semantic_on_cpu:
        tts.semantic_model.to("cpu")
        tts.semantic_mean = tts.semantic_mean.to("cpu", dtype=torch.float32)
        tts.semantic_std = tts.semantic_std.to("cpu", dtype=torch.float32)
        torch.cuda.empty_cache()

        def get_emb(input_features, attention_mask):
            param = next(tts.semantic_model.parameters())
            out = tts.semantic_model(
                input_features=input_features.to(device=param.device, dtype=param.dtype),
                attention_mask=attention_mask.to(param.device),
                output_hidden_states=True,
            )
            feat = out.hidden_states[17].float()
            mean = tts.semantic_mean.to(feat.device)
            std = tts.semantic_std.to(feat.device)
            return ((feat - mean) / std).to(tts.device)

        tts.get_emb = get_emb

    return tts


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--model-dir", required=True)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--fp16", action="store_true")
    parser.add_argument("--semantic-on-cpu", action="store_true")
    parser.add_argument("--qwen-emo", action="store_true")
    args = parser.parse_args()

    print(">> loading IndexTTS2...", flush=True)
    tts = _build_model(args)
    lock = threading.Lock()
    print(">> IndexTTS2 ready", flush=True)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args_) -> None:
            print(fmt % args_, flush=True)

        def _json(self, status: int, payload: dict) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if self.path == "/health":
                self._json(200, {"status": "ok"})
            else:
                self._json(404, {"error": "not found"})

        def do_POST(self) -> None:
            if self.path == "/shutdown":
                self._json(200, {"status": "shutting down"})

                def _stop() -> None:
                    with lock:
                        server.shutdown()

                threading.Thread(target=_stop, daemon=True).start()
                return
            if self.path != "/synthesize":
                self._json(404, {"error": "not found"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
                text = " ".join(str(payload["text"]).split())
                out_path = Path(payload["out_path"]).resolve()
                ref_audio = str(Path(payload["ref_audio"]).resolve())
                if not text:
                    raise ValueError("empty text")
                out_path.parent.mkdir(parents=True, exist_ok=True)
                with lock:
                    tts.infer(
                        spk_audio_prompt=ref_audio,
                        text=text,
                        output_path=str(out_path),
                        verbose=False,
                    )
                    gc.collect()
                    if torch.cuda.is_available():
                        torch.cuda.empty_cache()
                info = sf.info(str(out_path))
                self._json(
                    200,
                    {
                        "audio_path": str(out_path),
                        "duration_ms": round(info.duration * 1000),
                        "sample_rate": info.samplerate,
                    },
                )
            except Exception as exc:
                traceback.print_exc()
                self._json(
                    500,
                    {
                        "error": f"{type(exc).__name__}: {exc}",
                        "traceback": traceback.format_exc()[-2000:],
                    },
                )

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f">> listening on http://{args.host}:{args.port}", flush=True)
    server.serve_forever()
    server.server_close()


if __name__ == "__main__":
    main()
