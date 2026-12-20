# 架构决策记录

| 项目 | 内容 |
|---|---|
| 状态 | 已确认 |
| 日期 | 2026-10-30 |
| 关联文档 | [需求分析文档](AI科普视频Agent系统需求分析文档.md)、[架构选型方案](AI科普视频Agent系统架构选型方案.md) |

---

## ADR-014：Remotion 模板基础件（P1）与全片视觉规划（P2）

### 背景

逐镜头自由生成 Remotion TSX 时，42 个镜头彼此独立：每个镜头重新发明图标、箭头、缓动和构图，容易风格/母题断裂、代码冗长、反复触发布局与动作校验重试；同时全片缺少统一的视觉主线，相邻镜头缺少衔接规划。手工版视频的优势在于统一的设计 tokens、可复用基础件、按镜头类型沉淀的构图模式，以及全片预先安排的视觉叙事。需要在不破坏「Remotion 唯一渲染器、固定依赖宇宙、Docker 沙箱、无统一卡片」边界的前提下，把这些优势沉淀进自动流程。

### 决策

- **P1 模板基础件**：模板 `StyleTheme.tsx` 为 16 种风格补语义 `tokens`；新增 `motion.ts`（`enterStyle/ip/sp/EASE_OUT/EASE_INOUT`）、`Glyph.tsx`（统一线性图标）、`shapes.tsx`（`Arrow/Connector/Rule`）。基础件是可选的辅助，不替代各风格原生材质，也不引入统一卡片组件；修改模板后重建 `roxy-remotion:4.0.539` 镜像。
- **构图模式库**：在 `prompts/remotion/patterns/*.md` 沉淀 8 种构图配方（隐喻场景、对比、流程管线、分层堆栈、大数字、时间线、解剖标注、分栏），只规定结构与动效蓝本，不绑定配色/字体/材质。
- **P2 全片视觉规划**：逐镜生成前用当前文本模型做一次规划（`planner.py` + `plan_system.md`/`plan_episode.md`），输出 `throughline / motifs / sections / shots`，存入 `episode.visual_plan` 与 `visual_plan_hash`（迁移 `j5e6f7a8b9c0`）；规划只决定「画什么、怎么组织、母题是什么」，风格指南仍决定「怎么画」。
- **缓存与局部重生成**：规划输入 hash 覆盖剧集上下文、分镜文本/结构、规划提示词/模式文档、模型，不含风格；风格切换复用 plan，脚本/分镜/规划提示变化才重算。单镜 payload 注入共享规划、本镜方案、章节方案与相邻镜头摘要；单镜 `input_hash` 包含规划切片与模式 id；`prompt_hash()` 递归覆盖所有提示词/模式/风格文档与 Skill。
- **降级与校验**：规划失败或校验失败带错误重试一次，仍失败则使用确定性 `fallback_visual_plan`，不阻塞渲染；`shot_plan.motif_ids` 对应节点必须带 `data-motif="<id>"`，缺失由静态检查打回重试。`REMOTION_VISUAL_PLAN_ENABLED`（默认 true）可关闭规划，`REMOTION_PLAN_MAX_TOKENS=24576` 控制规划输出。`GET /episodes/{id}/remotion` 返回 `visual_plan`。

### 理由

1. 基础件与 tokens 降低每镜重复代码量，让模型把输出预算花在内容图形与构图上，减少行数/字符数超限与编译错误。
2. 构图模式库把「好镜头」的结构经验变成可复用提示词，同时保留自由 TSX 的表达力，不退回固定模板。
3. 全片规划解决跨镜头母题、节奏与构图重复问题；规划调用只有每期一次，成本远低于逐镜试错。
4. 规划 hash 不含风格，避免切换风格时重复规划；规划切片参与单镜 hash，只在相关镜头变化时重生成，保持缓存有效。
5. 确定性 fallback 保证规划服务不可用或输出异常时不阻塞现有自动流程；不引入视觉质检模型或新 QC 状态，符合现有边界。

### 代价与风险

- 每期新增一次规划 LLM 调用（约 4–12k 输出 tokens 上限）；规划质量仍取决于模型，提示词/模式库需按实际成片迭代。
- 所有镜头 payload 增加规划切片，输入 token 会上升；规划切片使全片改动可能影响多个镜头的缓存，但风格切换不触发重规划。
- 模板/Skill/提示词改动会改变 `prompt_hash`，导致已有 READY 镜头下次 codegen 重新生成；模板改动还需重建镜像。
- `data-motif` 与 `must_show` 检查只能验证「出现」而非视觉质量；最终效果仍需人工抽检。

### 重新评估触发条件

- 规划引入后成片质量提升不明显或规划 token 成本过高：缩小规划范围（仅 sections/motifs 或按分镜组规划）或默认关闭 `REMOTION_VISUAL_PLAN_ENABLED`。
- 规划校验失败率长期偏高：扩充/简化模式库，增加结构化输出约束或按分镜组局部 replan。
- 需要进一步保证布局/重叠/空白：再评估可选的沙箱确定性布局探针（Remotion renderStill + DOM 边界检查，开关控制），仍不引入视觉质检模型或新 QC 状态。

---

## ADR-012：本地单机运行时，移除 PostgreSQL/RabbitMQ/MinIO 和 Playwright

### 背景

原方案面向 Ubuntu VM 和多 worker 部署，使用 PostgreSQL 作为状态事实源、RabbitMQ 作为 Celery broker、MinIO 作为对象存储。项目实际变为个人 Windows 单机使用，且目标改为 GitHub 下载后一键安装；继续维护四容器完整栈会显著增加安装门槛、内存占用和故障面。

### 决策

- 运行时只保留本地单机栈：SQLite（`data/db/roxy.db`）+ 单个 Redis（Celery broker + result backend）+ 本地文件系统（`data/assets`、`output/`）。
- 移除 PostgreSQL、RabbitMQ、MinIO 的配置、依赖、compose 文件和部署文档；不做“完整栈/VM”双模式。
- 移除 Playwright 渲染器、HTML 模板、相关测试和 demo；`EpisodeSpec.renderer` 固定为 `remotion`，Remotion 是唯一渲染器。
- 前端构建产物 `web/dist` 由 FastAPI 直接托管；Docker 只保留给 Redis 和 Remotion 沙箱。
- TTS 降为可选组件；没有模型/GPU 时跳过配音，不影响脚本、分镜和画面流程。
- 仍然调用 DeepSeek/Seedream 云端 API 做 AI 推理；本决策只改变运行环境，不代表离线。

### 后果

- 安装和启动大幅简化，单机内存/磁盘占用下降。
- SQLite 单写者、无行锁：本地只运行一个主 worker，渲染并发建议固定为 1，不能依赖 `FOR UPDATE` 做并发控制。
- 没有对象存储副本：`data/`、`output/` 需要手动备份。
- 云端 API 成为硬依赖；断网时脚本、分镜、Remotion 代码、图像和视觉质检会失败。
- 历史架构文档中的 Postgres/RabbitMQ/MinIO 段落仅作记录，不再代表当前实现。

---

## ADR-013：AI 估算时长、镜头分组与同组视觉连续性

### 背景

逐句生成动画导致两个问题：一是每句都换画面，详细讲解被切碎；二是相关镜头各自独立生成，同一头牛/同一片草原在不同镜头里变成不同形象。同时，用户不应在脚本生成前预设视频时长。

