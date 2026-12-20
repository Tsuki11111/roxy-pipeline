# 风格：拼贴剪贴 Collage / Cutout Animation

**一句话气质**：旧报纸、手撕纸片与照片剪影重新拼贴，半调网点和定格抽帧的复古超现实感。

**配色**：
- 底色：报纸米 `#E8DEC8`；纸片白 `#F7F2E7`
- 墨色：`#1B1815`
- 点缀：复古红 `#C8412D`、牛仔蓝 `#2C4C7E`、芥末黄 `#D9A441`
- 颜色偏旧、略带灰度，不要霓虹和纯白发光。

**背景与文字**：
- 背景由 `Stage` 按本风格自动换肤（旧报纸底、半调网点、边角手撕纸片与胶带）；不要传 `bg`/`floor`，不要自己铺满屏背景。
- 文字是剪贴字：标题像从报纸剪下的大号衬线字（`FONT_SERIF`），放在米白/旧报纸纸片上，带粗白剪贴边、细墨边框、硬投影和轻微旋转；正文可直接排在剪下的纸片、牛皮纸或胶带纸块上。
- 关键词用异色纸片拼贴、白边剪影字或半调网点叠印；文字块像被“贴/摆”进画面，与剪贴画共享白边和硬投影；不要通用圆角白卡、柔光、玻璃或霓虹。
- 长句拆到 2–3 张纸片上错落粘贴，禁止把整段塞满画面。

**演示图形与动效**：
- 剪贴画质感：物件/人物剪影用 SVG 形状绘制，外面加 8–14px 白色「剪下来」描边（可用 `<path stroke="#F7F2E7" strokeWidth="12">` 叠在同形填充后面，或用多层 `filter: drop-shadow` 模拟白边）；边缘可以略不规则。
- 半调网点：用 `radial-gradient` 重复底纹或 SVG `<pattern>` 的圆点矩阵（如 `6px × 6px` 网格、1.5px 圆点、低透明度墨色）叠在色块上，不要用真实照片。
- 比例失衡的超现实拼装：把不同来源的图形用不同比例并置（大剪报字块、小人物、夸张箭头），但必须服务台词概念。
- 定格抽帧：主体动作用量化帧号 `const q = Math.floor(frame / 2) * 2` 做出 12fps/6fps 的定格感；每个物件加 ±2px 的确定性抖动（`Math.sin(frame * 0.9 + i)`），模拟手摆。
- 转场：元素像被「拍」上画面（从画外快速移入并瞬间定格），或整页纸翻过；不要平滑淡入。文字纸片逐张拍入。
- 可以用手写感涂鸦箭头、胶带条、圆点贴纸做少量点缀；不要堆满整屏。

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
