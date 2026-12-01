import { tileToEmoji } from './tileEmoji';
import { toActualDoraCodesFromIndicators } from './tileDora';
import { formatHandEmojiLine } from './formatHand';
import { ROUND_OUTCOME } from '../constants/game';
import { ROUND_END_LOG } from '../constants/messages';

function scoreChangesLines(scoreChanges) {
  if (!scoreChanges || !Object.keys(scoreChanges).length) return [];
  const changes = Object.entries(scoreChanges)
    .map(([p, v]) => `${p}: ${v >= 0 ? '+' : ''}${v}`)
    .join(' / ');
  return [`${ROUND_END_LOG.scoreChangesPrefix} ${changes}`];
}

function indicatorTilesLineOrEmpty(label, codes) {
  if (!codes?.length) return `${label}: ${ROUND_END_LOG.noneIndicator}`;
  return `${label}: ${codes.map(tileToEmoji).join('')}`;
}

function actualDoraLineOrEmpty(label, indicatorCodes) {
  return indicatorTilesLineOrEmpty(
    label,
    toActualDoraCodesFromIndicators(indicatorCodes ?? []),
  );
}

export function linesFromRoundEnd(data) {
  const out = data?.outcome;
  const lines = [];
  if (out === ROUND_OUTCOME.RYUKYOKU) {
    lines.push(ROUND_END_LOG.ryuukyokuHeader(data.reason));
    if (data.tenpai_players?.length)
      lines.push(ROUND_END_LOG.tenpai(data.tenpai_players));
    if (data.not_tenpai_players?.length)
      lines.push(ROUND_END_LOG.noten(data.not_tenpai_players));
    const rh = data.ryuukyoku_hands;
    if (rh && typeof rh === 'object') {
      for (const name of Object.keys(rh)) {
        const h = rh[name];
        if (!h || typeof h !== 'object') continue;
        const line = formatHandEmojiLine({
          name,
          closeTiles: h.close_tiles,
          openTiles: h.open_tiles,
        });
        if (line) lines.push(line);
      }
    }
    lines.push(...scoreChangesLines(data.score_changes));
    return lines;
  }
  if (out === ROUND_OUTCOME.CHOMBO) {
    lines.push(ROUND_END_LOG.chomboHeader(data.player));
    lines.push(actualDoraLineOrEmpty(ROUND_END_LOG.doraLabel, data.dora));
    lines.push(actualDoraLineOrEmpty(ROUND_END_LOG.kanDoraLabel, data.kan_dora));
    lines.push(...scoreChangesLines(data.score_changes));
    return lines;
  }
  if (out === ROUND_OUTCOME.NAGASHI_MULTI && Array.isArray(data.wins)) {
    lines.push(ROUND_END_LOG.nagashiMultiHeader);
    for (const w of data.wins) {
      if (w?.player) lines.push(`  ${w.player}`);
      lines.push(`  ${actualDoraLineOrEmpty(ROUND_END_LOG.doraLabel, w.dora)}`);
      lines.push(`  ${actualDoraLineOrEmpty(ROUND_END_LOG.kanDoraLabel, w.kan_dora)}`);
      lines.push(`  ${actualDoraLineOrEmpty(ROUND_END_LOG.uraDoraLabel, w.ura_dora)}`);
      lines.push(`  ${actualDoraLineOrEmpty(ROUND_END_LOG.kanUraDoraLabel, w.kan_ura_dora)}`);
    }
    lines.push(...scoreChangesLines(data.score_changes));
    return lines;
  }
  if (out === ROUND_OUTCOME.AGARI || data?.player) {
    const d = data;
    lines.push(ROUND_END_LOG.agariHeader(d.player));
    if (d.yaku?.length) lines.push(ROUND_END_LOG.yaku(d.yaku));
    if (d.han != null) lines.push(ROUND_END_LOG.hanFu(d.han, d.fu));
    const handLine = formatHandEmojiLine({
      closeTiles: d.close_tiles,
      openTiles: d.open_tiles,
    });
    if (handLine) lines.push(handLine);
    lines.push(actualDoraLineOrEmpty(ROUND_END_LOG.doraLabel, d.dora));
    lines.push(actualDoraLineOrEmpty(ROUND_END_LOG.kanDoraLabel, d.kan_dora));
    lines.push(actualDoraLineOrEmpty(ROUND_END_LOG.uraDoraLabel, d.ura_dora));
    lines.push(actualDoraLineOrEmpty(ROUND_END_LOG.kanUraDoraLabel, d.kan_ura_dora));
    lines.push(...scoreChangesLines(d.score_changes));
    return lines;
  }
  lines.push(ROUND_END_LOG.roundEndUnknown(out));
  lines.push(...scoreChangesLines(data.score_changes));
  return lines;
}
