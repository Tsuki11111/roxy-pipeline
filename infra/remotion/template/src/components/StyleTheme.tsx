import {createContext, useContext} from 'react';

export interface StyleTheme {
  id: string;
  name: string;
  palette: string[];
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
    stage: {text: '#23201b', background: '#f3eee3'},
  },
  'flat-vector': {
    id: 'flat-vector',
    name: '扁平矢量',
    palette: ['#FFF6E9', '#2B2BFF', '#FF5A4E', '#FFC62B', '#2EE6A8', '#151433'],
    stage: {text: '#151433', background: '#FFF6E9'},
  },
  'line-art': {
    id: 'line-art',
    name: '线条动画',
    palette: ['#0B1320', '#E9D7A5', '#F4EFE2'],
    stage: {text: '#F4EFE2', background: '#0B1320'},
  },
  isometric: {
    id: 'isometric',
    name: '等轴 2.5D',
    palette: ['#CFC7F2', '#B8E6CF', '#FFD3B0', '#BFDDF5', '#33314D'],
    stage: {
      text: '#33314D',
      background: 'linear-gradient(160deg, #F1EEFF 0%, #E6F0FA 48%, #FFF1E6 100%)',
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
  },
  'cel-boil': {
    id: 'cel-boil',
    name: '逐帧手绘·线条沸腾',
    palette: ['#F4ECD8', '#1E1A16', '#E6533C', '#F2C14E', '#3C7A89'],
    stage: {text: '#1E1A16', background: '#F4ECD8'},
  },
  collage: {
    id: 'collage',
    name: '拼贴剪贴',
    palette: ['#E8DEC8', '#1B1815', '#F7F2E7', '#C8412D', '#2C4C7E', '#D9A441'],
    stage: {text: '#1B1815', background: '#E8DEC8'},
  },
  liquid: {
    id: 'liquid',
    name: '液态流动',
    palette: ['#07142F', '#102A66', '#22D3EE', '#3B82F6', '#F472B6', '#E0F2FE'],
    stage: {
      text: '#EAF6FF',
      background: 'linear-gradient(150deg, #07142F 0%, #102A66 55%, #1B1240 100%)',
    },
  },
  morph: {
    id: 'morph',
    name: '形变动画',
    palette: ['#F4F1EA', '#FF6B4A', '#2F6BFF', '#FFC93C', '#3BB273', '#181A2A'],
    stage: {text: '#181A2A', background: '#F4F1EA'},
  },
  bauhaus: {
    id: 'bauhaus',
    name: '几何包豪斯',
    palette: ['#F1E9DA', '#E03C31', '#F2B705', '#1E4FA3', '#111111'],
    stage: {text: '#111111', background: '#F1E9DA'},
  },
  synthwave: {
    id: 'synthwave',
    name: '复古合成波',
    palette: ['#15002E', '#FF2BD6', '#00E5FF', '#FF7A3D', '#FFE45C', '#D8E4FF'],
    stage: {
      text: '#F7E9FF',
      background: 'linear-gradient(180deg, #0D0221 0%, #2A0845 55%, #15002E 100%)',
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
  },
  'variety-captions': {
    id: 'variety-captions',
    name: '综艺花字',
    palette: ['#FFE14D', '#FF4D8D', '#35D0FF', '#FF8A3D', '#FFFFFF', '#151515'],
    stage: {
      text: '#151515',
      background: 'linear-gradient(135deg, #FFF4B8 0%, #FFD4E8 50%, #CFF4FF 100%)',
    },
  },
  'sticker-explainer': {
    id: 'sticker-explainer',
    name: '粗描边贴纸科普',
    palette: ['#E9EEF2', '#334155', '#F8FAFC', '#FF5A36', '#2F6BFF', '#0F172A'],
    stage: {text: '#0F172A', background: '#E9EEF2'},
  },
  'pixel-art': {
    id: 'pixel-art',
    name: '像素风',
    palette: ['#0B1026', '#1D2B53', '#FF004D', '#FFA300', '#FFEC27', '#29ADFF', '#FFF1E8'],
    stage: {text: '#FFF1E8', background: '#0B1026'},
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
