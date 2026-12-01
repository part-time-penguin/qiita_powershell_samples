import { Tile } from './Tile';
import { OpenMeldBlock } from './OpenMeldBlock';
import { WIND_LABEL } from '../constants/tiles';
import { useTileHoverInfo } from '../hooks/useTileHoverInfo';

export function PlayerPanel({ variant, player, display, position }) {
  const { hoverInfo } = useTileHoverInfo(display);

  if (!player) return null;

  const {
    user_id,
    close_tiles,
    close_tiles_count,
    take_tsumo,
    open_tiles,
    open_tiles_meta,
    kawa,
    score,
    is_riichi,
    riichi_meta,
    active,
    seat,
  } = player;

  const isMe = variant === 'me';
  const sectionClass = isMe
    ? 'me'
    : `other-player${active ? ' active' : ''}`;

  return (
    <section className={sectionClass}>
      <div className="player-header">
        {!isMe && position && <span className="position">{position}</span>}
        <strong>{user_id}</strong>
        {seat && <span className="seat">（{WIND_LABEL[seat] ?? seat}）</span>}
        {is_riichi && <span className="riichi">リーチ</span>}
        {' '}点数: {score}
        {!isMe && <> 手牌: {close_tiles_count}枚</>}
      </div>
      <div className="open-tiles">
        副露:{' '}
        {open_tiles?.map((meld, i) => (
          <OpenMeldBlock
            key={i}
            meldIndex={i}
            meld={meld}
            meta={open_tiles_meta?.[i]}
            hoverInfo={hoverInfo}
          />
        ))}
      </div>
      <div className="kawa">
        河:{' '}
        {kawa?.map((c, i) => (
          <Tile
            key={`${c}-${i}`}
            code={c}
            title={hoverInfo(c)}
            className={riichi_meta?.kawa_index === i ? 'tile-highlight-riichi' : ''}
          />
        ))}
      </div>
      {isMe && (
        <div className="hand">
          手牌:{' '}
          <span className="hand-tiles">
            {close_tiles?.map((c, i) => (
              <Tile key={`${c}-${i}`} code={c} title={hoverInfo(c)} />
            ))}
          </span>
          {take_tsumo ? (
            <span className="hand-tsumo" aria-label="ツモ">
              <span className="tsumo-gap" />
              <Tile code={take_tsumo} title={hoverInfo(take_tsumo)} />
            </span>
          ) : null}
        </div>
      )}
    </section>
  );
}
