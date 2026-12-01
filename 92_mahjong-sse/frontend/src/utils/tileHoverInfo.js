import { getVisibleCountByCode, remainingTilesForCode } from './visibleTileCounts';
import { doraIndicatorToActualCode } from './tileDora';

function hasCode(code) {
  return typeof code === 'string' && code.length > 0;
}

export function buildDoraSet(display) {
  const out = new Set();
  if (!display || typeof display !== 'object') return out;
  for (const code of display.dora ?? []) {
    if (hasCode(code)) out.add(doraIndicatorToActualCode(code));
  }
  for (const code of display.kan_dora ?? []) {
    if (hasCode(code)) out.add(doraIndicatorToActualCode(code));
  }
  return out;
}

export function buildTileHoverInfo(code, visibleCountByCode, doraSet) {
  if (!hasCode(code)) return '';
  const lines = [`牌: ${code}`];
  if (visibleCountByCode && typeof visibleCountByCode === 'object') {
    lines.push(`残り: ${remainingTilesForCode(visibleCountByCode, code)}`);
  }
  if (doraSet instanceof Set) {
    lines.push(`ドラ: ${doraSet.has(code) ? 'はい' : 'いいえ'}`);
  }
  return lines.join('\n');
}

export function createTileHoverContext(display) {
  const visibleCountByCode = display ? getVisibleCountByCode(display) : null;
  const doraSet = buildDoraSet(display);
  const hoverInfo = (code) => buildTileHoverInfo(code, visibleCountByCode, doraSet);
  return { visibleCountByCode, doraSet, hoverInfo };
}
