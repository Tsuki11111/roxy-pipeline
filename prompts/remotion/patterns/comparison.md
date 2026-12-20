# 构图模式：对比 / 对照 Comparison

**模式 id**：`comparison`
**适合**：A vs B、新旧方案、错误与正确、前后差异、参数/表格比较、两个相近概念的辨析。
**核心**：左右两极 + 中间关系标记（VS/箭头/天平）；先给全貌，再逐项对照，最后给出结论。

## 构图骨架（1920×1080）

- 无角色：左右两栏各占 `x=110..880` 与 `x=1040..1810`，中缝留 160px 放 VS/箭头/分隔轴；顶部 `y=100–250` 放左右栏标题，主体 `y=280–860`。
- 有角色：角色在左时两栏整体移到右侧安全区（`x≥840`），改上下对照或缩小为两列 `x=900..1320` / `x=1420..1820`；角色在右时镜像，内容右边界 ≤1080。不要硬塞三列到 600px 里。
- 每栏 3–5 个对应行/维度；行必须对齐（同样的 y 高度），方便观众横向比较。
- 底部 `y≥940` 只留给字幕。

## 元素与母题

- 两栏使用同一套几何结构，仅用当前风格的两个强调色（`tokens.accent` / `tokens.accent2`）区分，不要彩虹配色。
- 中间元素：`VS` 圆形/斜杠/双向箭头/天平，随台词切换突出哪一侧。
- 每行：一个小图标（优先 `Glyph`）+ 短标签/数字/条形图；禁止空单元格，左右行都要填满。
- 若母题指定，把母题分别放进左右侧并添加 `data-motif="<id>"`，保持造型一致。

## 动效节奏

- 0–16 帧：左栏先入场（从左/下滑入，位移 ≥300），中缝 VS 缩放弹入。
- 25%–55%：右栏入场（从右/上滑入），形成完整对照。
- 55%–85%：逐行高亮差异（3–5 行错峰 4–6 帧），强调色块短暂扫过当前行；不要所有行同时闪。
- 85%–结束：结论词/符号定格，左右保持可见到镜头末。

## 关键片段（示例）

```tsx
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {Stage} from '../components/Stage';
import {Glyph} from '../components/Glyph';
import {EASE_OUT, enterStyle, ip, sp} from '../components/motion';
import {useEpisodeStyle} from '../components/StyleTheme';

const ROWS = [
  {icon: 'clock', left: '同步等待', right: '异步回调'},
  {icon: 'network', left: '强耦合', right: '松耦合'},
  {icon: 'shield', left: '难隔离', right: '进程隔离'},
] as const;

export const Shot_0001 = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const leftIn = sp(frame, fps, 0, 15, 120);
  const rightIn = sp(frame, fps, 10, 15, 120);
  const vsIn = sp(frame, fps, 5, 10, 160);
  const focus = ip(frame, [36, 72], [0, 2], EASE_OUT);

  return (
    <Stage>
      <div
        style={{
          position: 'absolute',
          left: 110,
          top: 110,
          width: 770,
          color: t.ink,
          fontFamily: t.fontDisplay,
          fontSize: 64,
          fontWeight: 800,
          ...enterStyle(leftIn, -420, 0, 0.94, -3),
        }}
      >
        传统做法
      </div>
      <div
        style={{
          position: 'absolute',
          left: 1040,
          top: 110,
          width: 770,
          color: t.accent2,
          fontFamily: t.fontDisplay,
          fontSize: 64,
          fontWeight: 800,
          ...enterStyle(rightIn, 420, 0, 0.94, 3),
        }}
      >
        新的做法
      </div>
      <div
        style={{
          position: 'absolute',
          left: 900,
          top: 420,
          width: 120,
          height: 120,
          display: 'grid',
          placeItems: 'center',
          color: t.ink,
          fontFamily: t.fontMono,
          fontSize: 44,
          fontWeight: 900,
          border: `${t.borderWidth}px solid ${t.line}`,
          background: t.surface,
          ...enterStyle(vsIn, 0, 0, 0.5, 0),
        }}
      >
        VS
      </div>
      {ROWS.map((row, index) => {
        const top = 300 + index * 170;
        const active = Math.round(focus) === index;
        const rowIn = sp(frame, fps, 16 + index * 4, 16, 130);
        return (
          <div key={row.left} style={{position: 'absolute', left: 110, top, width: 1710, height: 130}}>
            {[
              {x: 0, text: row.left, color: t.accent, p: leftIn},
              {x: 930, text: row.right, color: t.accent2, p: rightIn},
            ].map((cell) => (
              <div
                key={cell.x}
                style={{
                  position: 'absolute',
                  left: cell.x,
                  top: 0,
                  width: 770,
                  height: 120,
                  display: 'flex',
                  alignItems: 'center',
                  gap: 22,
                  padding: '0 24px',
                  color: t.ink,
                  fontFamily: t.fontBody,
                  fontSize: 44,
                  fontWeight: 700,
                  borderBottom: `${active ? t.borderWidth + 1 : 1}px solid ${active ? cell.color : t.line}`,
                  background: active ? t.surface : 'transparent',
                  ...enterStyle(cell.p, cell.x === 0 ? -320 : 320, 0, 0.96, 0),
                }}
              >
                <Glyph name={row.icon} size={58} color={cell.color} />
                {cell.text}
              </div>
            ))}
            <div
              style={{
                position: 'absolute',
                left: 840,
                top: 44,
                width: 60,
                height: 36,
                opacity: rowIn,
              }}
            >
              <Glyph name="flow" size={36} color={t.inkSoft} />
            </div>
          </div>
        );
      })}
    </Stage>
  );
};
```

## 错误示范

- 左右两栏行数/高度不对齐，观众无法横向比较。
- 两栏都套同一张通用白底卡片；应使用当前风格的原生分隔、色块或材质。
- 有角色时仍铺满 1920 宽导致压住角色；应改为上下对照或缩窄到安全区。
