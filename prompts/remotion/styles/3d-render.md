# 风格：3D 渲染质感 3D Render / CGI Motion Design

**一句话气质**：软胶、糖果色、棚拍柔光的 C4D/Blender 质感动画，圆润、柔软、有体积感。

**配色**：
- 背景：奶油 `#FFF3E6`、淡粉 `#FFD9EC`、天蓝 `#B8D8FF`、淡紫 `#D8C8FF`
- 主体糖果色：粉红 `#FFB7D5`、薄荷 `#A9E8D8`、鹅黄 `#FFE48A`、珊瑚 `#FF8F7A`
- 深色文字：`#2A2238`
- 用径向高光和渐变模拟材质，不要纯平涂。

**背景与文字**：
- 背景由 `Stage` 按本风格自动换肤（柔和棚拍渐变 + 散景光斑 + 底部软阴影）；不要传 `bg`/`floor`，不要自己铺满屏背景。
- 文字做成软胶感：深色 `#2A2238` 或奶白高对比、圆润粗无衬线字（`FONT_FAMILY`），可叠加同色系渐变、左上高光与柔和底部投影模拟膨胀软胶字；也可将大字直接排在浅色留白，配软胶几何装置。
- 长句用半透明奶白/粉彩渐变薄板承载，薄板带大圆角、顶部高光、内阴影和柔和长阴影，与软胶物件同一套材质和棚拍布光；不要通用白卡、硬黑描边或扁平纯色块。
- 关键词用糖果色高光/软胶小标签点出，文字随软胶物件的长尾缓动一起入场。

**演示图形与动效**：
- 在 SVG/CSS 里伪造 PBR 质感：每个立体物件至少三层——基础色形状、左上角径向高光（半透明白）、右下边缘暗部/反光（同色系低透明度）；外轮廓用圆角矩形/圆形。
- 棚拍布光：主光从左上，柔和投影落在右下；阴影用半透明椭圆/圆角块加 `filter: blur(8–16px)`，不要锐利黑边。
- 材质变化：软胶用轻微内外阴影 + 高光；玻璃用半透明白 + 细边高光；金属用多段线性渐变。不要画写实纹理。
- 克隆阵列：用 `Array.from({length: n})` 复制同一个小物件，波浪式错峰动画（每 index 延迟 2–4 帧，`Math.sin` 做轻微上下浮动）。
- 运动是长尾缓动：`Easing.out(Easing.exp)` 或 `Easing.bezier(0.16, 1, 0.3, 1)`；入场慢、收尾更慢，可加轻微回弹；不要硬切。
- 图形要圆润可读：把抽象概念做成浮空软胶几何/糖果色装置，讲数据可做堆叠球/柱子，讲流程做环形节点。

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
