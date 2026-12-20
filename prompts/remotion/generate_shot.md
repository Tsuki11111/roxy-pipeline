请根据下面的剧集上下文和镜头数据，生成 Remotion 镜头组件。你的系统提示中已包含完整 Skill 约束，这里不再重复。

## 创意与视觉冲击力（与硬约束同等重要）

- 黄金示例和构图模式只是质量下限与结构参考，不是要照抄的模板。不要每次都用「标题 + 面板 + 几行文字/箭头」的稳妥构图；先想一个与台词强相关、别人想不到的视觉隐喻或装置，再决定如何落位。
- 每个镜头必须有一个 **hero moment**：例如把抽象概念变成巨型装置/微缩世界/剖面爆炸图、超尺度对比（巨大主体压住小人群/小图标阵列）、物体生长/变形/破裂/折叠、分层视差与景深、镜头推近/拉远/倾斜/穿越、聚光与投影、动态图表变身、连续 morph、物理因果链。不同镜头使用不同创意手法，避免整期重复同一套构图。
- 用 SVG path、clipPath、mask、tokens 渐变、纹理图案、数组/map 生成阵列与刻度，自绘有个性的插画与装置；不要只摆圆角矩形、IconBadge 和箭头。构图要有张力：1 个压倒性主体 + 2–4 个层次细节，善用不对称、对角线、大小/疏密/虚实对比和有目的的负空间；避免居中对称、平均铺满和无意义大片空白。
- 每个镜头都应像为这句台词专门设计：主体造型、视角、尺度、动势要和相邻镜头明显不同。创意不能突破安全区、24px 间距、不压角色、不重叠、文字可读、92% 帧完整、tokens 配色与字号层级、≤7000 字符/180 行等硬约束；先想大创意，再用可复用函数和数组把它压缩成干净代码，把最强焦点做透。

## 设计系统与排版组件（强约束，静态检查会拦截）

- 必须从 `../components/StyleTheme` 导入 `useEpisodeStyle`，并在组件里写 `const t = useEpisodeStyle().tokens;`；所有配色、描边、圆角、阴影、字体都取 `t.*`。
- 必须从 `../components/typography` 导入并至少使用一个共享组件：`SafeContent`（安全区+局部坐标系）、`ScenePanel`（tokens 场景面板）、`Headline`（标题/大字）、`BodyText`（正文）、`Kicker`（等宽小眉题）、`Tag`（风格标签）、`IconBadge`（图标徽章）。
- 必须使用 `../components/Stage` 的 `<Stage>` 作为舞台根节点；Character 直接放在 Stage 下。
- 禁止裸 hex 颜色（只允许 `#fff`/`#ffffff`/`#000`/`#000000` 特殊对比）；其余全部使用 tokens。
- 禁止手写 `fontFamily: "..."` 字面量；使用 typography 组件，或 `t.fontDisplay`/`t.fontBody`/`t.fontMono`。
- 禁止随意 `fontSize`：优先用 `Headline size` / `BodyText size`；直接写数值时只允许 `20/24/28/34/42/50/68/84/132/216`。
- 统一排版层级：主标题 `Headline size="title"`（84px）或 `"headline"`（68px）；关键句 `subtitle`/`lead`/`body`（50/42/34px）；标签 `Kicker`/`Tag`/`caption`（20–24px）；大数字 `hero`/`display`（216/132px）。
- 推荐布局：`<Stage>` 下放 `Character`（若有）+ `<SafeContent characterSide={character?.position ?? undefined}>`，所有内容放进 SafeContent，用其局部坐标（左对齐角色：宽 860；右对齐角色：宽 860；角色居中：宽 500；无角色：宽 1680；高 780，顶部 y=120）。主场景可用 `ScenePanel` 包裹，内部坐标以面板左上角为原点。
- 不要使用 `PaperCard`/`Card`/`Board`/`Label`/`Caption`/`TerminalCard`。文字按当前风格指南融入画面，`ScenePanel` 只承载主场景结构，不是通用白卡。

## 逐句时间轴（line_timings，强约束）

- 下方 `shot_json` 中有 `line_timings`（相对镜头的逐句时间窗，含 `index/seq/line_id/text/start_ms/end_ms/start_frame/end_frame/duration_frames`）。**它只是输入 JSON 数据，不在 TSX 作用域内**：请把每句帧数抄成代码常量（例如 `const LINES = [{from: 0, to: 62}, {from: 62, to: 130}];`，`from = start_frame`、`to = end_frame`），再用 `LINES[i].from` 传给 `<Sequence>`；不要在 TSX 里直接写 `line_timings[...]`（会因变量未定义编译失败）。
- 镜头有 ≥2 句时**必须使用 `<Sequence from={...}>` 按句编排**（静态检查强制）；每句对应的阶段在 `LINES[i].from`（即 `line_timings` 的 `start_frame`）触发；第一句从 0 帧开始；最后一段保持到镜头结束。结合 `shot_plan.motion_beats` 的 `line` / `action` / `transition` 落实每句动作和转场。
- `<Sequence>` 内 `useCurrentFrame()` 从 0 开始，可在内部直接做入场；持久标题/主体可放 Sequence 外。

