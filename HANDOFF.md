# HANDOFF · Roxy Pipeline

> **读者**：下一个接手本项目的 Claude 会话
> **性质**：本项目**状态层的权威源** —— 做到哪、下一步做什么、踩过哪些坑。
> [README.md](README.md) 是它的**精简报告**（内容以本文为准，两者允许重复）；
> 需求、架构与选型理由见 [docs/](docs/)。
>
> **改动本项目时**：先改需求/架构/决策（设计变了才改），再改本文，最后同步 README。

---

## 0. 先读这些（按顺序）

1. **[README.md](README.md)** —— 项目是什么、当前阶段、技术栈、文档入口。**先读它。**
2. **本文件** —— 现在做到哪、下一步做什么、哪里有坑。
3. **[docs/AI科普视频Agent系统需求分析文档.md](docs/AI科普视频Agent系统需求分析文档.md)** —— 需求范围、验收标准、版权约束。
4. **[docs/AI科普视频Agent系统架构选型方案.md](docs/AI科普视频Agent系统架构选型方案.md)** —— 技术选型、模块/服务拆分、状态机、渲染流水线、接口。
5. **[docs/decisions-architecture.md](docs/decisions-architecture.md)** —— ADR：为什么这样选、代价是什么。

**动代码之前**，至少读架构方案的第 5（模块）、6（服务拆分）、9（状态机）、10（渲染）、11（AI 层）、12（接口）节。

---

## 1. 当前状态一句话

**M1 渲染原型 + M1.1 API/DB + M1.2 队列/渲染 worker + 文章导入/文稿优化 Agent + M3 分镜 Agent + 资产复用/持久化 + M4.1 逐句配音 + M4.2 句级对齐（字级可选） + M5.1 局部修改/续跑/发布包 + Web 控制台 + 分镜时间线编辑器 + Remotion 逐镜头代码生成 Agent（唯一生产渲染器）+ 真实音轨成片 + 背景音乐（BGM）已跑通（2026-12-20）；质检模块已移除，成片由用户自行质检；按主题自动生成脚本已移除。**

