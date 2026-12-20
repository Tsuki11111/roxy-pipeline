import type {CSSProperties, ReactNode} from 'react';
import {Glyph, type GlyphName} from './Glyph';
import {useEpisodeStyle, type StyleTokens} from './StyleTheme';

export type Tone =
  | 'ink'
  | 'inkSoft'
  | 'accent'
  | 'accent2'
  | 'accent3'
  | 'success'
  | 'warning'
  | 'danger'
  | 'surface'
  | 'bg';

export type TextSize =
  | 'hero'
  | 'display'
  | 'title'
  | 'headline'
  | 'subtitle'
  | 'lead'
  | 'body'
  | 'small'
  | 'caption'
  | 'micro';

type FamilyKey = 'fontDisplay' | 'fontBody' | 'fontMono';

export const TYPE_SCALE: Record<
  TextSize,
  {size: number; lineHeight: number; weight: number; tracking: number; family: FamilyKey}
> = {
  hero: {size: 216, lineHeight: 0.95, weight: 900, tracking: -6, family: 'fontDisplay'},
  display: {size: 132, lineHeight: 1.02, weight: 900, tracking: -3, family: 'fontDisplay'},
  title: {size: 84, lineHeight: 1.14, weight: 800, tracking: -1.5, family: 'fontDisplay'},
  headline: {size: 68, lineHeight: 1.2, weight: 800, tracking: -0.5, family: 'fontDisplay'},
  subtitle: {size: 50, lineHeight: 1.3, weight: 700, tracking: 0, family: 'fontDisplay'},
  lead: {size: 42, lineHeight: 1.42, weight: 600, tracking: 0, family: 'fontBody'},
  body: {size: 34, lineHeight: 1.5, weight: 500, tracking: 0, family: 'fontBody'},
  small: {size: 28, lineHeight: 1.45, weight: 500, tracking: 0, family: 'fontBody'},
  caption: {size: 24, lineHeight: 1.4, weight: 600, tracking: 0.5, family: 'fontBody'},
  micro: {size: 20, lineHeight: 1.3, weight: 700, tracking: 1.8, family: 'fontMono'},
};

export const ALLOWED_FONT_SIZES: number[] = Array.from(
  new Set(Object.values(TYPE_SCALE).map((item) => item.size)),
).sort((a, b) => a - b);

const TONE_KEYS: Record<Tone, keyof StyleTokens> = {
  ink: 'ink',
  inkSoft: 'inkSoft',
  accent: 'accent',
  accent2: 'accent2',
  accent3: 'accent3',
  success: 'success',
  warning: 'warning',
  danger: 'danger',
  surface: 'surface',
  bg: 'bg',
};

export const toneColor = (tokens: StyleTokens, tone: Tone): string => {
  const value = tokens[TONE_KEYS[tone]];
  return typeof value === 'string' ? value : tokens.ink;
};

const parseRgb = (color: string): [number, number, number, number] | null => {
  const hex = color.trim().match(/^#([0-9a-f]{3}|[0-9a-f]{6})$/i);
  if (hex) {
    const raw = hex[1].length === 3 ? hex[1].replace(/(.)/g, '$1$1') : hex[1];
    return [
      parseInt(raw.slice(0, 2), 16),
      parseInt(raw.slice(2, 4), 16),
      parseInt(raw.slice(4, 6), 16),
      1,
    ];
  }
  const rgb = color.trim().match(/^rgba?\(([^)]+)\)$/i);
  if (!rgb) return null;
  const parts = rgb[1].split(',').map((part) => parseFloat(part.trim()));
  if (parts.length < 3 || parts.some((part) => Number.isNaN(part))) return null;
  return [parts[0], parts[1], parts[2], parts[3] ?? 1];
};

export const readableOn = (background: string, tokens: StyleTokens): string => {
  const rgb = parseRgb(background);
  if (!rgb) return tokens.ink;
  const [r, g, b, a] = rgb;
  if (a < 0.25) return tokens.ink;
  const lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255;
  return lum > 0.56 ? tokens.ink : '#FFFFFF';
};

interface TextProps {
  children: ReactNode;
  tone?: Tone;
  style?: CSSProperties;
  'data-motif'?: string;
  'data-entity'?: string;
}

interface HeadlineProps extends TextProps {
  size?: TextSize;
}

export const Headline = ({
  children,
  size = 'title',
  tone = 'ink',
  style,
  ...markers
}: HeadlineProps) => {
  const t = useEpisodeStyle().tokens;
  const spec = TYPE_SCALE[size];
  return (
    <div
      data-roxy-text={`headline-${size}`}
      {...markers}
      style={{
        margin: 0,
        fontFamily: t[spec.family],
        fontSize: spec.size,
        lineHeight: spec.lineHeight,
        fontWeight: spec.weight,
        letterSpacing: spec.tracking,
        color: toneColor(t, tone),
        ...style,
      }}
    >
      {children}
    </div>
  );
};

interface BodyTextProps extends TextProps {
  size?: Extract<TextSize, 'lead' | 'body' | 'small' | 'caption' | 'micro'>;
}

export const BodyText = ({
  children,
  size = 'body',
  tone = 'ink',
  style,
  ...markers
}: BodyTextProps) => {
  const t = useEpisodeStyle().tokens;
  const spec = TYPE_SCALE[size];
  return (
    <div
      data-roxy-text={`body-${size}`}
      {...markers}
      style={{
        margin: 0,
        fontFamily: t[spec.family],
        fontSize: spec.size,
        lineHeight: spec.lineHeight,
        fontWeight: spec.weight,
        letterSpacing: spec.tracking,
        color: toneColor(t, tone),
        ...style,
      }}
    >
      {children}
    </div>
  );
};

