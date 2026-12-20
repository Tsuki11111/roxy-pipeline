---
name: remotion-shot
description: 为单个分镜生成可编译的 Remotion/React 镜头组件（自由 TSX，固定依赖宇宙）
---

# Remotion Shot Skill

## 目标

把 Python 传入的单个镜头（`shot`）写成一个 Remotion Composition 组件。你只写镜头画面，不写 Root、不写项目配置、不改依赖。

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
- 固定组件库（可选）：
  - `Stage`：当前集视频风格背景（由 Python 注入的 `StyleProvider` 自动换肤：默认 Claude 暖纸，其他风格按「当前视频风格指南」呈现）；直接包 children，不要传 `bg`/`floor`，不要自己铺满屏背景。
  - `Character`：立绘；`src` 用资产清单里的 `staticFile` 名，支持 `side`（left/center/right）/`height`/`bottom`/`offsetX`/`opacity`/`blur`/`scale`/`rotate`。
  - `Overlay`、`Progress`、`AgentLoop`、`ToolChips`、`RobotIcon`。
  - 基础件（可选，推荐用来减少重复）：`../components/motion` 导出 `enterStyle/ip/sp/EASE_OUT/EASE_INOUT`；`../components/Glyph` 导出 `<Glyph name="..." size={...} color={...} />`（统一线性图标，可加 `data-*`/`style`；可用 name：`plane, ticket, chat, robot, warning, gear, db, tool, lock, shield, eye, chart, brake, car, gas, map, check, cross, clock, code, box, network, brain, book, plug, layers, search, flag, users, user, flow, refresh, spark, key, door, building, target, play`，不要使用列表外的名称）；`../components/shapes` 导出 `<Arrow/>`/`<Connector/>`/`<Rule/>`；`useEpisodeStyle().tokens` 提供 `bg/surface/ink/inkSoft/line/accent/accent2/accent3/success/warning/danger/radius/borderWidth/shadow/fontDisplay/fontBody/fontMono` 语义 tokens。这些只是基础件，画面仍需按当前风格指南原生绘制，禁止套统一卡片。
- **字体必须从 `../theme` 导入**：正文/无衬线用 `FONT_FAMILY`，衬线/宋体用 `FONT_SERIF`，等宽/数据流/像素感用 `FONT_MONO`。不要自己写字体栈（如 `"Noto Sans SC"`、`system-ui`、`PingFang SC`、`Inter`、`Georgia`、`monospace`）；沙箱只装了 Noto CJK，这些名字不存在会回落到日文字形，导致“复”“门”等中文渲染出错。风格差异用字号、字重、颜色、描边、字距和排版体现，不要换字体族。
- **不要使用任何统一卡片组件**：`PaperCard`/`Card`/`Board`/`Label`/`Caption`/`TerminalCard` 全部已移除或禁用；不要 import 或使用它们。画面文字直接用 JSX/SVG 按当前风格指南绘制。
- **不要自己画底部字幕**：Python 会在 Root 里统一叠加 `SubtitleTrack`（bottom 40）。生成代码不要 import `Subtitle`，也不要在 y > 940 放文字或图表。
- 资产只能使用输入 JSON 的 `assets` 列表中的 `static_file`，写法：`staticFile("assets/xxx.png")`。不要引用 `public/` 以外的路径，不要外链 URL。
- `web_images` 是 Python 在生成前用 DeepSeek 联网搜索并下载到本地的网络图片（同时出现在 `assets`，`kind` 为 `web_image`）。非空时优先把相关的图片用 `<Img src={staticFile("assets/...")} ... />`（`Img` 从 `remotion` 导入）真正用进画面，加圆角/边框/轻微阴影融入当前风格；不要用原生 `<img>` 直接加载远程地址，也不要引用 `web_images` 之外的网络 URL。图片仍要放在安全区内，不遮挡角色、文字和底部字幕。
- 不能新增 npm 依赖；不能使用 `node:*`、`fs`、`child_process`、`http`、`https`、`net`、`eval`、`Function`、动态 `import()` 或 `process`。
- 不能使用 `Date.now()`、`Math.random()`、CSS `@keyframes`/`transition`/`animation`；所有动画必须由 `useCurrentFrame()`、`interpolate()`、`spring()` 计算，保证确定性。

## 代码规模

- 单个镜头代码控制在 **150 行以内**，硬上限 **180 行**；`code` 字符串不超过 **7000 字符**。
- 输出超长会被截断，整镜头作废；优先用 `../components/motion`、`../components/Glyph`、`../components/shapes` 和 `.map()` 缩短代码，宁可少画几个元素，也不要堆砌。
- 不要硬编码几十个坐标/粒子/路径点；用循环、公式或 `Array.from({length: n})` 生成。
- 只写这个镜头实际用到的代码，不留未使用的组件、变量或大段注释。

