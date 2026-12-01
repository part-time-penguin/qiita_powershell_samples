import { API_PATH } from './constants/api';

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8001';

async function postJson(url, body) {
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));

  if (!res.ok) throw new Error(JSON.stringify(data.detail ?? data) || res.statusText);
  return data;
}

export async function startGame() {
  return postJson(`${API_BASE}${API_PATH.gameStart}`, {});
}

export async function postAction(actionType, selectIndex) {
  return postJson(`${API_BASE}${API_PATH.gameAction}`, {
    action_type: actionType,
    select_index: selectIndex,
  });
}

export function streamUrl() {
  return `${API_BASE}${API_PATH.gameStream}`;
}
