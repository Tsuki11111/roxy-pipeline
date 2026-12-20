# 构图模式：分层堆栈 Layered Stack

**模式 id**：`layered-stack`
**适合**：系统架构分层、技术栈、冰山模型、自底向上的依赖、抽象层级、上下层关系。
**核心**：3–6 层垂直堆叠（或等轴层叠），从底层到顶层逐层搭建；用强调色标出当前讨论层，并让上层与下层发生动作。

## 构图骨架（1920×1080）

- 无角色：堆栈居中偏左 `x=180..1180`，每层宽 860–1000、高 90–130、层间距 18–30；右侧 `x=1260..1800` 放层名/说明/指示线。
- 有角色：角色在左时堆栈移到右侧 `x=900..1760`，层宽 700–820，说明标签嵌入层内或放层下方；角色在右时堆栈放 `x=100..1000`。层与层不要压到角色。
- 每层必须包含：层编号/图标（`Glyph`）+ 层名 + 关键内容（短词或小图形）；不要只画空色条。
- 可用等轴投影（如果当前风格适合）或扁平叠片；材质按当前风格 tokens 与指南。

## 元素与母题

- 底层→顶层顺序明确（可自下而上搭建，也可自上而下拆解，按台词决定）。
- 当前层高亮：`tokens.accent` 边框/侧条/文字；其他层用 `tokens.surface` + `tokens.line`，保持层次但不抢戏。
- 层间关系：向上箭头/连接线/承重块；说明「上层依赖下层」还是「下层支撑上层」。
- 母题若被指定：把母题放在某一层表面或作为层间支撑元素，添加 `data-motif="<id>"`。

## 动效节奏

- 0–14 帧：底层从下方/屏幕外滑入（位移 ≥300px），建立基座。
- 14–65%：上一层接一层从上方落位或从侧面推入（每层间隔 6–10 帧），每层落位有短促回弹或机械停靠（按风格定）。
- 每层落位时：右侧说明文字同步入场（stagger 4–6 帧），不要文字先于层出现。
- 65%–结束：高亮当前层并做轻微呼吸/扫光；整个堆栈保持可见到镜头末，不要淡出。

## 关键片段（示例）

```tsx
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {Stage} from '../components/Stage';
import {Glyph, type GlyphName} from '../components/Glyph';
import {EASE_OUT, enterStyle, ip, sp} from '../components/motion';
import {useEpisodeStyle} from '../components/StyleTheme';

const LAYERS: {name: string; icon: GlyphName}[] = [
  {name: '模型层', icon: 'brain'},
  {name: '工具层', icon: 'tool'},
  {name: '记忆层', icon: 'db'},
  {name: '应用层', icon: 'layers'},
];

export const Shot_0001 = () => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const active = Math.min(
    LAYERS.length - 1,
    Math.floor(ip(frame, [20, durationInFrames * 0.75], [0, LAYERS.length], EASE_OUT)),
  );
  return (
    <Stage>
      {LAYERS.map((layer, index) => {
        const y = 720 - index * 150;
        const enter = sp(frame, fps, index * 7, 15, 120);
        const isActive = index === active;
        return (
          <div
            key={layer.name}
            style={{
              position: 'absolute',
              left: 180,
              top: y,
              width: 960,
              height: 120,
              display: 'flex',
              alignItems: 'center',
              gap: 24,
              padding: '0 32px',
              background: isActive ? t.accent : t.surface,
              color: isActive ? t.bg : t.ink,
              border: `${t.borderWidth}px solid ${isActive ? t.accent : t.line}`,
              borderRadius: t.radius,
              boxShadow: isActive ? t.shadow : 'none',
              fontFamily: t.fontBody,
              fontSize: 46,
              fontWeight: 800,
              ...enterStyle(enter, 0, 360, 0.94, 0),
            }}
          >
            <Glyph name={layer.icon} size={64} color={isActive ? t.bg : t.accent} />
            <span style={{fontFamily: t.fontMono, fontSize: 34, opacity: 0.7}}>
              0{index + 1}
            </span>
            <span>{layer.name}</span>
          </div>
        );
      })}
    </Stage>
  );
};
```
（实际生成时把说明文字放到右侧 `x=1260` 并补上 2–3 条说明；无角色时可用满 1700px 宽。）

## 错误示范

- 每层只是无字色条，或 8 层堆满屏幕导致字太小。
- 层高亮乱七八糟同时亮 3 层；应一次只强调当前层。
- 有角色时堆栈左边压到角色；应重排到安全区。