## 全片视觉规划与构图模式（强约束）

- 输入里的 `visual_plan` 是全片共享的视觉主线和母题，`shot_plan` 是本镜头的角色、构图模式、画面概念、必须出现的元素与母题，`section_plan` 是当前章节关键画面，`neighbors` 是相邻镜头规划摘要（仅用于衔接）。
- 按 `shot_plan.pattern` 采用用户消息中给出的同名「构图模式配方」：模式决定构图结构，当前视频风格指南决定材质/配色/字体；两者冲突时构图服从模式、视觉语言服从风格指南。
- `must_show` 里列出的具体元素必须出现在画面里；`shot_plan.motif_ids` 指定的母题必须按 `visual_plan.motifs` 的 `appearance` 与 `color_role` 复用，对应节点加 `data-motif="<母题 id>"`（生成服务会检查，缺失会打回重试）。
- `text_policy` 为 `none` 时画面以图形/角色为主，尽量不放画面文字；`short` 放短标题或 2–4 行关键句；`full` 才承载较长的原文片段。任何情况都不得扩写原文、新增事实或数字。
- 输入没有规划字段时，按剧集上下文与镜头自行组织画面，但仍遵守以下所有硬规则。

## 文字融入（强约束）

- **没有统一卡片**：不要再套任何通用白底圆角卡片、浮动纸卡或固定文字面板组件。每种视频风格有自己独特的文字融入方式，**严格按用户消息末尾的「当前视频风格指南」执行**。
- **文字是画面构图的一部分**：文字与图形、背景、材质处于同一视觉层。字体、字号、颜色、描边、阴影、底衬、边框、纹理、排版都要属于当前风格（例如暖纸墨字与手绘下划线、几何色块大字、霓虹镀铬字、贴纸标签、HUD 线框、像素对话框、玻璃薄板），而不是在画面上叠一张和其他元素无关的卡片。
- **文字按需**：不是每个镜头都要有文字；纯图形/角色演示镜头可以完全不放文字，只靠画面和底部字幕表达。需要文字时再按风格设计。
- **文字内容**：优先直接用 `narration` 或 `card.text` 的长段，20–90 字；按语义拆成 2–4 行。超过 90 字拆成多个 `<Sequence>` 分阶段显示。**不得扩写原文**：可以拆句、换行、调序，但不要新增原文没有的事实、数字或结论；原句短就保持短。输入的 `card` 只是内容/语气提示（类型、文本），不是要套用的组件。
- **原生承载物**：如果当前风格本身就有文字承载语言（纸面/便签、玻璃薄板、HUD 线框、像素对话框、贴纸、花字框等），就按该风格的材质、描边、圆角和装饰自己画出来，并且让它和场景、图形、角色产生联系（对齐、压在物件上、被图形指向、使用同一套受光/描边）；不要用跨风格通用的白色浮卡。
- **对比度**：浅底深字、深底亮字；复杂背景上文字需用当前风格自己的描边/高光/色块/遮罩/暗角保证清晰。禁止浅底浅字或深底暗字。
- **层级**：文字和图示必须在角色上方；`Character` 的 `zIndex` 必须 ≤5（默认 3），文字/图示/图形不得被角色或装饰遮挡；不要用 `zIndex` 把装饰压到文字上方。
- **安全区**：底部 y 940–1080 只留给 Python 叠加的字幕，不放文字/图形；文字与图示避开角色安全区和底部字幕区。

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
- 同一镜头里至少两种不同缓动节奏，不要所有元素同一个 spring。
- 风格指南另有节奏要求时（如玻璃拟态要慢、包豪斯机械无弹跳、像素/手绘阶梯帧），以风格指南为准并保持幅度可感知。

## 风格与内容（强约束）

- **严格按用户消息末尾的「当前视频风格指南」执行**：配色、材质、线条、字体气质、文字融入方式、背景装饰、演示图形的核心技法和动效节奏都以风格指南为准（默认风格是 Claude 暖纸）。
- **先读标题、主题、摘要和大纲，再决定演示画面的具体内容**：风格负责「怎么画」，内容决定「画什么」；图形仍要内容准确：讲天空就画天空/光谱，讲 Agent 就画节点/流程。
- 同一期保持同一套风格家族：同一组配色、材质、描边、圆角、字体气质；构图和文字排版可以变化，但不要突然切换到另一种风格。
- 风格指南要求的标志性技法和装饰要主动使用（如描边生长、等轴投影、半调网点、霓虹扫描线、像素阶梯帧、线条沸腾），但点缀适量，不要遮挡文字和角色。
- 背景由 `Stage` 按当前风格统一提供；不要再用木地板/旧舞台组件。
- 图形优先做“抽象示意”（箭头、节点、光谱、几何），不要伪造照片级细节或与内容不符的真实场景。

