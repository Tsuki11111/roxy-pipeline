import type {CSSProperties} from 'react';
import {createContext, useContext} from 'react';
import {
  CLAY,
  FONT_FAMILY,
  FONT_SERIF,
  INK,
  INK_SOFT,
  PAPER_LIGHT,
  PAPER_DEEP,
} from '../theme';

export type PaperTone = 'cream' | 'sand' | 'peach' | 'sage';
export type PaperVariant =
  | 'note'
  | 'quote'
  | 'index'
  | 'letter'
  | 'sticky'
  | 'specimen';

export interface CardTheme {
  tones: Record<PaperTone, {paper: string; border: string}>;
  text: string;
  muted: string;
  accent: string;
  bodyFont: string;
  titleFont: string;
  bodyWeight: number;
  letterSpacing: number;
  lineHeight: number;
  variantRadius: Record<PaperVariant, string>;
  borderWidth: number;
  boxShadow: string;
  backdropFilter?: string;
  texture?: CSSProperties;
  star: boolean;
  cornerBrackets?: boolean;
  titleLetterSpacing?: number;
}

export interface StyleTheme {
  id: string;
  name: string;
  palette: string[];
  stage: {
    text: string;
    background: string;
  };
  card: CardTheme;
}

export const DEFAULT_STYLE_ID = 'claude-paper';

const DEFAULT_RADIUS: Record<PaperVariant, string> = {
  note: '6px 16px 8px 14px',
  quote: '4px 12px 5px 10px',
  index: '4px 8px 4px 8px',
  letter: '3px 6px 3px 6px',
  sticky: '2px 10px 3px 8px',
  specimen: '6px 18px 8px 16px',
};

const radius = (value: string): Record<PaperVariant, string> => ({
  note: value,
  quote: value,
  index: value,
  letter: value,
  sticky: value,
  specimen: value,
});

const tones = (
  cream: string,
  sand: string,
  peach: string,
  sage: string,
  border: string,
): Record<PaperTone, {paper: string; border: string}> => ({
  cream: {paper: cream, border},
  sand: {paper: sand, border},
  peach: {paper: peach, border},
  sage: {paper: sage, border},
});

const MONO_FONT =
  'ui-monospace, "Cascadia Mono", "Consolas", "Menlo", monospace';