- **Remotion 创意导演提示升级（2026-12-20，当前有效）**：按用户反馈“当前画面太中规中矩”，在不放松任何硬约束的前提下强化想象力、独特构图与视觉冲击力。① `prompts/remotion/system.md` 新增“创意与惊艳感是同等重要目标”：拒绝合规 PPT、居中标题+方框+箭头、均匀网格、通用卡片与千篇一律淡入；要求每镜有让人记住的 **hero moment**（原创视觉隐喻/装置、戏剧性尺度对比、前后景深与光感、夸张透视/斜角、生长/变形/破裂/折叠、镜头推拉/穿越、聚光阴影、动态图表变身/连续 morph），用 SVG path/clipPath/mask/tokens 渐变/纹理/阵列自绘有性格的主体，善用不对称、对角线、疏密虚实与负空间，先做透 1–2 个最强焦点。② `generate_shot.md` 新增“创意与视觉冲击力”段，明确黄金示例与构图模式只是质量下限和结构参考、不是照抄模板；每个镜头按本句台词专门设计，相邻镜头在主体造型/视角/尺度/动势上明显不同；大创意需用可复用函数/数组压缩进 ≤7000 字符/180 行。③ `plan_system.md` 新增“创意导演原则”：`throughline` 要提出有画面感的原创视觉世界/装置而非泛泛口号；`motifs` 设计独特可拟人化/可操作的原创物件（非默认圆点/箭头/齿轮/卡片）；`visual_concept` 必须包含出人意料的视觉隐喻/场景、英雄主体/装置及尺寸位置动作、与台词概念的对应、具体戏剧性变化，并写入 hero moment；相邻镜头构图/视角/尺度/动势必须交替；模式服务创意但仍守安全区/不重叠/文字层级/不编造事实。`plan_episode.md` 同步告知规划模型把整期当知识短片导演、layout_skeleton 只是参考。④ 8 份 `prompts/remotion/patterns/*.md` 各加一条模式专属“创意提示”（如 metaphor-scene 做微缩世界/物理装置、comparison 做两个视觉世界/天平/撕裂而非双表格、pipeline 做传送带/工厂/管道而非方框箭头、layered-stack 做等轴剖面/爆炸图、big-number 把数字做成物理装置并配尺度对比、timeline-journey 做蜿蜒路径与地标、anatomy-callout 做剖面/爆炸图/透明机械、split-panel 做舞台切片/镜面撕裂与 mini hero）。⑤ `SKILL.md` 新增“创意与视觉冲击力（与硬约束同等重要）”段并与硬约束并列说明。所有安全区/24px 间距/不压角色/不重叠/92% 帧完整/tokens 配色/字号白名单/≤7000 字符/180 行/固定依赖/不新增事实全部不变。提示词改动会改变 `prompt_hash()` 与 `plan_prompt_hash()`：旧 READY 镜头与已缓存 `visual_plan` 下次 codegen 会按新提示重算；这是预期缓存失效。验证：`PYTHONIOENCODING=utf-8 uv run pytest -q` 208 passed。当前改动留在工作区，未提交。
- **剪辑页背景音乐 BGM（2026-12-20，当前有效）**：编辑器时间线新增 A2「音乐」轨道，支持上传、在轨道内移动/裁剪、调音量、预览叠加与重渲染混入成片。数据层 `episode.bgm` JSON（迁移 `k6f7a8b9c0d1_episode_bgm.py`，down_revision `j5e6f7a8b9c0`，已应用到本地 SQLite），字段 `filename/path/mime/duration_ms/timeline_start_ms/source_in_ms/source_out_ms/volume`（默认音量 0.3，范围 0–1）。文件存 `data/assets/bgm/<episode_id>/<uuid>.<ext>`（gitignore），支持 `.mp3/.wav/.m4a/.aac/.ogg/.oga/.opus/.flac/.wma/.aif/.aiff/.webm`，上限 50MB、裁剪后至少 300ms；浏览器不能直接播放的格式（`.aac/.wma/.aif/.aiff`）上传时用 ffmpeg 转成 `.m4a`（AAC 192k + faststart），文件名保留原名并记录实际 `path/mime`。时长用 ffmpeg 解码（`-progress pipe:1`）探测并校验文件可解码。API：`POST /api/v1/episodes/{id}/bgm`（base64 JSON `{filename,data_base64}`，201，默认从音乐开头裁到视频总时长）、`PUT /api/v1/episodes/{id}/bgm`（`{timeline_start_ms,source_in_ms,source_out_ms,volume}`，校验窗口不得超出音频长度与视频总时长、区间 ≥300ms）、`DELETE /api/v1/episodes/{id}/bgm`（204，清理托管文件）、`GET /api/v1/episodes/{id}/bgm/audio`（音频流试听/波形/预览，`Cache-Control: no-store`）；渲染中（有 `current_node`）返回 409，仅 READY/PUBLISHED 或空闲可编辑。前端 `ShotTimeline` 增加 A2 轨（直角设计）与 `BgmWaveform`（Web Audio 解码画峰值波形，解码失败显示占位纹理）：片段可拖动移动（改 `timeline_start_ms`）、左右手柄裁剪（左手柄同时改 `timeline_start_ms` 与 `source_in_ms`，右手柄改 `source_out_ms`），未拖动不提交；底部工具栏提供上传/更换、音量滑块、移除确认与「应用并重渲染」。预览用隐藏 `<audio>` 与成片视频按 `timeline_start + (t - source_in)` 对齐并校正漂移；若当前 `render_spec.bgm` 与 `episode.bgm` 完全一致且状态 READY/PUBLISHED 则视为已混入成片（`bgmBaked`），预览不再叠加避免重复。渲染：`EpisodeSpec.bgm`（`BgmSpec`）参与 `spec_hash`，重渲染生成新 NodeRun，但镜头 `shot_render_hash` 不含 BGM，逐镜头缓存复用；`concat_and_mux` 用 ffmpeg `filter_complex` 对 BGM 按有效窗口裁切、`aresample/aformat` 统一 48kHz 立体声、`adelay` 延迟到时间线位置、`volume` 调音量、`afade` 首尾淡入淡出（`min(0.8s, clip/4)` / `min(1.5s, clip/3)`），与配音 `amix(duration=first:normalize=0)` 后经 `alimiter=limit=0.98` 防削波；无配音时用 `anullsrc` 占位；BGM 文件缺失抛 `FileNotFoundError`；已混入成片后若再次改动 BGM 显示「应用并重渲染」。删除期次时清理托管 BGM 文件。当前不做按人声自动 ducking，只有固定音量混音。测试 `tests/test_episode_bgm.py`（7 项）与浏览器/成片频谱实测均通过；未提交。
- **Remotion 思考策略调整（2026-12-20，当前有效）**：解决单镜头开思考容易撞 `max_tokens` 的问题，把推理集中到全片视觉规划一次调用，常规镜头不输出思考 token。① `app/providers/llm.py` 新增基于 `contextvars` 的 `llm_thinking_override(enabled, reasoning_effort)`，只在单次调用上下文生效，避免并发镜头共享 LLM 实例时互相覆盖；`DeepSeekClient._thinking_param()` 优先取该覆盖；日志增加 `reasoning_tokens`。② 配置：常规 codegen `REMOTION_THINKING_ENABLED=false`（默认）、`REMOTION_REASONING_EFFORT=low`；失败/截断重试升级 `REMOTION_RETRY_THINKING_ENABLED=true`、`REMOTION_RETRY_REASONING_EFFORT=low`；全片规划 `REMOTION_PLAN_THINKING_ENABLED=true`、`REMOTION_PLAN_REASONING_EFFORT=high`（每期一次，按 `visual_plan_hash` 缓存）；`REMOTION_THINKING_TOKEN_BUDGET=32768` 为开启思考时附加在正文 `max_tokens` 之上的独立思考预算，保证正文仍保有完整的 `REMOTION_SHOT_MAX_TOKENS`/`REMOTION_PLAN_MAX_TOKENS` 额度（DeepSeek 官方文档把 reasoning_tokens 计入 completion_tokens，故实际传 `max_tokens = 正文 + 思考预算`，只有 DeepSeek 且开启思考时生效）。③ `generate_remotion_code`：规划调用包在思考上下文；`_generate_with_retry` 第 1 次尝试默认非思考，第 2/3 次因校验/截断重试时切换思考；连续性修复、编译失败/布局探针打回的 `regenerate_payload` 一律以 `thinking_retry=True` 走思考重试；`_generate_one` 支持传入本次 `max_tokens`。④ 测试：`tests/test_llm_json.py`（调用级覆盖上下文）、`tests/test_remotion_agent.py`（默认关思考、截断重试升级思考且正文/思考预算分开）、`tests/test_remotion_planner.py`（规划思考 high、常规镜头非思考）均已覆盖。未提交。
- **风格列表与分镜组风格保存分离（2026-12-20，当前有效）**：按用户要求，`PUT /api/v1/episodes/{id}/style`（加入/移出风格列表）只更新 `style_ids` 与 `group_styles`，**不再触发** Remotion 重生成/重渲染；列表非空时会保留现有分组生效风格，避免增删可选风格悄悄改掉分镜组分配（旧列表为空时按新列表循环分配）。前端「风格」Tab 的分镜组下拉框改为本地草稿：修改后不发请求、不重渲染，只有点击「保存并重渲染」才调用新接口 `PUT /api/v1/episodes/{id}/style/groups`（`{"group_styles": {group_key: style_id}}`，一次提交所有分组）；后端以 `remotion_meta.group_styles`（上次生成时的生效映射）为基线，所有生效风格变化的分镜组 `shot_ids` 合并后只调用一次 `start_remotion_codegen(auto_render=True)`；已有代码但状态不支持自动生成时标记 `remotion_meta.status=stale`；无变化不生成任务。原单组接口 `PUT /style/group` 保留并复用同一逻辑。前端同时显示「有未保存的分镜组风格修改」，未保存时按钮禁用；旧列表为空时新增首个风格导致显示风格与上次生成不一致，也会启用「保存并重渲染」。相关测试 `tests/test_style_api.py`（风格增删不触发重生成且保留分组、批量保存只触发一次受影响组生成）。未提交。
- **Remotion 模板基础件 + 全片视觉规划（P1/P2，2026-12-20，当前有效）**：把手工版视频的优势沉淀进自动流程。**P1**：`infra/remotion/template/src/components/StyleTheme.tsx` 为 16 种风格补齐语义 `tokens`（bg/surface/ink/inkSoft/line/accent/accent2/accent3/success/warning/danger/radius/borderWidth/shadow/fontDisplay/fontBody/fontMono）；新增 `motion.ts`（`enterStyle`/`ip`/`sp`/`EASE_OUT`/`EASE_INOUT`）、`Glyph.tsx`（38 个统一线性图标，支持 `data-*` 透传）、`shapes.tsx`（`Arrow`/`Connector`/`Rule`）；新增 8 份构图模式配方 `prompts/remotion/patterns/*.md`（隐喻场景、对比、流程管线、分层堆栈、大数字、时间线、解剖标注、分栏）；`system.md`/`generate_shot.md`/`SKILL.md` 与 16 份风格指南同步 tokens/基础件说明，代码规模统一为 ≤7000 字符/180 行（推荐 150 行内）；不重新引入统一卡片。**P2**：新增 `app/agents/remotion/patterns.py`（模式目录）与 `planner.py`（`VisualPlan`/校验/缓存 hash/确定性 fallback）；新增提示词 `plan_system.md`/`plan_episode.md`；`episode` 新增 `visual_plan` JSON 与 `visual_plan_hash`（迁移 `j5e6f7a8b9c0_episode_visual_plan.py`，down_revision `i4d5e6f7a8b9`，已在临时库验证升降级并应用到本地 SQLite）。`generate_remotion_code` 生成前按「一次规划 + 缓存」得到全片 `throughline/motifs/sections/shots`（每镜 `role/pattern/visual_concept/must_show/motif_ids/text_policy`），规划输入 hash 覆盖剧集上下文、分镜文本/结构、规划提示词/模式文档与模型、**不含风格**；风格切换复用已有 plan，脚本/分镜/规划提示变化才重算；规划失败/校验失败带错误重试一次，仍失败使用 `fallback_visual_plan` 不阻塞生成。单镜 payload 注入 `visual_plan`（共享主线+母题）、`shot_plan`、`section_plan`、`neighbors`；`shot_plan.motif_ids` 对应节点必须带 `data-motif="<id>"`（缺失打回重试）；提示词顺序保持「静态规则+Skill（system）→ 剧集上下文+全片规划 → 风格指南 → 镜头数据+本镜方案+模式配方+相邻镜头」以保留 DeepSeek 前缀缓存。`prompt_hash()` 改为递归覆盖 `prompts/remotion/**/*.md`（含 patterns/styles/规划提示词）与 Skill；`RemotionEpisodeMeta` 增加 `visual_plan_hash`；`GET /api/v1/episodes/{id}/remotion` 返回 `visual_plan`（前端类型同步，首版无独立规划 UI）。配置 `REMOTION_VISUAL_PLAN_ENABLED=true`、`REMOTION_PLAN_MAX_TOKENS=12000`；测试环境默认关闭规划以保证既有用例稳定。验证：后端 `uv run pytest -q` 178 passed（新增 `tests/test_remotion_planner.py` 13 个用例覆盖模式目录/hash、校验与模式去重、fallback、规划重试与失败、规划缓存与风格切换、motif 检查、payload 注入、API 返回）；`npm run build` 通过；新镜像内 `tsc --noEmit` 通过；Remotion 镜像已重建并验证 `roxy-remotion:4.0.539`（`sha256:52014ce3...`，含 `Glyph.tsx`/`motion.ts`/`shapes.tsx` 与缓存 Chromium 157.0.8080.0）；`infra/remotion/Dockerfile` 把 `remotion browser ensure` 提前到模板 COPY 之前，后续改模板重建可复用浏览器层（首次构建仍需联网下载 Chromium）。未提交，待用户确认。
- **Remotion 画面质量四步优化（设计系统/逐句时间轴/布局蓝图/确定性探针 P3，2026-12-20，当前有效）**：针对自动视频与手工版在构图、切换节奏、字体精细度上的差距完成四步沉淀。① **设计系统与排版组件**：模板新增 `infra/remotion/template/src/components/typography.tsx`（10 级 `TYPE_SCALE`：hero216/display132/title84/headline68/subtitle50/lead42/body34/small28/caption24/micro20；`Headline/BodyText/Kicker/Tag/IconBadge/ScenePanel/SafeContent`，全部走 `useEpisodeStyle().tokens`，输出 `data-roxy-*` 标记；`SafeContent` 按角色位置限定 860×780/1680 局部安全区）；`Character/Stage/SubtitleTrack` 输出真实包围盒标记供探针识别。静态检查 `_check_design_system` 强制 `<Stage>` + tokens + typography 组件，禁止裸 hex（仅 #fff/#000）、字面量 `fontFamily`、非白名单 `fontSize`（20/24/28/34/42/50/68/84/132/216）；16 份风格指南补充「hex 只是语义参考、代码用 tokens」说明。② **逐句时间轴**：镜头 payload 注入 `line_timings`（`index/seq/line_id/text/start_ms/end_ms/start_frame/end_frame/duration_frames`，相对镜头）；`_check_sequence_timing` 强制 ≥2 句镜头使用 `<Sequence>`，并拒绝在 TSX 里直接引用 `line_timings` 变量（必须在代码里抄成常量如 `const LINES = [{from: 0, to: 62}, ...]` 再传给 Sequence）；Skill/提示词给出骨架。③ **布局蓝图与黄金示例**：规划 `ShotPlan` 增加 `layout{primary, secondary, annotation, text_hierarchy}` 与逐句 `motion_beats{line, action, transition}`；`validate_visual_plan(..., line_counts=...)` 要求覆盖 1..line_count 每句并规范化排序，`fallback_visual_plan` 按模式/角色位置确定性补齐；`patterns.py` 增加 `layout_skeleton`；8 份构图模式配方改写为手工版级别黄金示例（SafeContent + 层级排版 + ScenePanel/图形 + 逐句 Sequence + 多母题）。④ **确定性布局探针（P3）**：新增 `infra/remotion/template/scripts/probe.mjs`（`bundle → getCompositions → openBrowser("chrome") + renderStill` 在 `REMOTION_PROBE_FRAMES=0.92` 渲染关键帧并 `page.evaluate` 采集 DOM 几何），检查文字重叠（交集>6px 且面积比>22%）、文字/图形压角色（>8/10px）、越界（文字>4px/内容>12px）、进入底部字幕区（文字 y+h>944 / 内容>950）、字号<18、字体非 Noto CJK、可见元素<4、内容占位<420×220；输出 `[probe] shot_XXXX frame=...` 与 `PROBE_FAILED count=N`/`PROBE_OK`。服务端 `docker.probe_workdir` 在 validate 后执行；`generate_remotion_code` 最多 3 轮 validate→probe，编译/探针失败按 shot 精确解析并经 `_retry_feedback` 带指导重生，持续失败镜头记 `FAILED`（`error="布局探针未通过：..."`）且写入 `failures`，其余镜头可 READY（partial），无任何 READY 才抛错；探针是确定性 DOM/几何检查，不恢复 AI 视觉质检、不新增 `review` 表/QC 状态。配置 `REMOTION_LAYOUT_PROBE_ENABLED=true`、`REMOTION_PROBE_FRAMES=0.92`、`REMOTION_PROBE_TIMEOUT_S=600`、`REMOTION_SHOT_MAX_TOKENS=24576`（试跑第 3 镜 split-panel 双句在 16384 上限下连续 3 次截断，24576 后一次通过；api 仍按 `finish_reason=length` 重试）。验证：后端 `uv run pytest -q` 197 passed（新增 `tests/test_remotion_design_system.py` 覆盖设计系统/Sequence/line_timings/风格指南/黄金示例静态检查/探针重试/持续失败/部分失败回退，`tests/test_remotion_planner.py` 增加 layout/motion_beats/逐句校验与 fallback 用例）；8 份黄金示例在沙箱内逐个 `tsc` + 探针全部通过；镜像已重建 `roxy-remotion:4.0.539`（digest `sha256:c96653906e2491df16fe32a96fdaa7af54a4f5bec239892a83001f4012d8b91f`，含 `probe.mjs`/`typography.tsx`）；试跑集 `63a26a18-6a83-46a0-983f-489aa4d5ebc3` 重跑 4 镜全部 READY（探针通过），重渲染输出 `output/20261220-145733_63a26a18/episode.mp4`，抽帧检查构图/字体/图形/角色正常。未提交，待用户确认。
- **系列与视频分离（2026-12-20，当前有效）**：按用户要求把视频与系列分开管理：视频可以独立存在，不必属于系列；每个系列至少保留 1 个视频。数据层 `episode.series_id` 改为可空、外键 `ondelete="SET NULL"`（迁移 `i4d5e6f7a8b9_episode_optional_series.py`，down_revision `h3c4d5e6f7a8`，已应用到本地 SQLite 并验证升/降级）。接口：`POST /api/v1/episodes` 的 `series_id` 可选；`POST /api/v1/series` 必须传 `episode_ids`（至少 1 个）并自动清理被移空的原系列；新增 `PATCH /api/v1/episodes/{id}`（body `{"series_id": "...|null"}`）添加/更换/移出系列；新增 `DELETE /api/v1/series/{id}`（先解除视频归属再删系列，视频保留）；`SeriesRead` 返回 `episode_count`；删除、移出或切换走系列最后一个视频后通过 `app/core/series.py::cleanup_empty_series` 自动删除空系列。无系列视频的脚本校验、分镜任务/节奏校验/渲染 spec 使用 `DEFAULT_SECTION_LABELS` 默认章节标签、默认角色包（`roxy`/placeholder 回退）、`v1` 模板和空水印；`load_series` 判空；Remotion codegen 不再要求 series；发布包 metadata 的 `series_id`/`series_name` 为 `null`。前端「视频期」页改为「视频 / 系列」两个 Tab（`?tab=series` 持久化，视频 Tab 默认省略参数）：视频表新增「系列」列（未加入显示「未加入系列」），行操作提供「添加到系列 / 更改系列」弹窗（可不选即移出，并提示空系列自动移除）；导入文稿弹窗的系列改为可选；系列 Tab 展示系列名、视频数、章节、角色包、水印、包含视频、创建时间和删除（删除只解除归属）；「新建系列」弹窗必须选择至少 1 个视频。验证：后端 `uv run pytest -q` 165 passed，`npm run build` 通过；浏览器用临时视频验证新建系列、更改/移出系列、空系列自动清理、删除视频与导入弹窗可选系列，Tab 刷新保持，无 console 错误，临时数据已清理。
- **详情页 Tab 刷新保持（2026-12-18，当前有效）**：详情页当前 Tab 同步到 URL 查询参数 `?tab=overview|script|style|storyboard|audio|editor|package`（`overview` 时省略参数，切换用 `replace` 不增加历史记录）；浏览器刷新、直接打开链接或确认脚本自动跳到「风格」后都停留在对应 Tab。`npm run build` 通过，浏览器实测切到「剪辑」后 URL 为 `?tab=editor`，刷新仍停留在「剪辑」，无 console 错误。
- **镜头编辑器清理弃用控件（2026-12-18，当前有效）**：按用户反馈移除旧卡片渲染器遗留的 UI：剪辑页「镜头属性」删除卡片类型、背景（纸纹浅色/纸纹深色/木桌）、动作、入场方向下拉；「卡片文案」更名为「画面文案」。分镜 Tab 删除卡片列、动作列、背景列及编辑弹窗中的卡片类型/转场/角色位移/背景 key 字段；时间线片段不再按卡片类型着色和显示卡片名，改为显示台词（无台词时「镜头 N」）。背景与文字承载方式统一由当前视频风格决定（`Stage` + 风格指南），保存镜头时不再提交这些字段；后端 `shot` 表/分镜节奏仍保留旧字段兼容，当前渲染不依赖它们，已有镜头代码缓存不受影响（payload 未改）。`npm run build` 通过，后端 158 passed。后续若要彻底删除后端 `card_type/card_style/bg/transition/motion` 生成与校验，需要单独做数据迁移与提示词/测试改造。
- **模型配置页（2026-12-18，当前有效）**：按 CC Switch 风格实现多配置切换：Web 侧栏「模型配置」页分「文本 / Remotion」「图像生成」两个 Tab，用供应商列表展示名称/类型/Base URL/模型/Key 掩码与状态，每行支持「启用」「测试」「编辑」「复制」「删除」，右上角「添加供应商」弹窗配置（文本 `deepseek` / `ark` / `openai_compatible`，图像 `ark` / `openai_compatible` / `mock`）。新增连接测试与模型列表：`POST /api/v1/model-config/{llm|image}/test`（返回 `{ok, message}`；通过 `GET {Base URL}/models` 验证 Key/连接，LLM 遇到 404/405 时用 `max_tokens=1` 的 `/chat/completions` ping 兜底）与 `POST /api/v1/model-config/{llm|image}/models`（GET `{Base URL}/models`，解析 `data[].id` 排序去重返回 `{"models":[...]}`）；探针可使用 `profile_id` 对应的已保存 Key（不回传明文）或弹窗未保存的草稿 Key；图像方舟使用共享 ARK 凭证；Mock 不请求外网。前端列表行提供测试按钮，添加/编辑弹窗底部提供「测试连接」并内联显示结果，模型名旁「获取模型列表」后展示可搜索下拉，选择模型自动填入模型名输入框。多套配置保存在 `data/model_profiles.json`（`data/` gitignore）；默认从现有 `.env` 生成 DeepSeek 官方、火山方舟（豆包）与 Seedream；「启用」时把该配置同步写入本地 `.env`（`LLM_PROVIDER` / `IMAGE_PROVIDER`、`DEEPSEEK_*`、`ARK_*`、`CUSTOM_LLM_*`、`CUSTOM_IMAGE_*`；原子写并保留其它行/注释；图像方舟共用 ARK 凭证，只切 `ARK_IMAGE_MODEL`），当前使用中的配置不可删除（409）。接口：`GET /api/v1/model-config`；`POST/PUT/DELETE /api/v1/model-config/{llm|image}/profiles[/{id}]`；`POST .../{id}/activate`、`POST .../{id}/duplicate`；`POST /api/v1/model-config/{llm|image}/test`、`POST .../models`。API Key 只写不读回明文，GET 返回 `api_key_set` + `••••后四位` 掩码；编辑时 Key 留空保留旧值（换类型不沿用旧 Key）。`get_settings()` 按 `.env` 路径 + mtime + size 缓存（`clear_settings_cache()`），启用/编辑当前配置后 API 与各 worker 后续任务即时生效。Provider 行为：非 DeepSeek LLM 走标准 `{base_url}/chat/completions`，不发送 `thinking` / `response_format: json_object`，自定义 OpenAI 兼容服务 Key 可留空；自定义图像走 `{base_url}/images/generations`，支持 `url` 或 `b64_json`；联网图片搜索仅在文本启用 DeepSeek 时可用，其他供应商自动跳过；TTS 固定本地 IndexTTS2，页面只读。`tests/test_model_config.py` 17 个用例覆盖列表脱敏、增删改复制/启用、Key 保留、422 校验、当前项删除 409、共享 ARK 凭证、`.env` 热加载、OpenAI 兼容请求体与图像 b64、联网搜索跳过、模型列表解析/错误透传、连接测试成功/认证失败/ping 兜底、图像与 Mock 探针；后端 158 passed，`npm run build` 通过；浏览器实测真实 DeepSeek 获取到 2 个模型、选择 `deepseek-v4-pro` 自动填入模型名、点击「测试连接」显示「连接成功：API Key 有效，获取到 2 个模型」，curl 验证图像 Ark 模型列表返回 53 个模型，无 console 错误。**2026-12-18 追加**：点击「添加供应商」先弹出 CC Switch 风格选择器（顶部搜索名称/网址，左侧分类 全部/模型厂商/第三方平台/本地部署/自定义，两列卡片展示图标与副标题；点击预设后再进入详情弹窗并预填名称/类型/Base URL/模型）；目录在 `web/src/providerPresets.ts`，含 32 个文本预设（DeepSeek、火山方舟、Kimi、智谱、阿里云百炼、百度千帆、腾讯混元、MiniMax、阶跃星辰、讯飞星火、百川、零一万物、OpenAI、Gemini、xAI、Mistral、硅基流动、OpenRouter、302.AI、AiHubMix、Groq、Together、Fireworks、DeepInfra、Novita、Cerebras、SambaNova、NVIDIA NIM、Hugging Face Router、Ollama、LM Studio、自定义）与 9 个图像预设（火山方舟 Seedream、OpenAI 图像、智谱 CogView、硅基流动、302.AI、AiHubMix、Together、Mock、自定义）；供应商图标本地打包在 `web/public/provider-icons/`（simple-icons CC0-1.0 单色 SVG 按品牌色渲染 + 各官网 favicon，缺图回退首字徽标），选择器卡片与供应商列表行均渲染图标。模型配置页 UI 按用户 2026-12-18 反馈采用适度圆角（面板/卡片 8px、按钮/输入框 6px、弹窗 10px，不做胶囊或大圆角）；浏览器已验证选择器搜索/分类/图标加载、Kimi 预设预填详情与图像 Tab 选择器，无 console 错误。
- **资产库删除/导出/导入（2026-12-18，当前有效）**：新增 `DELETE /api/v1/assets/{id}`（删除资产记录；仅当文件位于配置的 `asset_root`（默认 `data/assets`）内且没有其他 `asset` 记录引用同一 `path` 时才物理删除，`character_packs/` 等库外文件保留）；`GET /api/v1/assets/{id}/download`（`Content-Disposition: attachment` 下载单张原图，文件名取自资产名并做非法字符清理）；`POST /api/v1/assets/export`（请求 `{"ids":[...]}`，返回流式 ZIP：`images/<序号>_<type>_<清理后名称>_<id8>.<ext>` + `manifest.json`，manifest 含完整资产元数据与 `exported_file`（原文件缺失时为 `null`），响应头 `X-Exported-Count` / `X-Missing-Count`）。新增 `POST /api/v1/assets/import`（请求体直接为 ZIP 字节，避免引入 python-multipart；manifest 必须存在，校验条目路径/后缀/大小：ZIP ≤200MB、单图 ≤50MB、解压总量 ≤300MB、条目 ≤500；恢复 type/name/reuse_key/source/status/provider/model/prompt/seed/reference/tags/meta，文件经 `ingest_asset` 复制进 `data/assets` 并去重；已存在的 `reuse_key` 计入 skipped，损坏/缺失条目计入 failed 并在 `errors` 返回；`AssetImportResult {total, imported, skipped, failed, errors}`）。前端资产库页新增行勾选、工具栏「导出选中 / 导出全部 / 删除选中」、行内「导出 / 删除」、预览弹窗「导出图片」、页头「导入」按钮（选择 ZIP）；删除有危险确认弹窗并说明文件清理范围；导出 ZIP 可原样重新导入。后端 141 passed，`npm run build` 通过；浏览器实测导出选中、单张导出、临时资产删除（记录 404 + `data/assets` 文件清理）、导入临时 ZIP（出现新资产并清理）；测试覆盖共享文件/库外文件保护、导出后重导入、重复 `reuse_key` 跳过、损坏/缺失条目、非法 ZIP 与缺 manifest。
- **质检模块移除（2026-12-17，当前有效）**：按用户要求删除整个质检模块，由用户自行质检。删除 `app/qc/`（规则/抽帧/DeepSeek 多模态/service/tasks）、`app/api/routes/reviews.py`、`EpisodeStatus.QC`、`Review`/`ReviewLevel` 模型、`episode.qc_meta`、`review` 表、QC API（`actions/qc`、`actions/retry-qc`、`actions/skip-qc`、`GET /episodes/{id}/qc`、`GET /qc/evidence`、`GET /qc/report`、`POST /reviews/{id}/resolve`）、`qc.episode` Celery 路由与 `tmp/qc` 清理、前端质检 Tab/类型/文案/按钮；同时删除资产图片 AI 检查（`POST /assets/{id}/check`、`check_image_asset`、`ASSET_AGENT_AUTO_CHECK`、前端「检查」按钮与复选框）。状态机现在 `RENDERING → READY`（`READY → PUBLISHED`），渲染成功直接写 `READY`；`CANCELLED` 续跑对旧数据成片推断为 `READY`，旧 `cancelled_from="QC"` 也映射 `READY`。迁移 `h3c4d5e6f7a8_remove_qc_module.py` 已应用到本地库（`QC` 期转 `READY`，删 `review` 表与 `episode.qc_meta`）。后端 118 passed，`npm run build` 通过，服务已重启并验证 OpenAPI 无质检路由。
- **Remotion codegen 状态恢复（2026-12-17）**：修复两个残留问题：`start_remotion_codegen` 重新开始时清除 `remotion_meta.cancel_requested`，否则用户取消后再点生成会被新任务立即判定为已取消；`workflow.reconcile_nodes` 现在也会回收 `READY`/`PUBLISHED` 期次上心跳超时的 `remotion.codegen` 节点（同时识别 `current_node="remotion.generate"` 映射），把 `remotion_meta.status` 从 `generating` 恢复为 `ready`/`failed`，避免进程被杀后卡片永久显示“生成中”。踩坑：重启 API/worker 会中断正在执行的 codegen（结果只在全部镜头完成后落盘），要等任务结束后再重启；`tests/test_m5.py`、`tests/test_remotion_agent.py` 共 29 passed。
- **DeepSeek 关闭思考过程（2026-12-17）**：`deepseek-flash` 默认开启 thinking，`usage.completion_tokens` 包含 `completion_tokens_details.reasoning_tokens`，Remotion 单镜头输出曾达 13–16k tokens（大部分为 `reasoning_content`）。`app/providers/llm.py` 的 `chat_json` / `chat_web_search_json` / `chat_vision_json` 现在统一传 `thinking: {"type": "disabled"}`，新增 `DEEPSEEK_THINKING_ENABLED=false`（默认关闭；设 true 可恢复思考）。实测关闭后响应不再返回 `reasoning_content`，`completion_tokens` 降为正文长度；`tests/test_llm_json.py` 增加请求参数断言。改动需重启 worker 后生效。**例外**：Remotion codegen 单独开启思考 + `reasoning_effort=low`，见下条。
- **Remotion 画面质量回归修复（2026-12-17）**：关闭思考后重新生成的 42 镜成片质量明显变差（空表格/空面板、元素重叠、镜头末尾整体淡出成空白、大片留白；`shot_0018` 用 `left=900 width=900` 的小写 `<div>` 压住右侧角色，而 `_check_layout` 只检查大写 JSX 组件漏掉了小写 div）。修复：① `app/core/config.py` 新增 `remotion_thinking_enabled=true`、`remotion_reasoning_effort="low"`（`deepseek_reasoning_effort="high"` 保留给全局开启时用），`generate_remotion_code` 只覆盖 Remotion 这路 `llm.thinking_enabled`/`reasoning_effort`，`DeepSeekClient` 仅在开启思考时发送 `reasoning_effort`；全局 `DEEPSEEK_THINKING_ENABLED=false` 不变（脚本/分镜/Asset/联网搜索仍关闭思考）。② `prompts/remotion/system.md`、`generate_shot.md`、`skills/remotion_shot/SKILL.md` 增加画面质量硬规则：每镜至少 3–8 个图形元素组成信息图、禁止空单元格/空容器和大片留白、元素间距 ≥24px 不重叠、精确分角色安全区（角色左 `left≥840`，角色右 `left≥60` 且右边界 ≤1080，居中左右分区，禁止 `left=900 width=900` 压右侧角色）、最后一段保持主体可见到镜头结束不淡出成空白。③ `.env.example` 增加 `REMOTION_THINKING_ENABLED=true`、`REMOTION_REASONING_EFFORT=low`。实测 low 思考单镜 `completion_tokens` 约 9.5–12.4k、耗时 35–42s（关闭思考约 2.5–3k，high 13–16k）；3 个诊断镜头（18/26/30）新提示词 + low 生成通过校验，布局与信息完整。
- **Remotion 生成进度（2026-12-17）**：之前编辑器「Remotion 渲染」卡片只显示“生成中”，因为 42 个镜头全部完成后才统一写 `remotion_shot`。新增 `app/agents/remotion/progress.py`：codegen 通过 Redis hash `roxy:remotion:progress:<episode_id>` 记录 `phase`（generating/writing/validating/done）、`total/completed/failed/skipped`、`percent`、开始/更新时间（TTL 1h，Redis 失败静默降级；`REMOTION_PROGRESS_ENABLED=true`，测试关闭）。`generate_remotion_code` 在准备 payload、每个镜头完成/缓存跳过/失败、写入、Docker 校验、完成时更新进度；`GET /api/v1/episodes/{id}/remotion` 在 `meta.status="generating"` 时把实时进度挂到 `meta.progress`；前端卡片新增 `Progress` 进度条与阶段/完成数/失败/缓存复用说明（沿用 3 秒轮询）。新增 `tests/test_remotion_progress.py` 与 API 断言，前端 `npm run build` 通过。
- **渲染逐镜头实时进度（2026-12-17）**：新增 `app/render/progress.py`，渲染任务通过 Redis hash `roxy:render:progress:<episode_id>` 记录 `phase`（rendering/concatenating/exporting/done/failed）、`total/completed/failed/skipped/percent`、`current_seq/current_shot_id/current_text`、开始/更新时间（TTL 2h，Redis 失败静默降级；`RENDER_PROGRESS_ENABLED=true`，测试关闭）。`render_episode_task` 启动进度，`render_shot_task` 每镜开始写入当前镜头与台词、完成/缓存复用/最终失败递增计数，`render_concat_task` 切换拼接/导出/完成阶段；`GET /api/v1/episodes/{id}` 在 `current_node="render.episode"` 时返回 `render_progress`。详情页进度卡与剪辑页「Remotion 渲染」卡片显示阶段、镜头完成数/总数、失败/缓存复用和当前正在渲染的镜头号与台词（页面 3 秒轮询）。新增 `tests/test_render_progress.py`，后端 134 passed，`npm run build` 通过，浏览器确认进度卡实时更新。
- **Remotion 工作目录旧文件清理与校验重试修正（2026-12-17）**：`_prepare_workdir` 覆盖复制模板前先清理模板中已删除的文件（`scripts`、`src/components` 中非模板文件，保留 `src/shots` 生成代码），避免旧 `PaperCard.tsx` 残留导致 `tsc` 失败；生成失败的镜头会删除其旧 `shot_XXXX.tsx`，`_write_root` 排除 `FAILED` 行，防止旧代码引用已移除组件拖垮校验；Docker 校验错误未指向具体镜头时不再回退重生成全部镜头（此前会误重跑 42 个镜头，耗时翻倍）。实测该期 42 镜头在关闭思考后约 3 分钟全部生成并通过校验，全部 READY、新 `prompt_hash`/镜像 digest 入库。新增回归测试 `test_prepare_workdir_prunes_stale_template_files`、`test_failed_shot_removes_stale_code_and_root_entry`；后端 130 passed。
- **Remotion 工作目录被清理误删修复（2026-12-17）**：`shutil.copytree` 会把模板目录旧 mtime（2026-10-30）复制到工作目录，清理任务按目录 mtime 判定超过 30 天，在 codegen 后把整期 `tmp/remotion/<episode_id>` 删掉，导致随后渲染报 `No entry point specified`（`src/index.ts` 缺失）。修复：`_prepare_workdir` 复制完成后 `os.utime(workdir, None)` 刷新时间；`cleanup_temp_dirs` 改用目录树内最新 mtime 判断年龄，避免旧目录时间戳误删新鲜文件。新增 `test_prepare_workdir_refreshes_mtime`，`test_cleanup_temp_dirs_removes_old_orphans` 增加“旧目录 mtime + 新文件”保留断言；后端 131 passed。
- **剪辑页镜头时间线重做（2026-12-17）**：按用户要求做成剪辑软件风格：新增 `web/src/components/ShotTimeline.tsx`，深色 NLE 风格时间线面板，含走带控制（回到开头 / 上一镜 / 播放暂停 / 下一镜 / 结尾）、`HH:MM:SS:FF` 时间码、缩放滑杆与「适应」、时间刻度尺、V1 画面轨 + A1 台词轨、可拖动播放头（与成片预览双向同步：`timeupdate`/`seeked`/播放时 rAF 节流刷新，点击/拖动刻度或轨道空白处 seek）、片段按卡片类型着色、选择片段同步镜头并 seek 到镜头起点；放大时显示镜头号/时长/类型/台词，缩略后自动隐藏文字避免拥挤。**时间线内全部直角（用户明确要求「不能用圆角」；以后任何前端杜绝滥用圆角，已写入 CLAUDE.md 与记忆）**。`CARD_LABELS` 移到 `web/src/ui.ts` 共用；替换旧 `.editor-timeline/.editor-shot` 样式；浏览器已验证选择镜头、seek、播放头、缩放/适应、无 console 错误。
- **Remotion 取消统一卡片设计（2026-12-17，当前有效）**：按用户要求移除统一卡片叠层，改为每种风格原生融入文字。删除 `infra/remotion/template/src/components/PaperCard.tsx`，模板 `StyleTheme.tsx` 只保留 `id/name/palette/stage` 供 `Stage` 换背景；`app/agents/remotion/service.py` 移除 `CARD_VARIANTS/TONES/TRANSITIONS/CARD_PATTERN`、`_card_style()`、payload `card_style` 与 variant/tone 校验，保留旧组件拦截并新增 `PaperCard` 拦截；`_check_layering` 只校验角色 zIndex ≤5，`_check_layout` 保留角色与图示/文字安全区。重写 `prompts/remotion/system.md`、`generate_shot.md`、`skills/remotion_shot/SKILL.md` 与 16 份 `prompts/remotion/styles/*.md`：每份指南改为「背景与文字」，定义本风格原生文字融入方式（暖纸墨字、纯色几何色块、贴纸、霓虹、HUD、玻璃薄板、像素对话框等），文字按需出现、与图形同层，不再套通用白色浮卡；`styles.py` 默认风格文案与 `web/src/pages/StyleTab.tsx` 同步去掉 PaperCard 描述；测试更新为 118 passed，`npm run build` 通过。提示词变化使 Remotion `prompt_hash` 变化，已有 READY 镜头保留、下次 codegen 会按新提示重生成；改动模板已重建 Remotion 镜像 `roxy-remotion:4.0.539`。
- **概览页 LLM 缓存命中率仪表盘（2026-12-17，当前有效）**：`app/providers/llm_metrics.py` 用 Redis 记录每次 DeepSeek 调用（chat/web_search/vision）的命中/未命中/提示/补全 tokens、耗时和最近 20 次调用，按全站与本期聚合（`llm_episode_scope` contextvar 在脚本导入/润色、分镜、Remotion/联网搜索、Asset Agent 调用处标注 episode_id）；配置 `LLM_METRICS_ENABLED=true`（测试默认关闭），Redis 不可用时静默降级并返回 `available=false`。新增 `GET /api/v1/episodes/{id}/cache-metrics`（`EpisodeCacheMetricsRead`）；期次详情「概览」新增「DeepSeek 缓存命中率」卡片：仪表盘显示本期命中率、本期/全站调用次数与命中/未命中 tokens、最近 20 次命中率与调用明细，每 2 秒轮询（仅概览 Tab 激活时）。只影响统计，不阻塞 LLM 调用。后端测试 123 passed，`npm run build` 通过，浏览器已验证仪表盘与实时刷新。
- **Remotion 中文字形修复（2026-12-17，当前有效）**：成片中“复”“门”等字呈现异常写法，根因是沙箱镜像只装 `fonts-noto-cjk`（含 JP/KR/SC/TC 多地区字形），模板 `FONT_FAMILY` 写的 `"Noto Sans SC"` 在镜像里不存在，Chromium 无 `lang` 时回落到 `Noto Sans CJK JP` 的日文字形。修复：`theme.ts` 字体栈显式以 `"Noto Sans CJK SC"` / `"Noto Serif CJK SC"` 优先并新增 `FONT_MONO`（`"Noto Sans Mono CJK SC"`）；新增 `infra/remotion/fonts.conf` 并由 `Dockerfile` 安装为 `/etc/fonts/conf.d/99-roxy-zh-cn.conf`，让 `sans-serif`/`serif`/`monospace` 通用族在无 lang 时也强制优先简体中文字形（旧代码硬编码 `system-ui`/`Noto Sans SC`/`Georgia`/`monospace` 也一并生效）；`SKILL.md`、`system.md`、`generate_shot.md` 与 16 份风格指南要求统一从 `../theme` 导入 `FONT_FAMILY`/`FONT_SERIF`/`FONT_MONO`，禁止自写字体栈。已重建镜像 `roxy-remotion:4.0.539`，用沙箱 Chromium 渲染对照图确认修复前后字形差异；后端 119 passed。提示词变化使 `prompt_hash` 变化，已有 READY 镜头下次 codegen 重生成；重新渲染旧镜头也会因镜像 digest 变化刷新缓存。
- **DeepSeek 缓存命中率优化（2026-12-17，当前有效）**：`app/providers/llm.py` 的普通/联网/视觉调用日志增加 `cache_hit_tokens`、`cache_miss_tokens`、`cache_hit_rate`（读取 `usage.prompt_cache_hit_tokens` / `prompt_cache_miss_tokens`，兼容 `prompt_tokens_details.cached_tokens`）。Prompt 统一按「静态规则 → 单期上下文 → 风格指南 → 单镜头动态数据」排序，使稳定前缀命中自动上下文缓存：`prompts/remotion/generate_shot.md`、`prompts/storyboard/generate.md`、`prompts/asset/generate.md`、`prompts/script/article.md`、`prompts/remotion/web_images.md` 已重排。Remotion 用户提示去掉重复注入的 Skill（Skill 只在系统提示中注入一次，用户提示减少约 17KB）。Remotion 多分镜组并发生成前先串行执行第一个待生成镜头作为缓存预热，其余分组等首个 LLM 调用返回后再并发。提示词内容变化会改变 Remotion `prompt_hash`，已有 READY 镜头保留但下次 codegen 时会按新提示重生成。测试 120 passed。
- **M8 多风格视频（2026-12-16，当前有效）**：脚本确认后详情页「风格」Tab 可从 16 种风格（Claude 暖纸默认风格 + 来自 `Vincentwei1021/mg-styles-15` 的 15 种 MIT 风格）多选；每个分镜组固定一种风格（`episode.style_ids` JSON 列表 + `episode.group_styles` JSON 映射；迁移 `f1a2b3c4d5e6`；无 `continuity_group` 的镜头单独成组），未显式指定的组按选择顺序循环分配。Remotion Root 按镜头包 `<StyleProvider styleId={...}>`，`Stage` 按风格切换背景（统一卡片组件已于 2026-12-17 移除，见上条）；16 份风格指南在 `prompts/remotion/styles/*.md`（原仓库提示词已改写成 Remotion 沙箱可用约束），`prompt_hash()` 覆盖全部指南，`shot_render_hash` 包含每镜头 style id。接口：`GET /api/v1/styles`、`GET /api/v1/episodes/{id}/style`、`PUT /api/v1/episodes/{id}/style`（`style_ids`）、`PUT /api/v1/episodes/{id}/style/group`（固定分镜组）；已有 Remotion 代码时只重生成受影响分镜组的镜头并自动重渲染，其余镜头缓存复用。前端 16 张预览卡在 `web/public/styles/`（MG 缩略图来自 mg-styles-15 MIT，`claude-paper.svg` 自制，许可证见目录 README）。后端测试 110 passed，`npm run build` 通过，浏览器已验证多选、分组下拉、锁定与重生成确认弹窗；本地 SQLite 已应用新表结构。
- **渲染联网图片搜索（2026-12-16，当前有效）**：Remotion 生成每个镜头前，Python 先调用 `DeepSeekClient.chat_web_search_json`（Chat Completions + 服务端工具 `deepseek_web_search`）让 Agent 自主判断该镜头是否需要真实网络图片；需要时联网搜索并返回可直接下载的图片 URL 列表，宿主 Python 下载、校验（SSRF/大小/格式/分辨率）、规范化（长边 ≤1600px，JPG/PNG）后写入 `data/assets/web_image/`，入库为 `Asset(type=web_image, source=web_search, status=CANDIDATE, provider=deepseek_web_search, reference=来源页, meta.license/image_url)`；同时复制到 workdir `public/assets/<checksum>.<ext>` 并把 `web_images` 追加进镜头 payload 与 `assets`（`kind=web_image`）。Remotion Agent 只能用 `Img` + `staticFile("assets/...")` 使用，禁止外链；搜索/下载失败自动降级，不影响原有纯代码生成。已生成过网络图片的镜头在 workdir 写 `web_images.json` sidecar，下次运行恢复文件并可命中镜头缓存（不重复搜索）；修改说明会重新询问是否更换图片。配置：`REMOTION_WEB_SEARCH_ENABLED=true`、`REMOTION_WEB_SEARCH_MAX_IMAGES=2`、`REMOTION_WEB_SEARCH_TIMEOUT_S=180`。提示词 `prompts/remotion/web_images.md` + `generate_shot.md`/`system.md`/`SKILL.md` 已同步；真实 DeepSeek 搜索+下载已验证，测试见 `tests/test_remotion_web_images.py`。
- **2026-11-01 运行时简化（当前有效）**：已移除 PostgreSQL、RabbitMQ、MinIO 和 VM 部署；默认 SQLite `data/db/roxy.db` + 单 Redis（Celery broker）+ 本地文件系统，FastAPI 托管 `web/dist`，TTS 为可选组件。Playwright 依赖、渲染器、模板、相关测试和 demo 也已移除，Remotion 是唯一渲染器。下文 2026-11-01 之前的历史条目里出现的 Postgres/RabbitMQ/MinIO/VM/Playwright 只作记录，不再是当前运行方式。
- **2026-11-01 运行时简化（当前有效）**：已移除 PostgreSQL、RabbitMQ、MinIO 和 VM 部署；默认 SQLite `data/db/roxy.db` + 单 Redis（Celery broker）+ 本地文件系统，FastAPI 托管 `web/dist`，TTS 为可选组件。Playwright 依赖、渲染器、模板、相关测试和 demo 也已移除，Remotion 是唯一渲染器。下文 2026-11-01 之前的历史条目里出现的 Postgres/RabbitMQ/MinIO/VM/Playwright 只作记录，不再是当前运行方式。
- 本地运行时已验证：`uv run pytest -q` 93 passed；Redis-only compose + API + 2 worker + beat；`/health` 正常，SQLite 6 期数据可见。
- **2026-11-01 脚本/分镜/连续性改造（当前有效）**：新建期不再填时长，脚本生成后由 AI 估算 `estimated_duration_s`；润色增加完整性校验（数字/英文 token、总字数下限）。分镜允许 1–4 句合并成一个镜头（`shot_line`），单镜 3–20 秒；新增 `continuity_group`/`scene`，同组共享背景与实体，Remotion 同组串行生成并要求 `data-entity`。旧期通过迁移回填单句 `shot_line`，行为不变。

