---
name: remotion-shot
description: 为单个分镜生成可编译的 Remotion/React 镜头组件（自由 TSX，固定依赖宇宙）
---

# Remotion Shot Skill

## 目标

把 Python 传入的单个镜头（`shot`）写成一个 Remotion Composition 组件。你只写镜头画面，不写 Root、不写项目配置、不改依赖。

## 创意与视觉冲击力（与硬约束同等重要）

- 你要像艺术指导一样为这一句台词设计一个专属画面，而不是把文字填进模板。拒绝 PPT 感：居中标题、整齐小方块、通用卡片、纯「文字+箭头」的流程图、平铺色块和乏味的淡入。
- 每个镜头至少一个 **hero moment**：原创视觉隐喻/装置、夸张尺度对比、前后景深与视差、戏剧性镜头运动（推近/拉远/横移/倾斜/穿越）、物体生长/破碎/折叠/morph、聚光与投影、动态图表变身、遮挡揭示等。结合当前风格指南的材质、纹理与视觉语言，不同镜头轮换不同创意手法。
- 用 SVG path、clipPath、mask、tokens 渐变（`linearGradient`/`radialGradient` 的颜色仍取 `t.*`）、几何数组 `map`、纹理图案自绘有性格的插画与装置；不要只依赖 `IconBadge`、圆角矩形和箭头。主体细节服务于概念，用 `Array.from`/`.map()` 生成阵列、刻度、粒子、网格等重复细节并控制代码长度。
- 构图要有张力：一个压倒性主体 + 2–4 个层次细节，善用不对称、对角线、大小/疏密/虚实对比和有目的的负空间；不要平均铺满，也不要大片无意义留白。画面至少 3–8 个图形元素且整体占位 ≥420×220。
- 黄金示例和构图模式配方只是质量下限与结构参考，不是要复制的模板；同一模式在不同镜头也要换视角、尺度和动势。创意必须服从安全区、24px 间距、不压角色、不重叠、文字可读、92% 帧完整、tokens 配色、字号层级、≤7000 字符/180 行与固定依赖。先想大创意，再用可复用子组件/数组/公式把最强焦点做透。

## 输出

只返回 JSON，不要 Markdown 代码块：

```json
{
  "schema_version": "1",
  "component_name": "Shot_0001",
  "code": "import ...; export const Shot_0001 = () => { ... }",
  "summary": "一句话说明这镜头怎么表达"
}
```

- `component_name` 必须与输入中的 `component_name` 完全一致。
- `code` 必须是完整 TSX 文件内容，导出同名 React 组件。
- 不要输出 `Root.tsx`、`index.ts`、`package.json` 或任何配置文件。

## 可用环境

- 1920×1080、25fps；`durationInFrames` 已由 Python 注入 Composition，组件只按 `useCurrentFrame()` 渲染。
- 可用依赖：`react`、`remotion`、`@remotion/*`、`../components/*`、`../theme`。
- 必须使用的组件：
  - `Stage`（`../components/Stage`）：舞台根节点，按当前集视频风格渲染背景（由 Python 注入的 `StyleProvider` 自动换肤）；直接包 children，不要传 `bg`/`floor`，不要自己铺满屏背景。
  - `Character`（`../components/Character`）：立绘；`src` 用资产清单里的 `staticFile` 名，支持 `side`（left/center/right）/`height`/`bottom`/`offsetX`/`opacity`/`blur`/`scale`/`rotate`；必须直接放在 `<Stage>` 下，不要包在动画/变换容器里。
  - `useEpisodeStyle`（`../components/StyleTheme`）：必须用 `const t = useEpisodeStyle().tokens;` 取得当前风格语义 tokens：`bg/surface/ink/inkSoft/line/accent/accent2/accent3/success/warning/danger/radius/borderWidth/shadow/fontDisplay/fontBody/fontMono`。**所有配色/描边/圆角/阴影/字体都来自 tokens**；禁止裸 hex 颜色（只允许纯白 `#ffffff`/`#fff` 和纯黑 `#000000`/`#000` 用于特殊对比），不要引入风格指南之外的颜色。
