import { LOG_STATUS_COPY } from '../constants/messages';

export function deriveGlobalStatus({
  streamActive,
  streamConnected,
  streamConnecting,
  streamReconnecting,
  actionSending,
}) {
  if (streamActive) {
    if (!streamConnected && !streamConnecting && !streamReconnecting) {
      return { message: LOG_STATUS_COPY.disconnected, variant: 'disconnected' };
    }
    if (streamConnecting && !streamConnected) {
      return { message: LOG_STATUS_COPY.connecting, variant: 'connecting' };
    }
    if (streamReconnecting && !streamConnected) {
      return { message: LOG_STATUS_COPY.reconnecting, variant: 'reconnecting' };
    }
  }

  if (actionSending) {
    return { message: LOG_STATUS_COPY.actionBusy, variant: 'busy' };
  }

  return null;
}
