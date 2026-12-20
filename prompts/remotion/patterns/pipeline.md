# 构图模式：流程管线 Pipeline

**模式 id**：`pipeline`
**适合**：输入→处理→输出、请求链路、Agent 循环、工具调用、步骤拆解、系统内部数据流。
**核心**：3–6 个节点沿一条清晰路径排列，用连线/箭头建立方向；逐个点亮节点，而不是一次全亮。

## 构图骨架（1920×1080）

- 无角色：横向主链放在 `x=120..1800, y=350–700`，节点宽 220–300、间距 80–120；标题/结论放上方 `y=120–260` 或下方 `y=760–880`。
- 有角色：角色在左时链整体放右侧 `x=880..1800`（可缩成 3–4 个节点或纵向链 `y=160–880`）；角色在右时内容 ≤1080；角色居中时链只能放在左侧 x≤600（纵向）或右侧 x≥1320。
- 节点之间用 `Connector`/`Arrow`（`../components/shapes`）连接，连线和节点用同一强调色/线宽；不要用 CSS 画随机线。
- 节点内部必须填满：图标（`Glyph`）+ 短标签 + 可选小状态（如数字/脉冲点）；禁止空框。

## 元素与母题

- 3–6 个节点，每个节点对应台词里的一个动作/角色/部件；节点数不要超过 6，超出的用子步骤（节点内脉冲/小徽章）表达。
- 当前激活节点：用 `tokens.accent` 填充或加高亮边，其他节点保持 `tokens.surface` + `tokens.line`；同一时刻只强调 1–2 个。
- 数据流：沿连接线移动的小圆点/短条，位置由 `frame` 计算，配合节点激活时间。
- 母题：若 `shot_plan.motif_ids` 指定，把母题作为某个节点/数据点，添加 `data-motif="<id>"`，造型按 `visual_plan.motifs` 复用。

## 动效节奏

- 0–12 帧：标题或第一节点从左侧冲入（位移 ≥300px），建立方向感。
- 12–70%：节点按台词顺序逐个出现（每个节点约 8–14 帧，间隔 4–8 帧），连接线用 `progress` 生长。
- 节点点亮后：小数据点沿连接线走到下一节点，激活高亮切换；重要节点加一次缩放冲击（0.7→1.06→1）。
- 70%–结束：最后一个节点/输出结论保持可见并做一次呼吸，不要全部淡出。

## 关键片段（示例）

```tsx
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {Stage} from '../components/Stage';
import {Glyph, type GlyphName} from '../components/Glyph';
import {Arrow} from '../components/shapes';
import {EASE_OUT, enterStyle, ip, sp} from '../components/motion';
import {useEpisodeStyle} from '../components/StyleTheme';

const NODES: {label: string; icon: GlyphName}[] = [
  {label: '用户输入', icon: 'chat'},
  {label: '检索资料', icon: 'search'},
  {label: '生成回答', icon: 'spark'},
];

export const Shot_0001 = () => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const activeIndex = Math.min(
    NODES.length - 1,
    Math.floor(ip(frame, [10, durationInFrames * 0.7], [0, NODES.length], EASE_OUT)),
  );
  return (
    <Stage>
      {NODES.map((node, index) => {
        const x = 150 + index * 570;
        const enter = sp(frame, fps, index * 6, 16, 130);
        const active = index === activeIndex;
        const lineProgress = ip(
          frame,
          [index * 6 + 6, index * 6 + 22],
          [0, 1],
          EASE_OUT,
        );
        return (
          <div key={node.label}>
            <div
              style={{
                position: 'absolute',
                left: x,
                top: 380,
                width: 400,
                height: 250,
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                justifyContent: 'center',
                gap: 20,
                background: active ? t.accent : t.surface,
                color: active ? t.bg : t.ink,
                border: `${t.borderWidth}px solid ${active ? t.accent : t.line}`,
                borderRadius: t.radius,
                boxShadow: active ? t.shadow : 'none',
                ...enterStyle(enter, 0, 320, 0.94, 0),
              }}
            >
              <Glyph name={node.icon} size={86} color={active ? t.bg : t.accent} />
              <div style={{fontFamily: t.fontBody, fontSize: 44, fontWeight: 800}}>
                {node.label}
              </div>
            </div>
            {index < NODES.length - 1 ? (
              <Arrow
                x1={x + 400}
                y1={505}
                x2={x + 560}
                y2={505}
                color={t.accent}
                width={6}
                progress={lineProgress}
              />
            ) : null}
          </div>
        );
      })}
    </Stage>
  );
};
```

## 错误示范

- 画了 10 个节点挤成蚂蚁大小，观众读不清；应合并为 3–6 个。
- 连接线没有方向或节点没有激活顺序，看起来像静态目录。
- 节点里只有标题没有图标/状态，信息图不完整。
