import { TILES_PER_KIND } from '../constants/tiles';

function pushStringCodes(counts, arr) {
  if (!Array.isArray(arr)) return;
  for (const c of arr) {
    if (typeof c !== 'string' || c.length === 0) continue;
    counts[c] = (counts[c] ?? 0) + 1;
  }
}

function pushOpenTiles(counts, openTiles) {
  if (!Array.isArray(openTiles)) return;
  for (const group of openTiles) {
    pushStringCodes(counts, group);
  }
}

function applyOpenTilesMetaAdjustment(counts, openTilesMeta) {
  if (!Array.isArray(openTilesMeta)) return;
  for (const meta of openTilesMeta) {
    if (!meta || typeof meta !== 'object') continue;
    const calledTile = meta.called_tile;
    if (typeof calledTile !== 'string' || calledTile.length === 0) continue;
    if ((counts[calledTile] ?? 0) > 0) {
      counts[calledTile] -= 1;
      if (counts[calledTile] <= 0) delete counts[calledTile];
    }
  }
}

export function getVisibleCountByCode(display) {
  const counts = {};
  if (!display || typeof display !== 'object') {
    return {};
  }

  const me = display.me;
  if (me && typeof me === 'object') {
    pushStringCodes(counts, me.close_tiles);
    if (typeof me.take_tsumo === 'string' && me.take_tsumo.length > 0) {
      counts[me.take_tsumo] = (counts[me.take_tsumo] ?? 0) + 1;
    }
    pushStringCodes(counts, me.kawa);
    pushOpenTiles(counts, me.open_tiles);
    applyOpenTilesMetaAdjustment(counts, me.open_tiles_meta);
  }

  for (const u of display.users ?? []) {
    if (!u || typeof u !== 'object') continue;
    pushStringCodes(counts, u.kawa);
    pushOpenTiles(counts, u.open_tiles);
    applyOpenTilesMetaAdjustment(counts, u.open_tiles_meta);
  }

  pushStringCodes(counts, display.dora);
  pushStringCodes(counts, display.kan_dora);
  pushStringCodes(counts, display.ura_dora);
  pushStringCodes(counts, display.kan_ura_dora);
  return counts;
}

export function remainingTilesForCode(visibleCountByCode, code) {
  const n = visibleCountByCode[code] ?? 0;
  return Math.max(0, TILES_PER_KIND - n);
}
