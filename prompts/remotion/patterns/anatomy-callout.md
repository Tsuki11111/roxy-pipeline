# 构图模式：解剖标注 Anatomy Callout

**模式 id**：`anatomy-callout`
**适合**：拆解一个系统/装置/概念的内部组成、部件命名、结构说明、是什么/由什么构成、技术内部原理。
**核心**：中间一个清晰的主体结构图 + 四周 3–5 条引出线标注部件；逐条讲解，标注与主体对应位置不重叠。

## 构图骨架（1920×1080）

- 无角色：主体结构图居中 `x=560..1360, y=180..820`；标注分布在左右两侧：左侧 `x=80..470`，右侧 `x=1450..1840`，各 2–3 条；也可上下分布但避免压字幕。
- 有角色：角色在左时主体图放 `x=980..1480, y=220..780`，标注放 `x=1500..1840` 或主体下方 `y=780–900`（最多 2–3 条），不要把标注塞到角色区域；角色在右时镜像。
- 每条标注：短标签（2–8 字）+ 可选 1 行说明；引出线从主体具体部件到标签，线用 `Connector`/`Arrow` 或 SVG path；线不能穿过其他文字。
- 底部 `y≥940` 留给字幕。

## 元素与母题

- 主体：由 3–8 个 SVG/几何部件组成（不是单个圆/方块），每个部件有可辨认的位置与强调色；可以是机器、大脑、网络节点、应用窗口等与内容准确的结构。
- 部件高亮：讲解到某部件时，该部件填充/描边 `tokens.accent`，对应标注同步点亮；其他部件保持基础色。
- 标注文字：按当前风格原生材质（纸面、贴纸、线框、玻璃薄板等）小面积承载；禁止统一白卡。
- 母题若指定：把母题作为主体的一部分或核心部件，添加 `data-motif="<id>"`，造型与全片一致。

## 动效节奏

- 0–14 帧：主体从中心放大/从侧面滑入（scale 0.7→1.04→1 或位移 ≥300），先建立整体。
- 14–25%：主体外部轮廓/背景光晕出现，提示「要拆解了」。
- 25%–80%：标注按台词顺序逐条出现：先长出引出线（progress 0→1），再弹出标签并点亮对应部件；每条间隔 8–14 帧，不要全部同时亮。
- 80%–结束：最后一次整体高亮/轻呼吸，所有标注保持完整可见，不要清空。

## 关键片段（示例）

```tsx
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {Stage} from '../components/Stage';
import {Glyph} from '../components/Glyph';
import {Connector} from '../components/shapes';
import {EASE_OUT, enterStyle, ip, sp} from '../components/motion';
import {useEpisodeStyle} from '../components/StyleTheme';

const PARTS = [
  {id: 'input', label: '输入', x: 700, y: 320, side: 'left'},
  {id: 'core', label: '推理核心', x: 960, y: 480, side: 'right'},
  {id: 'memory', label: '记忆', x: 760, y: 660, side: 'left'},
] as const;

export const Shot_0001 = () => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const enter = sp(frame, fps, 0, 14, 120);
  const active = Math.min(
    PARTS.length - 1,
    Math.floor(ip(frame, [18, durationInFrames * 0.8], [0, PARTS.length], EASE_OUT)),
  );
  return (
    <Stage>
      <svg
        viewBox="0 0 1920 1080"
        style={{position: 'absolute', inset: 0, width: 1920, height: 1080, ...enterStyle(enter, 0, 0, 0.72, 0)}}
      >
        <rect x={700} y={280} width={520} height={480} rx={t.radius} fill={t.surface} stroke={t.line} strokeWidth={t.borderWidth} />
        {PARTS.map((part, index) => (
          <g key={part.id} data-motif={part.id}>
            <circle
              cx={part.x}
              cy={part.y}
              r={62}
              fill={active === index ? t.accent : t.surface}
              stroke={t.accent}
              strokeWidth={t.borderWidth}
            />
            <circle cx={part.x} cy={part.y} r={20} fill={active === index ? t.bg : t.accent} />
          </g>
        ))}
      </svg>
      {PARTS.map((part, index) => {
        const isLeft = part.side === 'left';
        const labelX = isLeft ? 110 : 1500;
        const labelY = 260 + index * 190;
        const lineProgress = ip(
          frame,
          [10 + index * 8, 26 + index * 8],
          [0, 1],
          EASE_OUT,
        );
        const labelIn = sp(frame, fps, 18 + index * 8, 14, 120);
        const icon = index === 0 ? 'plug' : index === 1 ? 'brain' : 'db';
        return (
          <div key={part.id}>
            <Connector
              x1={part.x}
              y1={part.y}
              x2={isLeft ? labelX + 330 : labelX + 20}
              y2={labelY + 44}
              color={active === index ? t.accent : t.line}
              width={4}
              curve={isLeft ? 0.08 : -0.08}
              progress={lineProgress}
            />
            <div
              style={{
                position: 'absolute',
                left: labelX,
                top: labelY,
                width: 320,
                display: 'flex',
                alignItems: 'center',
                gap: 16,
                color: t.ink,
                fontFamily: t.fontBody,
                fontSize: 44,
                fontWeight: 800,
                opacity: active === index ? 1 : 0.72,
                ...enterStyle(labelIn, isLeft ? -280 : 280, 0, 0.94, 0),
              }}
            >
              <Glyph name={icon} size={56} color={active === index ? t.accent : t.inkSoft} />
              {part.label}
            </div>
          </div>
        );
      })}
    </Stage>
  );
};
```

## 错误示范

- 主体只有一个大圆，四周写四个词，没有真正拆出内部部件。
- 引出线交叉穿过标签或压到角色。
- 所有标注同时亮起，观众不知道讲到哪；应逐个点亮并与台词同步。
