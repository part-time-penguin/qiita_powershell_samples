import { useEffect, useRef } from 'react';
import { streamUrl } from '../api';

import { parseSseData } from '../utils/sse';
import { GAME_SSE, ACTION_EVENTS } from '../constants/api';

export function useGameStream({
  enabled,
  onLog,
  onDisplay,
  onRoundEnd,
  onGameEnd,
  onActionEvent,
  onStreamStart,
  onOpen,
  onError,
  onClose,
}) {
  const onLogRef = useRef(onLog);
  const onDisplayRef = useRef(onDisplay);
  const onRoundEndRef = useRef(onRoundEnd);
  const onGameEndRef = useRef(onGameEnd);
  const onActionEventRef = useRef(onActionEvent);
  const onStreamStartRef = useRef(onStreamStart);
  const onOpenRef = useRef(onOpen);
  const onErrorRef = useRef(onError);
  const onCloseRef = useRef(onClose);

  onLogRef.current = onLog;
  onDisplayRef.current = onDisplay;
  onRoundEndRef.current = onRoundEnd;
  onGameEndRef.current = onGameEnd;
  onActionEventRef.current = onActionEvent;
  onStreamStartRef.current = onStreamStart;
  onOpenRef.current = onOpen;
  onErrorRef.current = onError;
  onCloseRef.current = onClose;

  useEffect(() => {
    if (!enabled) return undefined;

    const es = new EventSource(streamUrl());
    onStreamStartRef.current?.();

    es.onopen = () => {
      onOpenRef.current?.();
    };
    es.onerror = (ev) => {
      onErrorRef.current?.(ev);
    };

    const handleEvent = (e) => {
      const data = parseSseData(e);
      if (!data) {
        console.warn('[MJ] SSE parse error', e.type, e.data);
        return;
      }
      switch (e.type) {
        case GAME_SSE.log:
          if (data.message) onLogRef.current?.(data.message);
          break;
        case GAME_SSE.display:

          onDisplayRef.current?.(data);
          break;
        case GAME_SSE.roundEnd:

          onRoundEndRef.current?.(data);
          break;
        case GAME_SSE.gameEnd:

          onGameEndRef.current?.(data);
          es.close();
          onCloseRef.current?.();
          break;
        default:
          if (ACTION_EVENTS.includes(e.type)) {
            onActionEventRef.current?.({ eventType: e.type, data });
          }
          break;
      }
    };

    es.addEventListener(GAME_SSE.log, handleEvent);
    es.addEventListener(GAME_SSE.display, handleEvent);
    es.addEventListener(GAME_SSE.roundEnd, handleEvent);
    es.addEventListener(GAME_SSE.gameEnd, handleEvent);
    ACTION_EVENTS.forEach((ev) => es.addEventListener(ev, handleEvent));

    return () => {
      es.close();
      onCloseRef.current?.();
    };
  }, [enabled]);
}
