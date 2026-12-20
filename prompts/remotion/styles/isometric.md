# 风格：等轴 2.5D Isometric / 2.5D

**一句话气质**：粉彩微缩岛屿/城市/装置以 30° 等轴投影搭建生长，信息密度高又可爱。

**配色**：
- 背景：薰衣草 `#CFC7F2`、天蓝 `#BFDDF5`、奶白 `#FFFFFF`
- 主体：薄荷 `#B8E6CF`、蜜桃 `#FFD3B0`、淡紫 `#CFC7F2`
- 文字/轮廓：墨蓝 `#33314D`
- 柔和阴影用同色系半透明，不要纯黑重阴影。

**背景与文字**：
- 背景由 `Stage` 按本风格自动换肤（粉彩摄影棚渐变 + 等距网格暗示）；不要传 `bg`/`floor`，不要自己铺满屏背景。
- 文字是微缩场景里的立体标牌/悬浮小标签/旗标：墨蓝 `#33314D` 粗无衬线字（`FONT_FAMILY`），用细杆、引导线或小旗杆锚定在对应等轴物件旁；短标签用白/粉彩小牌，带等轴侧面厚度和柔和同色系投影。
- 长句用一块较大的粉彩牌或直接排在场景留白区，牌面沿用同一套受光与投影；关键词可印在地块/建筑表面（配合等轴 `matrix` 变换），但保持清晰可读。不要通用平面白卡漂浮在画面上方。

**演示图形与动效**：
- 用 2.5D 投影画等轴物体：写一个 `iso(x, y, z)` 坐标函数或 SVG 变换矩阵（顶面 `matrix(0.866,0.5,-0.866,0.5,tx,ty)`，左面/右面用对应矩阵），每个物体画顶面、左面、右面三个平行四边形并用深浅不同的同色系区分受光面。
- 物体用 `Array.from` 生成并沿等轴网格排布；Z 序按画面 y 坐标从后往前绘制，远处颜色略浅、近处略深。
- 生长动画：地面砖块按波次 flip/drop 入场（每个延迟 2–4 帧）；建筑/物件先落底面，立面 `scaleY` 从 0 拉起并带回弹，顶面延迟 2–3 帧盖上；小物件和文字标牌逐个 pop 或从杆顶升起。
- 运镜是整组平移，不做旋转；前中后景用 1 : 0.8 : 0.6 的视差速度。用 `<g transform>`/外层 `div transform` 做平移，标牌跟随对应物件一起移动。
- 柔和阴影：用半透明椭圆或低透明度偏移形状模拟 AO，不要 CSS `filter: blur` 大范围模糊。
- 图形要服务台词概念：讲系统讲节点，讲城市讲建筑，讲流程讲传送带/管道，保持可读。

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