- 共享排版与版式组件（`../components/typography`，**必须导入并实际使用至少一个**）：
  - `<Headline size="title" tone="ink" style={...}>标题</Headline>`：标题/大字。`size` 可省略（默认 `title`）。字号层级固定为：`hero` 216px、`display` 132px、`title` 84px、`headline` 68px、`subtitle` 50px、`lead` 42px、`body` 34px、`small` 28px、`caption` 24px、`micro` 20px。大数字用 `size="hero"` 或 `size="display"`；主标题用 `title`/`headline`；要点句用 `subtitle`/`lead`。
  - `<BodyText size="body" tone="inkSoft" style={...}>说明文字</BodyText>`：正文/说明。`size` 仅 `lead`/`body`/`small`/`caption`/`micro`（默认 `body`）。正文至少 `body` 或 `lead`，不要整屏小字。
  - `<Kicker tone="accent" style={...}>小标签</Kicker>`：20px 等宽小标签/眉题。
  - `<Tag tone="accent" variant="solid" icon="check" style={...}>标签文字</Tag>`：风格化标签；`variant` 为 `solid` 或 `outline`；`icon` 可选 `Glyph` name。颜色自动按底色取可读前景。
  - `<IconBadge name="robot" tone="accent" size={88} iconSize={44} style={...} />`：图标方块徽章，自动使用 tokens 背景/边框/阴影/对比色。
  - `<ScenePanel x={900} y={130} w={860} h={720} tone="surface" accent="accent" style={...}>...</ScenePanel>`：用 tokens 塑形的场景面板/白板/对比区/堆栈底座，位置为舞台坐标；**其内部 `position: absolute` 的子元素以该面板左上角为坐标原点（局部坐标 0..w / 0..h）**。不是通用白卡：文字与图形仍按当前风格指南原生融入，只用于承载主场景结构。
  - `<SafeContent characterSide="left" style={...}>...</SafeContent>`：按角色位置自动选安全内容区并建立局部坐标系：`left` → x=900..1760、`right` → x=120..980、`center`（`align="left"` 默认，`align="right"` 镜像）→ 500px 宽、无角色 → x=120..1800；`y=120`、`h=780`。**推荐所有主要内容放进 SafeContent，内部绝对定位坐标以 SafeContent 左上角为原点**；可用 `x/y/w/h` 覆盖。`ScenePanel` 可直接放 SafeContent 内用局部坐标。
  - 所有组件都接受 `tone`（`ink/inkSoft/accent/accent2/accent3/success/warning/danger/surface/bg`）、`style` 以及 `data-motif`/`data-entity` 等 data 属性。字体由组件自动从 tokens 读取，**不要手写 fontFamily 字面量**。
- 其他基础件（推荐减少重复代码）：
  - `../components/motion` 导出 `enterStyle/ip/sp/EASE_OUT/EASE_INOUT`；`../components/Glyph` 导出 `<Glyph name="..." size={...} color={...} />`（可用 name：`plane, ticket, chat, robot, warning, gear, db, tool, lock, shield, eye, chart, brake, car, gas, map, check, cross, clock, code, box, network, brain, book, plug, layers, search, flag, users, user, flow, refresh, spark, key, door, building, target, play`，不要使用列表外的名称）；`../components/shapes` 导出 `<Arrow/>`/`<Connector/>`/`<Rule/>`。