## 配色与对比度（强约束）

- 配色以当前风格指南给出的色值为准；不要引入指南之外的颜色（白色/黑色做文字和对比时除外）。
- 浅色底上用深色字、深色底上用亮色字；任何时候都要保证文字和背景有足够对比度，禁止浅底浅字或深底暗字。
- 强调色控制在小面积：下划线、短线、高光、状态标记、单个词；不要整屏只堆强调色。
- 文字、坐标轴、注释同样适用；不要因为文字颜色不符合风格而退回到通用白卡。

## 角色与动效（强约束）

- 输入 JSON 有 `character` 时必须画出 Roxy，并且**整镜不能静止**；`<Character>` 不能只写 `src/side/height`。Character 必须直接放在 `<Stage>` 下，不要包在动画/变换容器里；它会自动进入背景层，所有文字/图示/SVG 都在它上方。
- 入场：从角色所在侧屏幕外冲入，280–360ms；`offsetX` 从 ±(400–600) 回到 0，`opacity` 0→1，`scale` 0.94→1，`rotate` ±2°→0；用 spring（damping 12–16）。
- 停留：保留呼吸/轻摆，`offsetX` 用 `Math.sin(frame / 18) * (4–10)`，`scale` 1±0.008；不要整镜定死。
- 动作节点：文字或关键图形出现时，至少做一次手势/前倾/让位，例如 `offsetX` 再偏 ±(20–60) 或 `scale` 1.01–1.04，持续 8–16 帧。
- 角色默认 zIndex 3，必须 ≤5；角色不能盖住文字/图示，也不要和文字/图示抢同一侧；文字区域上方不得再放角色/SVG/装饰。
- 构图安全区：角色与文字/图示/图形不得有任何空间交集。角色在左时所有内容 x ≥840；角色在右时所有内容右边界 ≤1080；角色居中时内容只能放左侧 x ≤600 或右侧 x ≥1320；至少留 40px 间距。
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

## 视觉要求

1. 这是横屏 1920×1080 的一个镜头，所有元素必须在安全区内；底部 y 940–1080 是字幕区，不要放内容。
2. 优先用画面表达输入里的概念：时间线、流程图、图表、几何装置、角色动作等，不要只堆文字。
3. 角色图和贴图必须来自 `assets`；背景由 `Stage` 按当前风格主题统一提供，不要传 bg/floor；没有合适素材时用 React/SVG 画图形，不要引用外部图片。有 `web_images` 时优先用其中的网络图片做画面主体（`Img` + `staticFile`）。
4. 画面文字按当前风格指南原生融入画面；不使用统一卡片组件；文字按需出现。
5. 使用 `spring`/`interpolate` 做自然入场；文字/图形切换幅度要大（位移 ≥300px、缩放变化 ≥0.3、旋转 ≥5° 或 rotateY ≥45°），并轮换不同切换方式。
6. 单镜头没有音频，不要尝试播放音频。
7. **画面质量硬规则**：
   - **信息图完整**：每个镜头至少有一个与内容相关的主题图形/流程图/对比图/装置，由 3–8 个图形元素组成；不能只是几行字配一个大色块或单个圆/方块。
   - **不留空容器/空表格**：自己画的面板、表格、对比栏必须填满对应内容；表格每行每列都要有文字或图形，禁止空单元格；不要画占半屏却只有一两行字的大空框。
   - **不重叠**：标题徽章、标签、正文、图形之间至少留 24px 间距；按固定坐标计算每个块的 left/top/width/height，徽章不能压住标题/正文/图形。
   - **安全区数值**：角色在左时内容 `left ≥ 840` 且右边界 `≤ 1800`；角色在右时内容 `left ≥ 60` 且右边界 `≤ 1080`；角色居中时内容放左侧 `left ≤ 600` 或右侧 `left ≥ 1320`；绝对定位内容容器必须直接按边界摆放，不能出现 `left=900` 且 `width=900` 压到右侧角色。
   - **不要空屏淡出**：除镜头间 6–10 帧切换外，不要把所有元素在末尾一起淡出到空白；多段 `<Sequence>` 的最后一段保持标题和主体图形可见到镜头结束。
   - **信息密度均衡**：有角色时内容区占满可用一侧的 600–900px 宽度，不要缩在角落；纯演示镜头主体居中或左右平衡，不要大片留白。

## 代码骨架