- 需求文档 v1.2、架构方案 v1.10、ADR-001～010 已写完。
- GitHub 仓库已创建：<https://github.com/Tsuki11111/roxy-pipeline>（Public）。
- 本地 initial commit 与文档规范化 commit 已推送到 `origin/main`（2026-10-26）。
- `.env`、洛琪希参考图、`tmp/` 已由 `.gitignore` 排除；仓库只提交 `.env.example`。
- 模型验证：
  - DeepSeek `deepseek-flash`：**PASS**。
  - 火山方舟 `doubao-seed-2-1-pro-260915` / `lite`：**PASS**；`turbo` 仍 `ModelNotOpen`。
  - 火山方舟 Seedream 5.0 Pro：**PASS**（关闭安全体验模式后，1024×1024 测试成功）。
  - 视觉质检：模块已于 2026-12-17 移除，成片与图片改由用户自行检查（历史方案：统一用 `deepseek-flash` 多模态）。
  - 火山 TTS：不使用（改为本地 IndexTTS2），云 TTS 凭据不再是 M4 前置条件。
- 角色包：正式资产选用豆包版 `character_packs/roxy/roxy_calm_standing_01.png`（1080×1920 RGBA，水印已排除，本地，gitignored）；ChatGPT 版留在 `alternates/`。Seedream 不能生成洛琪希。
- Batch 1 已完成：R-02 疑惑、R-03 惊讶、R-04 无奈、R-05 得意、R-06 思考，共 6 张入库；首版最低 18 张，还差 12 张。
- Batch 2 已完成：R-07 专注、R-09 认真、R-11 指向、R-16 开口、R-17 讲解指向，共 11 张入库；首版最低 18 张，还差 7 张。
- Batch 3 已完成：R-08 害羞、R-12 震惊、R-13 微笑、R-14 沉思、R-15 气鼓鼓，共 16 张入库；首版最低 18 张，还差 2 张（R-10 坐姿 + 至少 1 个闭/开口变体）。
- Batch 4 已完成：R-10 坐姿、R-01v 平静开口（重生成替换闭嘴版）、R-02v 疑惑开口、R-16v 说话闭口、R-18 白板讲解，共 21 张；最低 18 张已达标。
- Batch 5 已完成：R-19 敲键盘、R-20 调试翻车、R-21 灵光一现、R-22 怀疑审视，共 25 张；剩余 AI 主题 R-23～R-28 共 6 张。
- R-19 已完成重做：坐姿木桌版 `roxy_typing_sitting_01.png` 入正式资产；旧站立版移到 `alternates/`。
- Batch 7 已完成：R-28 被代码包围、R-29 跳跃欢呼、R-30 奔跑、R-31 后仰失衡、R-32 伸手抓取入库，共 35 张；R-29 保留 220px 脚下空档。
- Batch 8 已完成：R-33 抱 GPU、R-34 放大镜、R-35 推白板（场景资产 1536×1799 紧裁切）、R-36 大喇叭、R-37 提示牌入库，共 40 张。
- Batch 9 已完成：R-38 拉网线（场景资产 1124×1819，左边缘/网线底部贴画布边，用户接受）、R-39 抱 AI 机器人、R-40 举灯泡、R-41 修服务器、R-42 端托盘入库，共 45 张。
- Batch 10 全部 10 张已入库：B-01～B-05 + B-06 灵光、B-07 怀疑、B-08 崩溃、B-09 害羞、B-10 认真，共 55 个正式资产；1080×1350。B-09 为构图模板：人物/辫子/发带完整在画布内，腰部截断线不贴底边，底部留白。
- 新约束（2026-10-28）：角色不能全程静止；换位/让位/配合道具时，角色与物件作为整体做 120–300ms 的自然快速平移（参考 BV1BgH36DE7y）。已写入需求 F-47 与架构 10.11，待渲染阶段实现。
- 新约束（2026-10-28）：本地 Docker 与 VM 资源必须隔离；后端服务地址全部从环境变量/`Settings` 读取，不写死 `localhost`、VM IP 或容器名。已加 `ROXY_ENV`/`COMPOSE_PROJECT_NAME` 环境隔离、`.env.vm.example` 模板。
- 新约束（2026-10-29）：所有视觉模型调用统一用 `deepseek-flash` 多模态；生成图片资产直接读图检查，完整视频用抽帧 + ffmpeg 指标检查；不接入豆包 Vision 等第二视觉模型。
- 新约束（2026-10-29）：音色克隆只能用用户本人或明确授权的声音；禁止动画原声/声优本人音频克隆。当前方案为本地 IndexTTS2 zero-shot，参考音与模型放 `data/assets/voice/`，不提交公开仓库。
- Batch 6 已完成：R-23 戴眼镜、R-24 咖啡、R-25 摊手、R-26 数据展示、R-27 庆祝，共 30 张；只剩 R-28 被代码包围。
- M1 渲染链路原型已跑通：手写 3 镜头 JSON → 舞台 HTML → Playwright 逐帧 → ffmpeg；12 秒/300 帧/1920×1080/25fps/H.264/AAC，单进程约 160 秒。
- 角色换姿势已改为双层交叉淡入 + 横移（180ms），字幕和卡片同步短淡入；参考片实测换姿势约 0.2 秒，不是硬切。
- M1.1 API/DB 骨架已完成：`compose.infra.yml`、FastAPI 应用、SQLAlchemy 模型、Alembic 初始迁移；`/health` 正常，7 条测试通过。
- M1.2 队列/状态机/渲染 worker 骨架已完成：`outbox_event` + dispatcher、`app/workflow/`（Celery 路由、状态机、render_service、render_tasks）、`render.shot` 按镜头并行、`render.concat` 回写 episode；eager 模式单镜头 0.5 秒端到端输出 MP4。
- M1.2 API：`PUT /episodes/{id}/render-spec`、`POST /episodes/{id}/actions/render`，以及 confirm-script/cancel/publish 状态闸口；`Episode.render_spec` 是 M1.2 的临时手工 spec，等 M3 生成分镜后替换。
- M1.2 渲染增强：`CharacterSpec` 增加 `anchor_x/anchor_y/scale`；新增公开 `character_packs/placeholder/` 与 `specs/demo_placeholder.json`；golden frame 回归测试；当前 42 条测试通过（含 M2/M3/资产层）。
- 本机 Docker 已启动；Postgres 17 + RabbitMQ 4.4 + Redis 7 实机联调通过：API → outbox → Celery → 3 镜头 6.00 秒占位成片 READY。
- RabbitMQ 4.4 默认禁止 Celery 的临时非独占回复队列，`infra/rabbitmq.conf` 已开启 `deprecated_features.permit.transient_nonexcl_queues`；Celery 升级后复查。
- 脚本来源已改为文章导入 Agent：DeepSeek 理解长文，按 series 章节标签生成问题式小标题、章节目标和逐句口播，产物写入 `script_line` + `episode.script_meta`；`POST /episodes/{id}/actions/import-script` 支持最多 30000 字，导入后进入 SCRIPT_REVIEW。所有台词统一 `speaker=roxy`，洛琪希单人口播。
- 文稿润色 Agent：`POST /episodes/{id}/actions/optimize-script` 在 SCRIPT_REVIEW 阶段做口语化润色，保持章节/句数/说话人不变，校验通过才写回。
- 脚本 API：`GET /episodes/{id}/script`、`PATCH /script-lines/{id}`、`POST /episodes/{id}/script/validate`、confirm-script（校验通过才进 STORYBOARDING）。
- 按主题自动生成脚本（`script_graph`、`script.generate`、confirm-topic、retry/regenerate-script）已于 2026-10-29 移除；历史实现见 §6。
- M3 分镜 Agent 已跑通：`storyboard_graph` 按章节让 DeepSeek 分组镜头，代码做 schema 归一化 + 确定性节奏修复（连续 3 同卡片、角色连续 5、章节末 icon/pure_text、单镜 3–20s、多句镜头必须有 scene/continuity_group）。
- M3 API：generate/retry/regenerate-storyboard、`GET /episodes/{id}/storyboard`、storyboard/validate、confirm-storyboard（进 VOICING）、`PATCH /shots/{id}`、build-render-spec。
- M3 实测：29 句脚本生成 29 镜头、4 种卡片、角色占比 75.9%、节奏校验 valid；confirm 进 VOICING，build-render-spec 生成 29 镜头 spec，静帧已出图。
- LLM JSON 增加 `json-repair` 兜底；分镜单次输出上限提高到 `max(2000, 行数×220)`，避免截断。
- M3 已补：Seedream 生成 Agent 已实现（批量仍按需触发）、半身反应镜头/章首滑入已接入分镜与渲染；剩余 P1 多模态分镜评审、物件/卡片同组位移。
- 资产复用已落地：`asset` 表 + `data/assets` 持久化仓库；已有 3 张背景 + 7 个物件复制入库、56 个角色在原目录索引；`build-render-spec` 自动解析入库的纸纹/木地板。资产库页面支持缩略图 + 点击大图预览（复用 `/api/v1/assets/file`，弹窗展示类型/尺寸/来源/reuse_key/Prompt/路径）。
- `generate_seedream_image.py` 生成前查 `reuse_key`，命中 APPROVED 直接复用；生成后默认以 CANDIDATE 入库，`/assets/{id}/approve` 后才可复用。`scripts/tools/ingest_assets.py` 可批量索引已有图片。
- M4 音色已定：本地 **IndexTTS2** zero-shot 克隆，用户试听长文本后确认“效果非常好”。模型 `IndexTeam/IndexTTS-2` 在 `data/assets/voice/indextts2/`，参考音固定为 `data/assets/voice/indextts2/reference.wav`；RVC v3 / MeloTTS / Piper 已停用并清理，旧模型与工具链约 5GB 已删除。
- M4.1 逐句配音已跑通：`line_audio` 表按 `(script_line, text_hash, voice_key)` 缓存；`voice.episode` 在 media 队列逐句合成，音频按内容寻址存 `data/audio/lines/`，自动回写镜头时长并装配 `audio.wav`（-14 LUFS），句级对齐写入 `episode.audio_meta`；默认自动进入 RENDERING，成片封装真实 AAC 音轨。实测 3 句 / 10.25 秒成片通过。
- M4.2 对齐已跑通：默认句级（`ALIGN_LEVEL=sentence`），`voice.episode` 产出每句 start/end 并写 `audio_meta`，字幕整句显示，不加载对齐模型。字级为可选：`align.episode` 用中文 wav2vec2（`jonatasgrosman/wav2vec2-large-xlsr-53-chinese-zh-cn`）对每句做 CTC 强制对齐，字级时间写入 `audio_meta.lines[].chars` 和 `alignment.json`；模型在 `data/assets/voice/align/wav2vec2-chinese/`（1.2GB），显存不足自动回退 CPU。
- M4.3 质检已跑通（历史，2026-12-17 已移除）：`render.concat` 完成后默认进入 QC；规则检查流参数/时长/响度/对齐/字幕/资产，再按镜头抽首帧+中间帧送 `deepseek-flash` 多模态；结果写 `review` 表与 `episode.qc_meta`。一般视觉问题默认 warning，`QC_VISION_BLOCKING=true` 才作为 error；但 `text_occlusion`/`card_overlap`（角色遮挡卡片或图示文字）固定为 ERROR。QC Tab 显示证据帧和「去修复」，可直接跳到剪辑 Tab 对应镜头；编辑器支持角色高度/缩放/底部距离。图片资产可单独 `POST /assets/{id}/check`。以上功能与相关表/接口/配置均已删除，当前渲染完成直接 `READY`，由用户自行质检。
- **CANCELLED 续跑（2026-12-16）**：取消接口会记录 `episode.cancelled_from`（迁移 `g2b3c4d5e6f7`）；`POST /episodes/{id}/actions/resume` 对 `CANCELLED` 期按记录的原阶段恢复并重新投递任务，旧数据（`cancelled_from` 为空）按已有产物推断阶段（成片→READY、音频→ALIGNING/RENDERING、分镜→VOICING、仅脚本→STORYBOARDING）；无可用阶段返回 409。前端 `CANCELLED` 状态也会显示「续跑」。已用出错视频期 `e4783310...` 实测恢复 VOICING 并重新入队配音。
- M5.1 已跑通：`POST /episodes/{id}/actions/revise-line` 改单句后重置到 VOICING，只重合成变化句、重对齐并重渲染；镜头片段带 hash 缓存，未变化镜头直接复用；`POST /actions/resume` 按当前状态续跑；`workflow.reconcile_nodes` 清理 stale RUNNING 节点；`POST /actions/package` / `POST /actions/publish` 生成本地发布包（视频、封面、SRT、脚本、metadata、音频）。
- 最终视频输出：渲染完成后复制到 `output/YYYYMMDD-HHMMSS_<episode_id前8位>/episode.mp4`，同目录写 `metadata.json`；`episode.output_path` 指向该路径，`episode.output_meta` 记录本地路径与 MinIO URI。MinIO 上传由 `MINIO_UPLOAD_ENABLED` 控制，VM 可设 `MINIO_REQUIRED=true` 强制成功。
- 自动清理（2026-11-02；2026-12-17 随 QC 移除调整）：`workflow.cleanup` beat 任务默认每天清理 `tmp/remotion`（30 天）、`tmp/renders`（7 天）；`tmp/qc` 清理已随质检模块删除；成片只保留最新 `OUTPUT_KEEP_VERSIONS=2` 个版本。`output/` 当前版本、`data/assets`、`data/tools` 不自动删除。
- M6 Remotion 代码生成 Agent 已跑通（2026-10-30）：`app/agents/remotion/` 每镜头调用一次 DeepSeek 生成自由 TSX，Python 生成 `Root.tsx`/Composition（ID 用 `Shot-0001`，组件名 `Shot_0001`）；代码在 Docker 沙箱 `tsc --noEmit` + `remotion compositions` 校验，失败带编译错误重试一次；全部镜头 READY 才 `remotion_meta.enabled=true`，`POST /actions/rerender` 自动切 Remotion，失败直接报错，不再回退 Playwright。
- 镜头级 Agent 修改已跑通（2026-11-02）：编辑器「镜头属性」顶部有修改说明框（早期曾由 QC「去修复」自动带入问题/建议/证据，QC 模块已于 2026-12-17 移除）；`POST /episodes/{id}/remotion/shots/{shot_id}/revise` 将当前 TSX + 说明交给 Agent，仅重生成该镜头，校验通过后自动 rerender。
- Remotion 沙箱镜像 `roxy-remotion:4.0.539` 由 `infra/remotion/Dockerfile` 构建；运行参数 `--network none --read-only --init --user 10001 --cpus 2 -m 3g --memory-swap 3g --pids-limit 256`，`/tmp` 与 `/app/node_modules/.cache` 是限容 tmpfs；容器带 `roxy.pipeline=remotion` label，超时会主动 `docker rm -f`。构建用 `scripts/dev/build_remotion.ps1`，构建后清理本项目悬空镜像并清理 7 天前的 Build Cache（支持时再限制到 2GB）。
- **新期自动 codegen（2026-10-31 补）**：配音/对齐完成后 `start_auto_render` 先排队 `remotion.generate`（`REMOTION_AUTO_CODEGEN=true`），codegen 成功后自动 `start_render`；失败/部分 READY 时标记失败，不回退 Playwright。这样新导入的期不需要手动点「生成 Remotion 代码」。
- Remotion 实测：11 镜头整期真实 DeepSeek 生成 + Docker 渲染 + ffmpeg `-c copy` 拼接 + QC 全通过（最终 `health=OK`，0 warning）。首版因生成代码“浅底浅字”被 QC 报 4 条对比度 warning；补 Skill 配色约束并重生成后消失。最终改为 Claude 暖纸 `PaperCard` + 纯演示镜头混排。生成代码在 `tmp/remotion/<episode_id>/`，不进仓库。
- Remotion 生成质量约束：单个镜头代码 ≤7000 字符/180 行；浅色纸纹背景必须用深色字，白字只能放在 alpha ≥0.75 的深色实底上；有 `character` 时必须画 Roxy。早期不写这些约束时会出现“浅底浅字”与整镜头无角色。
- Remotion 缓存键：`shot_render_hash` 包含 renderer、Remotion 版本、镜像 digest、该镜头 code hash；代码或镜像变化只失效受影响镜头。
- Remotion 字幕（2026-10-30 补，2026-11-02 改样式）：Python 生成 Root 时给每个 Composition 包一层 `SubtitleTrack`，按 `build_timeline` 的句级 chunks（转成镜头内相对时间）显示底部字幕；生成代码不画字幕。当前为深色半透明底 + 白字，`renderer_version=m6.5-black-subtitle`，字幕层变化会让镜头缓存失效。
- Remotion 前端：编辑器「Remotion 渲染」卡片支持整期/单镜头生成、状态表、代码预览、「用 Remotion 重渲染」；API 为 `POST /actions/generate-remotion`、`GET /episodes/{id}/remotion`、`GET /episodes/{id}/remotion/shots/{shot_id}`。
- DeepSeek 输出上限：Remotion 单镜头代码默认 `max_tokens=40960`（`REMOTION_SHOT_MAX_TOKENS`，2026-12-20 从 24576 调高；全片规划 `REMOTION_PLAN_MAX_TOKENS=24576`，从 12000 调高）；6000/8192/16384 都会截断长镜头，尤其开启思考 + 黄金示例后；provider 会检测 `finish_reason=length` 并按失败重试，不再把截断 JSON 当成功。
- 当前阶段仍以角色立绘为主；背景/舞台/演示物件可按需通过 Asset Agent 生成，不再固定暂停。
- AI 主题扩展：需求新增 R-17～R-28（讲解指向/白板/敲键盘/调试翻车/灵光一现/怀疑审视等），核心 6 个提示词在 `character_packs/roxy/ai_pose_prompts.md`（本地）。背景已出纸纹 + 木地板；道具在生成中。
- 代码：`app/agents`、`app/voice`、`app/render`、`app/workflow`、`web/` 均已落地（`app/qc` 已于 2026-12-17 移除）；SSE 与登录权限未接。

