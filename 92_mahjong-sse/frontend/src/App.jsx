import { useState, useCallback, useEffect, useMemo, useRef } from 'react';
import { startGame, postAction } from './api';

import { buildOtherPlayersByRelative } from './utils/seatPosition';
import { linesFromRoundEnd } from './utils/roundEndLines';
import { ERROR_MESSAGES } from './constants/messages';
import { useGameStream } from './hooks/useGameStream';
import { deriveGlobalStatus } from './utils/deriveGlobalStatus';
import { GameEndScreen } from './components/screens/GameEndScreen';
import { PlayingScreen } from './components/screens/PlayingScreen';
import { Log } from './components/Log';
import './App.css';

function App() {
  const [started, setStarted] = useState(false);
  const [streamConnected, setStreamConnected] = useState(false);
  const [streamConnecting, setStreamConnecting] = useState(false);
  const [streamReconnecting, setStreamReconnecting] = useState(false);
  const streamEverConnectedRef = useRef(false);
  const [display, setDisplay] = useState(null);
  const [logMessages, setLogMessages] = useState([]);
  const [pendingAction, setPendingAction] = useState(null);
  const [gameEnd, setGameEnd] = useState(null);
  const [error, setError] = useState(null);
  const [actionSending, setActionSending] = useState(false);

  const addLog = useCallback((message) => {
    setLogMessages((prev) => [...prev, message]);
  }, []);

  useGameStream({
    enabled: started,
    onLog: (message) => {
      addLog(message);
    },
    onDisplay: (data) => {
      setDisplay(data);
    },
    onRoundEnd: (data) => {
      setLogMessages(linesFromRoundEnd(data));
    },
    onGameEnd: (data) => {
      setGameEnd(data);
    },
    onActionEvent: (action) => {
      setPendingAction(action);
    },
    onStreamStart: () => {
      setStreamConnecting(true);
      setStreamReconnecting(false);
      setStreamConnected(false);
    },
    onOpen: () => {
      streamEverConnectedRef.current = true;
      setStreamConnected(true);
      setStreamConnecting(false);
      setStreamReconnecting(false);
    },
    onError: () => {
      setStreamConnected(false);
      if (streamEverConnectedRef.current) {
        setStreamConnecting(false);
        setStreamReconnecting(true);
      } else {
        setStreamConnecting(true);
        setStreamReconnecting(false);
      }
    },
    onClose: () => {
      streamEverConnectedRef.current = false;
      setStreamConnected(false);
      setStreamConnecting(false);
      setStreamReconnecting(false);
    },
  });

  useEffect(() => {
    startGame()
      .then(() => setStarted(true))
      .catch((e) => setError(e.message || ERROR_MESSAGES.createRoomFailed));
  }, []);

  const handleActionSubmit = useCallback(
    async (selectIndex) => {
      if (!pendingAction || actionSending) {
        return;
      }

      const actionSnapshot = pendingAction;
      setPendingAction(null);
      setActionSending(true);
      setError(null);
      try {
        await postAction(actionSnapshot.eventType, selectIndex);
      } catch (e) {
        setError(e.message || ERROR_MESSAGES.actionSendFailed);
        setPendingAction(actionSnapshot);
      } finally {
        setActionSending(false);
      }
    },
    [pendingAction, actionSending],
  );

  const otherPlayersByRelativePosition = buildOtherPlayersByRelative(display);

  const streamActive = started && !gameEnd;

  const logStatus = useMemo(
    () =>
      deriveGlobalStatus({
        streamActive,
        streamConnected,
        streamConnecting,
        streamReconnecting,
        actionSending,
      }),
    [
      streamActive,
      streamConnected,
      streamConnecting,
      streamReconnecting,
      actionSending,
    ],
  );

  if (!started) {
    return error ? <p className="error">{error}</p> : null;
  }

  return (
    <div className="app app-with-log">
      {gameEnd ? (
        <GameEndScreen gameEnd={gameEnd} />
      ) : (
        <PlayingScreen
          display={display}
          otherPlayersByRelativePosition={otherPlayersByRelativePosition}
          pendingAction={pendingAction}
          error={error}
          onActionSubmit={handleActionSubmit}
          actionSending={actionSending}
        />
      )}
      <Log messages={logMessages} status={logStatus} />
    </div>
  );
}

export default App;
