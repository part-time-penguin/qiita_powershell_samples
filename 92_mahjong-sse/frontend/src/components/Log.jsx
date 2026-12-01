import { useRef, useEffect } from 'react';

function LogStatusFooter({ status }) {
  const message = status?.message ?? '';
  const variant = status?.variant ?? 'idle';
  const hasMessage = message.length > 0;
  const live = variant === 'disconnected' ? 'assertive' : 'polite';

  return (
    <div
      className={`log-status-footer log-status-footer--${variant}`}
      role="status"
      aria-live={hasMessage ? live : 'off'}
      aria-hidden={hasMessage ? undefined : true}
    >
      {message}
    </div>
  );
}

export function Log({ messages, status = null }) {
  const bottomRef = useRef(null);
  const prevLenRef = useRef(0);

  useEffect(() => {
    const newLen = messages?.length ?? 0;
    const prevLen = prevLenRef.current;
    if (newLen > prevLen) {
      bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
    prevLenRef.current = newLen;
  }, [messages?.length]);

  return (
    <aside className="log-panel">
      <h3>ゲームログ</h3>
      <div className="log-list">
        {messages?.length
          ? messages.map((msg, i) => (
              <div key={i} className="log-line">
                {msg}
              </div>
            ))
          : <div className="log-line log-empty">（ログなし）</div>}
        <div ref={bottomRef} />
      </div>
      <LogStatusFooter status={status} />
    </aside>
  );
}
