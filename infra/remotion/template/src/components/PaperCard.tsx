import type {CSSProperties, ReactNode} from 'react';
import {useEpisodeStyle} from './StyleTheme';
import type {PaperTone, PaperVariant} from './StyleTheme';

export type {PaperTone, PaperVariant} from './StyleTheme';

interface Props {
  text?: string;
  lines?: string[];
  title?: string;
  meta?: string;
  mark?: string;
  left?: number;
  top?: number;
  width?: number;
  minHeight?: number;
  variant?: PaperVariant;
  tone?: PaperTone;
  accent?: string;
  opacity?: number;
  scale?: number;
  translateX?: number;
  translateY?: number;
  rotate?: number;
  rotateY?: number;
  reveal?: number;
  zIndex?: number;
  style?: CSSProperties;
}

const Star = ({color}: {color: string}) => (
  <svg
    width={30}
    height={30}
    viewBox="0 0 32 32"
    fill="none"
    style={{position: 'absolute', right: 22, top: 20, opacity: 0.55}}
  >
    <path
      d="M16 3v26M3 16h26M6.8 6.8l18.4 18.4M25.2 6.8 6.8 25.2"
      stroke={color}
      strokeWidth="2"
      strokeLinecap="round"
    />
  </svg>
);

const CornerBrackets = ({color}: {color: string}) => {
  const common: CSSProperties = {
    position: 'absolute',
    width: 24,
    height: 24,
    borderColor: color,
    borderStyle: 'solid',
    opacity: 0.85,
  };
  return (
    <>
      <span style={{...common, left: 8, top: 8, borderWidth: '2px 0 0 2px'}} />
      <span style={{...common, right: 8, top: 8, borderWidth: '2px 2px 0 0'}} />
      <span
        style={{...common, left: 8, bottom: 8, borderWidth: '0 0 2px 2px'}}
      />
      <span
        style={{...common, right: 8, bottom: 8, borderWidth: '0 2px 2px 0'}}
      />
    </>
  );
};

const marked = (text: string, mark: string | undefined, accent: string): ReactNode => {
  if (!mark || !text.includes(mark)) return text;
  const parts = text.split(mark);
  return parts.map((part, index) => (
    <span key={index}>
      {part}
      {index < parts.length - 1 && (
        <span
          style={{
            background: `linear-gradient(transparent 68%, ${accent}33 68%)`,
            paddingBottom: 2,
          }}
        >
          {mark}
        </span>
      )}
    </span>
  ));
};