- **字体硬规则**：`fontFamily` 只能用 tokens 的 `t.fontDisplay` / `t.fontBody` / `t.fontMono`（或从 `../theme` 导入的 `FONT_FAMILY`/`FONT_SERIF`/`FONT_MONO`）；禁止手写 `"Noto Sans SC"`、`system-ui`、`PingFang SC`、`Inter`、`Georgia`、`monospace` 等字面量字体栈，否则会回退到日文字形出现“复”“门”等错字。SVG `<text>` 也写 `fontFamily={t.fontBody}` 或 `fontFamily={FONT_FAMILY}`。
- **字号硬规则**：优先用 `Headline`/`BodyText`/`Kicker`/`Tag`；直接写 `fontSize` 只允许 `20/24/28/34/42/50/68/84/132/216` 这 10 个值（静态检查会打回裸 hex、字面量 fontFamily 和随意字号）。不要靠 `transform: scale()` 把文字缩成 15px 以下。
- **不要使用任何统一卡片组件**：`PaperCard`/`Card`/`Board`/`Label`/`Caption`/`TerminalCard` 全部禁用；不要 import 或使用它们。
- **不要自己画底部字幕**：Python 会在 Root 里统一叠加 `SubtitleTrack`（bottom 40）。生成代码不要 import `Subtitle`，也不要在 y > 940 放文字或图形。
- 资产只能使用输入 JSON 的 `assets` 列表中的 `static_file`，写法：`staticFile("assets/xxx.png")`。不要引用 `public/` 以外的路径，不要外链 URL。
- `web_images` 是 Python 在生成前用 DeepSeek 联网搜索并下载到本地的网络图片（同时出现在 `assets`，`kind` 为 `web_image`）。非空时优先把相关的图片用 `<Img src={staticFile("assets/...")} ... />`（`Img` 从 `remotion` 导入）真正用进画面，加圆角/边框/轻微阴影融入当前风格；不要用原生 `<img>` 直接加载远程地址，也不要引用 `web_images` 之外的网络 URL。图片仍要放在安全区内，不遮挡角色、文字和底部字幕。
- 不能新增 npm 依赖；不能使用 `node:*`、`fs`、`child_process`、`http`、`https`、`net`、`eval`、`Function`、动态 `import()` 或 `process`。
- 不能使用 `Date.now()`、`Math.random()`、CSS `@keyframes`/`transition`/`animation`；所有动画必须由 `useCurrentFrame()`、`interpolate()`、`spring()` 计算，保证确定性。

## 逐句时间轴（line_timings，强约束）

- 输入 `shot_json` 里的 `line_timings` 是 Python 按配音/对齐算出的逐句时间窗（相对镜头，25fps），每项包含：`index`、`seq`、`line_id`、`text`、`start_ms`、`end_ms`、`start_frame`、`end_frame`、`duration_frames`。第一句 `start_frame=0`，最后一句 `end_frame=frame_count`。
- **`line_timings` 只是输入 JSON 数据，不在 TSX 作用域内**：必须把每句的 `start_frame`/`end_frame` 抄成代码常量（`const LINES = [{from: start_frame, to: end_frame}, ...]`），再用 `LINES[i].from` 传给 `<Sequence>`；禁止在 TSX 里直接引用未定义的 `line_timings` 变量。
- **镜头有 ≥2 句时，必须使用 remotion 的 `<Sequence from={...}>` 按句编排**（静态检查会强制要求出现 `<Sequence`）。第一句从 `0` 帧开始，后续阶段用对应句子的 `start_frame`（即 `LINES[i].from`）触发；需要限定持续时间的阶段可写 `durationInFrames`。持久主图形/标题可放在 Sequence 外保持到结尾，新增/切换的图形和文字放各自 `<Sequence>` 内。`<Sequence>` 内的 `useCurrentFrame()` 从 0 开始计，入场动画可直接用 `frame`。
- 对齐方式：每句台词对应 `shot_plan.motion_beats` 里同 `line` 的 beat；在句子 `start_frame` 附近（提前 0–4 帧准备、起点触发）切换/点亮该句的图形与文字，使用 beat 指定的 `transition` 或同等幅度动效。不要平均割裂帧数猜节奏。
- 示例骨架（把帧数抄成输入 `line_timings` 的真实值，不要写示例里的数字）：

