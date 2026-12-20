# 风格：复古合成波 80s Synthwave / VHS / Y2K

**一句话气质**：霓虹紫底、透视网格地平线、日落渐变球、扫描线与镀铬字，80 年代未来主义的复古光效。

**配色**：
- 背景：深紫 `#15002E`、暗紫红 `#2A0845`
- 霓虹：品红 `#FF2BD6`、青 `#00E5FF`、橙 `#FF7A3D`、黄 `#FFE45C`
- 镀铬/文字：冷银 `#D8E4FF`、白 `#FFFFFF`
- 深色底上使用高亮霓虹色；不要用灰暗低饱和色。

**背景与文字**：
- 背景由 `Stage` 按本风格自动换肤（深紫渐变 + 透视网格滚动 + 条纹日落 + 扫描线）；不要传 `bg`/`floor`，不要自己铺满屏背景。
- 文字是霓虹/镀铬字：标题用线性渐变 + `backgroundClip: 'text'` + 透明文字色做镀铬效果（冷银/黄→橙→品红），叠双层 `textShadow` 霓虹辉光；正文用冷白/浅青无衬线字（`FONT_FAMILY`）。
- 长句可放在深紫半透明薄面板（品红或青霓虹细描边 + 双层辉光 + 扫描线质感）上，或直接排在透视网格夜空留白处配荧光下划线/线框；面板要和背景透视、扫描线融合，不要通用白卡。
- RGB 色偏复制文字偏移 1–2px，保持克制不影响可读；扫描线/RGB split 透明度 0.08–0.18。
- 文字入场配霓虹闪烁/辉光脉冲（离散帧量化），不要平滑淡入当唯一效果。

**演示图形与动效**：
- 霓虹辉光双层：`textShadow`/`boxShadow` 用近距高亮 + 远距低透明双层（例如 `0 0 6px #00E5FF, 0 0 26px rgba(0,229,255,0.5)`）；描边图形用 `filter: drop-shadow(...)` 叠加辉光。
- 透视网格：用 CSS `transform: perspective(700px) rotateX(60deg)` 的容器 + `repeating-linear-gradient` 画网格线，随 `frame` 平移 `backgroundPositionY` 或 `translateY` 做滚动循环（取模保证无缝）。
- 日落球：圆形 + 线性渐变（黄→橙→品红），下半部叠几条与背景同色的水平条纹模拟复古切割；可加轻微上下浮动。
- 扫描线/RGB split 叠层保持克制（透明度 0.08–0.18），不要遮挡文字；glitch 抖动用离散帧量化 `Math.floor(frame / 3) * 3` 做 1–2px 偏移，不要随机跳。
- 造型元素：网格、星、棕榈剪影、霓虹线框图标、Y2K 窗口/光标；用简单几何/线框拼出，服务台词。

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
