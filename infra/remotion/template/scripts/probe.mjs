import {bundle} from '@remotion/bundler';
import {getCompositions, openBrowser, renderStill} from '@remotion/renderer';

const WIDTH = 1920;
const HEIGHT = 1080;

const parseFrames = (argv) => {
  const index = argv.indexOf('--frames');
  const raw = index >= 0 ? argv[index + 1] : '';
  const fractions = (raw || '0.92')
    .split(',')
    .map((item) => Number.parseFloat(item.trim()))
    .filter((value) => Number.isFinite(value) && value > 0 && value < 1);
  return fractions.length ? fractions : [0.92];
};

const analyzeFn = () => {
  const W = 1920;
  const H = 1080;
  const stage = document.querySelector('[data-roxy-stage]');
  const root = stage || document.body;
  const sr = root.getBoundingClientRect();
  const sx = W / (sr.width || W);
  const sy = H / (sr.height || H);
  const norm = (r) => ({
    x: (r.left - sr.left) * sx,
    y: (r.top - sr.top) * sy,
    w: r.width * sx,
    h: r.height * sy,
  });
  const EXCLUDE = '[data-roxy-backdrop],[data-roxy-character],[data-roxy-subtitle]';
  const skippedTags = new Set([
    'STYLE',
    'SCRIPT',
    'NOSCRIPT',
    'DEFS',
    'LINEARGRADIENT',
    'RADIALGRADIENT',
    'STOP',
    'CLIPPATH',
    'MASK',
    'PATTERN',
    'FILTER',
    'TITLE',
    'DESC',
    'BR',
    'SVG',
    'G',
    'SYMBOL',
  ]);
  const svgShapes = new Set([
    'PATH',
    'RECT',
    'CIRCLE',
    'ELLIPSE',
    'POLYGON',
    'POLYLINE',
    'LINE',
    'USE',
  ]);

  const opacityOf = (el) => {
    let value = 1;
    let node = el;
    while (node && node.nodeType === 1) {
      const cs = getComputedStyle(node);
      if (cs.display === 'none' || cs.visibility === 'hidden') return 0;
      const own = Number.parseFloat(cs.opacity || '1');
      if (Number.isFinite(own)) value *= own;
      if (node === root) break;
      node = node.parentElement;
    }
    return value;
  };

  const alphaOf = (color) => {
    if (!color || color === 'transparent') return 0;
    const match = color.match(/rgba?\(([^)]+)\)/i);
    if (!match) return 1;
    const parts = match[1].split(',').map((part) => Number.parseFloat(part.trim()));
    return parts.length >= 4 ? parts[3] : 1;
  };

  const textBoxes = [];
  let ownerSeq = 0;
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  let node = walker.nextNode();
  while (node) {
    const parent = node.parentElement;
    const raw = (node.textContent || '').replace(/\s+/g, ' ').trim();
    if (parent && raw && !parent.closest(EXCLUDE)) {
      const tag = parent.tagName;
      if (!['SCRIPT', 'STYLE', 'NOSCRIPT', 'TITLE', 'DESC'].includes(tag)) {
        const op = opacityOf(parent);
        if (op > 0.08) {
          const cs = getComputedStyle(parent);
          const fontSize = Number.parseFloat(cs.fontSize || '0');
          const family = cs.fontFamily || '';
          const range = document.createRange();
          range.selectNodeContents(node);
          const rects = range.getClientRects();
          const owner = ++ownerSeq;
          for (const r of rects) {
            if (r.width <= 2 || r.height <= 2) continue;
            const box = norm(r);
            if (box.w <= 2 || box.h <= 2) continue;
            textBoxes.push({
              owner,
              text: raw.slice(0, 24),
              ...box,
              fontSize,
              fontFamily: family,
            });
          }
        }
      }
    }
    node = walker.nextNode();
  }

  const contentBoxes = [];
  const all = root.querySelectorAll('*');
  for (const el of all) {
    if (el === root) continue;
    if (el.closest(EXCLUDE)) continue;
    const tag = el.tagName;
    if (skippedTags.has(tag)) continue;
    if (tag === 'TEXT' || tag === 'TSPAN') continue;
    const op = opacityOf(el);
    if (op <= 0.08) continue;
    const rect = el.getBoundingClientRect();
    if (rect.width <= 1 || rect.height <= 1) continue;
    const box = norm(rect);
    if (box.w < 6 || box.h < 6) continue;
    if (box.w * box.h > W * 0.82 * H) continue;
    const cs = getComputedStyle(el);
    let painted = false;
    if (svgShapes.has(tag)) {
      const fillAlpha = cs.fill === 'none' ? 0 : alphaOf(cs.fill);
      const strokeAlpha = cs.stroke === 'none' ? 0 : alphaOf(cs.stroke);
      const strokeWidth = Number.parseFloat(cs.strokeWidth || '0');
      painted = fillAlpha > 0.05 || (strokeAlpha > 0.05 && strokeWidth > 0);
    } else if (tag === 'IMG' || tag === 'IMAGE' || tag === 'CANVAS') {
      painted = true;
    } else {
      const bgAlpha = alphaOf(cs.backgroundColor);
      const bgImage = cs.backgroundImage && cs.backgroundImage !== 'none';
      const hasBorder = ['Top', 'Right', 'Bottom', 'Left'].some((side) => {
        const width = Number.parseFloat(cs[`border${side}Width`] || '0');
        const style = cs[`border${side}Style`];
        return width > 0 && style !== 'none' && style !== 'hidden';
      });
      painted = bgAlpha > 0.05 || bgImage || hasBorder;
    }
    if (!painted) continue;
    const marker =
      el.getAttribute('data-motif') ||
      el.getAttribute('data-entity') ||
      (el.hasAttribute('data-roxy-panel') ? 'panel' : '') ||
      (el.hasAttribute('data-roxy-icon') ? 'icon' : '') ||
      (el.hasAttribute('data-roxy-tag') ? 'tag' : '');
    const ownText = Array.from(el.childNodes)
      .filter((child) => child.nodeType === 3)
      .map((child) => child.textContent.trim())
      .join(' ')
      .slice(0, 14);
    const label = marker
      ? `${tag.toLowerCase()}[${marker}]`
      : ownText
        ? `${tag.toLowerCase()}“${ownText}”`
        : tag.toLowerCase();
    contentBoxes.push({...box, label});
  }

  let charBox = null;
  const charEl = root.querySelector('[data-roxy-character]');
  if (charEl) {
    const r = charEl.getBoundingClientRect();
    if (r.width > 1 && r.height > 1) charBox = norm(r);
  }

  const issues = [];
  const push = (message) => {
    if (!issues.includes(message)) issues.push(message);
  };
  const fmt = (box) =>
    `(${Math.round(box.x)},${Math.round(box.y)} ${Math.round(box.w)}x${Math.round(box.h)})`;

  for (const text of textBoxes) {
    const snippet = `「${text.text}」`;
    if (
      text.x < -4 ||
      text.y < -4 ||
      text.x + text.w > W + 4 ||
      text.y + text.h > H + 4
    ) {
      push(`文字超出画面 ${snippet} ${fmt(text)}`);
    }
    if (text.y + text.h > 944) {
      push(`文字进入底部字幕区 ${snippet} ${fmt(text)}`);
    }
    if (text.fontSize > 0 && text.fontSize < 18) {
      push(`字号过小 ${Math.round(text.fontSize)}px ${snippet}`);
    }
    const family = text.fontFamily || '';
    const allowed =
      family.includes('Noto Sans CJK SC') ||
      family.includes('Noto Serif CJK SC') ||
      family.includes('Noto Sans Mono CJK SC') ||
      family.includes('Noto Sans Mono');
    if (!allowed) {
      push(`字体不合规 ${snippet} fontFamily=${family.slice(0, 48)}`);
    }
    if (charBox) {
      const ox = Math.min(text.x + text.w, charBox.x + charBox.w) - Math.max(text.x, charBox.x);
      const oy = Math.min(text.y + text.h, charBox.y + charBox.h) - Math.max(text.y, charBox.y);
      if (ox > 8 && oy > 8) {
        push(`文字与角色重叠 ${snippet} ${fmt(text)} 与角色 ${fmt(charBox)}`);
      }
    }
  }

  for (let i = 0; i < textBoxes.length; i += 1) {
    const a = textBoxes[i];
    for (let j = i + 1; j < textBoxes.length; j += 1) {
      const b = textBoxes[j];
      if (a.owner === b.owner) continue;
      const ox = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x);
      const oy = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
      if (ox > 6 && oy > 6) {
        const overlap = ox * oy;
        const smaller = Math.min(a.w * a.h, b.w * b.h);
        if (overlap / Math.max(1, smaller) > 0.22) {
          push(
            `文字重叠 「${a.text}」与「${b.text}」 ${fmt(a)} / ${fmt(b)}`,
          );
        }
      }
    }
  }

  for (const box of contentBoxes) {
    if (
      box.x < -12 ||
      box.y < -12 ||
      box.x + box.w > W + 12 ||
      box.y + box.h > H + 12
    ) {
      push(`内容超出画面 ${box.label} ${fmt(box)}`);
    }
    if (box.y + box.h > 950) {
      push(`内容进入底部字幕区 ${box.label} ${fmt(box)}`);
    }
    if (charBox) {
      const ox = Math.min(box.x + box.w, charBox.x + charBox.w) - Math.max(box.x, charBox.x);
      const oy = Math.min(box.y + box.h, charBox.y + charBox.h) - Math.max(box.y, charBox.y);
      if (ox > 10 && oy > 10) {
        push(`图形与角色重叠 ${box.label} ${fmt(box)} 与角色 ${fmt(charBox)}`);
      }
    }
  }

  const textOwners = new Set(textBoxes.map((item) => item.owner)).size;
  const elementCount = contentBoxes.length + textOwners;
  if (elementCount < 4) {
    push(`画面内容元素过少（${elementCount} 个，至少需要 4 个图形/文本块）`);
  }
  const boxes = [...textBoxes, ...contentBoxes];
  if (boxes.length === 0) {
    push('画面没有可见内容');
  } else {
    let minX = Infinity;
    let minY = Infinity;
    let maxX = -Infinity;
    let maxY = -Infinity;
    for (const box of boxes) {
      minX = Math.min(minX, box.x);
      minY = Math.min(minY, box.y);
      maxX = Math.max(maxX, box.x + box.w);
      maxY = Math.max(maxY, box.y + box.h);
    }
    const spanW = maxX - minX;
    const spanH = maxY - minY;
    if (spanW < 420 || spanH < 220) {
      push(
        `主体内容占位过小（${Math.round(spanW)}x${Math.round(spanH)}，至少 420x220），画面容易大片留白`,
      );
    }
  }

  return {
    issues: issues.slice(0, 10),
    metrics: {
      textBoxes: textBoxes.length,
      contentBoxes: contentBoxes.length,
      elementCount,
    },
  };
};