### 决策

- 脚本 Agent 输出 `estimated_duration_s`，写入 `episode.estimated_duration_s` 和 `duration_source`；`target_duration_s` 仅作旧客户端兼容镜像。脚本不再按预设字数删减内容。
- 分镜 Agent 把 1–4 句连续台词合并成一个镜头，单镜 3–20 秒；详细讲解保持一个镜头，用 `Sequence` 演分子动画。
- `Shot` 通过 `shot_line` 关联多句台词；`Shot.script_line_id` 保留为首句兼容字段。
- 每个镜头带 `continuity_group` 和 `scene`（setting + entities）。同组共享背景与实体设定；Remotion 同组镜头串行生成，后一镜拿到前一镜代码，实体节点必须带 `data-entity` 标记。

### 后果

- 镜头数减少、单镜变长，渲染单镜耗时增加，但同组串行只在组内，组间仍并行。
- 脚本完整性校验变严（数字/英文 token、总字数下限），可能拒绝过度删减的润色结果。
- 旧期迁移后按单句 `shot_line` 兜底；没有 `continuity_group` 的期不追加连续性上下文。
- Prompt 变更会让旧 Remotion 代码缓存失效，旧期需要重新生成代码。

---

## ADR-001：采用方案 A（Python 模块化单体 + 进程级拆分 + Celery）

### 背景

系统需要完成从选题到成片的全自动流水线：脚本生成、分镜、逐句 TTS、强制对齐、HTML 卡片渲染、逐帧渲染、ffmpeg 拼接、质检与局部重跑。需求要求断点续跑、镜头级缓存、2 期并行和渲染横向扩展。

### 决策

采用 Python 3.12 + FastAPI + PostgreSQL + RabbitMQ + Redis + MinIO + Celery；一套代码库按进程拆分为 `api`、`workflow`、`agent`、`media`、`render`、`scheduler`；前端用 React + Vite + Ant Design；渲染用 Playwright/Chromium + ffmpeg。

### 理由

1. LLM、TTS、强制对齐、视觉质检和 ffmpeg 的主生态都在 Python，单一语言避免了 Java/Python 双语言契约和两套 CI。
2. 进程级拆分已经能满足“渲染单独扩容”，不需要为 MVP 支付微服务成本。
3. 现有 Ubuntu VM 可以直接用 Docker Compose 起步；渲染 worker 后续可接入同一队列横向扩展。
4. 状态机、断点续跑和局部重跑用“PostgreSQL 状态 + 幂等节点 + 内容寻址缓存”实现，逻辑透明、可测试。

### 代价与风险

- 单机 CPU/磁盘是主要瓶颈；需要独立数据盘和资源上限。
- Celery + 自研状态机要求严格的幂等设计，否则会重复执行或卡死。
- 没有高可用；单机故障会导致整条流水线停止。

### 重新评估触发条件

- 渲染 worker 超过 2 台机器，或工作流节点超过 40 个：考虑拆 render-service 或引入 Temporal。
- 团队规模扩大到需要独立部署/独立权限：按触发条件拆分服务。
- 渲染吞吐仍不足：评估 Remotion。

---

## ADR-002：LangGraph 只用于 AI 决策子图，不做媒体流水线总编排

### 背景

脚本生成、分镜生成和质检回炉都有状态、条件分支、循环和局部人工选择，适合用图表达；但 TTS、200 个镜头的 Chromium 渲染和 ffmpeg 拼接是长任务，需要分布式队列、心跳、重试和横向扩展。

### 决策

- LangGraph 负责 `script_graph`、`storyboard_graph`、`qc_repair_graph` 三个短生命周期子图。
- 媒体流水线仍由 PostgreSQL 状态机 + Celery/RabbitMQ 负责。
- LangGraph checkpoint 存 PostgreSQL 独立 schema `agent_checkpoints`（通过连接串 `search_path` 或独立数据库隔离），`thread_id = episode_id:stage:run_id`。
- 主人工闸口（选题确认、脚本确认）由 episode 状态机 + API 管理；图内 `interrupt` 只用于局部选择。
- 图节点不直接执行 Chromium/ffmpeg/TTS；需要媒体任务时写业务表并投递 Celery。
- `graph_version` 进入节点缓存键；升级图定义后不复用旧 checkpoint；阶段成功后 30 天清理 checkpoint。

### 理由

1. LangGraph 的条件边、循环、checkpoint 和 interrupt 正好覆盖 AI 子图，不需要自己写图调度。
2. LangGraph OSS 是进程内执行；把它当唯一编排器，200 个渲染任务仍要外挂 worker 池，等于多了一层而没有减少系统数量。
3. 保持 episode 状态机为唯一业务事实来源，图运行失败不会污染业务状态；渲染故障也不会拖住图。
4. 避免长期挂起的图线程和 checkpoint 膨胀，降低图版本升级的兼容成本。

### 代价与风险

- 两套编排概念（episode 状态机 + LangGraph），需要文档和代码都明确边界。
- checkpoint 可能包含 Prompt/模型输出，需要与业务数据同级保护。
- LangGraph 版本升级可能带来 checkpoint 不兼容；通过短生命周期和 `graph_version` 控制。

### 重新评估触发条件

- 媒体任务也需要在图里统一表达，且愿意接受 LangGraph Platform/Server + 自建 worker 池的运维成本。
- 工作流复杂到需要跨阶段持久化、定时器和分布式扇出：优先评估 Temporal，而不是把 LangGraph 扩成总编排器。

---

## ADR-003：部署与外部服务约束

### 已确认

- 部署：现有 Ubuntu VM 先跑。
- 模型：国内 LLM/TTS 为主。
- TTS：云 TTS 优先。

### 落地约束

1. 现有 VM 根分区约 18GB，必须挂 ≥200GB 数据盘（推荐 500GB）；Postgres、MinIO、备份都放 `/data`。
2. 该 VM 已占用 8088/8001/8002/8003/9000/9002；本项目使用 8080/8443 和 MinIO 9100/9101。
3. 2 期并行需要约 8–16 vCPU / 32GB；如果与 ItsMyGo/rag_helper 共用且资源不足，先单期串行或另开渲染机。
4. 云 TTS 的字级时间戳、并发配额和计费必须在选型阶段实测；不满足时用 WhisperX/ctc-forced-aligner 兜底。
5. Web 默认只暴露局域网；公网访问必须加 TLS、强认证、限流和审计。

### 待决事项

- 云 TTS 最终厂商与音色（Q-01）。
- 现有 VM 的实际 CPU/内存规格与数据盘挂载方案（Q-02、Q-03）。
- 2 期并行是否为 MVP 硬指标（Q-05）。
- `TOPIC_CONFIRMED` 状态语义（Q-06）。
- 字幕与镜头是否严格 1:1（Q-07）。

---

## ADR-004：LLM 供应商与模型约束

### 已确认

- DeepSeek 官方 API Key，可用模型仅 `deepseek-flash`。
- 火山引擎 API Key。

### 决策

- `deepseek-flash` 作为文本/代码主模型，承担脚本大纲、分段、逐句、分镜和自检。
- 火山方舟豆包 Pro 只做备选和 A/B 对照，不阻塞主流程；视觉模型可选，不作为关键路径。
- 视觉质检优先 DOM/几何规则；豆包 Vision / Qwen-VL / GLM-4V 只在配置后做语义抽查。
- 火山方舟 Seedream 用于图像素材候选（见 ADR-005），与文本 LLM 分开。