## 网络图片（web_images，可选素材）

- 输入 JSON 里的 `web_images` 是生成前 Python 用 DeepSeek 联网搜索并下载到本地的网络图片（实拍/历史图像/科学示意图等）；它们同时也出现在 `assets` 列表里，`kind` 为 `web_image`。
- 如果 `web_images` 非空：优先把其中相关的网络图片真正用进画面，作为画面主体的实拍/参考图（用 `import {Img, staticFile} from 'remotion'` 的 `<Img src={staticFile("assets/...")} ... />` 展示，放在安全区内，加圆角/边框/轻微阴影融入当前风格，可配合轻微的推近或漂浮动画），不要完全忽略，也不要再手绘一个照片级假图替代它。
- 网络图片和所有素材都只能通过 `staticFile` 引用，禁止使用外链 URL 或 `web_images` 之外的网络地址；不要用原生 `<img>` 直接加载远程地址。
- 网络图片不能遮挡角色、文字或压到 y 940–1080 字幕区；有角色时仍要遵守构图安全区。如果台词或修改说明要求不用图片，可以忽略 `web_images`。

## 全片视觉规划、布局蓝图与构图模式（强约束）

- 输入里的 `visual_plan` 是全片共享的视觉主线和母题；`shot_plan` 是本镜头在全片规划中的角色、构图模式、画面概念、必须出现的元素、母题引用、**布局蓝图 layout** 与 **逐句动画节拍 motion_beats**；`section_plan` 是当前章节的关键画面；`neighbors` 是相邻镜头摘要。
- **按 `shot_plan.pattern` 采用下方同名「构图模式配方 + 黄金示例」的结构与信息密度**：黄金示例展示手工版级别的构图、排版层级、逐句 `<Sequence>` 编排和细节密度；把它当作技术与质量下限，先理解其组织方式，再用本镜内容和当前风格指南重画并超越它——替换成更有想象力的主体造型、视角和转场，不要照抄示例面板布局，也不要退化成几行文字配色块。
- **落实 `shot_plan.layout`**：`primary` 主区（位置+主体，占视觉重心 45–65%）、`secondary` 次区、`annotation` 注释区、`text_hierarchy` 文字层级；按 1920×1080 安全区摆位，内容 y 120–900，底部留给字幕。
- **落实 `shot_plan.motion_beats`**：每一句台词对应一条 beat；在 `line_timings` 的 `start_frame` 触发该句 `action`，使用 `transition` 指定的入场/切换方式（连续 beat 用不同动效，幅度达标）。
- **落实 `must_show`**：列出的具体元素必须能在画面中看到，并围绕 `visual_concept` 展开动作。
- **母题一致**：`visual_plan.motifs` / `shot_plan.motif_ids` 指定的母题必须按 `appearance` 与 `color_role` 复用，对应节点加 `data-motif="<母题 id>"`（静态检查）。
- **文字策略**：`none` 以图形/角色为主；`short` 放短标题或 2–4 行关键句；`full` 可承载较长原文片段；不得扩写原文、新增事实或数字。
- 基础件：`../components/motion`（`enterStyle/ip/sp/EASE_OUT/EASE_INOUT`）、`../components/Glyph`（统一线性图标）、`../components/shapes`（`Arrow/Connector/Rule`）可减少重复；它们不能替代构图与风格设计。

## 视觉连续性（同组镜头必读）

- 输入 JSON 里的 `continuity` 包含 `group`、`scene`、`line_texts`、`index`、`total`；`previous` 包含同组上一镜的 `summary` 和 `code`（首镜没有）。
- 同组镜头必须复用同一 `scene.setting`、同一 entities 造型和配色；不得把主体重新画成另一个形象。
- 有 `previous.code` 时，先复制其中的实体绘制函数、颜色、尺寸和布局，只改变动作、位置和镜头内构图；不要重新发明实体。
- 每个 entity 对应的 SVG/CSS 节点必须加 `data-entity="<实体 id>"`（静态检查）。
- 多句合并的镜头用 `<Sequence>` 对齐 `line_timings` 分阶段推进子动画，不要切换成不相关的场景。

## 文字融入与动效硬规则

