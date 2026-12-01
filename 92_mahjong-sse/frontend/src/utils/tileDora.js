import { WIND_ORDER, DRAGON_ORDER } from '../constants/tiles';

function normalizeCode(code) {
  if (!code || typeof code !== 'string') return '';
  return code.trim().toUpperCase();
}

export function doraIndicatorToActualCode(code) {
  const u = normalizeCode(code);
  if (!u) return '';

  const m = u.match(/^([MPS])([1-9])$/);
  if (m) {
    const suit = m[1];
    const n = parseInt(m[2], 10);
    const next = n === 9 ? 1 : n + 1;
    return `${suit}${next}`;
  }

  const wi = WIND_ORDER.indexOf(u);
  if (wi >= 0) {
    return WIND_ORDER[(wi + 1) % 4];
  }

  const di = DRAGON_ORDER.indexOf(u);
  if (di >= 0) {
    return DRAGON_ORDER[(di + 1) % 3];
  }

  return u;
}

export function toActualDoraCodesFromIndicators(indicators) {
  if (!Array.isArray(indicators)) return [];
  const out = [];
  for (const c of indicators) {
    if (typeof c === 'string' && c.length > 0) {
      out.push(doraIndicatorToActualCode(c));
    }
  }
  return out;
}