### 理由

1. 用户实际体验 `deepseek-flash` 在文本/代码上强，不应按“flash”这个名字判断为轻量模型。
2. 豆包 Pro 未开通不应阻塞脚本/分镜主流程；保留备选用于 A/B 或故障切换。
3. 视觉质检的硬问题（文字溢出、角色裁切）用 DOM/几何规则更可靠，视觉模型能力不足也不影响主流程。
4. 图像生成是另一类模型（Seedream），不能拿文本 LLM 代替，也不能用来生成含文字的信息卡片。

### 需要手动配置

- DeepSeek Key 填入 `.env`，`DEEPSEEK_MODEL=deepseek-flash`。
- 豆包 Pro / 视觉模型按需开通；不配置也能跑文本主流程。
- 图像素材生成需要在方舟控制台开通 Seedream（候选 `doubao-seedream-5-0-pro-260628`），填入 `ARK_IMAGE_MODEL`。
- 确认火山引擎 Key 是否覆盖豆包语音 TTS；TTS 通常需要 AppID + Access Token，不是方舟 Key。

### 验证记录（2026-10-26）

- DeepSeek `/models` 返回 `deepseek-flash` 与 `deepseek-v4-pro`；按实际体验选 `deepseek-flash` 作为文本主模型。
- 火山方舟 Key 可访问 `/models`；`doubao-seed-2-1-pro-260915` 返回 `ModelNotOpen`，但豆包 Pro 已降为备选，不阻塞主流程。
- `/models` 列表包含 Seedream 图像生成模型（如 `doubao-seedream-5-0-pro-260628`），但需在控制台开通后才能调用。
- 批量探测结果：`doubao-seed-2-1-pro-260915`、`doubao-seed-2-1-turbo-260628`、`doubao-seed-2-1-lite-260915`、`doubao-seedream-5-0-pro-260628`、`doubao-seedream-5-0-flash-260915` 均为 `ModelNotOpen`（存在，可开通）；旧版 Doubao 文本/视觉模型与 Seedream 4.5 返回 `InvalidEndpointOrModel.NotFound`（当前账号无权限）。
- 更换 `ark-...` 格式的 API Key 后复测，鉴权通过，但上述模型仍为 `ModelNotOpen`；确认根因是模型未在方舟控制台开通，不是 Key 错误。
- 2026-10-26 再次复测：`doubao-seed-2-1-pro-260915` 与 `doubao-seed-2-1-lite-260915` 已 PASS；`doubao-seed-2-1-turbo-260628` 仍为 `ModelNotOpen`。
- Seedream 5.0 Pro/Flash 已开通，但返回 `SetLimitExceeded`（HTTP 429）：账号处于“安全体验模式”，用量达到设定上限；需在开通管理页调整或关闭安全体验模式，或改为按量付费。
- 关闭安全体验模式后复测：Seedream 5.0 Pro 生成成功（1024x1024, RGB），图像生成链路可用；1080x1920 立绘尺寸和参考图输入待测。
- 其他试用的豆包模型返回 `InvalidEndpointOrModel.NotFound`；视觉模型能力待实测，不作为关键路径。

### 风险与重新评估

- `deepseek-flash` 在长脚本/复杂分镜上质量不达标：用豆包 Pro 或第二家模型做 A/B，按评测结果切换，不靠名字假设。
- 视觉模型能力不足：以 DOM 规则和人工抽检为主，视觉模型只做辅助。
- 图像生成一致性差：固定 canonical 图/参考图/seed，人工筛选后固定资产化（见 ADR-005）。

---

## ADR-005：AI 生成美术素材，文字卡片仍用 HTML

### 背景

角色立绘、背景和装饰素材的产出是主要人工成本之一；用户希望用 AI 完成素材生成。但信息卡片承载大量文字，图像生成模型对中文文字和版式的准确率不可靠。

### 决策

- 角色/背景/装饰素材用图像生成模型（首选火山方舟 Seedream）产出候选，人工筛选/修图后入库。
- 入库后作为固定资产，不在每期视频中重新生成；角色 pack 版本化。
- 含文字的信息卡片仍由 HTML 模板渲染（F-25），图像生成只做美术层。
- 生成记录 `prompt`、`model`、`seed`、`reference_assets`、provider request id；后处理包括背景移除、缩放、描边。
- 图像生成 provider 可配置；未配置时使用 placeholder 素材，不影响渲染链路。
- 生成结果必须人工审核后才能进入资产库和成片。

### 理由

1. AI 能显著降低角色/背景的一次性制作成本，但无法保证文字卡片的准确性和版式一致性。
2. 固定资产化能解决角色形象漂移问题；每期重生成会让脸、服装、比例不断变化。
3. 人工筛选是必要的质量闸口，生成候选不等于可直接使用。

### 代价与风险

- 图像生成模型对透明底、线稿、文字的处理不稳定，需要后处理和人工修图。
- 角色一致性依赖参考图/seed，换模型或换 pack 会漂移；必须版本化并重渲染相关镜头。
- AI 生成的洛琪希衍生图仍受 C-01～C-06 约束，且受图像服务条款约束。
- 2026-10-26 实测：Seedream 5.0 Pro 可生成原创角色（1088×1920），但洛琪希名称、参考图或高度相似描述会触发版权过滤（`OutputImageSensitiveContentDetected.PolicyViolation`）；Roxy pack 必须自绘/外包，AI 只做原创角色/背景/装饰。

### 重新评估触发条件

- Seedream 角色一致性或线稿质量不达标：改外包/自绘，或换图像模型；不要把未筛选素材直接进成片。
- 图像生成成本高于人工：只保留背景/装饰生成，角色立绘改为人工。

---

## ADR-006：角色立绘用户提供，背景/演示物件 Seedream 生成

### 背景

Seedream 因版权过滤不能生成洛琪希；用户愿意用 ChatGPT / 豆包 / 自绘提供角色立绘。背景、舞台层和演示物件数量多、可复用，适合交给 Seedream。

### 决策

- 角色立绘：用户负责，系统不调用 Seedream 生成版权角色；pack 放 `character_packs/roxy/`，本地保留，不提交公开仓库。
- 背景 / 舞台层 / 演示物件：Seedream 生成候选，人工筛选后入库。
- 含文字的信息卡片：仍用 HTML 渲染；Seedream 只提供无文字的空壳/纹理/装饰。
- 图标：优先 SVG；需要 AI 版时用 Seedream 生成图标表再切图。
- 首版 Seedream 清单约 12–17 张：背景 3–4、演示物件 6–8、图标表 1、封面/片头片尾 2–4。

### 理由

1. 角色立绘涉及版权，交给用户生成/提供可以避免平台版权过滤和合规争议。
2. Seedream 擅长背景、纹理、空壳物件；文字卡片交给 HTML 能保证中文和版式准确。
3. 背景和物件一次生成、长期复用，符合固定资产化原则。

### 代价与风险

- 角色 pack 进度依赖用户产出；M1 先用占位 pack 跑通渲染。
- Seedream 物件的透视、留白区域和线条风格可能与 HTML 模板不一致，需要人工筛选和模板适配。
- 豆包等来源的水印/条款问题：不能直接入成片，使用前确认条款。

### 重新评估触发条件

- Seedream 的物件质量或一致性不足：改用 CSS/SVG 或人工素材。
- 角色 pack 供应不足：先用占位 pack 和单张立绘完成 M1，不阻塞渲染链路。