const STYLE_THEMES: Record<string, StyleTheme> = {
  [DEFAULT_STYLE_ID]: {
    id: DEFAULT_STYLE_ID,
    name: 'Claude 暖纸',
    palette: ['#f3eee3', '#23201b', '#bf5b3b', '#77856f'],
    stage: {text: INK, background: '#f3eee3'},
    card: {
      tones: {
        cream: {paper: PAPER_LIGHT, border: 'rgba(35,32,27,0.28)'},
        sand: {paper: PAPER_DEEP, border: 'rgba(35,32,27,0.18)'},
        peach: {paper: '#f2dccd', border: 'rgba(35,32,27,0.14)'},
        sage: {paper: '#e3e8dc', border: 'rgba(35,32,27,0.16)'},
      },
      text: INK,
      muted: INK_SOFT,
      accent: CLAY,
      bodyFont: FONT_SERIF,
      titleFont: FONT_FAMILY,
      bodyWeight: 500,
      letterSpacing: 0.4,
      lineHeight: 1.78,
      variantRadius: DEFAULT_RADIUS,
      borderWidth: 1,
      boxShadow:
        '10px 14px 0 rgba(35,32,27,0.05), 0 18px 42px rgba(35,32,27,0.09)',
      texture: {
        backgroundImage:
          'radial-gradient(rgba(35,32,27,0.035) 0.6px, transparent 0.6px)',
        backgroundSize: '5px 5px',
        opacity: 0.7,
      },
      star: true,
    },
  },
  'flat-vector': {
    id: 'flat-vector',
    name: '扁平矢量',
    palette: ['#FFF6E9', '#2B2BFF', '#FF5A4E', '#FFC62B', '#2EE6A8', '#151433'],
    stage: {text: '#151433', background: '#FFF6E9'},
    card: {
      tones: tones('#FFF6E9', '#FFE8B8', '#FFD6CC', '#D6F7EA', '#151433'),
      text: '#151433',
      muted: '#3A3770',
      accent: '#FF5A4E',
      bodyFont: FONT_FAMILY,
      titleFont: FONT_FAMILY,
      bodyWeight: 600,
      letterSpacing: 0.2,
      lineHeight: 1.62,
      variantRadius: radius('18px'),
      borderWidth: 4,
      boxShadow: '8px 8px 0 #151433',
      star: false,
    },
  },
  'line-art': {
    id: 'line-art',
    name: '线条动画',
    palette: ['#0B1320', '#E9D7A5', '#F4EFE2'],
    stage: {text: '#F4EFE2', background: '#0B1320'},
    card: {
      tones: tones(
        '#0F1A2B',
        '#122238',
        '#1A2140',
        '#0D2430',
        'rgba(233,215,165,0.55)',
      ),
      text: '#F4EFE2',
      muted: 'rgba(233,215,165,0.72)',
      accent: '#E9D7A5',
      bodyFont: FONT_SERIF,
      titleFont: FONT_SERIF,
      bodyWeight: 400,
      letterSpacing: 1.4,
      lineHeight: 1.75,
      variantRadius: radius('6px'),
      borderWidth: 1,
      boxShadow: '0 0 28px rgba(233,215,165,0.08)',
      star: false,
    },
  },
  isometric: {
    id: 'isometric',
    name: '等轴 2.5D',
    palette: ['#CFC7F2', '#B8E6CF', '#FFD3B0', '#BFDDF5', '#33314D'],
    stage: {
      text: '#33314D',
      background: 'linear-gradient(160deg, #F1EEFF 0%, #E6F0FA 48%, #FFF1E6 100%)',
    },
    card: {
      tones: tones('#FFFFFF', '#F4F1FF', '#FFF1E3', '#E8F8F0', '#D6CFF3'),
      text: '#33314D',
      muted: '#6B6888',
      accent: '#7C6CF0',
      bodyFont: FONT_FAMILY,
      titleFont: FONT_FAMILY,
      bodyWeight: 500,
      letterSpacing: 0.3,
      lineHeight: 1.7,
      variantRadius: radius('18px'),
      borderWidth: 1,
      boxShadow: '8px 12px 0 rgba(51,49,77,0.06), 0 18px 36px rgba(51,49,77,0.12)',
      star: false,
    },
  },
  '3d-render': {
    id: '3d-render',
    name: '3D 渲染质感',
    palette: ['#FFB7D5', '#FFF3E6', '#B8D8FF', '#D8C8FF', '#2A2238'],
    stage: {
      text: '#2A2238',
      background:
        'radial-gradient(circle at 28% 18%, #FFF1F7 0%, #E8F0FF 45%, #D9D4FF 100%)',
    },
    card: {
      tones: tones(
        'linear-gradient(145deg, #FFFFFF 0%, #FFF8FB 55%, #FFEAF3 100%)',
        'linear-gradient(145deg, #FFFDF8 0%, #FFF4E6 60%, #FFE8D6 100%)',
        'linear-gradient(145deg, #FFF8FB 0%, #FFE9F1 60%, #FFD9E8 100%)',
        'linear-gradient(145deg, #FFFFFF 0%, #EFFAF5 60%, #DFF4EA 100%)',
        'rgba(255,255,255,0.9)',
      ),
      text: '#2A2238',
      muted: '#6F6680',
      accent: '#FF7DB0',
      bodyFont: FONT_FAMILY,
      titleFont: FONT_FAMILY,
      bodyWeight: 500,
      letterSpacing: 0.2,
      lineHeight: 1.7,
      variantRadius: radius('28px'),
      borderWidth: 1,
      boxShadow:
        '0 16px 0 rgba(42,34,56,0.05), 0 24px 48px rgba(42,34,56,0.14), inset 0 2px 0 rgba(255,255,255,0.9)',
      star: false,
    },
  },
  'cel-boil': {
    id: 'cel-boil',
    name: '逐帧手绘·线条沸腾',
    palette: ['#F4ECD8', '#1E1A16', '#E6533C', '#F2C14E', '#3C7A89'],
    stage: {text: '#1E1A16', background: '#F4ECD8'},
    card: {
      tones: tones('#F8F1E0', '#F2E9D3', '#F6E0D5', '#E7EEE2', '#1E1A16'),
      text: '#1E1A16',
      muted: '#5B5146',
      accent: '#E6533C',
      bodyFont: FONT_SERIF,
      titleFont: FONT_FAMILY,
      bodyWeight: 500,
      letterSpacing: 0.5,
      lineHeight: 1.75,
      variantRadius: {
        note: '10px 18px 12px 16px',
        quote: '8px 14px 10px 12px',
        index: '8px 10px 8px 12px',
        letter: '6px 12px 8px 10px',
        sticky: '6px 14px 8px 12px',
        specimen: '10px 16px 12px 14px',
      },
      borderWidth: 2,
      boxShadow: '5px 6px 0 rgba(30,26,22,0.16)',
      star: false,
      texture: {
        backgroundImage:
          'radial-gradient(rgba(30,26,22,0.05) 0.7px, transparent 0.7px)',
        backgroundSize: '5px 5px',
        opacity: 0.6,
      },
    },
  },
  collage: {
    id: 'collage',
    name: '拼贴剪贴',
    palette: ['#E8DEC8', '#1B1815', '#F7F2E7', '#C8412D', '#2C4C7E', '#D9A441'],
    stage: {text: '#1B1815', background: '#E8DEC8'},
    card: {
      tones: tones('#F7F2E7', '#EFE5D2', '#F2DCD0', '#E3E8DC', '#1B1815'),
      text: '#1B1815',
      muted: '#5A5045',
      accent: '#C8412D',
      bodyFont: FONT_SERIF,
      titleFont: FONT_FAMILY,
      bodyWeight: 600,
      letterSpacing: 0.3,
      lineHeight: 1.7,
      variantRadius: radius('2px'),
      borderWidth: 2,
      boxShadow: '0 0 0 6px #F7F2E7, 6px 8px 0 rgba(27,24,21,0.18)',
      star: false,
      texture: {
        backgroundImage:
          'radial-gradient(rgba(27,24,21,0.10) 1px, transparent 1.2px)',
        backgroundSize: '8px 8px',
        opacity: 0.5,
      },
    },
  },
  liquid: {
    id: 'liquid',
    name: '液态流动',
    palette: ['#07142F', '#102A66', '#22D3EE', '#3B82F6', '#F472B6', '#E0F2FE'],
    stage: {
      text: '#EAF6FF',
      background: 'linear-gradient(150deg, #07142F 0%, #102A66 55%, #1B1240 100%)',
    },
    card: {
      tones: tones(
        '#0E2550',
        '#102A66',
        '#18245A',
        '#0B3550',
        'rgba(224,242,254,0.35)',
      ),
      text: '#EAF6FF',
      muted: '#A9D4E8',
      accent: '#22D3EE',
      bodyFont: FONT_FAMILY,
      titleFont: FONT_FAMILY,
      bodyWeight: 500,
      letterSpacing: 0.2,
      lineHeight: 1.7,
      variantRadius: radius('36px'),
      borderWidth: 1,
      boxShadow:
        '0 18px 40px rgba(2,8,23,0.45), inset 0 1px 0 rgba(224,242,254,0.35)',
      star: false,
    },
  },
  morph: {
    id: 'morph',
    name: '形变动画',
    palette: ['#F4F1EA', '#FF6B4A', '#2F6BFF', '#FFC93C', '#3BB273', '#181A2A'],
    stage: {text: '#181A2A', background: '#F4F1EA'},
    card: {
      tones: tones('#FFFFFF', '#FFF2EC', '#FFE8E2', '#EAF6EF', '#181A2A'),
      text: '#181A2A',
      muted: '#55536A',
      accent: '#FF6B4A',
      bodyFont: FONT_FAMILY,
      titleFont: FONT_FAMILY,
      bodyWeight: 600,
      letterSpacing: 0.2,
      lineHeight: 1.65,
      variantRadius: radius('22px'),
      borderWidth: 2,
      boxShadow: '8px 10px 0 rgba(24,26,42,0.12)',
      star: false,
    },
  },
  bauhaus: {
    id: 'bauhaus',
    name: '几何包豪斯',
    palette: ['#F1E9DA', '#E03C31', '#F2B705', '#1E4FA3', '#111111'],
    stage: {text: '#111111', background: '#F1E9DA'},
    card: {
      tones: tones('#F1E9DA', '#F6EEDB', '#F3DCD5', '#E1E8DC', '#111111'),
      text: '#111111',
      muted: '#3B3832',
      accent: '#E03C31',
      bodyFont: FONT_FAMILY,
      titleFont: FONT_FAMILY,
      bodyWeight: 600,
      letterSpacing: 0.5,
      lineHeight: 1.65,
      variantRadius: radius('0px'),
      borderWidth: 4,
      boxShadow: '10px 10px 0 #111111',
      star: false,
    },
  },
  synthwave: {
    id: 'synthwave',
    name: '复古合成波',
    palette: ['#15002E', '#FF2BD6', '#00E5FF', '#FF7A3D', '#FFE45C', '#D8E4FF'],
    stage: {
      text: '#F7E9FF',
      background: 'linear-gradient(180deg, #0D0221 0%, #2A0845 55%, #15002E 100%)',
    },
    card: {
      tones: tones(
        '#1A0938',
        '#221148',
        '#2A1245',
        '#14123F',
        'rgba(255,43,214,0.75)',
      ),
      text: '#F7E9FF',
      muted: '#C4A7E7',
      accent: '#00E5FF',
      bodyFont: FONT_FAMILY,
      titleFont: FONT_FAMILY,
      bodyWeight: 600,
      letterSpacing: 0.3,
      lineHeight: 1.68,
      variantRadius: radius('14px'),
      borderWidth: 2,
      boxShadow:
        '0 0 8px rgba(255,43,214,0.65), 0 0 30px rgba(255,43,214,0.3), inset 0 0 18px rgba(0,229,255,0.08)',
      star: false,
    },
  },
  'aurora-glass': {
    id: 'aurora-glass',
    name: '极光玻璃拟态',
    palette: ['#0A0E1A', '#7C6CFF', '#4CC9F0', '#FF6EC7', '#2DD4BF', '#F5F8FF'],
    stage: {
      text: '#F5F8FF',
      background: 'linear-gradient(145deg, #0A0E1A 0%, #111A38 55%, #0A0E1A 100%)',
    },
    card: {
      tones: tones(
        'rgba(255,255,255,0.10)',
        'rgba(255,255,255,0.14)',
        'rgba(255,180,220,0.10)',
        'rgba(160,240,220,0.10)',
        'rgba(255,255,255,0.30)',
      ),
      text: '#F5F8FF',
      muted: 'rgba(235,240,255,0.72)',
      accent: '#9E8CFF',
      bodyFont: FONT_FAMILY,
      titleFont: FONT_FAMILY,
      bodyWeight: 500,
      letterSpacing: 0.3,
      lineHeight: 1.75,
      variantRadius: radius('28px'),
      borderWidth: 1,
      boxShadow:
        '0 20px 50px rgba(5,10,25,0.35), inset 0 1px 0 rgba(255,255,255,0.28)',
      backdropFilter: 'blur(28px)',
      star: false,
    },
  },
  'variety-captions': {
    id: 'variety-captions',
    name: '综艺花字',
    palette: ['#FFE14D', '#FF4D8D', '#35D0FF', '#FF8A3D', '#FFFFFF', '#151515'],
    stage: {
      text: '#151515',
      background: 'linear-gradient(135deg, #FFF4B8 0%, #FFD4E8 50%, #CFF4FF 100%)',
    },
    card: {
      tones: tones('#FFE14D', '#FFD166', '#FFD4E4', '#CFF4FF', '#151515'),
      text: '#151515',
      muted: '#3B3320',
      accent: '#FF4D8D',
      bodyFont: FONT_FAMILY,
      titleFont: FONT_FAMILY,
      bodyWeight: 800,
      letterSpacing: 0.3,
      lineHeight: 1.6,
      variantRadius: radius('22px'),
      borderWidth: 4,
      boxShadow: '0 0 0 6px #FFFFFF, 8px 10px 0 rgba(21,21,21,0.25)',
      star: false,
    },
  },
  'sticker-explainer': {
    id: 'sticker-explainer',
    name: '粗描边贴纸科普',
    palette: ['#E9EEF2', '#334155', '#F8FAFC', '#FF5A36', '#2F6BFF', '#0F172A'],
    stage: {text: '#0F172A', background: '#E9EEF2'},
    card: {
      tones: tones('#F8FAFC', '#F1F5F9', '#FFF1EE', '#EEF6FF', '#CBD5E1'),
      text: '#0F172A',
      muted: '#475569',
      accent: '#FF5A36',
      bodyFont: FONT_FAMILY,
      titleFont: FONT_FAMILY,
      bodyWeight: 500,
      letterSpacing: 0.2,
      lineHeight: 1.68,
      variantRadius: radius('12px'),
      borderWidth: 1,
      boxShadow: '0 0 0 8px #FFFFFF, 8px 10px 0 rgba(15,23,42,0.12)',
      star: false,
    },
  },
  'pixel-art': {
    id: 'pixel-art',
    name: '像素风',
    palette: ['#0B1026', '#1D2B53', '#FF004D', '#FFA300', '#FFEC27', '#29ADFF', '#FFF1E8'],
    stage: {text: '#FFF1E8', background: '#0B1026'},
    card: {
      tones: tones('#1D2B53', '#231E4A', '#3A1E4A', '#14304A', '#FFF1E8'),
      text: '#FFF1E8',
      muted: '#B8B4D8',
      accent: '#FFEC27',
      bodyFont: MONO_FONT,
      titleFont: MONO_FONT,
      bodyWeight: 600,
      letterSpacing: 0.8,
      lineHeight: 1.55,
      variantRadius: radius('0px'),
      borderWidth: 4,
      boxShadow: '8px 8px 0 #000000',
      star: false,
      texture: {
        backgroundImage:
          'repeating-linear-gradient(0deg, rgba(0,0,0,0.18) 0 2px, transparent 2px 4px)',
        opacity: 0.45,
      },
    },
  },
  hud: {
    id: 'hud',
    name: '赛博 HUD',
    palette: ['#03161B', '#00E5FF', '#FF6A00', '#CFFAFF', '#FF3B30'],
    stage: {
      text: '#D9FBFF',
      background:
        'radial-gradient(circle at 70% 30%, #062B32 0%, #03161B 60%, #020D11 100%)',
    },
    card: {
      tones: tones(
        '#041E24',
        '#05262C',
        '#062D34',
        '#04242A',
        'rgba(0,229,255,0.55)',
      ),
      text: '#D9FBFF',
      muted: '#7FCAD6',
      accent: '#00E5FF',
      bodyFont: MONO_FONT,
      titleFont: MONO_FONT,
      bodyWeight: 500,
      letterSpacing: 0.8,
      lineHeight: 1.65,
      variantRadius: radius('4px'),
      borderWidth: 1,
      boxShadow:
        '0 0 14px rgba(0,229,255,0.25), inset 0 0 22px rgba(0,229,255,0.07)',
      star: false,
      cornerBrackets: true,
      texture: {
        backgroundImage:
          'repeating-linear-gradient(0deg, rgba(0,0,0,0.18) 0 2px, transparent 2px 4px)',
        opacity: 0.4,
      },
    },
  },
};

const DEFAULT_THEME = STYLE_THEMES[DEFAULT_STYLE_ID];

export const getStyleTheme = (styleId: string | null | undefined): StyleTheme => {
  if (!styleId) return DEFAULT_THEME;
  return STYLE_THEMES[styleId] ?? DEFAULT_THEME;
};

const StyleContext = createContext<StyleTheme>(DEFAULT_THEME);

export const StyleProvider = ({
  styleId,
  children,
}: {
  styleId?: string | null;
  children: React.ReactNode;
}) => (
  <StyleContext.Provider value={getStyleTheme(styleId)}>
    {children}
  </StyleContext.Provider>
);

export const useEpisodeStyle = (): StyleTheme => useContext(StyleContext);
