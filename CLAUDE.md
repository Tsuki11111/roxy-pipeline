# 项目约定（Roxy Pipeline）

## 刚进到这个目录，先做这两件事

1. 读 **[README.md](README.md)** —— 项目是什么、当前阶段、技术栈、文档入口。
2. 读 **[HANDOFF.md](HANDOFF.md)** —— 现在做到哪、下一步做什么、踩过哪些坑。

**顺序不要颠倒**：README 给全局，HANDOFF 给当前落点。

需要需求细节时读 **[docs/AI科普视频Agent系统需求分析文档.md](docs/AI科普视频Agent系统需求分析文档.md)**；
需要选型理由时读 **[docs/AI科普视频Agent系统架构选型方案.md](docs/AI科普视频Agent系统架构选型方案.md)** 与
**[docs/decisions-architecture.md](docs/decisions-architecture.md)**。
**动代码之前**，先读架构方案里对应的模块、状态机、渲染流水线、接口章节，别重复造已有的设计。

---

## 项目定位

AI 科普视频自动生成 Agent 系统：文章导入 → AI 结构化脚本/润色 → 分镜 → 逐句 TTS/对齐 → Remotion 逐帧渲染 → ffmpeg 拼接（成片由用户自行质检）。

- **个人自用项目**；洛琪希为《无职转生》角色，仅限非商业同人使用，遵守需求文档第 11 章。
- **当前阶段**：M1 渲染原型 + M1.1 API/DB + M1.2 队列/渲染 worker + 文章导入/文稿优化 Agent + M3 分镜 Agent + 资产持久化/复用 + Asset Agent + M4.1 逐句配音 + M4.2 句级对齐（字级可选） + M5.1 局部修改/续跑/发布包 + Web 控制台 + 分镜时间线编辑器 + Remotion 逐镜头代码生成 Agent（唯一生产渲染器）+ M8 多风格视频（16 种可选风格、分镜组固定风格）+ 渲染时 DeepSeek 联网图片搜索已跑通；**质检模块与资产 AI 图片检查已移除（2026-12-17），渲染完成直接进入 `READY`，由用户自行质检**；**Remotion 统一卡片组件已移除（2026-12-17），画面文字按当前视频风格指南原生融入画面**；**概览页已加 DeepSeek 缓存命中率实时仪表盘（2026-12-17，Redis 统计本期/全站命中率与最近调用）**；**资产库已支持删除（保护 `data/assets` 外与共享文件）、导出（单张原图 / ZIP + `manifest.json`）与导入（导出 ZIP，按 `reuse_key` 跳过已存在，2026-12-18）**；**新增「模型配置」页（2026-12-18，可切换文本/Remotion 与图像供应商，配置写入本地 `.env` 并热加载）**；按主题自动生成脚本的功能已移除；**Remotion 模板基础件（P1）与全片视觉规划（P2）已接入（2026-12-20）**；**Remotion 画面质量四步优化（设计与排版组件/逐句时间轴/布局蓝图/确定性布局探针 P3）已接入（2026-12-20）**；**Remotion 创意导演提示升级（2026-12-20：拒绝 PPT 模板感、每镜 hero moment、原创视觉隐喻/装置与电影感构图，黄金示例只作质量下限，硬约束不变）已接入**；**剪辑页背景音乐 BGM 功能已接入（2026-12-20：多格式上传、A2 轨道内移动/裁剪、音量、预览同步与重渲染混音）**，下一步成本报表与监控。
- **GitHub**：<https://github.com/Tsuki11111/roxy-pipeline>（Public）。
- **仓库不包含**：`.env`、洛琪希参考图/立绘、`tmp/`、私有 character pack。

---

## 协作偏好

- **全程中文回复。**
- **改了代码或设计，主动同步文档，不要等被提醒。** 三份文档分工不同，按这个顺序改：
  1. **需求 / 架构 / 决策** —— 设计变了才改；需求看范围，架构看做法，ADR 记取舍。
  2. **[HANDOFF.md](HANDOFF.md)** —— 记当前状态、下一步、踩过的坑，是**状态层的权威源**。
  3. **[README.md](README.md)** —— 精简报告，内容一律以 HANDOFF 为准。