---

## ADR-007：源 TTS 用本地 IndexTTS2，放弃 RVC 变声链

### 背景

M4 需要中文吐字清晰、音量充足的配音。实测 MeloTTS + RVC v3 的方案在短句上音色相似，但长文本吐字明显变差；定位后确认瓶颈在 MeloTTS 源语音，而不是 RVC 变声。用户不使用付费云 TTS，要求本地方案。

### 决策

- 源 TTS 用 **IndexTTS2 zero-shot 声音克隆**，模型 `IndexTeam/IndexTTS-2`，参考音为用户提供的 20 句干净录音中的 4.94 秒片段。
- IndexTTS2 跑在独立 Python 3.11 + torch 2.8 cu128 环境，由 `scripts/runtime/indextts_server.py` 常驻 `127.0.0.1:8765`，模型只加载一次，逐句合成走 HTTP。
- 8GB 显存：fp16、关闭 QwenEmotion、Wav2Vec2-BERT 放 CPU 做一次性音色编码。
- 删除 RVC 变声层、MeloTTS/Piper 基础设施和训练模型；不再维护第二套音色转换链。

### 理由

1. 长文本实测 224 字 / 44.7 秒，RTF 1.75，用户试听确认清晰度和音量达标。
2. zero-shot 直接用参考音，省去 RVC 训练、F0、index 调参和金属音问题。
3. 本地常驻服务没有按量费用，也避免跨境网络依赖。

### 代价与风险

- 需要 NVIDIA GPU；无 GPU 的 VM 不能跑 TTS，媒体 worker 要与 GPU 机器绑定。
- 模型与辅助权重约 8.3GB，显存占用高，单卡并行度有限，media worker 的 TTS 并发需限制为 1。
- IndexTTS2 暂未暴露语速和情绪参数；需要变速时用 ffmpeg 后处理，情绪控制后续再接。
- 参考音决定音色与部分韵律，换参考音会影响全片一致性。

### 重新评估触发条件

- IndexTTS-2.5 或后续版本在同等显存下明显更好：升级模型版本。
- 参考音克隆稳定性不足：增加参考音或改用微调，而不是回到 RVC。
- 需要多 worker 并发生成：再评估 vLLM 服务化或第二张 GPU。

---

## ADR-008：字级对齐用中文 wav2vec2，不引入整套 WhisperX

### 背景

字幕需要字级时间戳（F-22/F-28），但 IndexTTS2 只给句级音频和时长。WhisperX 默认中文对齐模型是 `jonatasgrosman/wav2vec2-large-xlsr-53-chinese-zh-cn`，但安装 WhisperX 会带入 faster-whisper、pyannote 等一整套 ASR/说话人日志依赖；本项目已经知道每句的准确台词，不需要再跑 ASR。

### 决策

- 只使用 WhisperX 同款中文 wav2vec2 CTC 模型，做“已知文本 → 音频”的强制对齐。
- 在独立 Python 3.11 进程运行 `scripts/runtime/align_words.py`，用 `torchaudio.functional.forced_align` 求字符级路径；不安装 WhisperX 包。
- 数字/符号先用 IndexTTS2 的文本归一化器转成实际读法，再用 `difflib` 映射回原文字符，保证字幕文本不变。
- 字级时间写入 `episode.audio_meta.lines[].chars` 与 `alignment.json`；字幕块用字级起止时间显隐。

### 理由

1. 已知台词，强制对齐比 ASR + 对齐更直接、更可控，也不会因为识别错字导致时间偏移。
2. 复用 IndexTTS2 的 Python 环境和 torch，不新增第二套深度学习依赖。
3. 中文模型按字符对齐，正好匹配中文字幕；英文/数字按字符映射后再合并为字幕块。

### 代价与风险

- 模型约 1.2GB，每次对齐任务加载需要 20–30 秒；没有常驻服务。
- 数字、英文缩写依赖归一化映射；异常文本可能退化为句内均匀分布。
- 目前是“块级显隐”，不是逐字卡拉 OK 高亮；如需逐字高亮，渲染层要再消费 `chars`。
- 与常驻 IndexTTS2 同时占显存时可能 OOM，脚本会回退 CPU，速度明显变慢。

### 重新评估触发条件

- 字幕需要逐字高亮/卡拉 OK：扩展渲染模板消费 `chars`，而不是改对齐方案。
- 长文本对齐准确率不足：评估 MMS_FA 或微调中文对齐模型。
- 对齐耗时成为瓶颈：改为常驻对齐服务，或与 TTS 分卡运行。

---

## ADR-009：所有视觉质检统一用 `deepseek-flash` 多模态

> **状态：已废弃（2026-12-17）** —— 按用户要求删除整个质检模块与资产图片 AI 检查，成片和素材由用户自行质检。下文仅保留为历史决策记录。

### 背景

现有火山账号没有可用的视觉模型；用户明确要求视觉模型调用全部使用 `deepseek-flash`，包括生成图片资产检查和完整视频检查。实测 `deepseek-flash` 能读取单张图片，也能比较同一视频的两帧并输出结构化 JSON。

### 决策

- 视觉质检固定使用 `deepseek-flash` 多模态，不接入豆包 Vision / Qwen-VL / GLM-4V 等第二视觉模型。
- 图片资产：直接把 PNG/JPEG 传给 `deepseek-flash`，检查角色完整性、裁切、水印、文字伪影、背景与风格一致性。
- 完整视频：用 ffmpeg 按镜头抽首帧/中间帧（必要时补章节边界帧），把帧图 + 时长/帧率/分辨率/响度/字幕对齐作为文本上下文一起送模型，输出 `VideoVerdict`。
- DOM/几何、像素统计、ffmpeg 流检查仍作为确定性前置规则，不替代模型。

### 理由

1. 账号只有 `deepseek-flash`，统一模型可以避免再申请、部署或下载第二套视觉模型。
2. 实测能识别角色外观和字幕块变化，图片与多帧 JSON 质检都可用。
3. 模型同时承担文本脚本、分镜和视觉判定，provider/重试/成本日志可以复用同一套。

### 代价与风险

- 视频不是原生输入，必须抽帧；抽帧数量直接决定 token 成本和漏检率，需要在“每镜头首帧 + 中间帧”与章节边界帧之间做取舍。
- 高分辨率多帧会增加请求体积和延迟；发送前统一缩放到质检分辨率（建议长边 ≤1280），保留原始帧用于人工复核。
- 单次图片数量受 API 限制，长视频要分批检查，不能一次塞完整片。
- 模型可能对画面细节产生误判；低置信度必须转人工，不自动打回。

### 重新评估触发条件

- 抽帧质检漏检率过高：增加关键帧/章节帧或改用视频原生视觉模型。
- token 成本超过预算：降低帧分辨率或减少抽帧密度。
- `deepseek-flash` 视觉能力不足：再评估第二视觉模型，但需用户确认。

---

## ADR-010：资产复用先用 LLM 上下文 + `reuse_key`，暂不引入 RAG

### 背景

Asset Agent 需要根据文本复用已有演示素材。可选方案：把所有资产塞进 LLM 上下文让模型选；或建立向量库做语义检索（RAG）。当前 `asset` 表只有几十张图，已有 `reuse_key` 精确索引。

### 决策