```tsx
import {Sequence, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {Stage} from '../components/Stage';
import {Character} from '../components/Character';
import {FONT_SERIF} from '../theme';

const NoteScene = ({duration}: {duration: number}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const enter = spring({frame, fps, config: {damping: 12, stiffness: 100}});
  const exit = interpolate(frame, [duration - 10, duration], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  return (
    <div
      style={{
        position: 'absolute',
        left: 140,
        top: 170,
        width: 900,
        opacity: enter * (1 - exit),
        transform: `translateY(${(1 - enter) * -160 - exit * 120}px) rotate(${(1 - enter) * -4}deg)`,
      }}
    >
      <div style={{fontFamily: FONT_SERIF, fontSize: 40, color: '#bf5b3b', letterSpacing: 2}}>
        为什么是蓝的？
      </div>
      <div
        style={{
          fontFamily: FONT_SERIF,
          fontSize: 62,
          lineHeight: 1.55,
          color: '#23201b',
          fontWeight: 600,
          marginTop: 12,
        }}
      >
        太阳光看着是白的，其实是由七种颜色的光混合而成的。
      </div>
      <div
        style={{
          marginTop: 26,
          height: 8,
          width: `${enter * 100}%`,
          maxWidth: 360,
          borderRadius: 4,
          background: '#bf5b3b',
          opacity: 0.75,
        }}
      />
    </div>
  );
};

export const Shot_0001 = () => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const noteFrames = Math.round(durationInFrames * 0.5);
  const enter = spring({frame, fps, config: {damping: 14, stiffness: 110}});
  const idle = Math.sin(frame / 18) * 8;
  const gesture = spring({
    frame: frame - Math.round(noteFrames * 0.5),
    fps,
    config: {damping: 12, stiffness: 90},
  });

  return (
    <Stage>
      <Character
        src="assets/xxx.png"
        side="right"
        offsetX={(1 - enter) * 440 + idle - gesture * 26}
        opacity={Math.min(1, enter * 1.6)}
        scale={0.94 + enter * 0.06 + gesture * 0.02}
        rotate={(1 - enter) * 2}
      />
      <Sequence from={0} durationInFrames={noteFrames}>
        <NoteScene duration={noteFrames} />
      </Sequence>
      <Sequence from={noteFrames - 4} durationInFrames={durationInFrames - noteFrames + 4}>
        <svg style={{position: 'absolute', left: 140, top: 180, width: 900, height: 660}}>
          {/* 光谱/波形/流程演示；这个镜头也可以完全不放文字 */}
        </svg>
      </Sequence>
    </Stage>
  );
};
```

> 上面的组件只是 Claude 暖纸风格的结构示意；生成时必须按当前视频风格指南改写字体、配色、材质和文字呈现方式，并给角色 props 使用基于 `useCurrentFrame()` 的 spring/呼吸/手势动效。

## 视觉连续性（强约束）

- 输入有 `continuity` 时，同组镜头必须保持同一场景、同一实体造型、同一配色；禁止把同一头牛/同一片草原画成不同形象。
- 有 `previous.code` 时复制其实体绘制函数、颜色和尺寸，只改动作/位置/构图；不要重新发明实体。
- 每个 scene entity 对应的节点加 `data-entity="<id>"`；缺少标记会被生成检查打回。
- 多句镜头用 `<Sequence>` 在一个场景里推进子动画，不切换成不相关场景。

## 常见错误

- 同组镜头重新设计实体，导致牛/草原前后不一致 → 复制 `previous.code` 的实体定义并加 `data-entity`。
- 使用了资产列表外的图片 → 渲染失败。
- 导出了错误的组件名 → Root 找不到组件。
- 使用 CSS 动画/`Date.now`/随机数 → 渲染不可复现。
- 使用 `PaperCard`/`Card`/`Board`/`Label`/`Caption`/`TerminalCard` 或任何统一卡片组件 → 会被生成检查拦下；文字按当前视频风格指南直接画。
- 不管什么风格都套同一张白底圆角卡片 → 文字和图形不在一个视觉层，必须按当前风格原生融入画面。
- 每个镜头都堆大段文字 → 纯演示/角色镜头可以不放文字；文字按需出现。
- 不按当前视频风格指南的配色/材质/文字排版方式 → 这是本期风格的核心，必须执行风格指南。
- 文字/图形入场都用同一种滑动、幅度太小 → 至少 3 种切换方式，位移 ≥300px、缩放变化 ≥0.3、旋转 ≥5° 或 rotateY ≥45°。
- 浅底浅字、深底暗字、文字压在复杂图形上没做对比处理 → 用风格自身的描边/底衬/遮罩保证可读。
- 文字或图示遮挡角色脸/手、压到 y 940–1080 字幕区、进入角色安全区 → 调整位置或分段。
- 空表格/空面板、只有一两行字配大色块、大片留白、徽章压标题、镜头末尾整体淡出成空白 → 按画面质量硬规则补全信息图和内容，保持主体可见到镜头结束。
- 把长段台词缩成关键词或扩写原文 → 保留原意与事实，20–90 字可分 2–4 行，超长用多个 `<Sequence>` 分时显示。
- 引入未安装的包 → 编译失败。