- **收到用户补充的新约束，立刻写进文档**，不要只留在对话里。
- **提交信息用 Conventional Commits，描述用中文**：`feat` / `fix` / `docs` / `refactor` / `test` / `chore` 等。
- **小改动不自动 commit/push**：小范围文档、提示词、清单调整留在工作区并口头说明；只有大功能、结构调整、里程碑或用户明确要求时才提交推送。
- **不擅自换技术栈**。见 README 技术栈表；有异议先讨论，再改文档。
- **先跑通再优化**；但状态机幂等、缓存键、渲染确定性这些地基不能省。
- **任何 Key / Token 只进本地 `.env`**；不要写进文档、代码、提交信息或聊天回复。
- **公开仓库**：不提交未授权的角色图、BGM、字体；默认用 placeholder 素材。
- **前端杜绝滥用圆角**：时间线、剪辑器、工具栏、片段等工具型 UI 用直角（`border-radius: 0`）；不要默认给卡片、按钮、片段套大圆角或胶囊形。**模型配置页例外**：按用户 2026-12-18 要求使用适度圆角（面板/卡片 8px、按钮/输入框 6px、弹窗 10px），不做胶囊或大圆角。
- **不删除 / 覆盖用户已有文件**；改动前先读。

---

## 硬约束

### 1. 技术栈已定

Python 3.12 + FastAPI + Pydantic v2 + SQLAlchemy 2.0 + SQLite + Redis/Celery + 本地文件系统 +
Remotion（Node 22，Docker 沙箱，唯一渲染器）+ ffmpeg + LangGraph（仅 AI 子图）；
前端 React + Vite + TypeScript + Ant Design。详见架构方案第 3 节。

**本地单机极简模式（唯一默认）**：SQLite `data/db/roxy.db` + 单 Redis 作 Celery broker + 本地文件系统（`data/assets`、`output/`）；前端由 FastAPI 托管 `web/dist`。Postgres/RabbitMQ/MinIO 和 VM 部署路径已移除。

### 2. LangGraph 边界

- LangGraph 只做 `storyboard_graph`；脚本来自文章导入与文稿优化，不再有按主题生成脚本的图。
- 媒体流水线（TTS、渲染、拼接）仍由 SQLite 状态机 + Celery 负责。
- `episode.status` 是业务事实来源；LangGraph checkpoint 不是。
- 图节点不直接跑 Chromium/ffmpeg/TTS。

### 3. 模型路由