- 现阶段不做 RAG/向量库。
- Asset Agent 把最近 80 个 APPROVED/CANDIDATE 资产的 `name/type/reuse_key/prompt` 作为上下文，由 DeepSeek 决定复用已有 `reuse_key` 还是新建。
- 复用命中后由数据库唯一索引保证不重复生成；语义不匹配才创建新 key。

### 理由

1. 资产量小，上下文足够覆盖；RAG 的召回和误复用成本反而更高。
2. `reuse_key` 是确定性的复用契约，比向量相似度更可控，也便于人工审核。
3. 不引入 embedding 模型、向量库和额外部署依赖。

### 代价与风险

- 资产超过上下文窗口或数量很大时，模型可能漏掉可复用项。
- 同义但不同 `reuse_key` 的资产可能重复生成，需要人工合并。
- 语义相似但视觉不合适的复用仍要靠资产检查和人工 approve。

### 重新评估触发条件

- APPROVED 资产超过约 100 个，或复用命中率明显下降：先加 SQLite FTS/Postgres 全文检索，再评估向量检索。
- 出现大量同义重复资产：引入规范化 key 或 embedding 去重。
- 需要跨系列检索大量素材：再评估独立向量库。

---

## ADR-011：Remotion 取代 Playwright 成为默认渲染器，每镜头一个 Composition

### 背景

Playwright 逐帧渲染稳定、可复现，但镜头画面由固定 HTML 模板驱动，动画表现力有限；用户要求“根据文章内容生成对应 Remotion 代码”，并希望角色/物件/图示能按镜头自由编排。可选方案：

1. 继续用 Playwright 模板，只加 CSS/JS 动画。
2. 每期生成一个完整 Remotion 工程/Composition。
3. 每个镜头一个 Composition，由 LLM 生成自由 TSX，在 Docker 沙箱内校验和渲染。

### 决策

采用方案 3：

- 每个镜头单独调用一次 DeepSeek，只生成 `src/shots/shot_<seq>.tsx`；Root、Composition、时长、素材映射由 Python 生成。
- Remotion 4.0.539 + Node 22 固定在 Docker 镜像 `roxy-remotion:4.0.539` 内；生成代码在 `--network none --read-only --user 10001 --cpus 2 -m 3g --pids-limit 256` 沙箱里 `tsc` + `remotion compositions` 校验和渲染。
- Remotion 为唯一生产 renderer（`REMOTION_ONLY=true`）；Playwright 后续由 ADR-012 移除。全部镜头代码 READY 才能渲染，codegen 或单镜头渲染失败即期次失败，不切换渲染器。
- 镜头缓存键包含 renderer、Remotion 版本、镜像 digest、该镜头 code hash；代码变化只失效受影响镜头。

### 理由

1. 每镜头一个 Composition 把失败隔离在单镜头，重试/局部修改成本最低，也天然适配现有镜头级缓存与并行。
2. 自由 TSX 让模型能按内容画流程图、粒子、终端、角色动作，而不是套固定卡片模板。
3. Docker 沙箱把“运行 LLM 生成的代码”限制在无网络、只读、非 root、资源受限的环境内；依赖宇宙固定在镜像里，不污染主仓库。
4. Remotion 的 `useCurrentFrame()` 是纯帧函数，配合固定 fps/尺寸仍满足确定性要求；输出经 ffmpeg 归一化后继续 `-c copy` 拼接。

### 代价与风险

- 多一个 Node/Chromium 运行时和 Docker 镜像（约 1–2GB），VM 需预留磁盘。
- 每镜头一次 LLM 调用，长代码可能被 `max_tokens` 截断；当前默认上限 40960（`REMOTION_SHOT_MAX_TOKENS`），并通过 Skill 限制代码 ≤7000 字符。
- 生成代码质量不稳定：可能出现浅底浅字、缺角色、布局空；需要 Skill 约束 + QC + 人工抽查。
- Remotion 许可：个人/非商业免费；商用需获得 Remotion 授权，本项目保持个人非商业。
- LLM 生成的代码有安全风险，必须始终在沙箱内执行，不能直接在宿主机 `npm run`。

### 重新评估触发条件

- 单镜头生成失败率长期 >20%，或 QC 文字/布局问题居高不下：考虑代码模板化 + 参数化组件，减少自由 TSX。
- 商用或分发需求出现：先确认 Remotion 许可，再决定是否替换为自研渲染器。
- Docker 在目标环境不可用：无法出片；必须预构建 `roxy-remotion` 镜像并做启动自检，不再回退 Playwright。




---

## ADR-012：渲染时由 Agent 自主用 DeepSeek 联网搜索图片，宿主侧下载入库

### 背景

用户希望 Agent 在渲染时自主使用 DeepSeek 的联网搜索能力寻找网络相关图片并加入视频。Remotion 生成代码运行在无网络的 Docker 沙箱中，不能在沙箱内联网或直接引用外链；DeepSeek 的联网工具声明在 Chat Completions 中有协议限制（声明 `deepseek_web_search` 时 `response_format` 必须为 text；图片搜索块只在用户消息带图时触发），需要决定搜索时机、图片落地与授权风险处理方式。

### 决策

- 在每镜头首次 Remotion codegen（或带修改说明重生成）之前，宿主 Python 通过 `DeepSeekClient.chat_web_search_json` 调用 Chat Completions + 服务端工具 `deepseek_web_search`，由 Agent 自主判断是否需要真实网络图片并搜索，返回严格 JSON 的图片 URL 列表。
- 使用文本深度搜索（模型打开网页后提供图片直链），不依赖需带图片才能触发的 `image_search`。
- 宿主 Python 负责下载与校验（SSRF/内网防护、12MB 上限、Pillow 格式与分辨率校验、长边 ≤1600px 规范化），保存到 `data/assets/web_image/` 并入库为 `Asset(type=web_image, source=web_search, status=CANDIDATE, reference=来源页, meta.license/image_url)`，同时复制到 workdir `public/assets/` 与 `web_images.json` sidecar。
- 图片通过镜头 payload 的 `web_images`/`assets` 注入；生成代码只能使用 `Img` + `staticFile`，禁止外链。搜索/下载失败自动降级，不影响原有生成。
- 采用非强制开关 `REMOTION_WEB_SEARCH_ENABLED`（默认开启），`REMOTION_WEB_SEARCH_MAX_IMAGES=2`，`REMOTION_WEB_SEARCH_TIMEOUT_S=180`；已有网络图片在缓存命中时从 sidecar 恢复文件，不重复搜索。

### 理由

1. 沙箱保持 `--network none`，生成代码仍不可访问网络，安全边界不退化。
2. 搜索与下载在宿主完成，可做 SSRF/大小/格式校验与统一规范化，避免把不可控外链直接交给渲染器。
3. Agent 参与“是否需要图片 + 搜索什么”，符合“自主使用 websearch”的诉求；不需要实拍/示意图的镜头不触发搜索，节省 token。
4. 网络图片作为 `CANDIDATE` 入库并记录来源/许可，便于发布前人工审核，符合公开仓库与非商业同人约束。

### 代价与风险

- 每次需要联网搜索的镜头会增加数千到数万 token 的输入开销（服务端搜索本身不计费），每个新镜头还会多一次短决策调用。
- 搜索结果的图片许可、水印、可达性不可完全保证；提示词虽要求开放授权与可访问直链，仍需人工抽检并在发布前确认许可。
- 外部网站可能拒绝下载或 DNS 代理环境特殊（本机代理 fake-IP `198.18.0.0/15`），下载失败时该镜头自动退回纯代码生成。

