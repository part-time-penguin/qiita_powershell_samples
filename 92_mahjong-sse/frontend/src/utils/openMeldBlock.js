import { CALL_TYPE } from '../constants/game';
import { MELD_LABELS } from '../constants/messages';

export function calledIndexInMeld(meld, meta) {
  if (!Array.isArray(meld) || !meta || typeof meta !== 'object') return -1;
  const calledTile = meta.called_tile;
  if (typeof calledTile !== 'string' || calledTile.length === 0) return -1;
  return meld.findIndex((code) => code === calledTile);
}

export function buildOpenMeldBlockDescription(meta) {
  if (!meta || typeof meta !== 'object') return '';

  const parts = [];

  const ct = meta.call_type;
  if (typeof ct === 'string' && MELD_LABELS.callType[ct]) {
    parts.push(MELD_LABELS.callType[ct]);
  }

  const from = meta.called_from_user;
  if (typeof from === 'string' && from.length > 0) {
    parts.push(MELD_LABELS.calledFrom(from));
  }

  if (ct === CALL_TYPE.CHI) {
    const pos = meta.called_tile_position;
    if (typeof pos === 'string' && MELD_LABELS.chiPosition[pos]) {
      parts.push(MELD_LABELS.chiPosition[pos]);
    }
  }

  return parts.join(' · ');
}

export function combineTileTitle(tileHover, blockDescription) {
  const t = typeof tileHover === 'string' ? tileHover.trim() : '';
  const b = typeof blockDescription === 'string' ? blockDescription.trim() : '';
  if (!b) return t;
  if (!t) return b;
  return `${t} · ${b}`;
}
