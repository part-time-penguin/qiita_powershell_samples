import { useMemo } from 'react';
import { createTileHoverContext } from '../utils/tileHoverInfo';

export function useTileHoverInfo(display) {
  return useMemo(() => createTileHoverContext(display), [display]);
}