---

## 2. 下一步做什么

### 2.1 立即

1. **Remotion 四步优化与创意提示验收（P3）**：用试跑集重跑后抽查构图、逐句切换、字体层级、探针效果，以及新创意提示下每镜是否有 hero moment、相邻镜头视角/尺度/动势是否有明显差异；单镜头不满意可在编辑器里只重新生成该镜头，再「用 Remotion 重渲染」；按需微调探针阈值（`REMOTION_PROBE_FRAMES`）与提示词。
2. **多风格真实渲染抽检**：分别用 Claude 暖纸 / 扁平矢量 / HUD 各生成或重渲 1 个镜头，检查背景、文字按风格原生融入效果、对比度与角色层级。
3. **渲染联网图片抽检**：用一期需要实拍/示意图的镜头跑 `generate-remotion`，检查 Agent 是否按需搜索、下载图片是否正确进入画面且不遮挡角色/文字/图示；在资产库确认 `web_image` 候选的来源链接、许可与水印后再用于发布。
4. **进入 M5.2 成本与监控**：M5.1 已闭环局部修改/续跑/发布包；下一步补 token/TTS 成本报表、告警和运维面板。
5. **M6 二阶段（可选）**：Remotion 代码在线编辑/候选对比、失败自动修复、按镜头类型路由模型、成本统计。
6. **M3 P1 待补**：多模态分镜评审、物件/文字同组位移。

