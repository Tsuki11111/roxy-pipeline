# 风格：赛博朋克 HUD / FUI Cyberpunk HUD / Fictional UI

**一句话气质**：深青黑底上的青色霓虹线框、目标锁定框、雷达扫描与等宽数据流，科幻电影界面感。

**配色**：
- 背景：深青黑 `#03161B`、暗青 `#041E24`
- 主色：青色 `#00E5FF`、浅青 `#CFFAFF`
- 警告/强调：橙 `#FF6A00`、红 `#FF3B30`（小面积）
- 文字：`#D9FBFF`；次级：`#7FCAD6`
- 只用青/橙霓虹与深色底，不要引入其他彩色。

**背景与卡片**：
- 背景由 `Stage` 按本风格自动换肤（深青黑底 + 六边/网格线 + 扫描线 + 暗角 + 角落雷达环）；不要传 `bg`/`floor`，不要自己铺满屏背景。
- 画面文字统一用 `PaperCard`；PaperCard 会按本风格换肤（深青半透明面板、细青描边与辉光、小圆角、等宽字体、四角括号装饰）；按 `card_style` 的 `variant`/`tone`/`transition` 使用，不要用 `style` 覆盖配色。

**演示图形与动效**：
- 线框生长：SVG 图形用 `strokeDasharray`/`strokeDashoffset` 随 `frame` 描边展开，元素按层级错帧出现；线宽 1.5–3px，`strokeLinecap="round"`，加低透明度外发光（`filter: drop-shadow(0 0 6px #00E5FF)`）。
- 目标锁定框：四角括号从大到小收缩吸附目标（`scale 1.4 → 1.0` + 快出缓入），配合十字准星与小标签（标签尽量简短的符号/数字，文字仍走 PaperCard）。
- 雷达/环形扫描：用 `conic-gradient` 扇区旋转（`transform: rotate(frame * 2deg)`）或 SVG 同心圆 + 刻度线；目标点用 `Math.sin` 做闪烁。
- 数据流：用等宽数字小字从伪随机但确定性的数组里滚动 3–5 帧后落定真实值；文字/光标用 `Math.floor(frame / 2) % 2` 闪烁；用 `Array.from` 生成数据列，不要 `Math.random`。
- 扫描线/RGB 轻微色差/辉光叠层统一质感，但要保持文字清楚；不要过曝或满屏噪点。
- 图形要像仪表盘一样服务台词：流程/状态/指标用线框节点、进度条、迷你折线（sparkline）表现。

**硬约束**：
- 只用 Remotion 的 `useCurrentFrame`/`interpolate`/`spring`，禁止 `Math.random`、`Date.now`、CSS 动画。
- 保持 Roxy 清晰可辨（有 `character` 时），角色动效按通用规则；卡片与图示避开角色安全区和底部字幕区 y≥940。
- 背景与卡片主题由 `Stage`/`PaperCard` 提供，不要自己重画。
