# 风格：Claude 暖纸 Claude Paper（默认兜底风格）

**一句话气质**：暖纸、墨字、陶土与鼠尾草点缀的手写笔记感科普画面。

**配色**：
- 纸底：`#f3eee3`；浅纸 `#faf6ed`；深纸 `#e9e1d2`
- 墨字：`#23201b`；次级墨字：`#5f574b`
- 强调色：陶土 `#bf5b3b`、鼠尾草 `#77856f`（小面积使用）

**背景与文字**：
- 背景由 `Stage` 自动渲染暖纸底、细纸纹、底部浅阴影和手绘星；不要传 `bg`/`floor`，不要自己铺满屏背景。
- 文字直接融入暖纸：墨字 `#23201b`，标题用衬线字（`FONT_SERIF`），正文用清晰宋体/衬线（`FONT_SERIF`）或无衬线（`FONT_FAMILY`）；陶土/鼠尾草只做小面积下划线、圈注和关键词强调。
- 文字像写在纸面或浅纸色便签上：用细手绘下划线、手绘星、箭头把文字和图示连起来；需要长段承载时用浅纸色手写便签条（细墨线、轻微旋转、纸张错位投影），不要通用白底圆角浮卡、深色玻璃、霓虹、终端 UI 或故障扫描线。
- 按内容排版标题 + 2–4 行长句 + 下划线强调词；不要缩成关键词，也不要让文字压住图形。

**演示图形与动效**：
- 图形优先做抽象示意：箭头、节点、光谱、几何形；讲天空画天空/光谱，讲流程画节点/流程，保持内容准确。
- 可以使用细线、圆角几何形、手绘星/下划线、纸张错位投影；不要写实照片级细节。
- 动画用 `useCurrentFrame()`、`interpolate()`、`spring()`；文字/图形入场和切换幅度要大（位移 ≥300px、缩放变化 ≥0.3、旋转 ≥5° 或 rotateY ≥45°），并在不同镜头轮换切换方式。
- 标题、关键词下划线可随文字入场生长（描边/宽度动画），保持手写笔记感。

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