```tsx
import {Sequence, useCurrentFrame, useVideoConfig} from 'remotion';
import {Stage} from '../components/Stage';
import {SafeContent, Headline, BodyText, Kicker} from '../components/typography';
import {EASE_OUT, enterStyle, ip, sp} from '../components/motion';
import {useEpisodeStyle} from '../components/StyleTheme';

const LINES = [
  {from: 0, to: 62},     // line_timings[0].start_frame / end_frame
  {from: 62, to: 130},   // line_timings[1].start_frame / end_frame
  {from: 130, to: 191},  // line_timings[2].start_frame / end_frame
];

const StagePanel = ({index}: {index: number}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const enter = sp(frame, fps, 0, 14, 115);
  return (
    <div style={{position: 'absolute', inset: 0, ...enterStyle(enter, 420, 0, 0.9, 4)}}>
      {/* 按本句内容绘制图形 + 文字 */}
    </div>
  );
};

export const Shot_0001 = () => {
  const t = useEpisodeStyle().tokens;
  return (
    <Stage>
      <SafeContent characterSide="none">
        <Kicker style={{position: 'absolute', left: 0, top: 0}}>标题眉题（可持久）</Kicker>
        <Sequence from={LINES[0].from}>
          <StagePanel index={0} />
        </Sequence>
        <Sequence from={LINES[1].from}>
          <StagePanel index={1} />
        </Sequence>
        <Sequence from={LINES[2].from}>
          <StagePanel index={2} />
        </Sequence>
      </SafeContent>
    </Stage>
  );
};
```

- 若只有 1 句或没有 `line_timings`，仍按 `start_frame=0` 入场，并在镜头末尾（约 92% 处）保持标题+主体图形可见；不要把所有元素淡出成空白。

## 设计系统与版式（静态检查强约束）

- 必须 `import {useEpisodeStyle} from '../components/StyleTheme'` 并写 `const t = useEpisodeStyle().tokens;`。
- 必须 `import {...} from '../components/typography'` 并实际使用至少一个组件（优先 `SafeContent` + `Headline`/`BodyText`/`Kicker`/`Tag`/`IconBadge`/`ScenePanel`）。
- 必须使用 `<Stage>` 作为舞台根。
- 禁止裸 hex（只允许 `#fff`/`#ffffff`/`#000`/`#000000`）；其余颜色一律 `t.*` tokens，必要时用 `rgba(255,255,255,...)` / `rgba(0,0,0,...)` 做透明度叠加。
- 禁止字面量 `fontFamily: "..."` / `fontFamily="..."`；改用 `t.fontDisplay`/`t.fontBody`/`t.fontMono` 或 `FONT_*` 导入。
- 禁止随意 `fontSize` 数字；用 typography 组件的 `size`，直接写时只允许 `20/24/28/34/42/50/68/84/132/216`。
- 排版层级建议：主标题 `title`/`headline`（84/68px）；关键句 `subtitle`/`lead`/`body`（50/42/34px）；说明 `small`/`caption`（28/24px）；眉题/数字标签 `micro`/`Kicker`（20px）。同一画面至少 2 级字号，避免所有文字一样大。

## 全片视觉规划与布局蓝图（强约束）

- 输入里的 `visual_plan` 是全片共享视觉主线与母题；`shot_plan` 包含本镜头角色、构图模式、画面概念、必须出现的元素、母题、`text_policy`，以及 **`layout`（主区/次区/注释区/文字层级）** 和 **`motion_beats`（逐句动画节拍）**；`section_plan` 是当前章节关键画面；`neighbors` 是相邻镜头规划摘要。
- **按 `shot_plan.pattern` 采用用户消息中给出的同名「构图模式配方 + 黄金示例」**：模式决定构图结构，当前风格指南决定材质/配色/字体。先对齐黄金示例的信息密度、层级、留白与逐句组织方式，再围绕本镜 hero moment 重画并超越它（换主体造型、视角、尺度和转场），不要缩水成几行字，也不要照抄示例面板布局。
- **按 `shot_plan.layout` 落位**：`primary` 是主区（位置+主体），`secondary` 是次区，`annotation` 是注释区，`text_hierarchy` 是文字层级。主区占视觉重心（约 45–65%），次区服务因果/对比，注释区放短标签/数字/说明；不要把所有元素堆在左上角或压成一条横幅。
- **按 `shot_plan.motion_beats` 编排**：每条 beat 的 `line` 对应 `line_timings` 中同 index 的句子；`transition` 指定该句的入场/切换方式；`action` 指定该句画面发生什么。连续 beat 换不同动效，不要整镜只有一种淡入。
- `must_show` 里列出的具体元素必须出现在画面里；`shot_plan.motif_ids` 指定的母题必须按 `visual_plan.motifs` 的 `appearance` 与 `color_role` 复用，对应节点加 `data-motif="<母题 id>"`（生成服务静态检查，缺失会打回重试）。
- `text_policy`：`none` 时画面以图形/角色为主，尽量不放画面文字；`short` 放短标题或 2–4 行关键句；`full` 才承载较长原文片段。任何情况都不得扩写原文、新增事实或数字。
- 输入没有规划字段时，按剧集上下文与镜头自行组织画面，但仍遵守以下所有硬规则。

