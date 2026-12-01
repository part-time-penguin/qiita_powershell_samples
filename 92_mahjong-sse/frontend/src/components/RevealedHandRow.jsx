import { Tile } from './Tile';
import { OpenMeldBlock } from './OpenMeldBlock';

export function RevealedHandRow({ name, hand, hoverInfo }) {
  if (!hand || typeof hand !== 'object') return null;
  const close = hand.close_tiles;
  const openRows = hand.open_tiles;
  const openMeta = hand.open_tiles_meta;
  const hasClose = Array.isArray(close) && close.length > 0;
  if (!hasClose) return null;

  return (
    <div className="ryuukyoku-hand-row">
      <span className="ryuukyoku-hand-name">{name}: </span>
      {close.map((c, i) => (
        <Tile key={`${name}-c-${i}`} code={c} title={hoverInfo(c)} />
      ))}
      {Array.isArray(openRows) && openRows.some((m) => m?.length) && (
        <>
          {' '}
          副露:{' '}
          {openRows.map((meld, mi) => (
            <OpenMeldBlock
              key={`${name}-o-${mi}`}
              meldIndex={mi}
              meld={meld}
              meta={openMeta?.[mi]}
              hoverInfo={hoverInfo}
            />
          ))}
        </>
      )}
    </div>
  );
}