- 文本/代码主模型：默认 DeepSeek `deepseek-flash`（当前 DeepSeek Key 只开放这个模型）；可通过 Web「模型配置」页（CC Switch 风格供应商列表）保存多套供应商配置并点击「启用」切换（`LLM_PROVIDER` = `deepseek` / `ark` / `openai_compatible`，对应 `DEEPSEEK_*` / `ARK_*` / `CUSTOM_LLM_*`）。点击「添加供应商」先弹选择器（搜索 + 分类 全部/模型厂商/第三方平台/本地部署/自定义，两列带本地图标卡片），目录在 `web/src/providerPresets.ts`（32 个文本、9 个图像预设），图标在 `web/public/provider-icons/`（simple-icons CC0-1.0 SVG + 官网 favicon，缺图回退首字徽标），点击预设后再进详情并预填。多套配置存 `data/model_profiles.json`（gitignore），启用时同步写入本地 `.env`；`get_settings()` 按 `.env` mtime 热加载，启用/编辑当前配置后 API 与 worker 后续任务即时生效。接口：`GET /api/v1/model-config`、`POST/PUT/DELETE /api/v1/model-config/{llm|image}/profiles[/{id}]`、`POST .../{id}/activate`、`POST .../{id}/duplicate`、`POST /api/v1/model-config/{llm|image}/test`（验证 Key/连接，LLM 在 `/models` 不可用时退回最小 chat ping）、`POST .../models`（读取 `{Base URL}/models` 返回模型列表）；API Key 只写不读回明文（只显示末四位掩码，编辑留空保持旧值），当前使用中的配置不可删除。DeepSeek 全局默认传 `thinking: {"type": "disabled"}` 关闭思考过程（`DEEPSEEK_THINKING_ENABLED=false`，设为 true 可恢复）。**Remotion 思考策略（2026-12-20）**：常规镜头 codegen 默认关闭思考（`REMOTION_THINKING_ENABLED=false`），全片视觉规划开启一次思考（`REMOTION_PLAN_THINKING_ENABLED=true`、`REMOTION_PLAN_REASONING_EFFORT=high`，结果按 plan hash 缓存），只有静态检查/布局探针失败或输出截断的镜头重试时才升级为思考（`REMOTION_RETRY_THINKING_ENABLED=true`、`REMOTION_RETRY_REASONING_EFFORT=low`）；开启思考时在正文 `max_tokens` 之外另加思考预算 `REMOTION_THINKING_TOKEN_BUDGET=32768`，避免思考 token 挤占正文输出额度（DeepSeek 文档仍将 reasoning_tokens 计入 completion_tokens，接口传参按正文+思考预算之和）。非 DeepSeek 供应商走标准 OpenAI 兼容 `{base_url}/chat/completions`，不发送 `thinking` / `response_format: json_object`，自定义 OpenAI 兼容服务 API Key 可留空。
- 豆包 Pro：作为可切换的备选供应商（`LLM_PROVIDER=ark`，模型 `ARK_MODEL_STRONG`），不阻塞主流程。
- 图像素材：默认火山方舟 Seedream 5.0 Pro（`IMAGE_PROVIDER=ark`）；模型配置页可切换 `openai_compatible`（`CUSTOM_IMAGE_*`，调用 `{base_url}/images/generations`，支持 url/b64_json）或 `mock`。生成候选后**人工筛选、固定资产化**；仅限原创角色/背景/装饰，洛琪希会被版权过滤，不能 AI 复刻。文本→素材规划由 `app/agents/asset/` 的 Asset Agent 用当前文本供应商 + `reuse_key` 复用，缺失才生成，Prompt 在 `prompts/asset/`。
- 质检：质检模块（规则 + DeepSeek 多模态视频质检）与资产 AI 图片检查已于 2026-12-17 移除，成片和素材由用户自行检查；不要再新增视觉质检模型或 `review` 表/QC 状态。
- Remotion 代码生成：`app/agents/remotion/` 使用当前文本供应商（默认 DeepSeek `deepseek-flash`），每镜头一次调用，Prompt 在 `prompts/remotion/`，Skill 在 `app/agents/remotion/skills/remotion_shot/SKILL.md`。
- 全片视觉规划（P2，2026-12-20）：生成镜头代码前先用当前文本模型做一次全片视觉规划（`app/agents/remotion/planner.py`，提示词 `prompts/remotion/plan_system.md` / `plan_episode.md`），结果写入 `episode.visual_plan` 与 `episode.visual_plan_hash`（迁移 `j5e6f7a8b9c0`）。规划只描述视觉主线 `throughline`、母题 `motifs`、章节 `sections` 和每镜 `pattern/visual_concept/must_show/motif_ids/text_policy`，不决定配色/材质；8 种构图模式配方在 `prompts/remotion/patterns/*.md`（目录 `app/agents/remotion/patterns.py`：隐喻场景、对比、流程管线、分层堆栈、大数字、时间线、解剖标注、分栏）。规划缓存 hash 覆盖剧集上下文、分镜文本/结构、规划提示词与模式文档、模型，不含风格；风格切换复用已有 plan。规划失败/校验失败重试一次后使用确定性 fallback，不阻塞生成。开关 `REMOTION_VISUAL_PLAN_ENABLED=true`、`REMOTION_PLAN_MAX_TOKENS=24576`；`GET /api/v1/episodes/{id}/remotion` 返回 `visual_plan`。
- Remotion 模板基础件（P1，2026-12-20）：`infra/remotion/template/src/components/StyleTheme.tsx` 为 16 种风格增加语义 `tokens`（`bg/surface/ink/inkSoft/line/accent/accent2/accent3/success/warning/danger/radius/borderWidth/shadow/fontDisplay/fontBody/fontMono`）；新增 `motion.ts`（`enterStyle`/`ip`/`sp`/`EASE_OUT`/`EASE_INOUT`）、`Glyph.tsx`（统一线性图标）、`shapes.tsx`（`Arrow`/`Connector`/`Rule`）。它们只是辅助基础件，不替代风格原生材质，不重新引入统一卡片。改动模板或提示词后必须重建镜像 `roxy-remotion:4.0.539`。
- 渲染联网图片：Remotion codegen 前由 `app/agents/remotion/web_images.py` 调用 DeepSeek 服务端工具 `deepseek_web_search`（Chat Completions，`response_format` 必须为 text，不能传 `json_object`）让 Agent 自主判断并搜索可下载的图片 URL；该能力仅 `LLM_PROVIDER=deepseek` 可用，其他供应商自动跳过。宿主 Python 负责下载（SSRF 校验、大小/格式/分辨率限制）、规范化到长边 ≤1600px，保存到 `data/assets/web_image/` 并入库为 `AssetType.WEB_IMAGE`（`source=web_search`、`status=CANDIDATE`、`reference=来源页`、`meta.license/image_url`），同时复制到 workdir `public/assets/` 和 `web_images.json` sidecar。镜头 payload 增加 `web_images` 与 `assets[kind=web_image]`，生成代码只能用 `Img` + `staticFile` 引用，禁止外链；搜索/下载失败自动降级。配置 `REMOTION_WEB_SEARCH_ENABLED` / `REMOTION_WEB_SEARCH_MAX_IMAGES` / `REMOTION_WEB_SEARCH_TIMEOUT_S`。网络图片为候选素材，发布前需人工确认许可/水印。
- **TTS：本地 IndexTTS2 zero-shot 声音克隆**（Python 3.11 独立环境 + 常驻 HTTP 服务），不使用付费云 TTS；参考音固定为 `data/assets/voice/indextts2/reference.wav`；模型配置页中 TTS 固定只读，不提供切换。
- **含文字的画面内容必须用代码渲染（React/Remotion），不得用图像生成模型**。
- **背景音乐（BGM）**：每期可选配 1 首 BGM，存 `episode.bgm`（`filename/path/mime/duration_ms/timeline_start_ms/source_in_ms/source_out_ms/volume`，默认音量 0.3），文件在 `data/assets/bgm/<episode_id>/`（gitignore）。支持 `.mp3/.wav/.m4a/.aac/.ogg/.oga/.opus/.flac/.wma/.aif/.aiff/.webm`（≤50MB，可解码且裁剪后 ≥300ms；`.aac/.wma/.aif/.aiff` 上传时转 `.m4a`）。剪辑页 A2 音乐轨支持拖动移动、左右手柄裁剪、音量与预览同步；「应用并重渲染」后由 ffmpeg `concat_and_mux` 按窗口混入成片（淡入淡出 + `amix` + `alimiter`）。`EpisodeSpec.bgm` 参与 `spec_hash`，但不进镜头 `shot_render_hash`（镜头缓存复用）。不做自动 ducking；BGM 仅限用户自有/授权素材，不得提交公开仓库。
- **脚本与配音统一为洛琪希单人口播**，不设旁白；`speaker` 字段仅为兼容旧数据保留，新导入统一写 `roxy`。脚本单句 ≤50 字，校验是硬闸口。
- **时长由 AI 估算**：新建视频期不填目标时长；脚本生成后 AI 输出 `estimated_duration_s`，Python 用字符数兜底。润色必须保留事实、数字、例子和限定条件，不得为简洁删减。
- **镜头分组**：一个镜头覆盖 1–4 句连续台词（`shot_line`），单镜 3–20 秒；详细讲解保持一个镜头，用子动画推进，不要每句生成一个动画。
- **视频风格**：脚本确认后可多选 16 种风格（默认 Claude 暖纸 + 来自 `mg-styles-15` 的 15 种 MG 风格，MIT；预览图与指南已同步）。一个视频可有多个风格；每个分镜组固定一种风格（`episode.style_ids` + `episode.group_styles`），同组所有镜头共用同一风格，不同组可混用。加入/移出风格列表（`PUT /style`）只更新可选范围、不触发重渲染；分镜组风格在前端草稿修改，点「保存并重渲染」（`PUT /style/groups`）才保存并只重生成受影响组。风格只影响 Remotion 画面，不改脚本/分镜/配音。
- **系列与视频分离**：每个视频可以不属于任何系列（`episode.series_id` 可空）；每个系列至少包含 1 个视频。创建系列必须传 `episode_ids`（至少 1 个）；视频页通过「添加到系列 / 更改系列」调用 `PATCH /api/v1/episodes/{id}` 设置或清空 `series_id`；删除系列只解除归属、保留视频；移出/切换/删除最后一个视频后自动清理空系列。无系列视频的脚本校验、分镜和渲染使用默认章节标签（`DEFAULT_SECTION_LABELS`）、默认角色包与 `v1` 模板、空水印。

