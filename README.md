# Roxy Pipeline

[![GitHub](https://img.shields.io/badge/GitHub-roxy--pipeline-181717?logo=github)](https://github.com/Tsuki11111/roxy-pipeline)
[![Status](https://img.shields.io/badge/status-local-green)]()
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)]()
[![FastAPI](https://img.shields.io/badge/FastAPI-framework-009688?logo=fastapi&logoColor=white)]()
[![SQLite](https://img.shields.io/badge/SQLite-local-003B57?logo=sqlite&logoColor=white)]()
[![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis&logoColor=white)]()
[![Remotion](https://img.shields.io/badge/Remotion-renderer-0B84F3)]()
[![LangGraph](https://img.shields.io/badge/LangGraph-AI%20subgraphs-1C3C3C)]()
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)]()

**本地单机 AI 科普视频工具**：从文章导入、AI 拆解润色、分镜，到逐句 TTS、Remotion 逐镜头渲染、ffmpeg 拼接的全自动流水线。默认 SQLite + 本地文件系统 + 单个 Redis，前端由 FastAPI 直接托管。

**定位**：个人自用、Windows 单机运行；洛琪希为《无职转生》角色，仅限非商业同人使用，遵守[需求文档第 11 章](docs/AI科普视频Agent系统需求分析文档.md)。
**当前阶段**：M1 渲染原型 + M1.1 API/DB + M1.2 队列/渲染 worker + 文章导入/文稿优化 Agent + M3 分镜 Agent + 资产持久化/复用 + Asset Agent + M4.1 逐句配音 + M4.2 句级对齐（字级可选） + M5.1 局部修改/续跑/发布包 + Web 控制台（含模型配置页与资产库导入/导出/删除） + 分镜时间线编辑器 + Remotion 逐镜头代码生成 Agent（唯一渲染器）+ M8 多风格视频 + 渲染时联网图片搜索 + Remotion 模板基础件与全片视觉规划（P1/P2）已跑通 + Remotion 画面质量四步优化（设计与排版组件、逐句时间轴、布局蓝图、确定性布局探针 P3，2026-12-20）+ Remotion 创意导演提示升级（拒绝 PPT 模板感、每镜 hero moment、原创视觉隐喻/装置与电影感构图，2026-12-20）+ 剪辑页背景音乐 BGM（多格式上传、轨道内移动/裁剪、音量、预览叠加与重渲染混音，2026-12-20）；质检模块已移除，渲染完成直接进入 READY，由用户自行质检；按主题自动生成脚本的功能已移除，下一步成本报表与监控。

<p align="center">
  <img src="docs/assets/showcase-promo.webp" alt="Roxy Pipeline 宣传图" width="100%" />
</p>

---

## 技术栈

| 层 | 选型 |
|---|---|
| 语言 | Python 3.12 |
| Web | FastAPI + Pydantic v2 + SQLAlchemy 2.0 + Alembic |
| 数据库 | SQLite —— 状态、脚本、镜头、节点、成本、审计 |
| 任务队列 | Redis 7 + Celery 5 —— 长任务、重试 |
| 缓存/锁 | Redis 7 —— 缓存、SSE 广播 |
| 文件存储 | 本地文件系统 —— `data/assets`、`output/` |
| AI 子图 | LangGraph —— 只做分镜 |
| 渲染 | Remotion（每镜头 LLM 生成 TSX，Docker 沙箱，唯一生产渲染器）+ ffmpeg |
| 文本模型 | 默认 DeepSeek `deepseek-flash`；模型配置页可切换火山方舟豆包 / 自定义 OpenAI 兼容 |
| TTS | 本地 IndexTTS2 zero-shot（Python 3.11 + torch 2.8 cu128，可选组件） |
| 图像生成 | 默认火山方舟 Seedream 5.0 Pro（背景/舞台/演示物件）；模型配置页可切换自定义 OpenAI 兼容图像服务 / Mock |
| 前端 | React + Vite + TypeScript + Ant Design；构建后由 FastAPI 托管 |
| 运行方式 | Windows 单机；Docker 仅用于 Redis 和 Remotion 沙箱 |
| 可观测 | structlog + Prometheus/Grafana + Sentry（后续） |

> 详细选型理由见 [架构选型方案](docs/AI科普视频Agent系统架构选型方案.md) 与 [ADR](docs/decisions-architecture.md)。
> 2026-11-01 起移除 PostgreSQL、RabbitMQ、MinIO 和 VM 部署路径，只保留本地单机运行时；旧方案仅存在于历史文档。

## 架构

```text
浏览器 ──HTTP──> FastAPI API（静态前端 + /api）
                          │
          ┌───────────────┼───────────────┐
          ▼               ▼               ▼
       SQLite           Redis         本地文件系统
   状态/元数据/审计   队列/缓存/广播   assets/output
                          │
    ┌─────────────┬───────┴───────┬─────────────┬─────────────┐
    ▼             ▼               ▼             ▼             ▼
workflow       agent           media         asset         render
状态机      LangGraph         TTS/对齐      Seedream    Remotion
重试/补偿   分镜              音频装配      素材候选      + ffmpeg
```

流水线：**文章导入 → AI 脚本/润色 → 分镜 → TTS → 对齐 → Remotion 逐镜头渲染 → 拼接 → 发布包**。

**四条边界：**

1. `episode.status` 是业务事实来源；LangGraph checkpoint 只是图运行状态。
2. 媒体任务（TTS、Chromium、ffmpeg）不进 LangGraph；由状态机 + Celery 调度。
3. 含文字的画面内容必须用 React/Remotion 代码渲染；Seedream 只做背景/舞台/演示物件。
4. 镜头是缓存和并行的最小单位；局部改一句只重跑受影响的镜头和拼接。

## 当前进度

| 阶段 | 状态 |
|---|---|
| 需求分析 v1.2 | ✅ 2026-10-26 |
| 架构选型 v1.3 + ADR-001～005 | ✅ 2026-10-26 |
| 仓库初始化 + 文档规范化 | ✅ 2026-10-26 |
| M1 渲染链路 + M1.1 API/DB | 🚧 渲染原型与 API/DB 骨架已跑通 |
| M1.2 队列/状态机/render worker | ✅ outbox + Celery `render.shot` 并行 + `render.concat`；Redis broker 验证 |
| 文章导入/文稿优化 Agent | ✅ DeepSeek 理解长文、拆章节问题、生成台词、润色；不再按主题自动生成脚本 |
| M3 分镜 Agent + 节奏规则 | ✅ `storyboard_graph` + 确定性节奏修复；半身反应镜头/章首滑入已接入，Seedream 素材按需生成 |
| M3.1 资产持久化/复用 | ✅ `asset` 表 + `data/assets` + `reuse_key`；生成前查重，生成后入库 |
| Asset Agent | ✅ 文本→无文字演示素材；优先 `reuse_key` 复用，缺失才调 Seedream |
| M4 源 TTS（IndexTTS2） | ✅ 本地 zero-shot 克隆 + 常驻服务；长文本 RTF 1.75 |
| M4.1 逐句配音 + 音轨 | ✅ `line_audio` + media 任务 + 句级对齐 + 真实音轨成片 |
| M4.2 对齐 | ✅ 默认句级，字幕整句显示；字级 wav2vec2 强制对齐可选 |
| M4.3 质检 | ❌ 已移除 | 2026-12-17 删除质检模块、`review` 表与 QC API；渲染完成直接 READY，由用户自行质检 |
| M5.1 局部修改/续跑/发布包 | ✅ 单句修订、镜头缓存、通用续跑、stale reconciler、本地发布包、时间戳输出目录 |
| Web 控制台 | ✅ 总览、视频期流程动作、脚本/分镜/音频/发布包、资产生成与审批、分镜时间线编辑器（含 BGM 音乐轨）、模型配置页 |
| 背景音乐（BGM） | ✅ 2026-12-20：剪辑页时间线新增 A2 音乐轨，支持 mp3/wav/m4a/aac/ogg/opus/flac/wma/aif/webm 等格式（非浏览器格式转 m4a）；轨道内拖动移动、左右裁剪、音量滑块、预览同步与「应用并重渲染」混入成片 |
| M6 Remotion 代码生成 Agent | ✅ 每镜头 DeepSeek 生成自由 TSX + Docker 沙箱校验/渲染 + 镜头级缓存；Playwright 已移除 |
| M8 视频风格 | ✅ 脚本确认后可选 16 种风格（Claude 暖纸 + mg-styles-15 的 15 种 MIT 风格）；风格列表多选、分镜组固定风格、按组局部重生成；已取消统一卡片设计，文字按各风格原生融入画面 |
| 渲染联网图片 | ✅ Remotion 生成前由镜头 Agent 自主调用 DeepSeek `deepseek_web_search` 搜索并下载网络图片，规范化后入库 `web_image`，通过 `staticFile` 渲染进镜头；搜索失败自动降级 |
| 系列与视频分离 | ✅ 2026-12-20：视频可独立存在；每个系列至少 1 个视频，视频页提供「添加到系列」，系列页管理/删除系列（删除保留视频，空系列自动清理） |
| Remotion 模板与视觉规划（P1/P2） | ✅ 2026-12-20：16 风格语义 tokens + motion/Glyph/shapes 基础件；新增 8 种构图模式配方；生成前一次全片视觉规划写入 `episode.visual_plan` 并注入逐镜生成（规划失败降级、风格切换复用、`GET /remotion` 返回 visual_plan） |
| Remotion 画面质量（P3） | ✅ 2026-12-20：`typography.tsx` 共享排版组件 + tokens/Stage/字号静态检查（禁裸 hex 与随意字号）；`line_timings` 逐句 `<Sequence>`；规划 `layout` 蓝图 + 逐句 `motion_beats`；8 份手工版黄金示例；沙箱 DOM 几何探针检查重叠/角色/字幕区/字号，按镜头打回重生（不引入 AI 视觉质检） |
| Remotion 创意导演提示 | ✅ 2026-12-20：规划/逐镜提示词、Skill 与 8 份构图模式统一强化——拒绝 PPT 模板感，每镜 hero moment、原创视觉隐喻/装置、戏剧性尺度/景深/动效，黄金示例只作质量下限；安全区/探针/tokens/字号/代码规模等硬约束不变 |
| M5.2 成本与监控 | ⏳ token/TTS 成本报表、告警与运维面板 |

## 界面预览

### 视频期详情与成片预览

<p align="center">
  <img src="docs/assets/showcase-episode-editor.webp" alt="Roxy Pipeline 视频期详情与成片预览" width="100%" />
</p>

### 多风格视频

<p align="center">
  <img src="docs/assets/showcase-styles.webp" alt="Roxy Pipeline 多风格视频选择" width="100%" />
</p>

### 镜头级 Agent 修改

<p align="center">
  <img src="docs/assets/showcase-agent-edit.webp" alt="Roxy Pipeline 镜头级 Agent 修改" width="100%" />
</p>

## 运行方式

- Windows 单机运行；配置模板为 `.env.example`，真实值只放本地 `.env`。
- 默认 SQLite + 本地文件系统 + 单个 Redis；Docker 只用于 Redis 和 Remotion 沙箱，不再提供 VM/Postgres/RabbitMQ/MinIO 部署路径。
- 后端所有服务地址只从 `Settings` / 环境变量读取，业务代码不写死地址。

## 快速开始

### 安装

```bash
git clone https://github.com/Tsuki11111/roxy-pipeline.git
cd roxy-pipeline
UV_DEFAULT_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple uv sync
uv run pytest -q
```

Remotion 沙箱镜像见下文「Remotion 渲染（默认）」；前端构建见「Web 控制台」。

### M1.1 API

本地默认 SQLite（`data/db/roxy.db`），不依赖 Docker 即可启动 API：

```bash
uv run alembic upgrade head
uv run uvicorn app.api.main:app --reload --port 8000
# http://127.0.0.1:8000/docs
```

`web/dist` 存在时，`http://127.0.0.1:8000` 会直接打开构建好的前端；开发热重载用 `npm run dev`（见 Web 控制台）。

### M1.2 队列渲染（需要 Redis）

```bash
docker compose -f compose.local.yml up -d
# .env 本地默认：
# DATABASE_URL=sqlite+aiosqlite:///./data/db/roxy.db
# REDIS_URL=redis://localhost:6380/0
# CELERY_BROKER_URL=redis://localhost:6380/0
uv run alembic upgrade head
uv run uvicorn app.api.main:app --reload --port 8000
```

另开终端启动 worker（渲染）和 beat；配音另起一个媒体 worker，TTS 并发固定为 1：

```bash
uv run celery -A app.workflow.celery_app worker -Q workflow,agent,render -l info -c 2
```

```bash
uv run celery -A app.workflow.celery_app worker -Q media -l info -c 1
```

> Windows 本机调试要加 `--pool=solo`（Celery prefork 在 Windows 不可用）；单机建议渲染并发 1。media worker 常驻 IndexTTS2 模型；默认句级对齐，开启 `ALIGN_LEVEL=char` 时才执行字级对齐，TTS 与字级对齐都必须单并发。

> 16GB 本机默认 `TTS_UNLOAD_AFTER_VOICE=true`：配音结束停掉常驻 TTS，对齐前再兜底 `/shutdown`；每镜头渲染、对齐、拼接结束都会回收内存，TTS 下次配音自动重启。

> 每个镜头独立按自己的起点初始化渲染器；角色从最近侧屏幕外 280ms 冲入，旧角色 80ms 模糊让位，只预加载本镜头素材。卡片与字幕换镜时直接切换，不再从透明淡入。

```bash
uv run celery -A app.workflow.celery_app beat -l info -s data/celerybeat-schedule
```

### 文稿导入与润色

不再按主题自动生成脚本；视频期通过「导入文稿」创建，或对已有空期调用导入接口：

```bash
curl -X POST http://localhost:8000/api/v1/episodes/<episode_id>/actions/import-script \
  -H "Content-Type: application/json" \
  -d '{"article":"完整文章正文...","optimize":true}'
```

查看/校验脚本：

```bash
curl http://localhost:8000/api/v1/episodes/<episode_id>/script
```

校验通过后可以先润色文稿：保持章节/句数不变，把整段口播改得更口语、增加生活例子，让洛琪希语气更丰富：

```bash
curl -X POST http://localhost:8000/api/v1/episodes/<episode_id>/actions/optimize-script \
  -H "Content-Type: application/json" \
  -d '{"apply":true}'
```

润色后必须重新通过同一套校验；不通过不会写回。确认脚本进入分镜阶段：

```bash
curl -X POST http://localhost:8000/api/v1/episodes/<episode_id>/actions/confirm-script
```

脚本由 `prompts/script/article.md` 和 DeepSeek `deepseek-flash` 生成，润色用 `prompts/script/optimize.md`；校验规则是单句 ≤50 字、章节顺序与覆盖、润色不得删减事实/数字/例子。脚本生成后由 AI 估算时长（`estimated_duration_s`），新建视频期不再要求填写目标时长。所有台词统一由洛琪希单人口播，不设旁白。

- 支持最多 30000 字；前端视频期页提供「导入文稿」按钮，可直接粘贴或上传 `.txt`/`.md`。
- 导入后保持 series 的章节标签顺序，生成问题式小标题和逐句台词。
- 自动跑脚本校验和可选润色；导入后进入 `SCRIPT_REVIEW`。校验不通过会标记 WARNING，`confirm-script` 仍会拦截，先修稿再确认。
- 视频期列表和详情页都有「取消」，运行中状态也可 `POST /api/v1/episodes/{id}/actions/cancel`；「删除」只清数据库记录和关联行，不动 `output/` 成片，运行中的期必须先取消再删。

### M3 分镜生成

确认脚本后，生成分镜：

```bash
curl -X POST http://localhost:8000/api/v1/episodes/<episode_id>/actions/generate-storyboard
```

查看分镜与节奏报告：

```bash
curl http://localhost:8000/api/v1/episodes/<episode_id>/storyboard
```

校验通过后确认分镜（进入 VOICING），再把 shot 表转成渲染 spec：

```bash
curl -X POST http://localhost:8000/api/v1/episodes/<episode_id>/actions/confirm-storyboard
```

```bash
curl -X POST http://localhost:8000/api/v1/episodes/<episode_id>/actions/build-render-spec
```

节奏规则是纯函数：连续 3 个同卡片、角色连续 5 个、章节末非 icon/pure_text、时长越界、台词覆盖不完整都会被确定性修复器拦住；一个镜头可覆盖 1–4 句连续台词，单镜 3–20 秒，章节台词 ≥4 句时必须至少合并一个多句镜头。`PATCH /api/v1/shots/{id}` 可手工改单个镜头。

### 资产入库与复用

把已有图片索引到数据库；`tmp/seedream_assets` 的背景/物件会复制到 `data/assets`，角色包在原目录索引：

```bash
uv run python scripts/tools/ingest_assets.py
```

查询可复用资产：

```bash
curl "http://localhost:8000/api/v1/assets?type=background&status=APPROVED"
```

生成新图时先给 `reuse_key`；命中 APPROVED 资产就不会调用 Seedream：

```bash
uv run python scripts/tools/generate_seedream_image.py --prompt "..." --out tmp/new_bg.png --asset-type background --reuse-key bg:paper:dark
```

新图默认以 `CANDIDATE` 入库，人工筛选后调用 `POST /api/v1/assets/{id}/approve` 才会被复用。所有新入库/索引的图片会复制到 `data/assets/<type>/`，路径记录在 `asset.path`，按 checksum 去重。

资产库管理接口：`DELETE /api/v1/assets/{id}`（删除记录；仅清理 `data/assets` 下无其他资产引用的文件）、`GET /api/v1/assets/{id}/download`（下载单张原图）、`POST /api/v1/assets/export`（`{"ids":[...]}` 返回含 `images/` 与 `manifest.json` 的 ZIP）、`POST /api/v1/assets/import`（请求体为导出 ZIP，按 `reuse_key` 跳过已存在项并返回导入/跳过/失败统计）。

### 文本生成演示素材 Agent

把一段科普文本交给 Asset Agent，它会规划无文字的 background/prop/icon/cover，先按 `reuse_key` 查已有资产，命中就复用，缺失才调用 Seedream 生成候选：

```bash
curl -X POST http://localhost:8000/api/v1/assets/generate \
  -H "Content-Type: application/json" \
  -d '{"text":"解释太阳光穿过三棱镜后为什么会出现七色光带","count":1}'
```

- 不生成角色立绘、动漫人物或带文字的信息卡片。
- 新图默认 `CANDIDATE`；`auto_approve=true` 时生成后直接 `APPROVED`（不做 AI 图片检查，由用户自行在资产库预览确认）。
- `IMAGE_PROVIDER=mock` 可本地跑通流程，不调用 Seedream。
- 按整期文稿生成时用 `POST /episodes/{id}/actions/generate-assets`：Agent 读取 `script_line` 的章节和台词，生成结果记录 `episode_id`，不是脱离文稿的自由生成。

### Windows 一键启动（本地极简模式）

双击仓库根目录的 `start-dev.bat`，或从 PowerShell 运行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/dev/start_all.ps1
```

脚本会启动 Docker（含本机 socket 清理）、单个 Redis 容器（AOF 持久化）、FastAPI、两个 Celery worker 和 beat；前端由 FastAPI 直接托管构建好的 `web/dist`，不再需要 Vite。默认使用 SQLite `data/db/roxy.db` 和本地文件系统 `data/assets`、`output/`，不启动 Postgres/RabbitMQ/MinIO；已运行的服务会跳过。

前端开发需要热重载时加 `-Dev`，会额外启动 Vite 到 5173：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/dev/start_all.ps1 -Dev
```

停止所有服务、关闭服务窗口并停止 Redis 容器，双击 `stop-dev.bat` 或运行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/dev/stop_all.ps1
```

启动脚本会在 `data/run/*.pid` 记录每个服务窗口，并在每次启动前自动关闭上次强杀后残留的空窗口；停止脚本按 PID 关掉整棵进程树，避免窗口越开越多。Redis 数据卷会保留，下次启动继续使用。只想停 API/worker、保留 Redis 时加 `-KeepRedis`：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/dev/stop_all.ps1 -KeepRedis
```

### Web 控制台

运行模式下直接打开 `http://127.0.0.1:8000`；开发模式（`-Dev`）使用 `http://127.0.0.1:5173`，Vite 把 `/api` 和 `/health` 代理到 `http://127.0.0.1:8000`。
- 页面：总览、视频期列表/详情、资产库、模型配置。
- 详情页 Tab 状态写入 URL 查询参数（`?tab=overview|script|style|storyboard|audio|editor|package`），刷新或分享链接后停留在当前 Tab。
- 详情页可直接导入/润色文稿、生成与确认分镜、配音、对齐、渲染、发布包和发布，运行中显示节点进度并支持取消；渲染中进度卡显示逐镜头实时进度：阶段（逐镜头渲染 / 拼接与混音 / 导出成片）、已完成/总镜头数、失败与缓存复用数，以及当前正在渲染的镜头号和台词（接口 `GET /api/v1/episodes/{id}` 的 `render_progress`，Redis 存储，`RENDER_PROGRESS_ENABLED=true`，不可用时自动降级）。
- 详情页「概览」显示 DeepSeek 缓存命中率仪表盘：本期/全站命中率、命中/未命中 tokens、最近 20 次调用明细，每 2 秒自动刷新（仅概览 Tab 激活时轮询）。指标由 `app/providers/llm_metrics.py` 写入 Redis，接口 `GET /api/v1/episodes/{id}/cache-metrics`，开关 `LLM_METRICS_ENABLED=true`；Redis 不可用时仅降级显示指标不可用，不影响 LLM 调用。
- 详情页「剪辑」tab 是分镜时间线编辑器：成片预览 + 深色剪辑软件风格时间线 + 视觉属性面板。时间线含走带控制（播放/暂停、上一镜/下一镜、首尾）、`HH:MM:SS:FF` 时间码、缩放与「适应」、时间刻度尺、V1 画面轨 / A1 台词轨、与预览同步的可拖动播放头；点击/拖动刻度或轨道空白 seek，点击片段选择镜头并跳到镜头起点；片段以台词作为标签，缩小时自动简化文字。属性面板可改画面文案、角色立绘/位置/高度/缩放/底部距离与贴图层；旧卡片时代的卡片类型、背景、动作、入场方向控件已移除（背景由当前风格决定）。保存后只重渲染受影响镜头。
- 详情页「风格」tab 在脚本确认后可从 16 种视频风格中多选，并为每个分镜组固定一种风格；同一视频可混用多种风格。加入/移出风格列表不会触发重渲染；修改分镜组风格后点击「保存并重渲染」才保存并只重生成受影响分镜组的 Remotion 代码、自动重渲染。
- 「镜头属性」顶部可直接写修改说明交给 Remotion Agent，只重生成当前镜头代码并自动重渲染。
- 模型配置页（CC Switch 风格）分「文本 / Remotion」「图像生成」两个 Tab，用供应商列表管理多套配置：每行显示名称、类型、Base URL、模型与 Key 掩码，支持「启用」「测试」「编辑」「复制」「删除」，右上角「添加供应商」弹窗配置（文本支持 DeepSeek 官方 / 火山方舟 / 自定义 OpenAI 兼容，图像支持 Seedream / 自定义 OpenAI 兼容 / Mock）。弹窗支持「测试连接」验证 API Key 与连通性，以及「获取模型列表」（调用 `{Base URL}/models`，可搜索选择并自动填入模型名）；列表行的测试按钮也可直接验证已保存配置。多套配置保存在 `data/model_profiles.json`，点击「启用」后写入本地 `.env` 并即时生效（API 与 worker 后续任务自动重新读取，无需重启）；API Key 只显示末四位掩码，编辑时留空保持原值；当前使用中的配置不可删除；联网图片搜索仅在文本启用 DeepSeek 时可用；TTS 固定本地 IndexTTS2 只读。接口：`GET /api/v1/model-config`、`POST/PUT/DELETE /api/v1/model-config/{llm|image}/profiles[/{id}]`、`POST .../{id}/activate`、`POST .../{id}/duplicate`、`POST /api/v1/model-config/{llm|image}/test`、`POST .../models`。
- 资产库支持按文稿生成素材、审批/拒绝、删除、单张导出，以及勾选/全部导出 ZIP（原图 + `manifest.json` 元数据）；页头「导入」可重新导入导出的 ZIP（按 `reuse_key` 跳过已存在项）；删除时只清理 `data/assets` 下无其他记录引用的文件，角色包等库外文件保留。表格展示缩略图，点击缩略图或「预览」可打开大图并查看类型、尺寸、来源、reuse_key、来源链接/许可、Prompt 与文件路径。
- 渲染时联网搜索到的网络图片以 `type=web_image`、`source=web_search`、`CANDIDATE` 状态出现在资产库；弹窗展示来源页面与许可信息，可在发布前审核/拒绝。
- 渲染完成后直接进入 READY，成片由用户在详情页自行预览/检查，再生成发布包或发布。
- 生产构建：`npm run build`，产物在 `web/dist/`。

### 分镜编辑器（视觉属性）

详情页「剪辑」tab：

- 上方是上一次成片预览；点时间线片段会选中镜头并把预览跳到对应时间点，播放时播放头同步移动；支持缩放/适应、时间码、走带控制与拖动播放头定位。
- 时间线为深色剪辑软件风格，含 V1 画面轨、A1 台词轨与 A2 音乐轨；片段以台词作为标签，时间线内全部使用直角。
- 背景音乐（A2 轨）：底部工具栏可上传/更换背景音乐（mp3/wav/m4a/aac/ogg/opus/flac/wma/aif/webm，≤50MB，浏览器不支持的格式自动转 m4a）、调音量（默认 0.3）、移除并确认；片段显示波形，可拖动移动位置，拖左右手柄裁剪起止（最短 300ms，不超出音乐与视频长度）；预览时背景音乐按时间线位置同步叠加（成片已混入相同 BGM 时不重复播放）；点「应用并重渲染」写入成片（首尾淡入淡出，与配音混音并限幅），成片状态显示「已混入成片 / 预览叠加」。相关 API：`POST/PUT/DELETE /api/v1/episodes/{id}/bgm`、`GET /api/v1/episodes/{id}/bgm/audio`。
- 属性面板可改画面文案、角色立绘/位置/高度/缩放/底部距离与贴图层；镜头时长由配音决定，只读。卡片类型、背景、动作、入场方向等旧卡片渲染器控件已移除；背景与文字承载方式由当前视频风格决定。
- **贴图层**：可上传 PNG/JPG/WebP，或输入描述让 DeepSeek 写 Seedream 提示词后在线生成候选；可调位置/宽度/底部距离/不透明度，白底素材选「白底融合」（multiply）。
- 「保存镜头」只写 `shot` 与缓存键；「保存并重渲染」会重建 `render_spec` 并投递渲染，未变化的镜头复用片段缓存。
- 预览基于上一次成片，重渲染完成后自动刷新视频。
- 相关 API：`GET /api/v1/episodes/{id}/video`、`POST /api/v1/episodes/{id}/actions/rerender`、`PATCH /api/v1/shots/{id}`（`card_text` / `overlay_*`）、`POST /api/v1/assets/upload`、`POST /api/v1/assets/image-prompt`、`POST /api/v1/assets/seedream`、`GET /api/v1/assets/file`。
- Seedream 生成的素材默认 `CANDIDATE`，可直接应用到镜头，后续在资产库审批；不可生成洛琪希等已有版权角色。

### Remotion 渲染（默认）

镜头画面只由 Remotion 渲染；`REMOTION_ONLY=true`，Playwright 已移除。

- 编辑器「Remotion 渲染」卡片点「生成 Remotion 代码」，或 `POST /api/v1/episodes/{id}/actions/generate-remotion`。
- 每个镜头单独调用一次 DeepSeek，生成自由 TSX；Python 负责 `Root.tsx`、时长、素材映射和 Composition 注册。
- 分镜可为镜头指定 `continuity_group` 与 `scene`（setting + entities）；同组共享背景和实体设定，codegen 按组串行，后一镜复用前一镜实体造型，实体节点必须带 `data-entity` 标记。
- 角色由 `Stage` 自动放到背景层，所有 SVG 图示、图形和文字始终在角色上方；角色不能遮挡图示/文字。
- 代码在 Docker 沙箱里 `tsc` + `remotion compositions` 校验，失败只带编译错误重试受影响镜头一次；覆盖复制模板前会清理已从模板删除的旧组件/脚本，生成失败镜头不会残留旧代码，校验错误未指向具体镜头时不会盲目重跑全部镜头。
- 全部镜头 READY 后 `remotion_meta.enabled=true`，后续 `POST /actions/rerender` 自动走 Remotion；新期在配音/对齐完成后会**自动排队 Remotion codegen 再渲染**（`REMOTION_AUTO_CODEGEN=true`），失败或未全部 READY 时标记失败、不渲染（不再有 Playwright 回退）。
- 生成过程中可在编辑器点「取消生成」，或调用 `POST /api/v1/episodes/{id}/actions/cancel-remotion`；已就绪的旧代码会保留。
- 渲染过程中详情页进度卡与剪辑页「Remotion 渲染」卡片显示逐镜头渲染进度（阶段、已完成/总镜头数、失败/缓存复用、当前镜头号与台词），数据来自 Redis `roxy:render:progress:<episode_id>`（`RENDER_PROGRESS_ENABLED=true`，不可用时自动降级）。
- 生成中编辑器「Remotion 渲染」卡片显示实时进度条：已完成/总镜头数、失败数、缓存复用数与当前阶段（生成镜头代码 / 写入结果 / Docker 沙箱校验）；进度存 Redis，`GET /api/v1/episodes/{id}/remotion` 在 `meta.progress` 返回（`REMOTION_PROGRESS_ENABLED=true`，不可用时自动降级）。
- 单镜头修改：`POST /api/v1/episodes/{id}/remotion/shots/{shot_id}/revise`，把当前 TSX 和修改说明交给 Agent，只重生成该镜头并在成功后自动重渲染；编辑器里的「提交修改并重渲染」用的就是这个接口。
- 渲染缓存键包含 renderer、Remotion 版本、镜像 digest、该镜头 code hash 和该镜头 style id，只失效受影响的镜头。
- **渲染时联网图片搜索**：每个镜头生成前，Agent 会调用 DeepSeek 服务端联网工具 `deepseek_web_search` 自主判断该镜头是否需要真实网络图片（实拍/历史图像/科学示意图等）；需要时联网搜索可下载的图片 URL，由宿主 Python 下载、校验并规范化（长边 ≤1600px）到 `data/assets/web_image/` 和 workdir `public/assets/`，同时入库为 `web_image` 候选资产（记录来源页、站点、许可、原图 URL），再作为 `web_images` 交给 Remotion Agent 用 `Img` + `staticFile` 放进画面。沙箱仍无网络，生成代码禁止引用任何外链；搜索/下载失败会自动降级，不影响生成。
- 联网搜索配置：`REMOTION_WEB_SEARCH_ENABLED=true`（关闭后完全走原有的纯代码生成）、`REMOTION_WEB_SEARCH_MAX_IMAGES=2`（每镜头最多几张）、`REMOTION_WEB_SEARCH_TIMEOUT_S=180`。已生成网络图片的镜头会把 `web_images.json` 存在 workdir，重跑时恢复文件并复用镜头缓存；修改镜头说明会重新询问是否替换图片。
- **创意导演提示（2026-12-20）**：`prompts/remotion/system.md`、`generate_shot.md`、`plan_system.md`、`plan_episode.md`、8 份 `patterns/*.md` 与 `SKILL.md` 统一要求拒绝 PPT 模板感，每镜设计 hero moment（原创视觉隐喻/装置、超尺度对比、景深与镜头运动、生长/变形/破裂/morph、聚光等），规划中的 `throughline`/`motifs`/`visual_concept` 与每句 `motion_beats` 要有具体戏剧动作，相邻镜头在构图/视角/尺度/动势上明显不同；黄金示例和模式骨架只是质量下限，不是照抄模板。所有安全区、24px 间距、不压角色、不重叠、92% 帧完整、tokens/字号白名单、≤7000 字符/180 行与固定依赖约束不变。提示词变化会使 `prompt_hash`/`plan_prompt_hash` 变化，旧 READY 镜头与缓存规划下次 codegen 重新生成。

### 视频风格（多选与分镜组固定）

- 脚本确认后，详情页「风格」Tab 可从 16 种风格中多选：默认 **Claude 暖纸** + 来自 [Vincentwei1021/mg-styles-15](https://github.com/Vincentwei1021/mg-styles-15) 的 15 种 MG 风格（MIT，含扁平矢量、线条动画、等轴 2.5D、3D 渲染质感、逐帧手绘·线条沸腾、拼贴剪贴、液态流动、形变动画、几何包豪斯、复古合成波、极光玻璃拟态、综艺花字、粗描边贴纸科普、像素风、赛博 HUD）。
- 每个分镜组固定一种风格；未单独指定的分组按所选风格顺序循环分配（风格列表增删时优先保留已有分组的生效风格）。同一分镜组的所有镜头共用该风格，不同分镜组可混用多种风格；风格只影响 Remotion 画面，不改脚本、分镜和配音。
- 相关 API：`GET /api/v1/styles`、`GET /api/v1/episodes/{id}/style`、`PUT /api/v1/episodes/{id}/style`（`{"style_ids": [...]}`，只更新风格列表，不触发重渲染）、`PUT /api/v1/episodes/{id}/style/group`（单组）、`PUT /api/v1/episodes/{id}/style/groups`（`{"group_styles": {...}}`，批量保存并触发受影响分镜组重生成与重渲染）。
- 风格指南在 `prompts/remotion/styles/*.md`；Python 生成 Root 时按镜头包 `<StyleProvider styleId={...}>`，`Stage` 自动切换风格背景。不再有统一卡片组件（`PaperCard` 已移除），文字由生成代码按当前风格指南原生融入画面（纸面墨字、几何色块、贴纸、霓虹、HUD、玻璃薄板等），不再是叠在画面上的独立卡片图层。加入/移出风格列表只改变可选范围；在分镜组下拉框修改后点击「保存并重渲染」，才会保存并只重新生成受影响分镜组的镜头、自动重渲染，其余镜头缓存复用。
- 风格预览图在 `web/public/styles/`：15 张 MG 缩略图来自 mg-styles-15（许可证与署名见该目录 `README.md` / `LICENSE-mg-styles-15.txt`），`claude-paper.svg` 为自制预览。

构建沙箱镜像（仓库根目录）：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/dev/build_remotion.ps1
```

- 脚本会构建镜像、清理本项目悬空镜像，并清理 7 天前的 Build Cache（支持时再限制到 2GB）；加 `-SkipCachePrune` 可跳过缓存裁剪。
- Docker 必须可用；镜像 tag 与 `REMOTION_IMAGE` 一致（默认 `roxy-remotion:4.0.539`）。
- 沙箱无网络、只读根文件系统、非 root、限制 CPU/内存/PID；生成代码只写 `tmp/remotion/<episode_id>/`，不进仓库。
- 运行容器带 `--init`、内存/swap 上限和限容 tmpfs；超时会主动删除容器，启动脚本会清理已退出的沙箱容器。
- 生成代码受 Skill 约束：单镜头 ≤7000 字符/180 行；不使用统一卡片组件，文字按当前风格指南原生融入画面、按需出现（纯演示镜头可不放文字）；`PaperCard`/`Card`/`Board`/`Label`/`Caption`/`TerminalCard` 会被生成检查拦截；文字/图形切换方式至少 3 种轮换，位移 ≥300px、缩放变化 ≥0.3、旋转 ≥5° 或 rotateY ≥45°（风格指南另有慢节奏要求时从其规定）。
- 背景与字幕：`Stage` 按镜头所属分镜组的 `StyleProvider` 渲染对应风格背景（默认 Claude 暖纸：纸纹 + 底部浅阴影 + 手绘星）；字幕始终为深色半透明底、白字圆角字幕条，生成代码不画字幕。
- 字体：模板与生成代码统一使用 `../theme` 导出的 `FONT_FAMILY` / `FONT_SERIF` / `FONT_MONO`（沙箱内对应 Noto Sans/Serif/Mono CJK SC），禁止自写字体栈；沙箱 fontconfig 强制通用族优先简体中文字形，避免回落到日文字形出现“复”“门”等错字。
- 有角色的镜头必须有动效：从屏幕外冲入、呼吸轻摆、至少一次手势/让位；静态 `<Character>` 会被生成检查拦下。
- 风格指南：每个镜头只按所属分镜组的风格指南（`prompts/remotion/styles/<id>.md`）配色/材质/线条/图形/动效；同组保持一致、跨组可混用；除所选风格自身的标志性视觉外，禁止与主题无关的赛博霓虹/故障/机器人装饰。
- 字幕由 Python 生成 Root 时统一叠加 `SubtitleTrack`，按句级时间轴显示；生成代码不画字幕。
- 改动 `infra/remotion/template/` 后需要重新构建镜像，沙箱才会使用新组件。
- Remotion 许可：个人/非商业项目免费；商用需另行获得 Remotion 授权。

### 成片输出

每次渲染完成，成片会复制到时间戳目录：

```text
output/20261029-185432_8c7ade6b/
├─ episode.mp4
└─ metadata.json
```

- `OUTPUT_ROOT=./output`，只写本地文件系统；默认每期保留最新 `OUTPUT_KEEP_VERSIONS=2` 个版本。
- 自动清理（每日）按目录树内最新文件时间判断 `tmp/remotion`（30 天）与 `tmp/renders`（7 天），避免模板旧时间戳导致新鲜工作目录被误删。
- `episode.output_path` 指向该目录，`episode.output_meta` 记录本地路径和导出时间。
- 没有对象存储副本；备份时同时保留 `data/db`、`data/assets`、`data/model_profiles.json` 和 `output/`。

### 模型校验

```bash
cp .env.example .env
# 在 .env 填入 DeepSeek / 火山方舟凭据
uv run python scripts/tools/check_llm.py --live
```

Celery/Redis worker 已在快速开始中给出启动命令；Web 控制台见上一节。

## 模型配置

| 用途 | 变量 | 当前状态 |
|---|---|---|
| 文本/代码主模型 | `LLM_PROVIDER=deepseek` + `DEEPSEEK_MODEL=deepseek-flash`（默认） | ✅ 可用；可在模型配置页切换 `ark` / `openai_compatible` |
| 文本备选/A-B | `LLM_PROVIDER=ark` + `ARK_MODEL_STRONG=doubao-seed-2-1-pro-260915` | ✅ 可用 |
| 自定义文本模型 | `LLM_PROVIDER=openai_compatible` + `CUSTOM_LLM_BASE_URL/MODEL/API_KEY` | ✅ OpenAI 兼容 `/chat/completions`，Key 可留空 |
| 图像素材 | `IMAGE_PROVIDER=ark` + `ARK_IMAGE_MODEL=doubao-seedream-5-0-pro-260628`（默认） | ✅ 可用（背景/舞台/演示物件）；可切换自定义 OpenAI 兼容图像服务 / `mock` |
| 视觉检查 | — | 质检模块已移除，成片与图片由用户自行检查 |
| TTS | `TTS_PROVIDER=indextts2` + `data/assets/voice/indextts2/` | ✅ 本地 IndexTTS2 zero-shot（不在模型配置页切换） |
| 对齐 | `ALIGN_LEVEL=sentence`（默认）/ `char` + `ALIGN_MODEL_DIR` | ✅ 默认句级；字级可选 |

- 点击「添加供应商」先弹出 CC Switch 风格选择器（搜索名称/网址 + 左侧分类：全部/模型厂商/第三方平台/本地部署/自定义，两列卡片带本地图标），点击预设后再进入详情并预填 Base URL 与模型名；预设目录在 `web/src/providerPresets.ts`（32 个文本、9 个图像），图标本地打包在 `web/public/provider-icons/`，缺图回退首字徽标；模型配置页使用适度圆角（6–10px，不做胶囊/大圆角）。
- 模型配置页（Web 侧栏「模型配置」，接口前缀 `/api/v1/model-config`）以供应商列表管理多套配置，保存到 `data/model_profiles.json`；点击「启用」时把该配置写入本地 `.env`，API 与 Celery worker 的后续任务按 `.env` 的 mtime 自动热加载，无需重启；API Key 只写不读回明文。`/test` 在 `/models` 不可用时对 LLM 退回 `max_tokens=1` 的最小对话请求验证连接；`/models` 读取 `{Base URL}/models` 并解析 `data[].id`。
- 非 DeepSeek 供应商走标准 OpenAI 兼容协议，不发送 DeepSeek 特有的 `thinking` 与 `response_format: json_object`；联网图片搜索 `deepseek_web_search` 仅在 `LLM_PROVIDER=deepseek` 时可用，其他供应商自动跳过。

- DeepSeek Base URL：`https://api.deepseek.com`
- 火山方舟 Base URL：`https://ark.cn-beijing.volces.com/api/v3`
- DeepSeek 提示词按「静态规则 → 单期上下文 → 风格指南 → 单镜头动态数据」组织以命中自动前缀缓存；Remotion Skill 只在系统提示注入一次，多分镜组并发生成前会先串行预热首个镜头；调用日志输出 `cache_hit_tokens` / `cache_miss_tokens` / `cache_hit_rate`。
- `deepseek-flash` 全局默认关闭思考模式：请求带 `thinking: {"type": "disabled"}`，不返回 `reasoning_content`，`completion_tokens` 不含思考过程；需要更强推理时在 `.env` 设 `DEEPSEEK_THINKING_ENABLED=true`。**Remotion 思考策略**：常规镜头 codegen 默认关闭思考（`REMOTION_THINKING_ENABLED=false`）；全片视觉规划开启一次思考（`REMOTION_PLAN_THINKING_ENABLED=true`、`REMOTION_PLAN_REASONING_EFFORT=high`，按 plan hash 缓存）；静态校验/布局探针失败或输出截断的镜头重试时升级为思考（`REMOTION_RETRY_THINKING_ENABLED=true`、`REMOTION_RETRY_REASONING_EFFORT=low`）；开启思考时 API 的 `max_tokens` 额外加 `REMOTION_THINKING_TOKEN_BUDGET=32768` 的思考预算，正文仍保有完整 `REMOTION_SHOT_MAX_TOKENS` / `REMOTION_PLAN_MAX_TOKENS` 额度。
- 校验脚本：[scripts/tools/check_llm.py](scripts/tools/check_llm.py)；Key 只在本地 `.env`，不会提交。

## 文档

| 文件 | 作用 |
|---|---|
| [HANDOFF.md](HANDOFF.md) | **状态层权威源** —— 当前进度、下一步、踩过的坑 |
| [CLAUDE.md](CLAUDE.md) | 给 AI 助手的项目约定与协作偏好 |
| [docs/AI科普视频Agent系统需求分析文档.md](docs/AI科普视频Agent系统需求分析文档.md) | 需求范围、验收标准、版权约束 |
| [docs/AI科普视频Agent系统架构选型方案.md](docs/AI科普视频Agent系统架构选型方案.md) | 技术选型、模块/服务拆分、渲染流水线、接口 |
| [docs/decisions-architecture.md](docs/decisions-architecture.md) | ADR：为什么这样选、代价是什么 |
| [.env.example](.env.example) | 环境变量模板；真实值填本地 `.env` |

> 本 README 是 [HANDOFF.md](HANDOFF.md) 的**精简报告**。两者内容允许重复；
> 当前状态如有出入，一律以 HANDOFF 为准。

## 说明

- 仓库**不包含**受版权保护的角色参考图、立绘、BGM 或未授权字体；洛琪希资产包由使用者本地提供并遵守非商业同人约束。
- 洛琪希等版权角色立绘由用户提供；Seedream 只做背景/舞台/演示物件，不能复刻洛琪希。
- 渲染时联网搜索到的图片只作为候选素材入库并记录来源/许可；公开发布前请自行确认图片许可、署名要求与水印情况（提示词已要求避开带水印图库预览图和未授权版权角色，但不能替代人工审核）。
- Seedream 实测会对洛琪希名称、参考图或高度相似特征触发版权过滤；不要尝试绕过。
- 公开仓库只保留文字规格和后续的原创占位素材（占位素材尚未创建）。
- 许可证待定；在选定前保留所有权利。