async function main() {
  const argv = process.argv.slice(2);
  const fractions = parseFrames(argv);
  const verbose = argv.includes('--verbose');
  let browser = null;
  try {
    const serveUrl = await bundle({
      entryPoint: '/app/src/index.ts',
      publicDir: '/app/public',
      outDir: '/tmp/probe-bundle',
      onProgress: () => {},
    });
    const compositions = await getCompositions(serveUrl, {logLevel: 'error'});
    if (!compositions.length) {
      console.error('[probe] error: no compositions found');
      process.exitCode = 1;
      return;
    }
    browser = await openBrowser('chrome', {logLevel: 'error'});
    const captured = [];
    const originalNewPage = browser.newPage.bind(browser);
    let pageSeq = 0;
    const proxy = new Proxy(browser, {
      get(target, prop) {
        if (prop === 'newPage') {
          return async (options) => {
            const page = await originalNewPage(options);
            const originalClose = page.close.bind(page);
            page.__roxyClose = originalClose;
            page.close = async () => {};
            captured.push(page);
            return page;
          };
        }
        const value = target[prop];
        return typeof value === 'function' ? value.bind(target) : value;
      },
    });

    const sorted = [...compositions].sort((a, b) => a.id.localeCompare(b.id));
    let totalIssues = 0;
    for (const comp of sorted) {
      const shotLabel = comp.id.replace(/-/g, '_').toLowerCase();
      const frames = Array.from(
        new Set(
          fractions.map((fraction) =>
            Math.max(0, Math.min(comp.durationInFrames - 1, Math.round(fraction * (comp.durationInFrames - 1)))),
          ),
        ),
      );
      const perFrame = [];
      for (let frameIndex = 0; frameIndex < frames.length; frameIndex += 1) {
        const frame = frames[frameIndex];
        const before = captured.length;
        await renderStill({
          composition: comp,
          serveUrl,
          frame,
          output: `/tmp/probe-${pageSeq}-${frameIndex}.jpg`,
          imageFormat: 'jpeg',
          jpegQuality: 40,
          scale: 0.5,
          puppeteerInstance: proxy,
          logLevel: 'error',
        });
        pageSeq += 1;
        const page = captured[captured.length - 1];
        if (!page || captured.length <= before) {
          console.error(`[probe] ${shotLabel} frame=${frame}: 无法获取渲染页面进行 DOM 检查`);
          process.exitCode = 1;
          return;
        }
        try {
          await page.evaluate(
            () =>
              new Promise((resolve) => {
                requestAnimationFrame(() => requestAnimationFrame(resolve));
              }),
          );
          const result = await page.evaluate(analyzeFn);
          perFrame.push({
            frame,
            fraction: Number((frame / Math.max(1, comp.durationInFrames - 1)).toFixed(2)),
            issues: result.issues,
            metrics: result.metrics,
          });
          if (verbose) {
            console.log(`[probe] ${shotLabel} metrics ${JSON.stringify(result.metrics)}`);
          }
        } finally {
          const close = page.__roxyClose;
          try {
            if (close) await close({silent: true});
          } catch {
            // ignore page close errors
          }
          const index = captured.indexOf(page);
          if (index >= 0) captured.splice(index, 1);
        }
      }
      const merged = new Map();
      for (const item of perFrame) {
        for (const issue of item.issues) {
          if (!merged.has(issue)) merged.set(issue, item.fraction);
        }
      }
      for (const [issue, fraction] of merged) {
        console.error(`[probe] ${shotLabel} frame=${fraction}: ${issue}`);
        totalIssues += 1;
      }
    }
    if (totalIssues > 0) {
      console.error(`PROBE_FAILED count=${totalIssues}`);
      process.exitCode = 1;
    } else {
      console.log(`PROBE_OK compositions=${sorted.length} frames=${fractions.join(',')}`);
    }
  } catch (error) {
    console.error(`[probe] error: ${error && error.stack ? error.stack : String(error)}`);
    process.exitCode = 1;
  } finally {
    if (browser) {
      try {
        await browser.close({silent: true});
      } catch {
        // ignore browser close errors
      }
    }
  }
}

await main();