### 重新评估触发条件

- 需要更严格的素材授权策略（白名单站点/仅 CC0/需人工预审批）：增加站点白名单或在资产库审批后才允许渲染。
- 联网搜索 token 成本显著上升，或需要双语/多图检索：调整每镜头最大图片数、在分镜阶段预搜索并按 reuse_key 复用。
- DeepSeek 独立 Search 接口支持图片搜索后：评估改为结构化 Search API，减少模型 token 开销。

---

## ADR-015：Remotion 画面质量四步优化（共享排版组件、逐句时间轴、布局蓝图与确定性布局探针）

### 背景

P1/P2 落地后，自动生成的视频与手工版相比仍有明显差距：生成代码直接写裸 hex 颜色和随意字号、自己堆绝对定位 div，画面字体/层级粗糙；所有元素用固定帧数猜动画节奏，与逐句 TTS 时间不对齐；规划只描述「画什么」，没有每镜的布局分区与逐句动画节拍；生成质量仍依赖模型自觉，缺少可自动执行的版式/重叠/安全区检查。用户要求把这四点沉淀进自动流程，同时遵守既有边界：不恢复 AI 视觉质检、不新增 `review` 表或 QC 状态、不重新引入统一卡片组件、生成代码只在 Docker 沙箱执行。

### 决策

采用四步组合，全部在现有 Remotion codegen → validate → render 链路内实现：

1. **设计系统与排版组件**：模板新增 `typography.tsx`（10 级 `TYPE_SCALE` + `Headline/BodyText/Kicker/Tag/IconBadge/ScenePanel/SafeContent`），全部消费风格 `tokens`；静态检查 `_check_design_system` 强制 `<Stage>`、`useEpisodeStyle().tokens`、typography 组件，禁止裸 hex（仅允许 `#fff/#000` 特殊对比）、字面量 `fontFamily`、非白名单 `fontSize`；16 份风格指南声明「hex 只是参考、代码用 tokens」。
2. **逐句时间轴**：`_shot_line_timings` 将 ShotLine 时长/余量换算为镜头内相对帧 `line_timings` 注入 payload；≥2 句镜头必须使用 `<Sequence>`，提示词/Skill 以 `line_timings[i].start_frame` 编排各句阶段的入场与切换。
3. **布局蓝图与黄金示例**：`ShotPlan` 增加 `layout{primary, secondary, annotation, text_hierarchy}` 与逐句 `motion_beats{line, action, transition}`；校验要求覆盖每句并规范化排序，fallback 按模式与角色位置确定性补齐；8 份构图模式配方改为手工版级别黄金示例（SafeContent 局部坐标 + 层级排版 + 真实图形 + 逐句 Sequence）。
4. **确定性布局探针（P3）**：`scripts/probe.mjs` 在沙箱内 `bundle → getCompositions → renderStill` 渲染关键帧（默认 92% 帧），用 DOM Range/元素包围盒检查文字重叠、文字/图形压角色、越界、底部字幕区、字号过小、字体回退、元素过少与占位过小；输出 `[probe] shot_XXXX` 行。服务端按镜头解析错误，带修复指导最多重试到 3 轮「validate → probe」；仅受影响镜头失败，其余可保持 READY（partial），全部失败才抛错。开关 `REMOTION_LAYOUT_PROBE_ENABLED`、`REMOTION_PROBE_FRAMES`、`REMOTION_PROBE_TIMEOUT_S`；单镜头输出上限 `REMOTION_SHOT_MAX_TOKENS=40960`（黄金示例 + 思考模式下 16384 仍会截断复杂镜头）。

### 理由

1. 把「字/色/布局」从模型自由发挥变成 tokens + 共享组件 + 静态检查，既提高排版一致性，又不牺牲各风格原生材质（组件只承载语义，背景与材质仍由风格/Stage 决定）。
2. 逐句 `line_timings` 让动画节拍对齐真实配音时间，避免固定帧猜测导致画面与台词错位；`<Sequence>` 是 Remotion 原生且确定性的分段方式。
3. 布局蓝图在生成前一次性规划主区/次区/注释区与逐句节拍，配合黄金示例降低模型对抽象规则的误解，减少返工。
4. 探针只做确定性的 DOM 几何检查，可复现、无模型成本、不引入 AI 视觉质检；按镜头定位问题让重试只重生成坏镜头，失败隔离且不阻塞其他镜头。

### 代价与风险

- 探针在 92% 帧（可配置多帧）检查，只能覆盖静态关键帧的几何问题，不能判断语义、审美或运动过程中的瞬时重叠；阈值过严可能误报，过松可能漏检。
- 探针会为每个镜头多跑一次 Chromium 渲染（半分辨率关键帧），增加 codegen 末尾耗时；全部镜头仍串行在单个沙箱容器内完成。
- 设计系统静态检查按正则扫描代码：注释已剥离，但动态拼接的颜色/字号或非典型写法可能绕过或误报；字号/hex 白名单需要随模板演进维护。
- 生成代码在 `<Sequence>` 内使用 `useCurrentFrame()` 得到的是 Sequence 内相对帧（Remotion 当前 API 行为随版本变化时需复核），提示词已约定用 `line_timings[i].start_frame` 作为 Sequence 起点。
- 模板/提示词/风格指南/模式文档改动都会改变 `prompt_hash` 与 `style_hash`，旧 READY 镜头下次 codegen 会重新生成；镜像需重建。

### 重新评估触发条件

- 探针误报率/漏检率明显：调整 `REMOTION_PROBE_FRAMES`（增加多帧）或阈值，或扩展检查项（不引入 AI 视觉质检）。
- 单镜头生成耗时成为瓶颈：评估并行探针容器或仅对重试镜头复用已通过结果。
- 模板组件/字号体系变更：同步更新静态检查白名单、Skill、8 份黄金示例并用沙箱重新验证。


---

## ADR-016：剪辑页背景音乐（BGM）——episode 内嵌配置、轨道裁剪与拼接期混音

### 背景

用户要求在剪辑页面为成片添加背景音乐，支持多种音频格式，并能在视频时间线轨道内裁剪。项目约束：本地单机极简模式、ffmpeg 已是唯一媒体处理工具、时间线工具型 UI 使用直角、渲染缓存不能因 BGM 改动而全部失效、不得引入付费云 TTS/外部音乐服务。需要决定 BGM 存哪里、裁剪状态怎么表达、何时混音、如何与预览同步。

### 决策

