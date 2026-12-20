# 风格：形变动画 Morphing / Shape Morph

**一句话气质**：一个图形丝滑连续地变成另一个图形，用形状叙事，干净利落又见功力。

**配色**：
- 底色：暖灰白 `#F4F1EA`
- 主色：珊瑚 `#FF6B4A`、钴蓝 `#2F6BFF`、明黄 `#FFC93C`、绿 `#3BB273`
- 深色轮廓/文字：`#181A2A`
- 平涂大色块，少量同色系深浅变化；不要复杂纹理。

**背景与文字**：
- 背景由 `Stage` 按本风格自动换肤（暖灰白底 + 缓慢变形的几何色块）；不要传 `bg`/`floor`，不要自己铺满屏背景。
- 文字是利落的编辑感排版：深墨 `#181A2A` 粗无衬线字（`FONT_FAMILY`），关键词放进珊瑚/钴蓝/明黄色块；正文直接排在暖灰白底，与几何图形对齐。
- 文字承载块参与形变：圆形/胶囊/方块随图形形变成标签或矩形，文字随之做约 10–15% 的挤压拉伸和轻微旋转；变形中保持字形可读，落定后稳定。
- 不要通用白色浮卡、柔光玻璃、复杂纹理或渐变；文字和图形共享同一套纯色与形变节奏。

**演示图形与动效**：
- 形变实现：优先用 SVG `<path>`，让前后两个形状顶点数一致、首顶点方位对应，再逐顶点 `interpolate`；复杂形状先收敛为中介简单形状（圆/胶囊）再展开，采用 `A → 圆 → B` 两段，每段 8–12 帧。
- 也可以对 CSS `borderRadius` / `clipPath` 做插值，或在 SVG polygon 点数组之间做线性插值；保持形状轮廓连续，不要跳变。
- 形变全程叠加约 10–15% 的 squash & stretch 与轻微旋转，掩盖插值的机械感。
- 缓动中段最快：`Easing.bezier(0.7, 0, 0.3, 1)` 或 `Easing.inOut(Easing.cubic)`；起止各留 3 帧缓冲。
- 用「形变 + 位移 + 旋转」叙事：圆变太阳、方块变手机、箭头变水滴；颜色场可用遮罩 `clipPath` 做硬边 wipe。
- 形变目标要对应台词里的概念，不要无意义地炫技；同一时刻一个主动变形体 + 少量静态陪衬。

**硬约束**：
- 只用 Remotion 的 `useCurrentFrame`/`interpolate`/`spring`，禁止 `Math.random`、`Date.now`、CSS 动画。
- 保持 Roxy 清晰可辨（有 `character` 时），角色动效按通用规则；文字与图示避开角色安全区和底部字幕区 y≥940。
- 背景由 `Stage` 提供，不要自己重画；文字与图示直接用 JSX/SVG 按本风格绘制，不套统一卡片组件。
**模板语义 tokens 与基础件**：
- 从 `../components/StyleTheme` 的 `useEpisodeStyle().tokens` 读取本风格语义 tokens（`bg/surface/ink/inkSoft/line/accent/accent2/accent3/success/warning/danger/radius/borderWidth/shadow/fontDisplay/fontBody/fontMono`），它们与上方配色一致；按需使用，不要引入 tokens/本指南之外的跨风格配色或材质。
- 图标优先用 `../components/Glyph`，箭头/连线用 `../components/shapes` 的 `Arrow/Connector/Rule`，入场/呼吸用 `../components/motion` 的 `enterStyle/ip/sp/EASE_OUT/EASE_INOUT`；这些只是辅助基础件，文字与图形仍必须按本风格的原生材质与构图绘制，禁止套统一卡片组件。

**设计系统与排版硬约束（静态检查会拦截）**：
- 上方配色 hex 只是本风格的语义参考，生成代码不得直接写 hex（仅 `#fff`/`#000` 用于高对比文字或遮罩）；所有颜色通过 `useEpisodeStyle().tokens` 读取（`t.bg/t.surface/t.ink/t.inkSoft/t.line/t.accent/t.accent2/t.accent3/t.success/t.warning/t.danger` 等）。
- 画面文字统一用 `../components/typography` 的 `Headline/BodyText/Kicker/Tag`（以及需要时 `IconBadge/ScenePanel/SafeContent`）；字体、字号、字重由组件与 `tokens.fontDisplay/fontBody/fontMono` 决定，禁止在生成代码里写 `fontFamily` 字面量或非层级 `fontSize`。
- 探针会检查文字重叠、进入角色/底部字幕区、字号过小与元素过少；按 `line_timings` 逐句用 `<Sequence>` 分阶段，最后一句结束后保持完整构图。
