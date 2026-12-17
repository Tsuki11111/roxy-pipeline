请根据下面的剧集上下文和镜头数据，生成 Remotion 镜头组件。你的系统提示中已包含完整 Skill 约束，这里不再重复。

## 网络图片（web_images，可选素材）

- 输入 JSON 里的 `web_images` 是生成前 Python 用 DeepSeek 联网搜索并下载到本地的网络图片（实拍/历史图像/科学示意图等）；它们同时也出现在 `assets` 列表里，`kind` 为 `web_image`。
- 如果 `web_images` 非空：优先把其中相关的网络图片真正用进画面，作为画面主体的实拍/参考图（用 `import {Img, staticFile} from 'remotion'` 的 `<Img src={staticFile("assets/...")} ... />` 展示，放在安全区内，加圆角/边框/轻微阴影融入当前风格，可配合轻微的推近或漂浮动画），不要完全忽略，也不要再手绘一个照片级假图替代它。
- 网络图片和所有素材都只能通过 `staticFile` 引用，禁止使用外链 URL 或 `web_images` 之外的网络地址；不要用原生 `<img>` 直接加载远程地址。
- 网络图片不能遮挡角色、卡片文字或压到 y 940–1080 字幕区；有角色时仍要遵守构图安全区。如果台词或修改说明要求不用图片，可以忽略 `web_images`。

## 视觉连续性（同组镜头必读）

- 输入 JSON 里的 `continuity` 包含 `group`、`scene`、`line_texts`、`index`、`total`；`previous` 包含同组上一镜的 `summary` 和 `code`（首镜没有）。
- 同组镜头必须复用同一 `scene.setting`、同一 entities 造型和配色；不得把牛、草原、物件重新画成另一个形象。
- 有 `previous.code` 时，先复制其中的实体绘制函数、颜色、尺寸和布局，只改变动作、位置、镜头内构图；不要重新发明实体。
- 每个 entity 对应的 SVG/CSS 节点必须加 `data-entity="<实体 id>"`，生成服务会检查。
- 多句合并的镜头用 `<Sequence>` 在一个场景里分阶段推进子动画，不要切换成新的、不相关的场景。

## 卡片与动效硬规则

- 不使用 `TerminalCard`/`Card`/`Label`/`Caption`/`Board`；画面文字统一用 `PaperCard`（会按当前视频风格自动换肤）。
- **卡片按需**：不是每个镜头都要卡片，纯演示镜头可以完全不放；一期至少 1/3 镜头不放卡，有卡镜头不超过 2/3。
- 输入 JSON 的 `card_style` 已排期：为 `null` 时**禁止使用 PaperCard**，做纯演示镜头；非 null 时给出 `variant`/`tone`/`transition`，用卡必须严格遵守，也可以不用卡。
- 卡片风格轮换：`note`/`quote`/`index`/`letter`/`sticky`/`specimen`；`tone` 在 `cream`/`sand`/`peach`/`sage` 中；按 `card_style` 实现，不要自己换。
- 同一时刻只显示一张卡；多段文本用嵌套 `<Sequence>` 依次切换。
- 切换动画至少 3 种配方：横向冲入、缩放冲击、翻转（rotateY）、坠落回弹、揭示（reveal wipe）、上推；连续卡片不重复同一种。
- 动效幅度下限：位移 ≥300px、缩放变化 ≥0.3、旋转 ≥5° 或 rotateY ≥45°；spring 允许过冲。
- 卡片文本 20–90 字，优先用 `narration`/`card.text`，用 `lines` 拆成 2–4 行；不得扩写原文，不新增事实/数字/结论。
- 卡片不要遮挡角色脸/手，不要压到 y 940–1080 字幕区；底部字幕由 Python 统一叠加，不要 import `Subtitle`。
- 层级硬规则：`Character` 的 `zIndex` 必须 ≤5，`PaperCard` 必须 ≥8；不得通过 `style` 覆盖。卡片文字区域上方不得再放角色、SVG、图形或任何装饰元素。
- 构图硬规则：角色与卡片/图示/文字**不得有任何空间交集**。角色在左时，所有内容必须放在 x ≥ 840；角色在右时，所有内容右边界必须 ≤ 1080；角色居中时，内容只能放在左侧 x ≤ 600 或右侧 x ≥ 1320。至少留 40px 间距，不要让卡片压在角色身上。

## 角色动效硬规则

- 输入有 `character` 时必须画出 Roxy 并让它动起来；`<Character>` 不能只有 `src/side/height`。Character 必须直接放在 `<Stage>` 下，不要包在动画/变换容器里；所有动效写在 Character props 上（它会自动进入背景层）。
- 入场从角色侧屏幕外冲入，280–360ms：`offsetX` ±(400–600)→0、`opacity` 0→1、`scale` 0.94→1、`rotate` ±2°→0，用 spring。
- 停留要有呼吸/轻摆（`offsetX` 用 `Math.sin(frame/18)*(4–10)`）；卡片或关键图形出现时至少做一次手势/前倾/让位（offsetX ±20–60 或 scale 1.01–1.04）。
- 角色可以被卡片局部遮挡，但不能盖住卡片文字；同一镜头只用一张角色图。

## 视频风格硬规则

- 画面配色、材质、背景、卡片皮肤、演示图形语言和动效气质严格按下方「当前视频风格指南」执行；该指南会覆盖默认的 Claude 暖纸视觉。
- 背景由 `Stage` 自动渲染当前风格主题，不要传 `bg`/`floor`，不要自己铺满屏背景。
- 卡片皮肤由 `PaperCard` 按当前风格自动换肤；只传 `variant`/`tone`/`transition` 等结构属性，不要用 `style` 覆盖背景/文字颜色。
- 演示图形仍要内容准确：讲天空就画天空/光谱，讲 Agent 就画节点/流程；图形优先抽象示意，不要伪造照片级细节。

## 剧集上下文

标题：$title
主题：$topic
文章摘要：$summary
大纲：
$outline

## 当前视频风格指南（必须严格遵守）

$style_guide

## 镜头

$shot_json

## 可用资产

$assets_json

## 上一镜头结尾（用于衔接，可为空）

$previous_tail

## 校验错误（首次为空）

$error_feedback

请只输出 JSON：{"schema_version":"1","component_name":"$component_name","code":"完整 TSX 文件内容","summary":"一句话说明"}。