1. **配置随 episode 存 JSON**：`episode.bgm`（迁移 `k6f7a8b9c0d1`）保存 `filename/path/mime/duration_ms/timeline_start_ms/source_in_ms/source_out_ms/volume`，每期 1 首；不新建独立表或资产库类型，文件托管在 `data/assets/bgm/<episode_id>/`，删除/更换/删除期次时清理托管文件（只删 `bgm_root` 内）。
2. **上传即规范化**：支持 mp3/wav/m4a/aac/ogg/oga/opus/flac/wma/aif/aiff/webm，用 ffmpeg 解码探测时长并校验可解码、上限 50MB、裁剪后至少 300ms；浏览器不能直接播放的 `.aac/.wma/.aif/.aiff` 上传时转 `.m4a`（AAC 192k + faststart），保留原文件名。
3. **时间线窗口模型**：`timeline_start_ms` 是 BGM 在成片时间线的起点，`source_in_ms..source_out_ms` 是音乐内部的裁剪区间；有效区间必须在音乐长度与视频总时长内且 ≥300ms，后端 422 校验、前端拖拽时同样钳制。前端 A2 轨道支持整体拖动、左手柄（同时平移起点与 `source_in`）、右手柄（改 `source_out`）；未真正拖动不提交。
4. **渲染期混音而非预处理文件**：BGM 参数进入 `EpisodeSpec.bgm` 并参与 `spec_hash`（重渲染生成新 NodeRun），但不进镜头 `shot_render_hash`，镜头缓存全部复用；`concat_and_mux` 在拼接阶段用 ffmpeg `filter_complex` 裁切 → 48kHz 立体声统一 → 音量 → 淡入淡出 → `adelay` → 与配音 `amix` → `alimiter=0.98`。无配音时用 `anullsrc` 占位。
5. **预览与成片区分**：编辑器用隐藏 `<audio>` 与成片视频同步，按 `timeline_start + (t - source_in)` 对齐并校正漂移；若当前 `render_spec.bgm` 与 `episode.bgm` 完全一致且成片 READY/PUBLISHED，视为已混入成片，预览不再叠加，避免双份 BGM。

### 理由

- BGM 是期次级可选属性且只有一首，放 episode JSON 比独立表/资产类型更简单，与 `style_ids`/`group_styles` 的轻量配置风格一致。
- 上传时转码保证浏览器都能预览/解码波形，同时保留原始格式文件（浏览器支持的）避免二次有损转码。
- 用「时间线起点 + 音乐内区间」表达裁剪可同时支持从音乐中间截取和放到视频任意位置，且两个维度独立、适合拖拽。
- 混音放在 ffmpeg 拼接阶段：不改动 TTS 产物与原有音频流水线，镜头级缓存不受影响，且天然获得淡入淡出/限幅；BGM 改动重渲染成本仅是拼接混音（秒级）而非重渲全部镜头。
- 预览叠加使用 `<audio>` 而非预混音频文件：无需额外混音任务，参数改动即时可听，并通过 baked 判断避免重复播放。

### 代价与风险

- 不做人声自动 ducking：用户需手动把音量调到合适值；后续若需要可增加按 `audio_meta` 人声段做 sidechain 压缩的选项，但会增加复杂度和渲染时间。
- 每期仅 1 首 BGM，不支持多段/音乐歌单；需要多段 BGM 时需把 `episode.bgm` 升级为数组并迁移。
- 预览同步依赖浏览器 `<audio>` 与 `<video>` 各自时钟，seek/暂停时可能短暂不同步，当前用 0.22s 漂移校正缓解；baked 判断按字段完全相等，若手工改过 `render_spec` 可能出现显示「预览叠加」但仍能重渲染修正。
- `.aac/.wma/.aif` 等转码会改变编码与轻微时长（ADTS 帧填充，实测约 0.1–0.2s 偏移），`duration_ms` 以转码后文件探测为准。
- BGM 文件体积计入本地磁盘；50MB 上限与 gitignore 保证不进入仓库，但公开分享前仍需确认音乐授权。

### 重新评估触发条件

- 需要每期多首 BGM / 分段配乐：改为数组模型并补迁移与轨道多片段渲染。
- 需要自动压低人声/闪避：引入 sidechaincompress，并评估对混音流程与测试的影响。
- 需要跨期复用 BGM 资产库：把 BGM 纳入 `asset` 表（`reuse_key`）并在上传时去重。

---

## ADR-017：风格列表增删不渲染，分镜组风格草稿保存才重生成

### 背景

原先 `PUT /episodes/{id}/style` 增删可选风格列表时，会按循环分配重新计算分镜组生效风格并自动触发受影响组的 `remotion.generate`；分镜组下拉框一改也立即保存并重生成。用户要求：加入/移出风格列表不应触发重渲染；分镜组风格允许修改，但未保存前不渲染，只有点击「保存并重渲染」才保存并重渲染。

### 决策

1. **`PUT /episodes/{id}/style` 只维护可选范围**：保留现有分组生效风格（列表非空时写入 `group_styles` 固定旧分配），不调用 `_regenerate_shots`、不创建 outbox 事件；仅当旧列表为空时按新列表循环分配。
2. **分镜组保存使用草稿 + 批量接口**：前端风格页下拉框只修改本地 `groupDraft`，不发请求；按钮「保存并重渲染」调用新接口 `PUT /episodes/{id}/style/groups`（`{"group_styles": {...}}`），一次提交所有分组当前显示的风格；原单组接口 `/style/group` 复用同一后端逻辑。
3. **以已生成映射为基线计算受影响组**：后端优先取 `remotion_meta.group_styles`（上一次 codegen 的生效映射）作为基线，与保存后的生效映射比较，把所有生效风格变化的分镜组 `shot_ids` 合并后只调用一次 `start_remotion_codegen(auto_render=True)`；无变化不生成任务；已有代码但状态不可自动生成时标记 `remotion_meta.status=stale`。
4. **前端脏状态判断**：草稿与已保存值不同，或已渲染映射（`remotion_meta.status` 为 ready/partial/failed）中的风格与当前显示值不同时启用「保存并重渲染」；stale/generating/cancelled 不作为脏基线，避免保存后按钮残留可点。

### 理由

- 符合用户操作心智：风格列表只是「可选池」，真正把某个风格应用到镜头是一次明确的保存动作，避免挑选风格过程中反复调用模型和重渲染。
- 批量接口避免多个分镜组逐组分次保存时，第一个请求开启 codegen 导致后续请求 409；一次 codegen 也只重生成所有受影响组。
- 以 `remotion_meta.group_styles` 为基线可覆盖「列表变更后显示风格与上次生成不一致」的情况，用户点保存时能把差异补齐。

### 代价与风险

- 加入/移出风格列表后界面与成片可能短暂不同步，直到用户点击「保存并重渲染」；界面通过顶部说明文案提示这一行为。
- 修改分镜组下拉框未保存时切换 Tab/刷新页面会丢失草稿（当前无本地持久化）。
- 旧列表为空、首次加入多个风格时仍会按顺序循环分配；如不希望自动分配，需要手动逐组保存覆盖，界面会将与上次生成不一致的分配标记为待保存。

### 重新评估触发条件

- 需要分组风格的草稿持久化或多用户协作：引入服务端草稿字段或前端 local storage。
- 需要风格列表变化也自动预览/渲染：恢复列表更新触发只生成不渲染的轻量流程，但需与用户确认。

---

## ADR-018：Remotion 思考策略——规划一次推理、镜头默认非思考、失败重试升级

### 背景

Remotion 单镜头 codegen 默认开启思考（`REMOTION_THINKING_ENABLED=true`、`reasoning_effort=low`）时，复杂镜头思考 + JSON + TSX 容易触达 `max_tokens` 并触发重试；同时全片视觉规划（P2）反而走全局非思考。用户要求把推理强度保留在关键位置，但不让常规镜头输出思考 token，并让思考预算不挤占正文 `max_tokens`。

### 决策