### 2.2 待决事项

| 编号 | 问题 | 现状/建议 |
|---|---|---|
| Q-05 | 2 期并行是否硬指标 | 本地单机先按单期串行；资源足够再开 2 期 |
| Q-06 | `TOPIC_CONFIRMED` 语义 | 按主题生成已移除；该状态仅为历史枚举，新期从 DRAFT 直接导入文稿 |
| Q-07 | 字幕与镜头是否严格 1:1 | 数据模型支持 1:N；MVP 先 1:1 |
| Q-08 | 是否自动上传平台 | 非目标；先做本地发布包 |
| Q-11 | Seedream 立绘尺寸/参考图 | 已确认 1024×1024 可用；立绘尺寸与参考图输入待测 |
| Q-12 | `deepseek-flash` JSON 能力 | 用 Pydantic + JSON 解析兜底；实测后记录 |

---

## 3. 项目结构

当前仓库（全部模块）：

```text
roxy_pipline/
├─ CLAUDE.md / HANDOFF.md / README.md
├─ .env.example / .gitignore / pyproject.toml / uv.lock / alembic.ini
├─ start-dev.bat                     # 一键启动
├─ stop-dev.bat                      # 停止并关闭服务窗口
├─ compose.local.yml                 # 单 Redis（Celery broker）
├─ docs/
│  ├─ AI科普视频Agent系统需求分析文档.md
│  ├─ AI科普视频Agent系统架构选型方案.md
│  ├─ decisions-architecture.md
│  ├─ history/completed-milestones.md
│  └─ assets/roxy_reference.webp     # 本地保留，gitignore
├─ app/
│  ├─ api/
│  │  ├─ main.py                     # FastAPI + web/dist 托管
│  │  └─ routes/
│  │     ├─ episodes/                # crud/script/storyboard/media/render/lifecycle
│  │     └─ assets/shots/series/script_lines/health.py
│  ├─ agents/                        # script / storyboard / asset / remotion
│  ├─ voice/                         # TTS、对齐、音轨
│  ├─ render/                        # Remotion 渲染、编码、时间线
│  ├─ assets/                        # 资产领域 + reuse_key
│  ├─ storage/                       # paths/assets/output 本地文件
│  ├─ providers/                     # llm / imagegen / tts
│  ├─ workflow/                      # Celery、outbox、状态机、cancel、resume/revision
│  ├─ publish/                       # 发布包
│  └─ core/ db/ models/ schemas/
├─ migrations/                       # Alembic
├─ infra/remotion/
│  ├─ Dockerfile
│  └─ template/                      # Node/Remotion 工程骨架
├─ prompts/                          # script / storyboard / remotion / asset
├─ web/                              # React + Vite + Ant Design
├─ tests/                            # 扁平 pytest 用例
├─ scripts/
│  ├─ dev/start_all.ps1              # 一键启动
│  ├─ dev/stop_all.ps1               # 按 PID 停止并关闭窗口
│  ├─ runtime/                       # indextts_server.py / align_words.py
│  └─ tools/                         # check_llm / seedream / ingest_assets 等
├─ character_packs/                  # roxy 本地 pack、placeholder 公开包
├─ data/                             # gitignore：db/assets/voice/tools/backup
├─ output/                           # gitignore：成片
└─ tmp/                              # gitignore：可清理中间产物
```

