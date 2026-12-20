# 风格：赛博朋克 HUD / FUI Cyberpunk HUD / Fictional UI

**一句话气质**：深青黑底上的青色霓虹线框、目标锁定框、雷达扫描与等宽数据流，科幻电影界面感。

**配色**：
- 背景：深青黑 `#03161B`、暗青 `#041E24`
- 主色：青色 `#00E5FF`、浅青 `#CFFAFF`
- 警告/强调：橙 `#FF6A00`、红 `#FF3B30`（小面积）
- 文字：`#D9FBFF`；次级：`#7FCAD6`
- 只用青/橙霓虹与深色底，不要引入其他彩色。

**背景与文字**：
- 背景由 `Stage` 按本风格自动换肤（深青黑底 + 六边/网格线 + 扫描线 + 暗角 + 角落雷达环）；不要传 `bg`/`floor`，不要自己铺满屏背景。
- 文字是 FUI 覆盖层：等宽字体（`FONT_MONO`）、青色 `#00E5FF`/浅青 `#D9FBFF`，直接画在细线框面板、四角括号、刻度、扫描线和小标签里；面板用深青半透明填充 + 1px 青描边 + 低透明度外发光，不要通用圆角白卡。
- 标题可用等宽编号（如 `SYS.01`），重要句子大号高对比，小标签尽量简短；橙色/红色只做警告点缀；文字用打字机/数据落定动效（`Math.floor(frame / 2)` 量化和光标闪烁）。

**演示图形与动效**：
- 线框生长：SVG 图形用 `strokeDasharray`/`strokeDashoffset` 随 `frame` 描边展开，元素按层级错帧出现；线宽 1.5–3px，`strokeLinecap="round"`，加低透明度外发光（`filter: drop-shadow(0 0 6px #00E5FF)`）。
- 目标锁定框：四角括号从大到小收缩吸附目标（`scale 1.4 → 1.0` + 快出缓入），配合十字准星与小标签（标签用等宽字符/符号或简短数字）。
- 雷达/环形扫描：用 `conic-gradient` 扇区旋转（`transform: rotate(frame * 2deg)`）或 SVG 同心圆 + 刻度线；目标点用 `Math.sin` 做闪烁。
- 数据流：用等宽数字小字从伪随机但确定性的数组里滚动 3–5 帧后落定真实值；文字/光标用 `Math.floor(frame / 2) % 2` 闪烁；用 `Array.from` 生成数据列，不要 `Math.random`。
- 扫描线/RGB 轻微色差/辉光叠层统一质感，但要保持文字清楚；不要过曝或满屏噪点。
- 图形要像仪表盘一样服务台词：流程/状态/指标用线框节点、进度条、迷你折线（sparkline）表现，文字与线框共享同一套四角括号和刻度语言。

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