## 文字融入（强约束）

- **没有统一卡片**：不要再套任何通用白底圆角卡片、浮动纸卡或固定文字面板组件。每种视频风格有自己独特的文字融入方式，**严格按用户消息末尾的「当前视频风格指南」执行**。
- **文字是画面构图的一部分**：用 typography 组件保证 tokens 字体/颜色/层级，再按当前风格指南加原生材质与排版细节（纸面墨字与手绘下划线、几何色块大字、霓虹描边、贴纸标签、HUD 线框、像素对话框、玻璃薄板等）；文字与图形、背景、材质处于同一视觉层。
- **文字内容**：优先直接用 `narration` 或 `card.text` 的长段，20–90 字；按语义拆成 2–4 行。超过 90 字拆成多个 `<Sequence>` 分阶段显示。**不得扩写原文**：可以拆句、换行、调序，但不要新增原文没有的事实、数字或结论；原句短就保持短。输入的 `card` 只是内容/语气提示（类型、文本），不是要套用的组件。
- **对比度**：浅底深字、深底亮字；复杂背景上文字需用当前风格自己的描边/高光/色块/遮罩/暗角保证清晰。禁止浅底浅字或深底暗字。`Tag`/`IconBadge` 会自动按底色选对比前景。
- **层级**：文字和图示必须在角色上方；`Character` 的 `zIndex` 必须 ≤5（默认即 ≤ -1），文字/图示/图形不得被角色或装饰遮挡；不要用 `zIndex` 把装饰压到文字上方。
- **安全区**：底部 y 940–1080 只留给 Python 叠加的字幕，不放文字/图形；文字与图示避开角色安全区和底部字幕区（探针会检查元素是否进入 y>944/950）。

## 背景与字幕

- 背景由 `Stage` 按当前风格主题统一渲染；不要传 `bg`/`floor`，不要自己铺满屏背景。
- 底部字幕由 `SubtitleTrack` 统一叠加：深色半透明底、白字、圆角字幕条；生成代码不画字幕。

## 切换动效（强约束）

同一期至少用 **3 种不同入场/切换方式**，连续出现的文字或图形不要重复同一种：

1. **横向冲入**：`translateX ±(400–600)` + `rotate ±6°` + spring。
2. **缩放冲击**：`scale 0.5 → 1.06 → 1`，配合 opacity 0→1。
3. **翻转**：`rotateY 70 → 0` + `translateX ±200`，带 perspective。
4. **坠落回弹**：`translateY -500 → 0`，spring 允许明显过冲。
5. **揭示**：`clipPath` wipe 0 → 1 + `scale 0.94 → 1`。
6. **上推**：旧元素 `translateY -400` 退出，新元素从 `+400` 推入。

- 动效幅度下限：位移 ≥300px、缩放变化 ≥0.3、旋转 ≥5° 或 rotateY ≥45°。
- 文字内容与演示图形错开 3–8 帧切换；多行文字逐行 stagger（每行延迟 4–8 帧）。
- 同一镜头里至少两种不同缓动节奏，不要所有元素同一个 spring。风格指南另有节奏要求时（如玻璃拟态要慢、包豪斯机械无弹跳、像素/手绘阶梯帧），以风格指南为准并保持幅度可感知。
- 动效应服务 `motion_beats`：同一句内多个元素错峰，不同句之间在 `line_timings` 的 `start_frame` 切换。

