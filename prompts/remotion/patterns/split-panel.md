# 构图模式：分栏 / 分屏 Split Panel

**模式 id**：`split-panel`
**适合**：多个并列要点、三类原因、四步清单、维度拆解、产品或方案的多面展示。
**核心**：把画面按清晰网格分成 2–4 个不等/等宽区域，每区一个独立信息单元（图标+标题+图形/短句），用分隔线/留白/材质区隔而不是通用卡片。

## 构图骨架（1920×1080）

- 无角色：可用「1 大 + 2 小」非对称布局：左大区 `x=100..900, y=140..880`，右两点上下分布 `x=980..1820, y=140..500` / `y=540..900`；或 3 等宽列 `x=100..620`, `x=700..1220`, `x=1300..1820`，`y=180..860`。4 列时每列宽约 400，字号相应缩小但 ≥38。
- 有角色：角色在左时改为右侧 2 列（`x=900..1320`, `x=1420..1820`, `y=160..860`）或上下两区；角色在右时内容 `x≤1080`；角色居中时只能放左侧 `x≤600` 或右侧 `x≥1320`，放不下就改 2 栏/纵向。
- 分栏之间用 `tokens.line` 细线、留白或风格原生材质分隔；严禁把每栏做成通用白底圆角卡片。
- 每栏必须填满：图标（`Glyph`）+ 标题 + 短说明（≤ 2 行）或一个小图形（迷你柱/环/节点示意图）。禁止空栏。

## 元素与母题

- 2–4 栏，每栏对应台词里的一个并列要点；优先使用不同强调色 `tokens.accent` / `accent2` / `accent3` 做小面积区分，主色保持统一。
- 栏内图形要有变化：不要 3 栏都画同一个圆图标；可用 `Glyph` 不同图标、不同迷你图（柱/进度/连线）。
- 母题若指定：放在某栏的主体位置或作为连接多栏的线索，添加 `data-motif="<id>"`。

## 动效节奏

- 0–12 帧：第一栏（或大栏）从下方/侧面入场（位移 ≥300px），标题先出现。
- 12–70%：其余栏按顺序错峰入场（每栏间隔 6–10 帧），栏内图形再延迟 4–6 帧跟进；当前讲解栏用强调色边/底色块/图标点亮，其他栏稍微降对比。
- 70%–结束：所有栏保持可见并完成一次整体对齐/呼吸；不要最后只剩一栏。

## 关键片段（示例）

```tsx
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {Stage} from '../components/Stage';
import {Glyph, type GlyphName} from '../components/Glyph';
import {EASE_OUT, enterStyle, ip, sp} from '../components/motion';
import {useEpisodeStyle} from '../components/StyleTheme';

const PANELS: {title: string; icon: GlyphName; note: string}[] = [
  {title: '理解', icon: 'eye', note: '看清问题结构'},
  {title: '规划', icon: 'map', note: '拆分可执行步骤'},
  {title: '执行', icon: 'tool', note: '调用工具并修正'},
];

export const Shot_0001 = () => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const focus = Math.floor(
    ip(frame, [16, durationInFrames * 0.72], [0, PANELS.length], EASE_OUT),
  );
  const accentFor = [t.accent, t.accent2, t.accent3];
  return (
    <Stage>
      {PANELS.map((panel, index) => {
        const enter = sp(frame, fps, index * 7, 15, 120);
        const active = index === Math.min(PANELS.length - 1, focus);
        const x = 100 + index * 590;
        return (
          <div
            key={panel.title}
            style={{
              position: 'absolute',
              left: x,
              top: 190,
              width: 540,
              height: 660,
              display: 'flex',
              flexDirection: 'column',
              gap: 24,
              padding: '42px 36px',
              background: active ? t.surface : 'transparent',
              borderTop: `${t.borderWidth + 4}px solid ${active ? accentFor[index] : t.line}`,
              borderBottom: `1px solid ${t.line}`,
              color: t.ink,
              fontFamily: t.fontBody,
              ...enterStyle(enter, 0, 360, 0.94, 0),
            }}
          >
            <Glyph name={panel.icon} size={96} color={accentFor[index]} />
            <div style={{fontFamily: t.fontDisplay, fontSize: 62, fontWeight: 800}}>
              {panel.title}
            </div>
            <div style={{fontSize: 40, lineHeight: 1.5, color: t.inkSoft}}>
              {panel.note}
            </div>
            <div style={{marginTop: 'auto', height: 16, width: `${40 + index * 25}%`, background: accentFor[index]}} />
          </div>
        );
      })}
    </Stage>
  );
};
```

## 错误示范

- 三栏内容完全相同或只有标题没有图形/说明，像空目录。
- 每栏都套白底圆角卡片，与风格材质脱节。
- 有角色时仍按 3 栏铺满全屏，导致栏内容进入角色安全区。
