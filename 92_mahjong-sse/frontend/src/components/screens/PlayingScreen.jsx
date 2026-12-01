import { RELATIVE_POSITION_LABELS } from '../../constants/labels';
import { RELATIVE_SEAT } from '../../constants/game';
import {
  TableInfoBoardLeft,
  TableInfoBoardRest,
  TableInfoRyuukyoku,
} from '../TableInfo';
import { PlayerPanel } from '../PlayerPanel';
import { ActionPrompt } from '../ActionPrompt';

export function PlayingScreen({
  display,
  otherPlayersByRelativePosition,
  pendingAction,
  error,
  onActionSubmit,
  actionSending,
}) {
  return (
    <div className="game-area playing-screen">
        {error && <p className="error">{error}</p>}
        <div className="board">
          <div className="board-top">
            <TableInfoBoardLeft display={display} />
            <div className="board-slot board-slot-toimen">
              <PlayerPanel
                variant="other"
                player={otherPlayersByRelativePosition[RELATIVE_SEAT.TOIMEN]}
                position={RELATIVE_POSITION_LABELS[RELATIVE_SEAT.TOIMEN]}
                display={display}
              />
            </div>
            <TableInfoBoardRest display={display} />
            <TableInfoRyuukyoku display={display} />
          </div>
          <div className="board-slot board-slot-kamicha">
            <PlayerPanel
              variant="other"
              player={otherPlayersByRelativePosition[RELATIVE_SEAT.KAMICHA]}
              position={RELATIVE_POSITION_LABELS[RELATIVE_SEAT.KAMICHA]}
              display={display}
            />
          </div>
          <div className="board-slot board-slot-shimocha">
            <PlayerPanel
              variant="other"
              player={otherPlayersByRelativePosition[RELATIVE_SEAT.SHIMOCHA]}
              position={RELATIVE_POSITION_LABELS[RELATIVE_SEAT.SHIMOCHA]}
              display={display}
            />
          </div>
        </div>
        <PlayerPanel variant="me" player={display?.me} display={display} />
        <ActionPrompt
          pendingAction={pendingAction}
          display={display}
          onSubmit={onActionSubmit}
          disabled={actionSending}
        />
    </div>
  );
}