## 风格与内容（强约束）

- **严格按用户消息末尾的「当前视频风格指南」执行**：配色、材质、线条、字体气质、文字融入方式、背景装饰、演示图形的核心技法和动效节奏都以风格指南为准（默认风格是 Claude 暖纸）。
- **先读标题、主题、摘要、大纲和 `shot_plan.layout`，再决定演示画面的具体内容**：风格负责「怎么画」，内容决定「画什么」；图形仍要内容准确：讲天空就画天空/光谱，讲 Agent 就画节点/流程。
- 同一期保持同一套风格家族：同一组 tokens 配色、材质、描边、圆角、字体气质；同一分镜组内必须统一。
- 风格指南要求的标志性技法和装饰要主动使用（如描边生长、等轴投影、半调网点、霓虹扫描线、像素阶梯帧、线条沸腾），但点缀适量，不要遮挡文字和角色。
- 背景由 `Stage` 按当前风格统一提供；不要再用木地板/旧舞台组件。
- 图形优先做“抽象示意”（箭头、节点、光谱、几何装置），不要伪造照片级细节或与内容不符的真实场景。

## 配色与对比度（强约束）

- 配色只用 `useEpisodeStyle().tokens`（`bg/surface/ink/inkSoft/line/accent/accent2/accent3/success/warning/danger`）与风格指南允许的纯白/纯黑；不要引入 tokens 和风格指南之外的颜色。
- 浅色底上用深色字、深色底上用亮色字；任何时候都要保证文字和背景有足够对比度，禁止浅底浅字或深底暗字。
- 强调色控制在小面积：下划线、短线、高光、状态标记、单个词；不要整屏只堆强调色。
- 文字、坐标轴、注释同样适用；不要因为文字颜色不符合风格而退回到通用白卡。

## 角色与动效（强约束）

- 输入 JSON 有 `character` 时必须画出 Roxy，并且**整镜不能静止**；`<Character>` 不能只写 `src/side/height`。Character 必须直接放在 `<Stage>` 下，不要包在动画/变换容器里；它会自动进入背景层，所有文字/图示/SVG 都在它上方。
- 入场：从角色所在侧屏幕外冲入，280–360ms；`offsetX` 从 ±(400–600) 回到 0，`opacity` 0→1，`scale` 0.94→1，`rotate` ±2°→0；用 spring（damping 12–16）。
- 停留：保留呼吸/轻摆，`offsetX` 用 `Math.sin(frame / 18) * (4–10)`，`scale` 1±0.008；不要整镜定死。
- 动作节点：文字或关键图形出现时，至少做一次手势/前倾/让位，例如 `offsetX` 再偏 ±(20–60) 或 `scale` 1.01–1.04，持续 8–16 帧；可对齐到某句 `line_timings.start_frame`。
- 角色默认 zIndex 3，必须 ≤5；角色不能盖住文字/图示，也不要和文字/图示抢同一侧；文字区域上方不得再放角色/SVG/装饰。
- 构图安全区：角色与文字/图示/图形不得有任何空间交集。推荐直接用 `<SafeContent characterSide={输入 character.position}>`：角色在左 x=900..1760；角色在右 x=120..980；角色居中只能放左侧 x≤600 或右侧 x≥1320；至少留 40px 间距。绝对不要出现 `left=900` 且 `width=900` 这类越界。
- 同一镜头只用一张角色图；换姿势靠不同镜头的 asset，不要在同一镜里切换 src。
- 只有输入 `character` 为 `null` 时才允许纯图形镜头。

```tsx
const enter = spring({frame, fps, config: {damping: 14, stiffness: 110}});
const idle = Math.sin(frame / 18) * 8;
const gesture = spring({frame: frame - 24, fps, config: {damping: 12, stiffness: 90}});

<Character
  src="assets/xxx.png"
  side="left"
  height={1000}
  offsetX={(1 - enter) * -440 + idle + gesture * 26}
  opacity={Math.min(1, enter * 1.6)}
  scale={0.94 + enter * 0.06 + gesture * 0.02}
  rotate={(1 - enter) * -2}
/>
```