M1 计划新增的目录见架构方案附录 A：`app/`（api/workflow/agents/domains/providers）、`templates/`、`prompts/`、`assets/`、`character_packs/`、`migrations/`、`tests/`、`web/`。

---

## 4. 环境与约定

### 4.1 模型与接口

| 用途 | 配置 | 状态 |
|---|---|---|
| 文本/代码主模型 | `DEEPSEEK_MODEL=deepseek-flash` | ✅ 可用 |
| 文章导入/润色 | `DEEPSEEK_MODEL=deepseek-flash` + `prompts/script/` | ✅ 真实调用已验证 |
| 文本备选/A-B | `ARK_MODEL_STRONG=doubao-seed-2-1-pro-260915` | ✅ 可用 |
| 图像素材 | `ARK_IMAGE_MODEL=doubao-seedream-5-0-pro-260628` | ✅ 可用（原创角色/背景；洛琪希会被版权过滤） |
| 视觉检查 | —（质检模块已移除） | 成片与图片由用户自行检查 |
| TTS | `TTS_PROVIDER=indextts2` + `data/assets/voice/indextts2/` | ✅ 本地可用（IndexTTS2 zero-shot） |

- DeepSeek Base URL：`https://api.deepseek.com`
- 火山方舟 Base URL：`https://ark.cn-beijing.volces.com/api/v3`
- IndexTTS2：独立 Python 3.11 环境 `data/tools/indextts-venv`（torch 2.8 cu128）；`app/providers/tts.py` 自动拉起 `scripts/runtime/indextts_server.py`（`127.0.0.1:8765`，模型常驻）；8GB 显存用 fp16 + Wav2Vec2-BERT 放 CPU；长文本实测 RTF 1.75。
- 对齐：默认 `ALIGN_LEVEL=sentence`，字幕整句显示，不运行 wav2vec2；字级模式设 `ALIGN_LEVEL=char`，同一 Python 3.11 环境运行 `scripts/runtime/align_words.py`；模型 `data/assets/voice/align/wav2vec2-chinese/`；默认 `ALIGN_DEVICE=cuda`，与常驻 TTS 抢显存时脚本会自动回退 CPU。
- 校验脚本：`python scripts/tools/check_llm.py --live`（DeepSeek 必检，Ark 可选）；`--require-ark` 把 Ark 当必检。
- 图像生成测试产物在 `tmp/seedream_probe.png`（gitignore）。

### 4.2 本地渲染环境（M1）

- 依赖安装（PyPI 直连容易卡，国内镜像更快）：
  `UV_DEFAULT_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple uv sync`
- 渲染依赖：Remotion 镜像 `roxy-remotion:4.0.539`（Docker）+ ffmpeg；Playwright 已移除。
- ffmpeg 用 `imageio-ffmpeg` 自带二进制（`imageio-ffmpeg==0.6.0`，含 libx264/AAC），本机不需要系统 ffmpeg。
- 测试：`uv run pytest -q`
- 渲染由 Celery/Remotion 执行；旧的 `render_demo.py` 和静帧脚本已删除。
- 当前单进程速度约 **0.53 秒/帧**；10 分钟片约 2.3 小时，后续必须并行 render worker。

### 4.2.1 API（M1.1）

- 本地默认 SQLite，先迁移再启动：
  `uv run alembic upgrade head`
  `uv run uvicorn app.api.main:app --reload --port 8000`
  打开 `http://127.0.0.1:8000/docs`；`web/dist` 存在时 `/` 直接打开前端。
- 数据文件：`data/db/roxy.db`。不再提供 Postgres/MinIO 配置。
- 端口：API 8000、Redis 6380；Remotion 只在 Docker 内部运行。

### 4.2.2 队列与 render worker（M1.2）

- `.env` 本地默认：`DATABASE_URL=sqlite+aiosqlite:///./data/db/roxy.db`、`REDIS_URL=redis://localhost:6380/0`、`CELERY_BROKER_URL=redis://localhost:6380/0`。
- 启动 Redis 和迁移：
  `docker compose -f compose.local.yml up -d`
  `uv run alembic upgrade head`
- 分别启动：
  `uv run uvicorn app.api.main:app --reload --port 8000`
  `uv run celery -A app.workflow.celery_app worker -Q workflow,agent,render -l info -c 1`
  `uv run celery -A app.workflow.celery_app worker -Q media -l info -c 1`
  `uv run celery -A app.workflow.celery_app beat -l info -s data/celerybeat-schedule`
- `-c` 是同时渲染的 Chromium 数量；单机 SQLite 建议固定 `-c 1`，避免并发写。
- media worker 常驻 IndexTTS2（GPU），并发必须为 1；Windows 调试同样加 `--pool=solo`。
- Windows 本机 Celery 默认 prefork 不可用：调试加 `--pool=solo`（单并发）。
- Windows 一键启动（本地极简模式）：双击仓库根目录 `start-dev.bat`（内部 `scripts/dev/start_all.ps1`），只启动 Docker、单个 Redis 容器、API、两个 worker 和 beat；前端由 FastAPI 托管 `web/dist`，默认 SQLite + 本地文件系统，不启动 Postgres/RabbitMQ/MinIO。`-Dev` 参数会额外启动 Vite。
- 停止服务：双击 `stop-dev.bat` 或运行 `scripts/dev/stop_all.ps1`，按 `data/run/*.pid` 关闭整棵进程树，并 `docker compose -f compose.local.yml down` 停止 Redis（数据卷保留）；启动脚本每次会先清理上次残留的空窗口，避免服务窗口越积越多。只想保留 Redis 时加 `-KeepRedis`。
- Celery broker 固定为 Redis：`CELERY_BROKER_URL=redis://localhost:6380/0`，不再回退 RabbitMQ。
- 队列：`workflow`（状态推进/outbox 补投）、`agent`（`storyboard.generate`）、`media`（`voice.episode` / `align.episode`）、`render`（`render.episode` / `render.shot` / `render.concat`）。
- 触发真实队列渲染：通过前端视频期详情页或对应 API 动作发起；旧的队列 demo 脚本已删除。
- beat 每 5 秒执行 `workflow.dispatch_outbox`，把 PENDING 事件投到 Redis；失败按指数退避，5 次后置 FAILED。
- `CELERY_TASK_ALWAYS_EAGER=true` 只用于任务级测试；在 async dispatcher 里同步执行 task 会和事件循环冲突。

