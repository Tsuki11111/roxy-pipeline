import {createContext, useContext} from 'react';
import {FONT_FAMILY, FONT_MONO, FONT_SERIF} from '../theme';

export interface StyleTokens {
  bg: string;
  surface: string;
  ink: string;
  inkSoft: string;
  line: string;
  accent: string;
  accent2: string;
  accent3: string;
  success: string;
  warning: string;
  danger: string;
  radius: number;
  borderWidth: number;
  shadow: string;
  fontDisplay: string;
  fontBody: string;
  fontMono: string;
}

export interface StyleTheme {
  id: string;
  name: string;
  palette: string[];
  tokens: StyleTokens;
  stage: {
    text: string;
    background: string;
  };
}

export const DEFAULT_STYLE_ID = 'claude-paper';

const STYLE_THEMES: Record<string, StyleTheme> = {
  [DEFAULT_STYLE_ID]: {
    id: DEFAULT_STYLE_ID,
    name: 'Claude 暖纸',
    palette: ['#f3eee3', '#23201b', '#bf5b3b', '#77856f'],
    tokens: {
      bg: '#f3eee3',
      surface: '#faf6ed',
      ink: '#23201b',
      inkSoft: '#5f574b',
      line: 'rgba(35,32,27,0.20)',
      accent: '#bf5b3b',
      accent2: '#77856f',
      accent3: '#d9a441',
      success: '#77856f',
      warning: '#bf5b3b',
      danger: '#a33a2a',
      radius: 10,
      borderWidth: 2,
      shadow: '0 10px 24px rgba(35,32,27,0.12)',
      fontDisplay: FONT_SERIF,
      fontBody: FONT_SERIF,
      fontMono: FONT_MONO,
    },
    stage: {text: '#23201b', background: '#f3eee3'},
  },
  'flat-vector': {
    id: 'flat-vector',
    name: '扁平矢量',
    palette: ['#FFF6E9', '#2B2BFF', '#FF5A4E', '#FFC62B', '#2EE6A8', '#151433'],
    tokens: {
      bg: '#FFF6E9',
      surface: '#FFFFFF',
      ink: '#151433',
      inkSoft: '#4A4868',
      line: '#151433',
      accent: '#2B2BFF',
      accent2: '#FF5A4E',
      accent3: '#FFC62B',
      success: '#2EE6A8',
      warning: '#FFC62B',
      danger: '#FF5A4E',
      radius: 14,
      borderWidth: 4,
      shadow: '6px 6px 0 #151433',
      fontDisplay: FONT_FAMILY,
      fontBody: FONT_FAMILY,
      fontMono: FONT_MONO,
    },
    stage: {text: '#151433', background: '#FFF6E9'},
  },
  'line-art': {
    id: 'line-art',
    name: '线条动画',
    palette: ['#0B1320', '#E9D7A5', '#F4EFE2'],
    tokens: {
      bg: '#0B1320',
      surface: 'rgba(233,215,165,0.06)',
      ink: '#F4EFE2',
      inkSoft: 'rgba(244,239,226,0.72)',
      line: '#E9D7A5',
      accent: '#E9D7A5',
      accent2: '#F4EFE2',
      accent3: '#E9D7A5',
      success: '#E9D7A5',
      warning: '#E9D7A5',
      danger: '#E9D7A5',
      radius: 2,
      borderWidth: 1.5,
      shadow: 'none',
      fontDisplay: FONT_SERIF,
      fontBody: FONT_SERIF,
      fontMono: FONT_MONO,
    },
    stage: {text: '#F4EFE2', background: '#0B1320'},
  },
  isometric: {
    id: 'isometric',
    name: '等轴 2.5D',
    palette: ['#CFC7F2', '#B8E6CF', '#FFD3B0', '#BFDDF5', '#33314D'],
    tokens: {
      bg: '#E6F0FA',
      surface: '#FFFFFF',
      ink: '#33314D',
      inkSoft: '#67627F',
      line: '#33314D',
      accent: '#6C5CE7',
      accent2: '#4FA8D8',
      accent3: '#FFB870',
      success: '#7FD3B2',
      warning: '#FFD36E',
      danger: '#FF8A7A',
      radius: 16,
      borderWidth: 3,
      shadow: '12px 18px 0 rgba(51,49,77,0.10)',
      fontDisplay: FONT_FAMILY,
      fontBody: FONT_FAMILY,
      fontMono: FONT_MONO,
    },
    stage: {
      text: '#33314D',
      background: 'linear-gradient(160deg, #F1EEFF 0%, #E6F0FA 48%, #FFF1E6 100%)',
    },
  },
  '3d-render': {
    id: '3d-render',
    name: '3D 渲染质感',
    palette: ['#FFB7D5', '#FFF3E6', '#B8D8FF', '#D8C8FF', '#2A2238'],
    tokens: {
      bg: '#FFF3E6',
      surface: 'rgba(255,255,255,0.65)',
      ink: '#2A2238',
      inkSoft: '#6B5E7A',
      line: 'rgba(42,34,56,0.16)',
      accent: '#FFB7D5',
      accent2: '#B8D8FF',
      accent3: '#D8C8FF',
      success: '#A9E8D8',
      warning: '#FFE48A',
      danger: '#FF8F7A',
      radius: 24,
      borderWidth: 1.5,
      shadow: '0 18px 38px rgba(42,34,56,0.16)',
      fontDisplay: FONT_FAMILY,
      fontBody: FONT_FAMILY,
      fontMono: FONT_MONO,
    },
    stage: {
      text: '#2A2238',
      background:
        'radial-gradient(circle at 28% 18%, #FFF1F7 0%, #E8F0FF 45%, #D9D4FF 100%)',
    },
  },
  'cel-boil': {
    id: 'cel-boil',
    name: '逐帧手绘·线条沸腾',
    palette: ['#F4ECD8', '#1E1A16', '#E6533C', '#F2C14E', '#3C7A89'],
    tokens: {
      bg: '#F4ECD8',
      surface: '#F8F1E0',
      ink: '#1E1A16',
      inkSoft: '#5A4B3E',
      line: '#1E1A16',
      accent: '#E6533C',
      accent2: '#F2C14E',
      accent3: '#3C7A89',
      success: '#3C7A89',
      warning: '#F2C14E',
      danger: '#E6533C',
      radius: 8,
      borderWidth: 3,
      shadow: '4px 5px 0 rgba(30,26,22,0.18)',
      fontDisplay: FONT_SERIF,
      fontBody: FONT_FAMILY,
      fontMono: FONT_MONO,
    },
    stage: {text: '#1E1A16', background: '#F4ECD8'},
  },
  collage: {
    id: 'collage',
    name: '拼贴剪贴',
    palette: ['#E8DEC8', '#1B1815', '#F7F2E7', '#C8412D', '#2C4C7E', '#D9A441'],
    tokens: {
      bg: '#E8DEC8',
      surface: '#F7F2E7',
      ink: '#1B1815',
      inkSoft: '#5B544B',
      line: '#1B1815',
      accent: '#C8412D',
      accent2: '#2C4C7E',
      accent3: '#D9A441',
      success: '#2C4C7E',
      warning: '#D9A441',
      danger: '#C8412D',
      radius: 2,
      borderWidth: 3,
      shadow: '6px 7px 0 rgba(27,24,21,0.25)',
      fontDisplay: FONT_SERIF,
      fontBody: FONT_SERIF,
      fontMono: FONT_MONO,
    },
    stage: {text: '#1B1815', background: '#E8DEC8'},
  },
  liquid: {
    id: 'liquid',
    name: '液态流动',
    palette: ['#07142F', '#102A66', '#22D3EE', '#3B82F6', '#F472B6', '#E0F2FE'],
    tokens: {
      bg: '#07142F',
      surface: 'rgba(16,42,102,0.68)',
      ink: '#EAF6FF',
      inkSoft: 'rgba(224,242,254,0.74)',
      line: 'rgba(34,211,238,0.55)',
      accent: '#22D3EE',
      accent2: '#3B82F6',
      accent3: '#F472B6',
      success: '#22D3EE',
      warning: '#F472B6',
      danger: '#F472B6',
      radius: 36,
      borderWidth: 1.5,
      shadow: '0 18px 44px rgba(3,10,26,0.38)',
      fontDisplay: FONT_FAMILY,
      fontBody: FONT_FAMILY,
      fontMono: FONT_MONO,
    },
    stage: {
      text: '#EAF6FF',
      background: 'linear-gradient(150deg, #07142F 0%, #102A66 55%, #1B1240 100%)',
    },
  },
  morph: {
    id: 'morph',
    name: '形变动画',
    palette: ['#F4F1EA', '#FF6B4A', '#2F6BFF', '#FFC93C', '#3BB273', '#181A2A'],
    tokens: {
      bg: '#F4F1EA',
      surface: '#FFFDF7',
      ink: '#181A2A',
      inkSoft: '#5B5A66',
      line: '#181A2A',
      accent: '#FF6B4A',
      accent2: '#2F6BFF',
      accent3: '#FFC93C',
      success: '#3BB273',
      warning: '#FFC93C',
      danger: '#FF6B4A',
      radius: 22,
      borderWidth: 2,
      shadow: '0 18px 44px rgba(24,26,42,0.12)',
      fontDisplay: FONT_SERIF,
      fontBody: FONT_FAMILY,
      fontMono: FONT_MONO,
    },
    stage: {text: '#181A2A', background: '#F4F1EA'},
  },
  bauhaus: {
    id: 'bauhaus',
    name: '几何包豪斯',
    palette: ['#F1E9DA', '#E03C31', '#F2B705', '#1E4FA3', '#111111'],
    tokens: {
      bg: '#F1E9DA',
      surface: '#FFFFFF',
      ink: '#111111',
      inkSoft: '#111111',
      line: '#111111',
      accent: '#E03C31',
      accent2: '#F2B705',
      accent3: '#1E4FA3',
      success: '#1E4FA3',
      warning: '#F2B705',
      danger: '#E03C31',
      radius: 0,
      borderWidth: 4,
      shadow: 'none',
      fontDisplay: FONT_FAMILY,
      fontBody: FONT_FAMILY,
      fontMono: FONT_MONO,
    },
    stage: {text: '#111111', background: '#F1E9DA'},
  },
  synthwave: {
    id: 'synthwave',
    name: '复古合成波',
    palette: ['#15002E', '#FF2BD6', '#00E5FF', '#FF7A3D', '#FFE45C', '#D8E4FF'],
    tokens: {
      bg: '#15002E',
      surface: 'rgba(42,8,69,0.72)',
      ink: '#D8E4FF',
      inkSoft: 'rgba(216,228,255,0.72)',
      line: 'rgba(255,43,214,0.60)',
      accent: '#FF2BD6',
      accent2: '#00E5FF',
      accent3: '#FF7A3D',
      success: '#00E5FF',
      warning: '#FFE45C',
      danger: '#FF7A3D',
      radius: 12,
      borderWidth: 2,
      shadow: '0 0 24px rgba(255,43,214,0.45)',
      fontDisplay: FONT_FAMILY,
      fontBody: FONT_FAMILY,
      fontMono: FONT_MONO,
    },
    stage: {
      text: '#F7E9FF',
      background: 'linear-gradient(180deg, #0D0221 0%, #2A0845 55%, #15002E 100%)',
    },
  },
  'aurora-glass': {
    id: 'aurora-glass',
    name: '极光玻璃拟态',
    palette: ['#0A0E1A', '#7C6CFF', '#4CC9F0', '#FF6EC7', '#2DD4BF', '#F5F8FF'],
    tokens: {
      bg: '#0A0E1A',
      surface: 'rgba(255,255,255,0.10)',
      ink: '#F5F8FF',
      inkSoft: 'rgba(235,240,255,0.72)',
      line: 'rgba(255,255,255,0.30)',
      accent: '#7C6CFF',
      accent2: '#4CC9F0',
      accent3: '#FF6EC7',
      success: '#2DD4BF',
      warning: '#FF6EC7',
      danger: '#FF6EC7',
      radius: 28,
      borderWidth: 1,
      shadow: '0 18px 50px rgba(0,0,0,0.35)',
      fontDisplay: FONT_FAMILY,
      fontBody: FONT_FAMILY,
      fontMono: FONT_MONO,
    },
    stage: {
      text: '#F5F8FF',
      background: 'linear-gradient(145deg, #0A0E1A 0%, #111A38 55%, #0A0E1A 100%)',
    },
  },
  'variety-captions': {
    id: 'variety-captions',
    name: '综艺花字',
    palette: ['#FFE14D', '#FF4D8D', '#35D0FF', '#FF8A3D', '#FFFFFF', '#151515'],
    tokens: {
      bg: '#FFE14D',
      surface: '#FFFFFF',
      ink: '#151515',
      inkSoft: '#3A3A3A',
      line: '#151515',
      accent: '#FF4D8D',
      accent2: '#35D0FF',
      accent3: '#FF8A3D',
      success: '#35D0FF',
      warning: '#FFE14D',
      danger: '#FF4D8D',
      radius: 16,
      borderWidth: 5,
      shadow: '5px 6px 0 #151515',
      fontDisplay: FONT_FAMILY,
      fontBody: FONT_FAMILY,
      fontMono: FONT_MONO,
    },
    stage: {
      text: '#151515',
      background: 'linear-gradient(135deg, #FFF4B8 0%, #FFD4E8 50%, #CFF4FF 100%)',
    },
  },
  'sticker-explainer': {
    id: 'sticker-explainer',
    name: '粗描边贴纸科普',
    palette: ['#E9EEF2', '#334155', '#F8FAFC', '#FF5A36', '#2F6BFF', '#0F172A'],
    tokens: {
      bg: '#E9EEF2',
      surface: '#F8FAFC',
      ink: '#0F172A',
      inkSoft: '#475569',
      line: '#0F172A',
      accent: '#FF5A36',
      accent2: '#2F6BFF',
      accent3: '#FFC93C',
      success: '#2EE6A8',
      warning: '#FFC93C',
      danger: '#FF5A36',
      radius: 18,
      borderWidth: 4,
      shadow: '7px 7px 0 #0F172A',
      fontDisplay: FONT_FAMILY,
      fontBody: FONT_FAMILY,
      fontMono: FONT_MONO,
    },
    stage: {text: '#0F172A', background: '#E9EEF2'},
  },
  'pixel-art': {
    id: 'pixel-art',
    name: '像素风',
    palette: ['#0B1026', '#1D2B53', '#FF004D', '#FFA300', '#FFEC27', '#29ADFF', '#FFF1E8'],
    tokens: {
      bg: '#0B1026',
      surface: '#1D2B53',
      ink: '#FFF1E8',
      inkSoft: '#83769C',
      line: '#FFF1E8',
      accent: '#FF004D',
      accent2: '#29ADFF',
      accent3: '#FFEC27',
      success: '#00E436',
      warning: '#FFA300',
      danger: '#FF004D',
      radius: 0,
      borderWidth: 4,
      shadow: '8px 8px 0 #000000',
      fontDisplay: FONT_MONO,
      fontBody: FONT_MONO,
      fontMono: FONT_MONO,
    },
    stage: {text: '#FFF1E8', background: '#0B1026'},
  },
  hud: {
    id: 'hud',
    name: '赛博 HUD',
    palette: ['#03161B', '#00E5FF', '#FF6A00', '#CFFAFF', '#FF3B30'],
    tokens: {
      bg: '#03161B',
      surface: 'rgba(4,30,36,0.72)',
      ink: '#D9FBFF',
      inkSoft: '#7FCAD6',
      line: '#00E5FF',
      accent: '#00E5FF',
      accent2: '#FF6A00',
      accent3: '#CFFAFF',
      success: '#00E5FF',
      warning: '#FF6A00',
      danger: '#FF3B30',
      radius: 0,
      borderWidth: 1,
      shadow: '0 0 18px rgba(0,229,255,0.35)',
      fontDisplay: FONT_MONO,
      fontBody: FONT_MONO,
      fontMono: FONT_MONO,
    },
    stage: {
      text: '#D9FBFF',
      background:
        'radial-gradient(circle at 70% 30%, #062B32 0%, #03161B 60%, #020D11 100%)',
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
