import { Tile } from './Tile';
import { toActualDoraCodesFromIndicators } from '../utils/tileDora';
import { useTileHoverInfo } from '../hooks/useTileHoverInfo';
import { RevealedHandRow } from './RevealedHandRow';
import { WIND_LABEL } from '../constants/tiles';
import { TABLE_INFO_COPY } from '../constants/messages';

function useTableInfoContext(display) {
  const { hoverInfo } = useTileHoverInfo(display);

  if (!display) return null;

  const {
    rest,
    dora,
    kan_dora,
    ura_dora,
    kan_ura_dora,
    wind,
    current_round,
    honba,
    riichi_deposit,
    ryuukyoku_hands: ryuuHands,
  } = display;

  const kyokuInWind =
    current_round > 0 ? ((current_round - 1) % 4) + 1 : 0;

  return {
    hoverInfo,
    rest,
    uraDoraActual: toActualDoraCodesFromIndicators(ura_dora ?? []),
    kanUraDoraActual: toActualDoraCodesFromIndicators(kan_ura_dora ?? []),
    wind,
    kyokuInWind,
    honba,
    riichi_deposit,
    ryuuHands,
    doraActual: toActualDoraCodesFromIndicators(dora ?? []),
    kanDoraActual: toActualDoraCodesFromIndicators(kan_dora ?? []),
  };
}

export function TableInfoBoardLeft({ display }) {
  const ctx = useTableInfoContext(display);
  if (!ctx) return null;

  const {
    hoverInfo,
    wind,
    kyokuInWind,
    honba,
    riichi_deposit,
    doraActual,
    kanDoraActual,
    uraDoraActual,
    kanUraDoraActual,
  } = ctx;

  return (
    <div className="table-info-left">
      <div className="table-info-field">
        {TABLE_INFO_COPY.fieldWind} {WIND_LABEL[wind] ?? wind} / {TABLE_INFO_COPY.round}{' '}
        {kyokuInWind} / {TABLE_INFO_COPY.honba} {honba}
        {riichi_deposit > 0 && ` / ${TABLE_INFO_COPY.deposit} ${riichi_deposit}`}
      </div>
      <div className="table-info-dora">
        {TABLE_INFO_COPY.doraActual}{' '}
        {doraActual.length
          ? doraActual.map((c, i) => <Tile key={`dora-${i}`} code={c} title={hoverInfo(c)} />)
          : '-'}
        {kanDoraActual.length > 0 && (
          <>
            {' '}
            {TABLE_INFO_COPY.kanDoraActual}{' '}
            {kanDoraActual.map((c, i) => (
              <Tile key={`kan-${i}`} code={c} title={hoverInfo(c)} />
            ))}
          </>
        )}
        {uraDoraActual.length > 0 && (
          <>
            {' '}
            {TABLE_INFO_COPY.uraDora}{' '}
            {uraDoraActual.map((c, i) => (
              <Tile key={`ura-${i}`} code={c} title={hoverInfo(c)} />
            ))}
          </>
        )}
        {kanUraDoraActual.length > 0 && (
          <>
            {' '}
            {TABLE_INFO_COPY.kanUraDora}{' '}
            {kanUraDoraActual.map((c, i) => (
              <Tile key={`kanura-${i}`} code={c} title={hoverInfo(c)} />
            ))}
          </>
        )}
      </div>
    </div>
  );
}

export function TableInfoBoardRest({ display }) {
  const ctx = useTableInfoContext(display);
  if (!ctx) return null;

  const { rest } = ctx;

  return (
    <div className="table-info-rest">
      {TABLE_INFO_COPY.restTiles} {rest} {TABLE_INFO_COPY.restSuffix}
    </div>
  );
}

export function TableInfoRyuukyoku({ display }) {
  const ctx = useTableInfoContext(display);
  if (!ctx) return null;

  const { hoverInfo, ryuuHands } = ctx;

  if (!ryuuHands || typeof ryuuHands !== 'object' || Object.keys(ryuuHands).length === 0) {
    return null;
  }

  return (
    <div className="table-info-ryuukyoku ryuukyoku-reveal-hands">
      {TABLE_INFO_COPY.ryuukyokuHands}{' '}
      {Object.entries(ryuuHands).map(([name, h]) => (
        <RevealedHandRow key={name} name={name} hand={h} hoverInfo={hoverInfo} />
      ))}
    </div>
  );
}