### 4.2.3 文章导入与文稿润色（取代 M2 主题生成）

- 唯一的脚本来源是文章导入：`POST /api/v1/episodes/{id}/actions/import-script`，body 为 `{article, optimize, instructions}`；最多 30000 字（`SCRIPT_ARTICLE_MAX_CHARS`）。
- 导入同步调用 DeepSeek（不投队列），按 series 章节标签生成问题式小标题、章节目标和逐句台词；写 `script_line`，`episode.script_meta` 记录 summary/outline/article_chars/validation。
- 所有导入台词统一写 `speaker=roxy`，由洛琪希单人口播；校验不再限制洛琪希 15 字或台词占比，单句统一 ≤50 字。
- 导入后进入 SCRIPT_REVIEW；校验不通过会保留稿件并标 WARNING，`confirm-script` 仍返回 409。
- 润色：`POST /api/v1/episodes/{id}/actions/optimize-script`（`{apply, instructions}`），保持章节/句数/说话人不变，校验通过才写回，`script_meta.optimization` 记录修改句数。
- 查看脚本：`GET /api/v1/episodes/{id}/script`；编辑单句：`PATCH /api/v1/script-lines/{line_id}`；重新校验：`POST /api/v1/episodes/{id}/script/validate`。
- `POST /api/v1/episodes/{id}/actions/confirm-script` 通过后进 STORYBOARDING。
- Prompt 在 `prompts/script/article.md` 与 `prompts/script/optimize.md`。
- 取消：`POST /api/v1/episodes/{id}/actions/cancel` 把状态转 CANCELLED；media/render 任务在检查点抛 `TaskCancelled` 停止重试。
- 删除：`DELETE /api/v1/episodes/{id}`，运行中状态返回 409，只清 DB 关联行，不动 `output/` 与 MinIO 成片。

### 4.2.4 分镜 Agent（M3）

- 确认脚本后 episode 进入 STORYBOARDING，再调 `POST /api/v1/episodes/{id}/actions/generate-storyboard`；任务投到 `agent` 队列。
- 查看/校验分镜：`GET /api/v1/episodes/{id}/storyboard`、`POST /api/v1/episodes/{id}/storyboard/validate`。
- 编辑单镜头：`PATCH /api/v1/shots/{shot_id}`，支持 card_type / character_image / character_position / duration_ms / bg / transition / motion；修改后会自动重算节奏。
- `POST /api/v1/episodes/{id}/actions/confirm-storyboard` 校验通过后进入 VOICING。
- `POST /api/v1/episodes/{id}/actions/build-render-spec` 把 shot 表转成 `EpisodeSpec` 存回 `episode.render_spec`，之后可直接调 `actions/render` 渲染。
- 节奏规则是纯函数（`app/agents/storyboard/rhythm.py`）；LLM 只负责语义选镜，违规由确定性修复器兜底，最多修 4 轮。
- 分镜生成使用 `prompts/storyboard/`；`shot.cache_key` 由台词文本、卡片类型、payload、角色图和模板版本计算。

### 4.2.5 资产持久化与复用（M3.1）

- 已有图片入库：`uv run python scripts/tools/ingest_assets.py`；会把 `tmp/seedream_assets` 的背景/物件复制到 `data/assets`，角色包在原目录索引，写入 `asset` 表。
- `asset.reuse_key` 是复用的唯一键：背景 `bg:paper:light` / `bg:floor:wood` / `bg:wood:table`，角色 `character:<pack>:<id>`，物件 `prop:<name>`。
- `build-render-spec` 会优先解析 `APPROVED` 的背景/地面资产；找不到才退回 placeholder。
- 生成前先查复用键：`generate_seedream_image.py --reuse-key bg:paper:dark --asset-type background`；命中 APPROVED 时不会调用 Seedream。
- 新生成图默认 `CANDIDATE` 入库，人工筛选后 `POST /api/v1/assets/{id}/approve` 才可复用；拒绝用 `/reject`。
- 查询资产：`GET /api/v1/assets?type=background&status=APPROVED` 或 `?reuse_key=...`。
- 资产库管理：`DELETE /api/v1/assets/{id}` 删除记录并仅清理 `data/assets` 下无其他记录引用的文件；`GET /api/v1/assets/{id}/download` 下载原图；`POST /api/v1/assets/export`（`{"ids":[...]}`）导出含 `manifest.json` 的 ZIP；`POST /api/v1/assets/import` 直接以 ZIP 字节为请求体导入，按 `reuse_key` 跳过已存在项并返回 `total/imported/skipped/failed/errors`。
- 本机 `ASSET_ROOT=./data/assets`；VM 用 `/data/assets`（数据盘），备份时一起备份 `data/assets` 和 `character_packs/`。

### 4.3 Git 与提交

- Remote：`origin` → `https://github.com/Tsuki11111/roxy-pipeline.git`
- 分支：`main`
- 提交信息：Conventional Commits，描述中文；例：
  - `docs: 补充 M1 渲染链路设计`
  - `feat(render): 增加镜头级 ffmpeg 编码`
- **不要提交**：`.env`、`docs/assets/roxy_reference.webp`、`tmp/`、`data/`、私有 `character_packs/*`。

### 4.4 Docker 与端口

- 运行目标：Windows 单机；Docker 仅用于 Redis 和 Remotion 沙箱，不再有 VM 部署。
- **本地栈**：`compose.local.yml`（project `roxy-local-min`）只起 `roxy-local-min-redis`，数据卷 `roxy-min-redis-data`，AOF 持久化。
- **配置来源**：本地 `.env` 用 `.env.example`；`.env.vm.example` 已删除。
- **后端解耦**：数据库、Redis、API 地址全部经 `app/core/config.py` 的 `Settings` 读取；业务模块不得出现 `localhost` 或容器名。
- 端口：API 8000、Vite 5173、Redis 6380；Remotion 容器只在 Docker 内部运行。
- 数据目录：`data/db`、`data/assets`、`output/`、`tmp/`；升级/重装前手动备份。
- 根分区约 18GB 不够；数据盘挂 `/data`，`PGDATA`、`MINIO_DATA`、备份都指过去。
- MinIO 预签名 URL 要区分 `MINIO_INTERNAL_ENDPOINT`（容器内 `http://minio:9000`）与 `MINIO_PUBLIC_ENDPOINT`（浏览器可访问的外部地址）。

### 4.5 渲染约定

- 输出规格：1920×1080、25fps、H.264/AAC 48kHz。
- 所有动画由 `renderAt(tMs)` 计算，禁用 CSS animation / `Date.now()` / `Math.random()`；随机用固定 seed。
- 角色切换按镜头自己的 `start_ms` 初始化；`character_from` 提供上一镜角色，新角色从最近侧屏幕外 280ms 冲入，旧角色 80ms 模糊让位；换镜时卡片与字幕直接切换，不做透明淡入。
- 镜头片段编码参数必须完全一致，最终 `-c copy` 拼接。
- 含文字卡片用 HTML；Seedream 只做背景/舞台/演示物件（无文字空壳）。
- 背景/演示物件生成后固定资产化，不每期重生成。
- Remotion 为唯一渲染器；Playwright 已移除。Remotion 输出经 ffmpeg 统一为 1920×1080/25fps/H.264/yuv420p/CRF18，保证 `-c copy` 拼接。
- Remotion 代码只存在于 `tmp/remotion/<episode_id>/`；`remotion_shot` 表记录 code_hash/status/input_hash。
- 生成代码约束：单镜头 ≤7000 字符；浅底必须深字，白字必须有深色实底；有 `character` 必须出现 Roxy；不能用随机/时间/CSS 动画。
- 布局与文字约束：Remotion 不做关键词标签；不再使用统一卡片组件或 `card_style` 排期，文字由生成代码按当前视频风格指南原生融入画面（风格原生材质/排版，与图形、背景同层），按需出现，纯演示镜头可不放文字。文字/图形切换位移 ≥300px、缩放变化 ≥0.3、旋转 ≥5° 或 rotateY ≥45°；风格指南另有节奏要求（如玻璃拟态慢节奏、包豪斯机械无弹跳）时从其规定。
- 字体约束：模板与生成代码的 `fontFamily` 只用从 `../theme` 导入的 `FONT_FAMILY`（无衬线，`"Noto Sans CJK SC"` 优先）、`FONT_SERIF`（衬线，`"Noto Serif CJK SC"` 优先）或 `FONT_MONO`（等宽/像素感，`"Noto Sans Mono CJK SC"` 优先），禁止自写字体栈。镜像内 `/etc/fonts/conf.d/99-roxy-zh-cn.conf` 强制通用族优先简体中文字形，避免回落到日文字形出现“复”“门”等错字。
- 镜头分组：`shot_line` 关联 1–4 句连续台词，单镜 3–20 秒；详细讲解保持一个镜头，用 `<Sequence>` 演分子动画；章节台词 ≥4 句时至少一个多句镜头。
- 视觉连续性：`continuity_group` + `scene`（setting/entities）同组共享；Remotion 同组按 seq 串行生成，后一镜 payload 带 `previous.code`，实体节点必须带 `data-entity="<id>"`，缺失重试一次后失败。
- 镜头级 Agent 修改：编辑器「镜头属性」顶部有「让 Agent 修改这个镜头」输入框。提交 `POST /episodes/{id}/remotion/shots/{shot_id}/revise`（`instruction`）后，后端把当前 TSX + 修改说明交给 Remotion Agent 只重生成该镜头，校验通过后自动重渲染；其他镜头复用缓存。
- 视频风格：`episode.style_ids` 是逗号语义的 JSON 字符串列表（多选，空列表回退 Claude 暖纸），`episode.group_styles` 是分镜组固定风格映射；分组 key 用 `continuity_group`，无分组的镜头 key 为 `shot:<shot_id>`。`PUT /style` 只改风格列表/保留分组（不触发重生成）；`PUT /style/group` 改单组、`PUT /style/groups` 批量改组并保存；保存时以 `remotion_meta.group_styles` 为基线，只把生效风格变化的分镜组 `shot_ids` 传给 `start_remotion_codegen(auto_render=True)`，其余镜头靠 `input_hash` 缓存复用。风格指南在 `prompts/remotion/styles/`，修改任意指南会使 `prompt_hash` 变化并失效全部镜头。
- 渲染联网图片：`app/agents/remotion/web_images.py` + `prompts/remotion/web_images.md`。每个镜头首次生成（或带修改说明重生成）时调用 DeepSeek `deepseek_web_search` 服务端工具；只接受直接图片 URL，宿主下载并规范化（长边 ≤1600px）后保存 `data/assets/web_image/<checksum16>.<ext>`，同时写入 workdir `public/assets/` 与 `web_images.json` sidecar；资产行 `type=web_image`、`source=web_search`、`status=CANDIDATE`，`reference` 存来源页面，`meta` 存 `image_url/source_url/site/license/description`。payload 增加 `web_images`（字段 `static_file/title/description/site/license/source_url`）并把图片追加进 `assets`（`kind=web_image`）；生成代码只能用 `Img` + `staticFile` 引用，禁止外链。搜索/下载失败只记 warning 并继续生成。缓存：`input_hash` 已包含注入后的 `web_images`/`assets`，命中缓存时从 sidecar 恢复图片文件，不重复联网搜索。开关 `REMOTION_WEB_SEARCH_ENABLED` / `REMOTION_WEB_SEARCH_MAX_IMAGES` / `REMOTION_WEB_SEARCH_TIMEOUT_S`。
- 角色层级：`Stage` 使用 `isolation:isolate` 建立层叠上下文，`Character` 固定 `zIndex:-1`，所有 SVG/图形/文字在其上方；渲染前会把 `infra/remotion/template/src/components` 同步到现有 workdir，`renderer_version=m6.5-black-subtitle` 使旧片段缓存失效。
- 角色动效：有 `character` 的镜头必须有入场（offsetX ±400–600、opacity 0→1、scale 0.94→1、rotate ±2°）、呼吸轻摆和至少一次手势/让位；生成检查会拒绝只有 `src/side/height` 的静态 `<Character>`。
- 背景与字幕：`Stage` 按当前 `StyleProvider` 渲染风格背景（默认 Claude 暖纸：纸纹 + 底部浅阴影 + 手绘星；其余 15 种 MG 风格使用各自背景装饰），不再使用旧纸纹/木地板资产；`SubtitleTrack` 为深色半透明底 + 白字圆角字幕条。
- 改动 `infra/remotion/template/` 后必须重建镜像 `roxy-remotion:4.0.539`，否则沙箱仍用旧组件。根目录 `.dockerignore` 只保留 `infra/remotion/template` 作为构建上下文，Dockerfile 的 apt 源使用阿里云镜像；否则会把 `data/output/tmp` 共十几 GB 送进 Docker，且 `deb.debian.org` 在国内容易卡死。
- Remotion 字幕由 Root 里的 `SubtitleTrack` 统一叠加（bottom 40，深色半透明底 + 白字字幕条）；生成代码不画字幕，y 940–1080 的底部区留给字幕。
- 画面长段文本由生成代码直接按当前风格绘制（JSX/SVG 文字 + 该风格材质/排版），Python 只负责底部字幕 `SubtitleTrack`。文本长度和分段由模型决定，优先直接用 `narration`/`card.text` 的长段，不得扩写原文。
- Docker 不可用或镜像缺失时 Remotion 生成失败，期次标记失败；`REMOTION_ONLY=true` 下不回退其他渲染器。

