# 构图模式：大数字 Big Number

**模式 id**：`big-number`
**适合**：关键统计、倍数、百分比、成本/延迟/规模、一个反直觉数字、量化结论。
**核心**：一个占画面主体的巨大数字/单位 + 2–3 个解释性图形（柱、环、对比条、人物/图标），让数字有上下文而不是孤零零。

## 构图骨架（1920×1080）

- 无角色：巨数字放左侧或中心 `x=140..980`，字号 220–360，单位/副标 56–80；右侧 `x=1080..1780` 放对比条形/环形图/3 条解释。
- 有角色：角色在左时数字区 `x=900..1420`，解释图 `x=1480..1800`（或竖排在数字下方 `y=560–860`）；角色在右镜像。绝不能让巨大数字压到角色身上。
- 巨数字最多 1 个主数字 + 1 个小注释；不要把 4 个同等大小的数字堆一起。
- 底部字幕区 `y≥940` 清空。

## 元素与母题

- 主数字：用当前风格的原生字效（tokens.fontDisplay/fontMono、描边、填色、下划线、色块），颜色 `tokens.accent` 或 `tokens.ink`；单位略小但清晰。
- 解释图：至少 3 个元素——例如 3 根不同高度的柱子、一个进度环、对比前后条、若干小方块阵列；用真实数值比例，不要随机高度。
- 注释：把数字放回台词语境（「每 100 次」「相比之前」），只使用台词已有事实，不新增数字。
- 母题若指定：把母题放到数字旁或作为统计对象，添加 `data-motif="<id>"`。

## 动效节奏

- 0–10 帧：主数字从画外冲入/砸落（scale 0.5→1.08→1，位移 ≥300），同时播放一次强调色扫光。
- 10–45%：数字滚动/落定（用 `ip` 对 0→目标值做确定性插值，持续 12–24 帧；不要 `Math.random`）；单位随后弹出。
- 45%–80%：解释图逐项生长（柱子从 0 长到真实比例、环扫到百分比），每项 stagger 4–6 帧；重点解释条高亮。
- 80%–结束：主数字和图表保持完整可见，留 1 次轻微回弹或呼吸，不要清空。

## 关键片段（示例）

```tsx
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {Stage} from '../components/Stage';
import {Glyph} from '../components/Glyph';
import {EASE_OUT, enterStyle, ip, sp} from '../components/motion';
import {useEpisodeStyle} from '../components/StyleTheme';

export const Shot_0001 = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const enter = sp(frame, fps, 0, 13, 120);
  const count = ip(frame, [6, 34], [0, 87], EASE_OUT);
  const bars = [
    {label: '基线', value: 0.42, color: t.inkSoft},
    {label: '当前', value: 0.87, color: t.accent},
    {label: '目标', value: 0.72, color: t.accent2},
  ];
  return (
    <Stage>
      <div
        style={{
          position: 'absolute',
          left: 160,
          top: 180,
          width: 760,
          color: t.accent,
          fontFamily: t.fontMono,
          fontSize: 300,
          fontWeight: 900,
          lineHeight: 1,
          letterSpacing: -10,
          ...enterStyle(enter, -360, 0, 0.5, -4),
        }}
      >
        {Math.round(count)}%
      </div>
      <div
        style={{
          position: 'absolute',
          left: 180,
          top: 540,
          width: 720,
          color: t.ink,
          fontFamily: t.fontBody,
          fontSize: 50,
          fontWeight: 700,
          lineHeight: 1.4,
          ...enterStyle(ip(frame, [22, 38], [0, 1], EASE_OUT), 0, 60, 0.96, 0),
        }}
      >
        任务成功率提升到 87%
      </div>
      <div
        style={{
          position: 'absolute',
          left: 1120,
          top: 210,
          width: 640,
          height: 560,
          display: 'flex',
          alignItems: 'flex-end',
          gap: 44,
          padding: '40px 32px',
          border: `${t.borderWidth}px solid ${t.line}`,
          borderRadius: t.radius,
          background: t.surface,
        }}
      >
        {bars.map((bar, index) => {
          const grow = sp(frame, fps, 26 + index * 5, 15, 110);
          const h = 380 * bar.value * grow;
          return (
            <div key={bar.label} style={{flex: 1, textAlign: 'center'}}>
              <div style={{height: 360, display: 'flex', alignItems: 'flex-end'}}>
                <div
                  style={{
                    width: '100%',
                    height: h,
                    background: bar.color,
                    borderRadius: t.radius,
                  }}
                />
              </div>
              <div
                style={{
                  marginTop: 18,
                  color: t.ink,
                  fontFamily: t.fontBody,
                  fontSize: 36,
                  fontWeight: 700,
                }}
              >
                {bar.label}
              </div>
            </div>
          );
        })}
        <Glyph
          name="chart"
          size={72}
          color={t.accent}
          style={{position: 'absolute', right: 30, top: 26}}
        />
      </div>
    </Stage>
  );
};
```

## 错误示范

- 只有一个巨大数字和空白背景，没有解释性图形。
- 数字占满全屏压住角色或底部字幕。
- 数字动画用随机抖动；必须确定性插值，且最终停在真实值。
