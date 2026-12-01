import tileDisplayMap from '../constants/tileDisplayMap.json';

export function tileToEmoji(code) {
  if (!code || typeof code !== 'string') return '';
  const u = code.toUpperCase();
  const mapped = tileDisplayMap[u];
  if (typeof mapped === 'string' && mapped.length > 0) return mapped;
  return code;
}
