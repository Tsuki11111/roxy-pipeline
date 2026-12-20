# 构图模式：时间线 / 旅程 Timeline Journey

**模式 id**：`timeline-journey`
**适合**：发展历史、版本演进、阶段流程、故事情节推进、学习/使用旅程、从过去到未来。
**核心**：一条明确的时间轴/路径 + 3–5 个里程碑节点 + 移动标记/角色沿轴推进；每个节点对应台词的一段。

## 构图骨架（1920×1080）

- 无角色：横向时间轴走 `x=140..1780, y=520–560`；里程碑交替放在轴上方/下方（上节点 `y=170–440`，下节点 `y=620–880`），每个节点含年份/阶段标签 + 图标/短说明。
- 有角色：角色在左时轴改为 `x=860..1800`，节点可只在上方或改纵向轴（`x=1100`, `y=150–880`）；角色在右镜像。轴不能穿过角色身体。
- 纵向轴版本：轴在 `x=360` 或 `x=1500`，3–5 个节点沿 y 分布，说明在轴右侧/左侧；适合有角色或信息较多时。
- 底部 `y≥940` 留给字幕。

## 元素与母题

- 时间轴：主线 + 进度高亮线（`tokens.accent`）+ 圆形/方块节点；节点之间有刻度/短竖线增强节奏。
- 里程碑：每个节点必须有 `Glyph` 图标 + 阶段/年份 + 一行关键词；不要空节点。
- 移动标记：一个发光圆点/角色小图标沿轴移动，位置由 `frame` 与台词进度计算。
- 母题若指定：把母题作为旅程中的旅人或节点插图，添加 `data-motif="<id>"`，保持造型一致。

## 动效节奏

- 0–12 帧：时间轴从左端生长出来（可用 `clipPath`/宽度从 0 到 100%，或 `Rule` 的 `p` 属性），轴头标记弹出。
- 12–75%：移动标记按台词推进到每个节点；节点到达时放大/点亮并弹出标签（标签 stagger 4 帧），未到达节点保持低对比但可见。
- 节点切换：当前节点用强调色高亮，前一个回到常规；不要同时亮所有节点。
- 75%–结束：最后一个节点/终点点亮并保持完整，不要整体淡出。

## 关键片段（示例）

```tsx
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {Stage} from '../components/Stage';
import {Glyph, type GlyphName} from '../components/Glyph';
import {EASE_OUT, enterStyle, ip, sp} from '../components/motion';
import {useEpisodeStyle} from '../components/StyleTheme';

const STEPS: {year: string; label: string; icon: GlyphName}[] = [
  {year: '2022', label: '规则系统', icon: 'gear'},
  {year: '2023', label: '检索增强', icon: 'search'},
  {year: '2024', label: '工具调用', icon: 'tool'},
  {year: '2025', label: '自主 Agent', icon: 'robot'},
];

export const Shot_0001 = () => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const progress = ip(frame, [8, durationInFrames * 0.78], [0, 1], EASE_OUT);
  const x1 = 160;
  const x2 = 1760;
  const markerX = x1 + (x2 - x1) * progress;
  return (
    <Stage>
      <div
        style={{
          position: 'absolute',
          left: x1,
          top: 532,
          width: x2 - x1,
          height: 8,
          background: t.line,
          opacity: 0.35,
        }}
      />
      <div
        style={{
          position: 'absolute',
          left: x1,
          top: 532,
          width: (x2 - x1) * progress,
          height: 8,
          background: t.accent,
        }}
      />
      <div
        style={{
          position: 'absolute',
          left: markerX - 20,
          top: 516,
          width: 40,
          height: 40,
          borderRadius: 999,
          background: t.accent,
          boxShadow: t.shadow,
        }}
      />
      {STEPS.map((step, index) => {
        const nx = x1 + ((x2 - x1) / (STEPS.length - 1)) * index;
        const reached = markerX >= nx - 2;
        const pop = sp(frame, fps, index * 6, 13, 130);
        const above = index % 2 === 0;
        return (
          <div key={step.year} style={{position: 'absolute', left: nx - 150, top: 0, width: 300}}>
            <div
              style={{
                position: 'absolute',
                left: 130,
                top: 510,
                width: 40,
                height: 40,
                borderRadius: 999,
                background: reached ? t.accent : t.surface,
                border: `${t.borderWidth}px solid ${t.accent}`,
              }}
            />
            <div
              style={{
                position: 'absolute',
                top: above ? 190 : 620,
                left: 0,
                width: 300,
                textAlign: 'center',
                color: reached ? t.ink : t.inkSoft,
                opacity: Math.min(1, pop * 1.4),
                transform: `translateY(${(1 - pop) * (above ? -180 : 180)}px) scale(${0.9 + pop * 0.1})`,
              }}
            >
              <Glyph name={step.icon} size={76} color={reached ? t.accent : t.inkSoft} />
              <div style={{fontFamily: t.fontMono, fontSize: 40, fontWeight: 800, marginTop: 10}}>
                {step.year}
              </div>
              <div style={{fontFamily: t.fontBody, fontSize: 40, fontWeight: 700}}>
                {step.label}
              </div>
            </div>
          </div>
        );
      })}
    </Stage>
  );
};
```
（当有角色时，将 `x1/x2` 改为安全区范围，或改成纵向时间轴。）

## 错误示范

- 时间轴只有 1–2 个点，像普通标题；至少 3 个里程碑。
- 节点文字压在轴上或上下节点撞在一起；保持上下交替与足够间距。
- 移动标记跳跃与节点触发不同步；用同一个 `progress` 驱动轴、标记和节点高亮。