### 4.6 资产生产分工

| 资产 | 生产者 | 说明 |
|---|---|---|
| 洛琪希等版权角色立绘 | 用户（ChatGPT/豆包/自绘） | 系统不调用 Seedream；pack 在 `character_packs/roxy/`，不提交公开仓库 |
| 背景/舞台层 | Seedream | 纸纹、木纹台面、桌面 |
| 演示物件 | Seedream | 终端/浏览器/气泡卡片外框、道具；只出无文字空壳 |
| 含文字画面 | React/Remotion 代码 | 文字和版式由生成代码按当前风格绘制 |
| 图标 | SVG 优先；需要 AI 版时 Seedream 图标表 | 统一线条风格 |
| 封面/片头片尾 | Seedream + 模板 | 复用背景，不每期重生成 |

Seedream 首版约 12–17 张：背景 3–4、演示物件 6–8、图标表 1、封面/片头片尾 2–4。

---

## 5. 踩过的坑 / 已知风险

### 5.1 GitHub 推送网络不稳

- `gh repo create` 可能返回 `unexpected EOF` / 500，但仓库实际已创建；先用 `gh repo view` 确认，再补 remote。
- `git push` 可能报 `schannel: server closed abruptly` / `Internal Server Error`；先 `git ls-remote origin main` 确认是否真的没推上去，再重试。
- 本机 GitHub SSH 未配置（`git@github.com: Permission denied (publickey)`），目前走 HTTPS。
- 若推送报错但 `gh repo view` 能看到 commit，按“实际成功”处理，不要重复 force push。

### 5.2 火山方舟模型状态

- `/models` 只返回平台目录，**不代表账号已开通**。
- `ModelNotOpen` = 模型存在，但未开通；去控制台「开通管理 / 模型广场」开通。
- `InvalidEndpointOrModel.NotFound` = 模型/接入点不存在，或当前账号无权限；换模型或找商务。
- Seedream 的 `SetLimitExceeded`（HTTP 429）= 账号处于“安全体验模式”且达到用量上限；在开通管理页调整/关闭安全体验模式。
- 换 Key 前先看错误码：`ModelNotOpen` 不是 Key 错误，别反复重置 Key。
- 当前账号无可用豆包视觉模型；质检模块已移除，不再需要视觉质检模型。

### 5.3 模型路由

- DeepSeek Key 只开放 `deepseek-flash`；不要调用 `deepseek-v4-pro`，即使 `/models` 里能看到。
- `deepseek-flash` 是文本/代码主模型，不是“廉价小模型”；豆包 Pro 仅备选/A-B。
- 不要把 Chromium/ffmpeg 放进 LangGraph 节点；图只做 AI 决策。
- 含文字卡片永远用 HTML，不要用图像模型生成。

### 5.4 素材与版权

- 公开仓库不提交洛琪希参考图/立绘；`docs/assets/roxy_reference.webp` 已 gitignore。
- Seedream 版权过滤：带“洛琪希”名字、参考图，或高度相似的“蓝发魔女 + 长风衣”描述，会返回 `OutputImageSensitiveContentDetected.PolicyViolation`；不要用改词/裁剪参考图的方式绕过。AI 生成只用于原创角色/背景/装饰；洛琪希 pack 自绘或外包。
- ChatGPT 在线生图可用于本地洛琪希候选（用户自用、非商业）；产物只放 `character_packs/roxy/`（gitignored），不要提交公开仓库。处理脚本：`scripts/tools/prepare_character_asset.py`。
- 豆包生成图右下角有“豆包 AI 生成”水印；不要直接入成片。脚本可用 `--keep-largest-component` 排除孤立水印；使用前先确认豆包条款是否允许去除/隐藏水印。
- 原创角色/背景 AI 生成后必须人工筛选、去背景、统一尺寸、入库；不要每期重生成。
- AI 生成的洛琪希衍生图仍受 C-01～C-06 约束；生成服务条款也要看。
- 字体/BGM 只用 OFL 或已授权素材。

### 5.5 环境

- 本机 Python 可用；Docker Desktop/WSL2 尚未验证。
- **IndexTTS2 常驻内存**：本机实测常驻服务私有内存约 17GB，系统提交上限只剩 3–4GB；字级模式下再启动对齐子进程加载 1.2GB wav2vec2 会报 `DefaultCPUAllocator: not enough memory`。`align.episode` 会先 POST IndexTTS2 `/shutdown`（`ALIGN_STOP_TTS=true`）释放内存，再跑对齐；配音结束也会主动停服务（`TTS_UNLOAD_AFTER_VOICE=true`），下次配音自动重启。默认句级模式不加载对齐模型，但保留这些回收逻辑。16GB 本机不要关闭该行为。
- **IndexTTS2 启动 OSError 1455（页面文件太小，2026-12-16 修复）**：非管理员 16GB 本机可用提交内存约 11GB，而默认加载会在 CPU 同时持有 GPT 随机权重 + 3.3GB 权重文件、Wav2Vec2Bert 随机权重 + 2.2GB 权重，加载阶段提交内存耗尽，`safe_open` 直接报 1455。`scripts/runtime/indextts_server.py` 已做低内存加载补丁：GPT 改为 `meta` 初始化 + `torch.load(mmap=True)` + `load_state_dict(assign=True)` 并重建 3 类非持久化 buffer（`pe`/`bias`/`masked_bias`）；Wav2Vec2Bert 改为 `low_cpu_mem_usage=True` + `torch_dtype=torch.bfloat16`，`get_emb` 自动按模型 dtype 转输入并在 CPU 算完转回 GPU。实测冷启动约 30s、首句合成约 13s。不要改回默认加载，除非本机页面文件/提交上限已调大。
- VM 根分区 18GB 不能放 MinIO 数据；先挂数据盘。
- 2 期并行需要约 8–16 vCPU / 32GB；资源不足先单期串行。

### 5.6 M1 渲染环境

- PyPI 直连会卡住：`uv sync` 用 `UV_DEFAULT_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple`。
- Playwright 1.64 需要新 Chromium（1248），本机只有 1217；把 `playwright` 钉在 `==1.59.0`，避免重下浏览器。
- 本机没有系统 ffmpeg；用 `imageio-ffmpeg` 自带二进制，已确认有 libx264/AAC。
- 单进程渲染约 0.53 秒/帧：300 帧 12 秒片约 160 秒；10 分钟片约 2.3 小时，必须并行化。
- **不要假设逐镜头渲染从 t=0 开始**：必须用镜头 `start_ms` 初始化，否则会拿第 1 镜角色做过渡，出现空白帧、拉伸和错误平移。
- `specs/demo_episode.json` 引用本地 `character_packs/roxy/` 和 `tmp/seedream_assets/`；这些不进公开仓库，公开复现需要 placeholder pack。
- Windows 控制台输出中文可能乱码，不影响文件；需要时设 `PYTHONUTF8=1`。
- 本机 Docker Desktop 未启动：`compose.infra.yml` 只做了 `docker compose config` 校验，实际容器启动要在 VM 上验证。

### 5.7 Remotion 沙箱与生成

- Composition ID 不能含下划线，用 `Shot-0001`；组件导出名仍是 `Shot_0001`。
- `--read-only` 下 Remotion/Chromium 会写 `/app/node_modules/.cache`，必须挂 tmpfs，否则 `EROFS`。
- Windows Git Bash 下 Docker `--mount` 路径要做 `MSYS_NO_PATHCONV=1`，否则盘符被改写。
- DeepSeek 单镜头代码很长：`max_tokens=6000/8192` 都会截断长镜头（表现为空 content 或半截 JSON）；现用 16384，并检测 `finish_reason=length`。
- 生成代码不能用 `staticFile()` 二次包裹 `Stage` 的 `bg/floor`；模板用 `assetSrc()` 兼容“资产名或已解析 URL”。
- `Card` 同时接受流水线类型（`chat_bubble`/`pure_text`）和原型别名（`chat`/`pure`）；chat 气泡渲染 `body` 以支持 `lines`。
- 部分镜头生成成功时 `remotion_meta.enabled` 必须保持 `false`，否则 Root 缺 Composition 会渲染失败。
- 模型默认会写浅色字：必须在 Skill 里明确“浅底深字 / 白字必须有深色实底”，否则会出现 QC 报的文字不可读。
- 旧 `Card` 是绝对定位、`zIndex=4` 的 820px 白块，模型把图表画到同一区域会被整块盖住。现禁止 Remotion 使用 `TerminalCard`/`Card`/`Label`/`Caption`/`Board`；2026-12-17 起 `PaperCard` 与 `card_style` 排期也已移除，改为各风格原生文字融入，生成检查仍会拦截统一卡片组件。
- 沙箱只装 `fonts-noto-cjk`，CSS 写 `"Noto Sans SC"` 等名称并不存在，且无 `lang` 时 fontconfig 会把 `sans-serif` 回落到 `Noto Sans CJK JP`，导致“复”“门”等字出现日式写法。已用 `theme.ts` 的 SC 字体栈 + `infra/remotion/fonts.conf`（安装为 `/etc/fonts/conf.d/99-roxy-zh-cn.conf`）修复；改字体配置或模板后必须重建镜像。
- 前端判断“已有 Remotion 代码”依赖 `EpisodeRead.remotion_meta`；该字段曾在 schema 中遗漏，导致风格切换不弹重生成确认框，现已补上。
- 分镜组风格只在点击「保存并重渲染」时保存并排队 `remotion.generate`（READY 等状态）；增删风格列表不触发重生成。若 `current_node` 非空会 409。测试时不要拿用户的真实成片期做切换验证，可用临时期测完删除。
- DeepSeek 联网工具（Chat Completions）：声明 `tools: [{"type":"deepseek_web_search"}]` 时 `response_format` 必须为 text（传 `json_object` 会 400），`temperature` 等参数被忽略，`tool_choice` 不能强制指定工具；所以 `chat_web_search_json` 不带 `response_format`，靠提示词约束 + `extract_json` 容错解析。服务端搜索工具本身不计费，只算 token。
- 纯文本提问不会触发 DeepSeek `image_search`（`tool_image_search=0`，`image_search` 只在用户消息带图片时触发）；本项目用的是文本深度搜索，由模型打开网页后返回可直接下载的图片 URL。实测模型有时会返回图库/带水印页面或下载失败的链接，下载前必须校验格式/大小并记录来源与许可。
- 本机代理/TUN 的 fake-IP DNS 会把公网域名解析到 `198.18.0.0/15`（`ipaddress.is_global == False`）；SSRF 防护不能只用 `is_global`，`web_images._is_public_host` 允许域名解析到该网段，但仍拒绝本机/内网/保留地址字面量。
- 联网图片注入后重算 `input_hash` 时，必须排除运行时字段 `input_hash` 和 `skip`，否则第二次 codegen 不会命中缓存、会重复调用模型（搜索本身仍受 `has_existing` 保护不会重复）。
- P3 布局探针 `scripts/probe.mjs` 在镜像内 `/app/scripts/probe.mjs`；改模板后必须先重建 `roxy-remotion:4.0.539`，否则 `probe_workdir` 找不到脚本。镜像复用缓存 Chromium，改模板只触发最后 COPY 层（`remotion browser ensure` 层仍约 5 分钟，不要中断）。
- 探针默认只在 92% 帧检查，避免入场动画中途误报；黄金示例中 `Kicker` 位于 top 0 时，84/68px `Headline` 字形包围盒会向上溢出约 11–13px，`Headline` 需 top ≥46；`display` 132px 字形上溢约 25px（big-number 示例 Kicker top14 / Headline top78 / caption top258）。
- 探针问题按 `[probe] shot_XXXX frame=...` 行定位；重试经 `_retry_feedback` 包装后作为 `error_feedback` 传给重生，失败镜头写入 `error="布局探针未通过：..."` 与 `failures`，其余镜头可 READY（partial）。`tests/conftest.py` 设 `REMOTION_LAYOUT_PROBE_ENABLED=false`，测探针时在用例内 monkeypatch `settings.remotion_layout_probe_enabled=True` 并 mock `docker.probe_workdir` / `validate_workdir`。
- 改了 `prompts/remotion/styles/*.md`（追加设计系统约束）、`prompts/remotion/` 任一提示词、patterns 文档或 `SKILL.md` 会改变 `prompt_hash`/`plan_prompt_hash`/`style_hash`，旧 READY 镜头与缓存 `visual_plan` 下次 codegen 重新生成；这是预期缓存失效。

---


## 6. 历史记录

已完成里程碑的详细记录已归档到 [docs/history/completed-milestones.md](docs/history/completed-milestones.md)；本文只保留当前状态、下一步和仍然有效的坑。
