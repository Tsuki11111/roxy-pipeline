# 风格：粗描边贴纸人科普 MG Sticker Explainer / PaperClip Style

**一句话气质**：蓝灰米白冷静底、实拍感贴纸剪影配粗白描边、扁平图标与精确图表，大画布平移缩放讲清硬核知识。

**配色**：
- 背景：画布蓝灰 `#E9EEF2`、米白 `#F8FAFC`
- 主体：石板灰 `#334155`、深墨 `#0F172A`、蓝 `#2F6BFF`
- 强调：橙红 `#FF5A36`（只做小面积重点）
- 克制配色：2–3 个主色 + 1 个强调色，保持「严肃科普」感。

**背景与卡片**：
- 背景由 `Stage` 按本风格自动换肤（蓝灰底 + 极淡方格网 + 留白）；不要传 `bg`/`floor`，不要自己铺满屏背景。
- 画面文字统一用 `PaperCard`；PaperCard 会按本风格换肤（米白纸卡、粗白贴纸描边 + 灰蓝细边、贴纸投影、小圆角）；按 `card_style` 的 `variant`/`tone`/`transition` 使用，不要用 `style` 覆盖配色。

**演示图形与动效**：
- 贴纸化：用 SVG 形状/图标绘制物件，在主体外侧加 8–12px 白色描边（同形白色底层或 `stroke="#F8FAFC" strokeWidth="10" strokeLinejoin="round"`），让不同元素统一成贴纸质感；再叠一层 1px 灰蓝细边。
- 扁平图标 + 精确图表：柱状图生长（`scaleY` 0→1 + stagger）、数字滚动计数（用 `Math.round(interpolate(...))`，不要随机）、路径描边生长、节点连线；对齐到网格，不画装饰性噪点。
- 大画布镜头感：把一组信息排在一个虚拟大画布上，用外层 `<g transform={translate(...) scale(...)}>` 或容器 transform 做缓慢平移/缩放，一个镜头串起 2–3 个信息点。
- 解说词逐句驱动元素入场：每句台词对应一个新视觉元素，入场要干净利落（短 spring + 轻微 overshoot，不要花哨弹跳）。
- 卡片切换可以配合镜头平移/缩放，动效幅度按通用规则做足；保持画面信息密度高但层次清楚。

**硬约束**：
- 只用 Remotion 的 `useCurrentFrame`/`interpolate`/`spring`，禁止 `Math.random`、`Date.now`、CSS 动画。
- 保持 Roxy 清晰可辨（有 `character` 时），角色动效按通用规则；卡片与图示避开角色安全区和底部字幕区 y≥940。
- 背景与卡片主题由 `Stage`/`PaperCard` 提供，不要自己重画。