export const PaperCard = ({
  text,
  lines,
  title,
  meta,
  mark,
  left = 120,
  top = 130,
  width = 1040,
  minHeight = 380,
  variant = 'note',
  tone = 'cream',
  accent,
  opacity = 1,
  scale = 1,
  translateX = 0,
  translateY = 0,
  rotate = 0,
  rotateY = 0,
  reveal = 1,
  zIndex = 8,
  style,
}: Props) => {
  const theme = useEpisodeStyle();
  const card = theme.card;
  const palette = card.tones[tone];
  const accentColor = accent ?? card.accent;
  const items = lines ?? (text ? [text] : []);

  const body =
    variant === 'quote'
      ? 34
      : variant === 'sticky'
        ? 28
        : variant === 'index'
          ? 26
          : 30;

  const common: CSSProperties = {
    position: 'absolute',
    left,
    top,
    width,
    minHeight,
    padding:
      variant === 'letter'
        ? '42px 44px 38px 96px'
        : variant === 'specimen'
          ? '0 0 26px'
          : '38px 42px 36px',
    boxSizing: 'border-box',
    borderRadius: card.variantRadius[variant],
    background: palette.paper,
    border: `${card.borderWidth}px solid ${palette.border}`,
    boxShadow: card.boxShadow,
    backdropFilter: card.backdropFilter,
    transform: `perspective(1400px) translate(${translateX}px, ${translateY}px) scale(${scale}) rotate(${rotate}deg) rotateY(${rotateY}deg)`,
    transformOrigin: 'center center',
    opacity,
    zIndex,
    overflow: 'hidden',
    color: card.text,
    clipPath:
      reveal < 1 ? `inset(0 ${Math.max(0, (1 - reveal) * 100)}% 0 0)` : undefined,
  };

  const texture: CSSProperties = {
    position: 'absolute',
    inset: 0,
    pointerEvents: 'none',
    ...(card.texture ?? {}),
  };

  const textStyle: CSSProperties = {
    position: 'relative',
    margin: 0,
    display: 'flex',
    flexDirection: 'column',
    gap: 14,
    fontFamily: card.bodyFont,
    fontSize: body,
    fontWeight: card.bodyWeight,
    lineHeight: card.lineHeight,
    letterSpacing: card.letterSpacing,
  };

  return (
    <div
      style={{
        ...common,
        ...style,
        // 卡片永远盖在角色和演示图形上方，保证文字不被遮挡。
        zIndex: Math.max(zIndex, Number(style?.zIndex) || 0, 8),
      }}
    >
      {card.texture ? <div style={texture} /> : null}
      {card.cornerBrackets ? <CornerBrackets color={accentColor} /> : null}

      {variant === 'specimen' && (
        <div
          style={{
            position: 'relative',
            display: 'flex',
            justifyContent: 'space-between',
            padding: '24px 34px 15px',
            borderBottom: `1px solid ${palette.border}`,
            color: card.muted,
            fontFamily: card.titleFont,
            fontSize: 16,
            letterSpacing: 2,
          }}
        >
          <span>{title ?? '卡片样本'}</span>
          <span>{meta ?? '长文本'}</span>
        </div>
      )}

      {variant === 'quote' && (
        <div
          style={{
            position: 'relative',
            fontFamily: card.bodyFont,
            fontSize: 120,
            lineHeight: 0.7,
            color: accentColor,
            opacity: 0.32,
            marginBottom: 14,
          }}
        >
          “
        </div>
      )}

      {variant === 'index' && (
        <div
          style={{
            position: 'relative',
            height: 4,
            width: 86,
            background: accentColor,
            marginBottom: 26,
          }}
        />
      )}

      {variant === 'letter' && (
        <div
          style={{
            position: 'absolute',
            left: 64,
            top: 36,
            bottom: 34,
            width: 1,
            background: `${accentColor}55`,
          }}
        />
      )}

      {title && variant !== 'specimen' && (
        <div
          style={{
            position: 'relative',
            marginBottom: 22,
            color: card.muted,
            fontFamily: card.titleFont,
            fontSize: 17,
            letterSpacing: card.titleLetterSpacing ?? 2,
          }}
        >
          {title}
        </div>
      )}

      {(variant === 'note' || variant === 'specimen') && card.star ? (
        <Star color={accentColor} />
      ) : null}

      <div
        style={{
          ...textStyle,
          padding: variant === 'specimen' ? '30px 34px 0' : 0,
        }}
      >
        {items.map((line, index) => (
          <div key={index}>{marked(line, mark, accentColor)}</div>
        ))}
      </div>

      {variant === 'specimen' && (
        <div
          style={{
            position: 'relative',
            display: 'flex',
            justifyContent: 'space-between',
            margin: '30px 34px 0',
            paddingTop: 14,
            borderTop: `1px solid ${palette.border}`,
            color: card.muted,
            fontFamily: card.titleFont,
            fontSize: 15,
            letterSpacing: 1.5,
          }}
        >
          <span>
            {meta ??
              (theme.id === 'claude-paper' ? 'Claude style' : theme.name)}
          </span>
          <span>{items.join('').length} 字</span>
        </div>
      )}

      {variant === 'quote' && meta && (
        <div
          style={{
            position: 'relative',
            marginTop: 28,
            color: card.muted,
            fontFamily: card.titleFont,
            fontSize: 16,
            letterSpacing: 1.5,
          }}
        >
          {meta}
        </div>
      )}
    </div>
  );
};
