import { tileToEmoji } from './tileEmoji';

export function formatHandEmojiLine({ name, closeTiles, openTiles }) {
  if (!Array.isArray(closeTiles) || closeTiles.length === 0) return null;
  const hand = closeTiles.map(tileToEmoji).join('');
  const melds = Array.isArray(openTiles)
    ? openTiles.map((m) => m.map(tileToEmoji).join('')).join(' ')
    : '';
  const body = `${hand}${melds ? `  副露: ${melds}` : ''}`;
  if (name) return `${name} 手牌: ${body}`;
  return `手牌: ${body}`;
}