### 3.1 Remotion 渲染边界

- **Remotion 是唯一渲染器**；Playwright 已移除，不再有回退路径。
- **新期自动 codegen**：配音/对齐完成后 `start_auto_render` 先排队 `remotion.generate`（`REMOTION_AUTO_CODEGEN=true`），成功后自动进入渲染；codegen 失败或未全部 READY 时标记失败，不回退到其他渲染器。不要只在编辑器手动点生成。生成中可调用 `POST /actions/cancel-remotion` 取消，已就绪的旧代码保留。
- **每镜头一个 Composition**：LLM 只生成 `src/shots/shot_<seq>.tsx`；Root、Composition ID、时长、尺寸、素材映射由 Python 生成，LLM 不得改。
- **多风格与文字融入**：Python 生成 Root 时为每个镜头包 `<StyleProvider styleId={...}>`（取自该镜头所属分镜组的固定风格）；`Stage` 通过 `useEpisodeStyle()` 切换背景与基础色，不再有统一卡片组件（`PaperCard` 已删除）。16 份风格指南在 `prompts/remotion/styles/*.md`，每份定义本风格的原生文字融入方式（纸面墨字、几何色块、贴纸、霓虹、HUD、玻璃薄板等）；生成代码按当前镜头的「当前视频风格指南」直接绘制文字与图形，不能套跨风格通用白色浮卡。缓存键包含每镜头 style id，`prompt_hash` 包含全部风格指南。
- **风格选择接口**：`GET /api/v1/styles`（16 种可选）；`GET /api/v1/episodes/{id}/style`（分镜组及生效风格）；`PUT /api/v1/episodes/{id}/style`（`{"style_ids": [...]}`，多选风格列表）；`PUT /api/v1/episodes/{id}/style/group`（`{"group_key": "...", "style_id": "..."}`，固定某分镜组风格）。脚本确认前 409；未显式指定的分组按风格列表顺序循环分配；已有 Remotion 代码时只重生成受影响分镜组的镜头并自动重渲染，其余镜头缓存复用。
- **镜头级 Agent 修改**：编辑器「镜头属性」提供修改说明输入框，`POST /episodes/{id}/remotion/shots/{shot_id}/revise` 把当前 TSX + 说明交给 Agent 只重生成该镜头，成功后自动重渲染。仍走同一套 Docker 校验、缓存键和 READY 闸口。
- **全片视觉规划与构图模式（P2）**：payload 注入共享的 `visual_plan`（主线 + 母题）、当前镜头的 `shot_plan`/`section_plan`/`neighbors`；提示词按「静态规则 → 剧集上下文 + 全片规划 → 风格指南 → 镜头数据 + 镜头方案 + 模式配方」排序以保持前缀缓存友好。`shot_plan.motif_ids` 对应元素必须带 `data-motif="<id>"`，缺失会被静态检查打回重试。单镜 `input_hash` 包含规划切片与模式 id；`prompt_hash()` 递归覆盖 `prompts/remotion/**/*.md`（含 `patterns/` 与规划提示词）及 Skill；规划切片未变且风格未变时镜头缓存复用，风格变化只重生成受影响镜头、不重算规划。
- **设计与排版系统（2026-12-20）**：模板新增 `infra/remotion/template/src/components/typography.tsx`（10 级 `TYPE_SCALE`、`Headline/BodyText/Kicker/Tag/IconBadge/ScenePanel/SafeContent`，`SafeContent` 按角色位置限定安全区并建立 860×780/1680 局部坐标）。静态检查强制 `<Stage>` + `useEpisodeStyle().tokens` + typography 组件，禁止裸 hex（仅 `#fff/#000`）、字面量 `fontFamily`、非白名单 `fontSize`（20/24/28/34/42/50/68/84/132/216）。16 份风格指南注明 hex 只是语义参考、代码用 tokens。
- **逐句时间轴（2026-12-20）**：镜头 payload 注入 `line_timings`（`start_frame/end_frame/duration_frames` 等，相对镜头）；≥2 句镜头必须使用 `<Sequence>`，按 `line_timings[i].start_frame` 编排逐句入场/切换。
- **布局蓝图与黄金示例（2026-12-20）**：规划 `ShotPlan` 增加 `layout{primary, secondary, annotation, text_hierarchy}` 与逐句 `motion_beats{line, action, transition}`，校验覆盖 `1..line_count` 每句；8 份构图模式文档改为手工版级别黄金示例。
- **创意导演提示（2026-12-20）**：`prompts/remotion/`（system/generate_shot/plan_system/plan_episode 与 8 份 patterns）及 `SKILL.md` 要求拒绝 PPT 模板感，每镜有 hero moment（原创视觉隐喻/装置、超尺度对比、景深与镜头运动、生长/变形/破裂/morph、聚光等），规划 `throughline/motifs/visual_concept` 必须具体且有戏剧动作，相邻镜头构图/视角/尺度/动势明显不同；黄金示例与模式骨架只是质量下限不是模板。所有静态检查、探针、安全区、tokens/字号白名单、≤7000 字符/180 行与不新增事实约束不变。提示词改动会使 `prompt_hash`/`plan_prompt_hash` 变化，旧 READY 镜头与缓存规划下次 codegen 重新生成。
- **确定性布局探针（P3，2026-12-20）**：`infra/remotion/template/scripts/probe.mjs` 在沙箱内 `renderStill` 渲染关键帧（默认 `REMOTION_PROBE_FRAMES=0.92`），采集 DOM 几何检查文字重叠、压角色、越界、底部字幕区、字号过小、字体回退、元素过少/占位过小；失败按 `[probe] shot_XXXX` 定位镜头并带指导重生，最多 3 轮校验/探针，仅失败镜头 FAILED（其余可 READY/partial）。开关 `REMOTION_LAYOUT_PROBE_ENABLED`、`REMOTION_PROBE_FRAMES`、`REMOTION_PROBE_TIMEOUT_S`。这是确定性 DOM/几何检查，不是 AI 视觉质检；测试默认关闭探针。
- **视觉连续性**：分镜输出 `continuity_group` 与 `scene`（setting + entities）；同组共享背景和实体设定，codegen 按组串行，后一镜复用前一镜实体造型；实体节点必须带 `data-entity="<id>"`，缺失会重试并失败。
- **角色层级**：`Stage` 用 `isolation:isolate` 建立独立层叠上下文；`Character` 固定 `zIndex:-1`，所有 SVG 图示/图形/文字都在角色上方。生成代码不得把 Character 包进动画/变换容器，角色 zIndex ≤5；文字/图示不得被角色或装饰遮挡。
- 生成代码只能在 **Docker 沙箱**执行（`--network none --read-only --user 10001 --cpus 2 -m 3g --pids-limit 256`），禁止在宿主机直接 `npm run`。
- 生成代码只写 `tmp/remotion/<episode_id>/`，不进主仓库；固定依赖宇宙（react/remotion/@remotion/*/模板组件），不得新增 npm 依赖、外链或 Node 内置模块。
- 全部镜头代码 READY 才启用 Remotion；单镜头失败即失败，不切换渲染器。缓存键必须包含 renderer、Remotion 版本、镜像 digest、该镜头 code hash 和该镜头 style id；codegen 的 `input_hash` 同时包含注入后的 `web_images`/素材与风格元数据。
- Remotion 输出必须经 ffmpeg 归一化为 1920×1080/25fps/H.264/yuv420p，帧数与时间线一致，保证 `-c copy` 拼接。
- 生成质量约束：单镜头代码 ≤7000 字符/180 行；浅底深字、白字必须有深色实底；有 `character` 必须出现 Roxy；禁止随机/时间/CSS 动画。
- 布局与文字约束：Remotion 不做关键词标签；不再使用统一卡片组件或 `card_style` 排期，文字按当前视频风格指南原生融入画面（风格原生材质/排版，与图形、背景同一视觉层），按需出现，纯演示镜头可不放文字。文字/图形切换位移 ≥300px、缩放变化 ≥0.3、旋转 ≥5° 或 rotateY ≥45°（风格指南另有慢节奏要求时从其规定）。
- 角色动效：有 `character` 的镜头必须有入场（offsetX ±400–600、opacity 0→1、scale 0.94→1、rotate ±2°）、呼吸轻摆和至少一次手势/让位；禁止只有 `src/side/height` 的静态 `<Character>`，生成服务会检查并重试。
- 背景与字幕：`Stage` 按当前 `StyleProvider` 渲染对应风格背景（默认 Claude 暖纸：纸纹 + 底部浅阴影 + 手绘星；其余 15 种风格用各自背景装饰），不要再用旧纸纹/木地板资产；`SubtitleTrack` 保持深色半透明底 + 白字圆角字幕条。
- 风格约束：按每个镜头所属分镜组的风格指南（`prompts/remotion/styles/<id>.md`）执行配色/材质/线条/图形/动效；同一分镜组内保持统一，不同分镜组可混用所选风格；除所选风格自身的标志性视觉外，禁止与内容无关的赛博霓虹、故障扫描线、机器人装饰。
- 字幕：由 Python 生成 Root 时统一叠加 `SubtitleTrack`（句级 chunks、镜头内相对时间），生成代码不画字幕；字幕层变化要提升 `renderer_version` 失效镜头缓存。
- 画面长段文本由生成代码直接按当前风格绘制（JSX/SVG 文字 + 该风格的材质/排版），Python 只叠加底部字幕；文本长度和分段由模型决定，优先直接用 `narration`/`card.text` 的长段，不得扩写原文。`PaperCard`/`TerminalCard`/`Card`/`Label`/`Caption`/`Board` 禁止用于新镜头（生成服务会拦截）。
- 字体：模板与生成代码的 `fontFamily` 只能用从 `../theme` 导入的 `FONT_FAMILY`（无衬线）、`FONT_SERIF`（衬线）或 `FONT_MONO`（等宽/像素感），禁止自写 `"Noto Sans SC"`、`system-ui` 等字体栈。镜像内 `infra/remotion/fonts.conf` 强制通用字族优先简体中文字形（Noto CJK SC），避免回落到日文字形出现“复”“门”等错字；改模板或字体配置后必须重建镜像。
- 改动 `infra/remotion/template/` 后必须重建镜像，否则沙箱仍用旧组件。
- 许可：个人/非商业免费；商用需 Remotion 授权，本项目保持个人非商业。镜像 `roxy-remotion:4.0.539` 由 `infra/remotion/Dockerfile` 构建。

### 4. 密钥与素材

- `.env` 已在 `.gitignore`；仓库只提交 `.env.example`。
- **资产分工**：洛琪希等版权角色立绘由用户用 ChatGPT/豆包/自绘提供；背景、舞台层、演示物件由 Seedream 生成；含文字画面用 React/Remotion 代码渲染。
- **素材生成**：角色立绘由用户提供；背景/舞台/演示物件可通过 `scripts/tools/generate_seedream_image.py` 或 Asset Agent 按文稿生成候选，人工 approve 后复用。
- `docs/assets/roxy_reference.webp` 已 gitignore，不随公开仓库分发。
- `character_packs/*` 默认忽略，只允许 `character_packs/placeholder/`。
- **图片资产必须可复用、持久化**：所有图像先查 `asset` 表的 `reuse_key`；已入库且 `APPROVED` 的资产直接复用，不重复生成。新生成的背景/物件必须复制到 `data/assets` 并记录 checksum、prompt、model、seed；角色包在原目录索引。禁止每期重新生成。
- **音色克隆数据合规**：IndexTTS2 / 声音克隆只能用用户本人声音或用户持有明确书面授权的声音；禁止用动画原声、声优本人音频克隆或生成新台词。参考音与音色模型放 `data/assets/voice/`（gitignore），不提交公开仓库；`series.voice_profile` 固定 provider、模型、参考音等参数。
- AI 生成图带可见水印（如“豆包 AI 生成”）时不得直接入成片；先确认服务条款，允许再用脚本排除/遮罩。
- `tmp/`、`data/` 忽略；生成的样片/帧不要提交。

### 5. 运行环境

- 开发机：Windows 11 + Git Bash；Python 可用；Docker Desktop 已可用。本地默认 `compose.local.yml` 只起 Redis；Docker 仅用于 Redis 和 Remotion 沙箱。
- **Remotion 沙箱**：需要 Docker；优先用 `scripts/dev/build_remotion.ps1` 构建镜像（构建后清理悬空镜像和 7 天前 Build Cache），tag 与 `REMOTION_IMAGE` 一致（默认 `roxy-remotion:4.0.539`）。沙箱容器带 `--init`、内存/swap 上限和限容 tmpfs，超时会主动删除；生成代码在 `tmp/remotion/`；镜像 digest + 版本进入镜头缓存键。Windows Git Bash 挂载路径需 `MSYS_NO_PATHCONV=1`。
- **IndexTTS2 独立环境**：主项目 Python 3.12；IndexTTS2 固定在 `data/tools/indextts-venv`（Python 3.11 + torch 2.8 cu128），由 `scripts/runtime/indextts_server.py` 常驻 `127.0.0.1:8765`；模型在 `data/assets/voice/indextts2/`（gitignore）。8GB 显存下用 fp16，并把 Wav2Vec2-BERT 放 CPU 做一次性音色编码。TTS 是可选组件，未安装时跳过配音。
- **对齐**：默认句级对齐（`ALIGN_LEVEL=sentence`），配音本身产出每句起止时间，字幕整句显示，不加载对齐模型。字级对齐为可选（`ALIGN_LEVEL=char`）：同一 Python 3.11 环境运行 `scripts/runtime/align_words.py`，中文模型在 `data/assets/voice/align/wav2vec2-chinese/`；`align.episode` 与 `voice.episode` 都在 media 队列，TTS 并发固定 1。
- **内存自动回收**：配音结束停掉 IndexTTS2（`TTS_UNLOAD_AFTER_VOICE=true`），对齐前再兜底 `/shutdown`（`ALIGN_STOP_TTS=true`）；每个镜头渲染后、对齐/拼接结束都调用 `release_memory()`。TTS 下次配音自动重启。16GB 本机不要关闭这些行为。
- **最终视频输出**：渲染完成后写到 `output/YYYYMMDD-HHMMSS_<episode_id8>/episode.mp4`，同目录写 `metadata.json`；`episode.output_path` 指向该文件，只写本地文件系统。
- **单机资源**：数据目录为 `data/`、`output/`、`tmp/`；它们都在 gitignore 中，升级/重装前手动备份。`workflow.cleanup` 每日清理过期 `tmp/remotion`（30 天）、`tmp/renders`（7 天）；成片默认保留最新 `OUTPUT_KEEP_VERSIONS=2` 版。`output/` 当前版本、`data/assets`、`data/tools` 不自动删除。
- **后端禁止写死服务地址**：数据库、Redis、API 地址全部从环境变量 / `Settings` 读取；业务模块不出现 `localhost` 或容器名。地址只出现在 `.env` 和 compose 的环境变量里。
- 磁盘建议：程序 + 依赖约 5GB；TTS 模型/venv 约 16GB；生成产物另计，建议至少预留 30GB。
- 端口：API 8000、Vite 5173、Redis 6380；Remotion 沙箱只在 Docker 内部运行。

---

## 文档权威

| 文档 | 作用 |
|---|---|
| [docs/AI科普视频Agent系统需求分析文档.md](docs/AI科普视频Agent系统需求分析文档.md) | 需求范围、验收标准、版权约束 |
| [docs/AI科普视频Agent系统架构选型方案.md](docs/AI科普视频Agent系统架构选型方案.md) | 技术选型、模块/服务拆分、渲染与接口设计 |
| [docs/decisions-architecture.md](docs/decisions-architecture.md) | ADR：为什么这样选、代价是什么 |
| [HANDOFF.md](HANDOFF.md) | 当前状态、下一步、坑 |
| [README.md](README.md) | 精简报告 |

**冲突时**：范围看需求，设计看架构，状态看 HANDOFF。
