import { Tile } from './Tile';
import { remainingTilesForCode } from '../utils/visibleTileCounts';
import { useTileHoverInfo } from '../hooks/useTileHoverInfo';
import { GAME_SSE } from '../constants/api';
import { CONFIRM_KIND, PATTERN_CHOICE } from '../constants/game';
import {
  ACTION_EVENT_LABELS,
  CONFIRM_LABELS,
  ACTION_PROMPT_COPY,
} from '../constants/messages';

export function ActionPrompt({ pendingAction, display, onSubmit, disabled }) {
  const { visibleCountByCode: visibleByCode, hoverInfo } = useTileHoverInfo(display);

  if (!pendingAction) return null;
  const { eventType, data } = pendingAction;

  const noteLabel = (note, kind) => {
    if (note == null) return null;
    if (typeof note === 'string' || typeof note === 'number' || typeof note === 'boolean') {
      return String(note);
    }
    return null;
  };

  const noteTiles = (note, kind) => {
    if (kind !== CONFIRM_KIND.REACH) return [];
    if (!Array.isArray(note?.agari_tiles)) return [];
    return note.agari_tiles;
  };

  if (eventType === GAME_SSE.selectDropTile) {
    const tiles = data?.tiles ?? [];
    const takeTile = data?.take_tile ?? null;
    const displayTiles = takeTile ? [...tiles, takeTile] : tiles;
    return (
      <div className="action-prompt">
        <p>{ACTION_EVENT_LABELS[eventType]}</p>
        <div className="tile-choices">
          {displayTiles.map((code, i) => (
            <button
              key={i}
              type="button"
              className="tile-btn"
              onClick={() => onSubmit(i)}
              disabled={disabled}
            >
              <span className="tile-btn-stack">
                <Tile code={code} title={hoverInfo(code)} />
                {visibleByCode ? (
                  <span className="tile-remaining">
                    残{remainingTilesForCode(visibleByCode, code)}
                  </span>
                ) : null}
              </span>
            </button>
          ))}
        </div>
      </div>
    );
  }

  if (eventType === GAME_SSE.requestConfirm) {
    const kind = data?.kind ?? '';
    const title =
      data?.prompt_title ??
      CONFIRM_LABELS[kind] ??
      ACTION_EVENT_LABELS[GAME_SSE.requestConfirm];
    return (
      <div className="action-prompt">
        <p>{title}</p>
        <div className="yes-no">
          <button type="button" onClick={() => onSubmit(0)} disabled={disabled}>
            {ACTION_PROMPT_COPY.confirmNo}
          </button>
          <button type="button" onClick={() => onSubmit(1)} disabled={disabled}>
            {ACTION_PROMPT_COPY.confirmYes}
          </button>
        </div>
      </div>
    );
  }

  if (eventType === GAME_SSE.requestPatternChoice) {
    const title =
      data?.prompt_title ?? ACTION_EVENT_LABELS[GAME_SSE.requestPatternChoice];
    const kind = data?.kind ?? '';
    const choices = data?.choices ?? [];
    return (
      <div className="action-prompt">
        <p>{title}</p>
        <div className="pattern-choices">
          {choices.map((choice, i) => {
            const meld = choice?.tiles ?? [];
            const typeStr = choice?.type ?? '';
            const label = choice?.label ?? typeStr;
            const choiceNote = choice?.notes ?? null;
            const labelNote = noteLabel(choiceNote, kind);
            const waits = noteTiles(choiceNote, kind);
            return (
              <button
                key={i}
                type="button"
                className="pattern-btn"
                onClick={() => onSubmit(i)}
                disabled={disabled}
                title={label}
              >
                {typeStr && typeStr !== PATTERN_CHOICE.SKIP ? (
                  <span className="pattern-type-label">{typeStr}</span>
                ) : null}
                {meld.length > 0 ? (
                  meld.map((c, j) => <Tile key={j} code={c} title={hoverInfo(c)} />)
                ) : (
                  <span>{label}</span>
                )}
                {labelNote ? <span className="pattern-note">{labelNote}</span> : null}
                {waits.length > 0 ? (
                  <span className="pattern-note pattern-note-tiles">
                    <span>{ACTION_PROMPT_COPY.waitLabel}</span>
                    {waits.map((code, j) => (
                      <span key={`${i}-${j}-${code}`} className="pattern-note-tile-stack">
                        <Tile
                          code={code}
                          className="pattern-note-tile"
                          title={hoverInfo(code)}
                        />
                        {visibleByCode ? (
                          <span className="tile-remaining">
                            残{remainingTilesForCode(visibleByCode, code)}
                          </span>
                        ) : null}
                      </span>
                    ))}
                  </span>
                ) : null}
              </button>
            );
          })}
          {kind !== PATTERN_CHOICE.REACH ? (
            <button type="button" onClick={() => onSubmit(-1)} disabled={disabled}>
              {ACTION_PROMPT_COPY.skip}
            </button>
          ) : null}
        </div>
      </div>
    );
  }

  return (
    <div className="action-prompt">
      <p>{ACTION_PROMPT_COPY.selectActionFallback(eventType)}</p>
    </div>
  );
}