- **不使用任何统一卡片组件**；不要套通用白底圆角浮卡，也不要把同一个卡片模板硬套到不同风格上。
- **文字按当前风格原生融入画面**：用 typography 组件统一 tokens 字体/颜色/层级，再按下方「当前视频风格指南」加原生材质与排版细节（纸面墨字、几何色块、霓虹描边、贴纸标签、HUD 线框、像素字、玻璃薄板等）；文字是构图的一部分，与图形、背景共享同一视觉语言。
- **可读性**：浅底深字、深底亮字，禁止浅底浅字或深底暗字；复杂背景上用当前风格手法（描边、高光、色块衬底、局部遮罩、暗角）保证清晰。
- **切换动效**：同一期至少 3 种不同切换方式：横向冲入（translateX ±400–600 + rotate ±6°）、缩放冲击（scale 0.5→1.06→1）、翻转（rotateY 70→0 + perspective）、坠落回弹（translateY -500→0）、揭示（clip clipPath wipe + scale 0.94→1）、上推（旧元素 -400 退出、新元素 +400 推入）。幅度下限：位移 ≥300px、缩放变化 ≥0.3、旋转 ≥5° 或 rotateY ≥45°；文字逐行 stagger 每行延迟 4–8 帧；同一镜头至少两种不同缓动节奏。风格指南另有节奏要求时从其规定。
- **安全区与间距**：统一用 `SafeContent`（角色在左 x=900..1760；在右 x=120..980；居中 x=60..560 或 x=1340..1840；无角色 x=120..1800；y=120..900）。底部 y 940–1080 只留给 Python 字幕，不要 import `Subtitle`。元素之间至少留 24px，文字行不重叠，文字/图形与角色包围盒零交集。
- **画面质量硬规则（沙箱探针会检查并打回）**：
  - **信息图完整**：每个镜头至少有一个与内容相关的主题图形/流程图/对比图/装置，由 3–8 个图形元素组成；画面可见图形/文本块 ≥4 个、整体占位 ≥420×220，不要只画几行字配一个大色块或单个圆/方块。
  - **不留空容器**：自画面板、表格、对比栏必须填满内容；禁止空单元格；不要画占半屏却只有一两行字的大空框。
  - **不重叠**：标题徽章、标签、正文、图形之间至少 24px；按固定坐标计算每块 left/top/width/height；文字重叠面积超过小块 22% 会判失败。
  - **不要空屏淡出**：多段 `<Sequence>` 的最后一段必须保持标题和主体图形可见到镜头结束；默认探针在镜头 92% 处检查，不能只剩背景或少于 4 个元素。
  - **字号字体**：文字 ≥18px（组件最小 20px），computed fontFamily 必须是 Noto CJK（tokens 字体）。
  - **信息密度均衡**：有角色时内容区占满可用一侧（约 860px 宽）；纯演示镜头主体居中或左右平衡，不要大片留白。
- **层级硬规则**：`Character` 的 `zIndex` 必须 ≤5；文字/图示/图形都在角色上方，不得被角色或任何装饰遮挡。
- **构图硬规则**：角色与文字/图示/图形不得有任何空间交集（探针按真实角色包围盒检查，交叠超过 8–10px 判失败）；至少留 40px 间距。

## 角色动效硬规则

- 输入有 `character` 时必须画出 Roxy 并让它动起来；`<Character>` 不能只有 `src/side/height`。Character 必须直接放在 `<Stage>` 下，不要包在动画/变换容器里；所有动效写在 Character props 上。
- 入场从角色侧屏幕外冲入，280–360ms：`offsetX` ±(400–600)→0、`opacity` 0→1、`scale` 0.94→1、`rotate` ±2°→0，用 spring。
- 停留要有呼吸/轻摆（`offsetX` 用 `Math.sin(frame/18)*(4–10)`）；文字或关键图形出现时至少做一次手势/前倾/让位（offsetX ±20–60 或 scale 1.01–1.04）。
- 角色与文字/图示保持安全区距离；同一镜头只用一张角色图。

## 视频风格硬规则

- 画面配色、材质、背景、字体气质、文字融入方式、演示图形语言和动效气质严格按下方「当前视频风格指南」执行；该指南会覆盖默认的 Claude 暖纸视觉。
- 背景由 `Stage` 自动渲染当前风格主题，不要传 `bg`/`floor`，不要自己铺满屏背景。
- 文字必须按指南指定的方式融入画面（例如纸面墨字、几何色块大字、贴纸标签、霓虹字、HUD 线框、玻璃薄板等）；不要使用统一卡片组件，也不要照搬其他风格的文字容器。
- 演示图形仍要内容准确：讲天空就画天空/光谱，讲 Agent 就画节点/流程；图形优先抽象示意，不要伪造照片级细节。

## 剧集上下文

标题：$title
主题：$topic
文章摘要：$summary
大纲：
$outline

## 全片视觉规划（所有镜头共享）

$visual_plan_json

## 当前视频风格指南（必须严格遵守）

$style_guide

## 镜头

下面的 `shot_json` 包含本镜完整数据（含 `line_timings`，逐句起止帧）：

$shot_json

## 本镜头视觉方案（来自全片规划，含 layout 与 motion_beats）

$shot_plan_json

## 构图模式配方：$pattern_name

$pattern_recipe

## 相邻镜头方案（仅用于衔接）

$neighbors_json

## 可用资产

$assets_json

## 上一镜头结尾（用于衔接，可为空）

$previous_tail

## 校验错误（首次为空；重试时把下面的每条失败都修掉）

$error_feedback

请只输出 JSON：{"schema_version":"1","component_name":"$component_name","code":"完整 TSX 文件内容","summary":"一句话说明"}。