1. **推理集中在全片视觉规划**：planner 开启思考（`REMOTION_PLAN_THINKING_ENABLED=true`、`REMOTION_PLAN_REASONING_EFFORT=high`），每期只调用一次并按 `visual_plan_hash` 缓存；常规镜头 codegen 默认关闭思考（`REMOTION_THINKING_ENABLED=false`）。
2. **失败镜头升级思考**：静态校验、布局探针失败、编译错误、连续性修复与截断重试时，仅对该镜头启用思考（`REMOTION_RETRY_THINKING_ENABLED=true`、`REMOTION_RETRY_REASONING_EFFORT=low`）；`_generate_with_retry` 第 1 次尝试非思考，重试（attempt > 0）或 `thinking_retry=True` 的修复调用升级思考。
3. **按调用覆盖思考参数**：`app/providers/llm.py` 增加 `contextvars` 级 `llm_thinking_override(enabled, reasoning_effort)`，`DeepSeekClient._thinking_param()` 优先使用上下文覆盖；避免并发镜头共享同一 LLM client 时靠修改实例属性互相串味。
4. **思考预算与正文预算分开**：新增 `REMOTION_THINKING_TOKEN_BUDGET`（默认 32768）。DeepSeek 官方文档将 reasoning_tokens 计入 completion_tokens，因此开启思考时实际传 `max_tokens = 正文预算 + 思考预算`（仅 DeepSeek 生效），保证正文 `REMOTION_SHOT_MAX_TOKENS`/`REMOTION_PLAN_MAX_TOKENS` 额度不被思考挤占；关闭思考时仍只传正文预算。

### 理由

- 每期一次规划思考 + 缓存，比每镜头思考少一个数量级的思考 token 调用，同时规划级视觉主线/motifs/layout/motion_beats 仍提供最强推理。
- 常规镜头已有黄金示例、设计系统静态检查与确定性布局探针作为外部化校验，大多数镜头不需要自身 CoT；困难镜头失败时再升级思考，把成本花在真正需要的地方。
- contextvars 覆盖天然适配 asyncio 并发，无需改造所有 LLM 调用签名或测试替身。
- 思考预算单列使“思考不挤占正文额度”成为显式配置，同时保留 DeepSeek 仍将 reasoning 计入 completion 时的安全余量。

### 代价与风险

- 常规镜头关闭思考后，局部构图与细节质量可能下降；需要依赖规划质量、黄金示例、静态检查与探针重试兜底，建议用试跑集 A/B 对比。
- 升级思考仅发生在校验/探针/连续性失败之后；若模型首轮写出能通过静态检查但视觉平庸的代码，不会触发思考升级。
- 规划思考使用 `high` 且思考预算较大，单次规划耗时和 token 成本上升；但每期只发生一次，且规划缓存复用。
- 思考预算只是 API `max_tokens` 上限的扩展，不改变服务端对 reasoning tokens 的计费/统计；实际用量仍以 `usage.completion_tokens_details.reasoning_tokens` 为准。

### 重新评估触发条件

- 常规镜头非思考后成片质量明显下降：扩大失败判定（例如加入更多探针帧/检查项）或考虑对特定复杂镜头类型（角色多、图表多）始终开启思考。
- 单次规划 thinking high 成本/耗时过高：下调 `REMOTION_PLAN_REASONING_EFFORT` 或 `REMOTION_THINKING_TOKEN_BUDGET`。
- Provider 调整 reasoning token 与 `max_tokens` 的计费/截断口径：同步调整 `REMOTION_THINKING_TOKEN_BUDGET` 与文档。

---

## ADR-019：Remotion 创意导演提示升级——拒绝 PPT 模板感，每镜 hero moment

### 背景

P1/P2/P3 建立 tokens、黄金示例、布局蓝图与确定性探针后，生成镜头能稳定通过校验，但画面整体仍偏中规中矩：规划与提示词强调“合规、清晰、不重叠”，模型倾向选择居中标题 + 面板 + 箭头/文字的稳妥模板，缺少让人记住的视觉创意与镜头间的构图差异。用户要求在不放弃任何硬约束的前提下，让 AI 做得更惊艳、独特，充分发挥想象力与创造力。

### 决策

1. **明确创意是同等目标而非附加项**：在 `system.md`、`generate_shot.md`、`SKILL.md` 增加“创意与视觉冲击力（与硬约束同等重要）”章节，并列明拒绝的模板套路（居中标题 + 方框 + 箭头、均匀网格、通用卡片、平铺色块、单一淡入）和鼓励的 hero moment 手法（原创视觉隐喻/装置、超尺度对比、景深与镜头运动、生长/变形/破裂/折叠/morph、聚光与阴影、动态图表变身）。
2. **把创意前置到规划层**：`plan_system.md` 增加“创意导演原则”，要求 `throughline` 是有画面感的原创视觉世界、`motifs` 是独特可操作的原创物件、`visual_concept` 必须包含意外隐喻 + 英雄主体 + 台词对应 + 戏剧性变化，逐句 `motion_beats.action` 要有具体戏剧动作，相邻镜头在构图/视角/尺度/动势上明显不同；`plan_episode.md` 同步强化。
3. **黄金示例降级为质量下限**：8 份 `patterns/*.md` 各加模式专属“创意提示”，并统一声明骨架与黄金示例只是质量下限与结构参考，不是照抄模板；`generate_shot.md` 同步改为引导“理解组织方式后用本镜内容重画并超越”。
4. **硬约束不放松**：安全区、24px 间距、不压角色、不重叠、92% 帧完整、tokens 配色、字号白名单/层级、≤7000 字符/180 行、固定依赖、确定性、不新增事实与母题 `data-motif`/实体 `data-entity` 标记全部保持不变，仍由静态检查、布局探针与重试兜底。

### 理由

- 画面惊艳程度主要受规划与生成提示词的“目标函数”影响：当提示词只把“不违规、信息完整”当目标时，模型会收敛到最安全、最像 PPT 的构图；把 hero moment、原创装置、镜头差异写成显式要求，才能让模型在硬约束允许的创意空间里主动探索。
- 在规划层先确定视觉世界、母题造型、每镜概念与戏剧变化，再进入代码生成，比在单镜提示里零散要求“做得好看”更稳定，也能让整期形成统一且有变化的视觉节奏。
- 保留黄金示例与模式文档作为排版权威，仅改变其定位（下限而非模板），避免去掉结构参考后退化回空表格、重叠、越界等已被 P3 探针拦下的问题。

### 代价与风险

- 更高密度的 SVG 自绘可能让代码更容易接近 7000 字符/180 行或触发探针；依赖 prompt 中的“可复用函数/数组 + 1–2 个焦点”压缩指引与现有 3 轮校验/探针重试兜底。
- 模型对“惊艳”的理解可能过于拥挤，挤占文字可读性；提示词已明确优先做透焦点、保留负空间和层级，仍需用试跑集人工抽检。
- 改动全部提示词、模式文档与 Skill 会使 `prompt_hash`/`plan_prompt_hash` 变化，旧 READY 镜头和缓存 `visual_plan` 下次 codegen 全部重生成，产生额外 token 与时间成本。

### 重新评估触发条件

- 新提示词重跑试跑集后画面仍偏保守或反而过度拥挤/频繁触发探针：调整各模式“创意提示”的强度与示例密度，或增加具体构图手法词表。
- 创意要求导致单镜截断率明显上升：结合思考重试策略评估提高 `REMOTION_SHOT_MAX_TOKENS` 或精简提示词。
- 后续引入多候选镜头生成：可把 hero moment、相邻镜头差异与构图多样性作为候选择优标准。