## 视觉要求（硬规则 + 探针）

1. 这是横屏 1920×1080 的一个镜头，所有元素必须在安全区内；底部 y 940–1080 是字幕区，不要放内容。推荐统一用 `SafeContent` + 局部坐标，画面文字/图形留在 y 120–900。
2. 优先用画面表达输入里的概念：时间线、流程图、图表、几何装置、角色动作等，不要只堆文字。参考每种构图模式的黄金示例，做出 3–8 个图形元素组成的完整信息图，有大中小层级与错落节奏。
3. 角色图和贴图必须来自 `assets`；背景由 `Stage` 按当前风格主题统一提供，不要传 bg/floor；没有合适素材时用 React/SVG 画图形，不要引用外部图片。有 `web_images` 时优先用其中的网络图片做画面主体（`Img` + `staticFile`）。
4. 画面文字按当前风格指南原生融入画面；不使用统一卡片组件；文字按需出现。标题、关键句、标签形成至少 2 级字号层级。
5. 使用 `spring`/`interpolate` 做自然入场；文字/图形切换幅度要大（位移 ≥300px、缩放变化 ≥0.3、旋转 ≥5° 或 rotateY ≥45°），并按 `motion_beats` 轮换不同切换方式。
6. 单镜头没有音频，不要尝试播放音频。
7. **画面质量硬规则（沙箱探针会按关键帧 DOM 几何检查并打回）**：
   - **信息图完整**：每个镜头至少有一个与内容相关的主题图形/流程图/对比图/装置，由 3–8 个图形元素组成；画面可见图形/文本块 ≥4 个，整体占位至少 420×220，不能只是几行字配一个大色块或单个圆/方块。
   - **不留空容器/空表格**：自己画的面板、表格、对比栏必须填满对应内容；表格每行每列都要有文字或图形，禁止空单元格；不要画占半屏却只有一两行字的大空框。
   - **不重叠**：标题徽章、标签、正文、图形之间至少留 24px 间距；按固定坐标计算每个块的 left/top/width/height，文字行之间不得重叠（重叠面积超过较小块 22% 会被判失败），徽章不能压住标题/正文/图形。
   - **安全区数值**：角色在左时内容 x=900..1760；角色在右时 x=120..980；角色居中时放左侧 x=60..560 或右侧 x=1340..1840；无角色 x=120..1800；所有内容 y=120..900，右边界 ≤1860，底边 ≤944。用 `<SafeContent>` 可自动满足左右边界。
   - **字体字号**：只用 tokens 字体族（探针检查 computed fontFamily 必须包含 Noto CJK）；画面文字 ≥18px（组件最小 20px）；禁止任意字号。
   - **角色不重叠**：任何文字/图形与角色包围盒的交叠超过 8–10px 会被探针判失败；装饰也不得压进角色区域。
   - **不要空屏淡出**：除镜头间 6–10 帧切换外，不要把所有元素在末尾一起淡出到空白；多段 `<Sequence>` 的最后一段保持标题和主体图形可见到镜头结束，默认探针在镜头 92% 处检查不能空屏/缺元素。
   - **信息密度均衡**：有角色时内容区占满可用一侧（SafeContent 860px 宽），不要缩在角落；纯演示镜头主体居中或左右平衡，不要大片留白。

## 代码规模

- 单个镜头代码控制在 **150 行以内**，硬上限 **180 行**；`code` 字符串不超过 **7000 字符**。
- 输出超长会被截断，整镜头作废；优先用 `../components/typography`、`../components/motion`、`../components/Glyph`、`../components/shapes` 和 `.map()` 缩短代码，宁可少画几个重复元素，也不要堆砌。
- 不要硬编码几十个坐标/粒子/路径点；用循环、公式或 `Array.from({length: n})` 生成。
- 只写这个镜头实际用到的代码，不留未使用的组件、变量或大段注释。
