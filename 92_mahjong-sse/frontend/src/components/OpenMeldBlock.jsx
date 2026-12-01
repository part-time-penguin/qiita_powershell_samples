import { Tile } from './Tile';
import {
  buildOpenMeldBlockDescription,
  calledIndexInMeld,
  combineTileTitle,
} from '../utils/openMeldBlock';

export function OpenMeldBlock({ meld, meta, hoverInfo, meldIndex }) {
  const blockDescription = buildOpenMeldBlockDescription(meta);
  const calledIdx = calledIndexInMeld(meld, meta);
  const ariaLabel = blockDescription || undefined;

  return (
    <span className="meld" aria-label={ariaLabel}>
      {meld.map((c, j) => (
        <Tile
          key={`meld-${meldIndex}-${j}`}
          code={c}
          title={combineTileTitle(hoverInfo(c), blockDescription)}
          className={calledIdx === j ? 'tile-highlight-called' : ''}
        />
      ))}
    </span>
  );
}