export const Kicker = ({
  children,
  tone = 'inkSoft',
  style,
  ...markers
}: TextProps) => {
  const t = useEpisodeStyle().tokens;
  const spec = TYPE_SCALE.micro;
  return (
    <div
      data-roxy-text="kicker"
      {...markers}
      style={{
        margin: 0,
        fontFamily: t.fontMono,
        fontSize: spec.size,
        lineHeight: spec.lineHeight,
        fontWeight: spec.weight,
        letterSpacing: spec.tracking,
        color: toneColor(t, tone),
        ...style,
      }}
    >
      {children}
    </div>
  );
};

interface TagProps extends TextProps {
  tone?: Tone;
  variant?: 'solid' | 'outline';
  icon?: GlyphName;
}

export const Tag = ({
  children,
  tone = 'accent',
  variant = 'solid',
  icon,
  style,
  ...markers
}: TagProps) => {
  const t = useEpisodeStyle().tokens;
  const color = toneColor(t, tone);
  const solid = variant === 'solid';
  const fg = solid ? readableOn(color, t) : color;
  return (
    <div
      data-roxy-tag="1"
      {...markers}
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: 10,
        padding: '8px 18px',
        fontFamily: t.fontBody,
        fontSize: 24,
        lineHeight: 1.25,
        fontWeight: 800,
        letterSpacing: 0.5,
        color: fg,
        background: solid ? color : t.surface,
        border: `${Math.max(1, Math.min(t.borderWidth, 3))}px solid ${
          solid ? color : t.line
        }`,
        borderRadius: Math.max(0, Math.min(t.radius, 18)),
        boxShadow: solid ? t.shadow : 'none',
        boxSizing: 'border-box',
        ...style,
      }}
    >
      {icon ? <Glyph name={icon} size={24} color={fg} stroke={2.6} /> : null}
      {children}
    </div>
  );
};

interface IconBadgeProps {
  name: GlyphName;
  tone?: Tone;
  size?: number;
  iconSize?: number;
  style?: CSSProperties;
  'data-motif'?: string;
  'data-entity'?: string;
}

export const IconBadge = ({
  name,
  tone = 'accent',
  size = 88,
  iconSize,
  style,
  ...markers
}: IconBadgeProps) => {
  const t = useEpisodeStyle().tokens;
  const color = toneColor(t, tone);
  const fg = readableOn(color, t);
  return (
    <div
      data-roxy-icon="1"
      {...markers}
      style={{
        width: size,
        height: size,
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
        flexShrink: 0,
        background: color,
        color: fg,
        border: `${t.borderWidth}px solid ${t.line}`,
        borderRadius: Math.max(0, Math.min(t.radius, 18)),
        boxShadow: t.shadow,
        boxSizing: 'border-box',
        ...style,
      }}
    >
      <Glyph
        name={name}
        size={iconSize ?? Math.round(size * 0.52)}
        color={fg}
        stroke={2.4}
      />
    </div>
  );
};

interface ScenePanelProps {
  x: number;
  y: number;
  w: number;
  h: number;
  children?: ReactNode;
  tone?: Tone;
  accent?: Tone;
  style?: CSSProperties;
  'data-motif'?: string;
  'data-entity'?: string;
}

export const ScenePanel = ({
  x,
  y,
  w,
  h,
  children,
  tone = 'surface',
  accent,
  style,
  ...markers
}: ScenePanelProps) => {
  const t = useEpisodeStyle().tokens;
  return (
    <div
      data-roxy-panel="1"
      {...markers}
      style={{
        position: 'absolute',
        left: x,
        top: y,
        width: w,
        height: h,
        boxSizing: 'border-box',
        background: toneColor(t, tone),
        border: `${t.borderWidth}px solid ${
          accent ? toneColor(t, accent) : t.line
        }`,
        borderRadius: t.radius,
        boxShadow: t.shadow,
        overflow: 'hidden',
        ...style,
      }}
    >
      {children}
    </div>
  );
};

interface SafeContentProps {
  children: ReactNode;
  characterSide?: 'left' | 'right' | 'center' | null;
  align?: 'left' | 'right';
  x?: number;
  y?: number;
  w?: number;
  h?: number;
  style?: CSSProperties;
}

const SAFE_ZONE: Record<'left' | 'right' | 'center' | 'none', {x: number; w: number}> = {
  left: {x: 900, w: 860},
  right: {x: 120, w: 860},
  center: {x: 60, w: 500},
  none: {x: 120, w: 1680},
};

export const SafeContent = ({
  children,
  characterSide = null,
  align = 'left',
  x,
  y = 120,
  w,
  h = 780,
  style,
}: SafeContentProps) => {
  const side = characterSide ?? 'none';
  const zone =
    side === 'center'
      ? align === 'right'
        ? {x: 1340, w: 500}
        : SAFE_ZONE.center
      : SAFE_ZONE[side];
  return (
    <div
      data-roxy-content="1"
      style={{
        position: 'absolute',
        left: x ?? zone.x,
        top: y,
        width: w ?? zone.w,
        height: h,
        boxSizing: 'border-box',
        ...style,
      }}
    >
      {children}
    </div>
  );
};
