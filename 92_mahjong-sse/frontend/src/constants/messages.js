import { GAME_SSE } from './api';
import { CONFIRM_KIND, CALL_TYPE, CHI_TILE_POSITION } from './game';

export const ERROR_MESSAGES = {
  createRoomFailed: '対局の開始に失敗しました',
  actionSendFailed: '送信に失敗しました',
};

export const ACTION_EVENT_LABELS = {
  [GAME_SSE.selectDropTile]: '捨てる牌を選んでください',
  [GAME_SSE.requestConfirm]: '確認しますか？',
  [GAME_SSE.requestPatternChoice]: '候補を選んでください',
};

export const CONFIRM_LABELS = {
  [CONFIRM_KIND.REACH]: 'リーチしますか？',
  [CONFIRM_KIND.AGARI]: 'アガりますか？',
  [CONFIRM_KIND.CHANKAN]: '槍槓（ロン）しますか？',
  [CONFIRM_KIND.KYUUSHU]: '九種九牌で流しますか？',
};

export const ACTION_PROMPT_COPY = {
  confirmNo: 'しない',
  confirmYes: 'する',
  skip: 'スキップ',
  waitLabel: '待ち:',
  selectActionFallback: (eventType) => `操作を選択してください (${eventType})`,
};

export const SCREEN_COPY = {
  gameEnd: {
    title: 'ゲーム終了',
    rankLine: (rank, player, score) => `${rank}位: ${player} — ${score}点`,
  },
};

export const LOG_STATUS_COPY = {
  disconnected: '更新が止まっています',
  connecting: 'サーバに接続中…',
  reconnecting: '再接続中…',
  actionBusy: '操作中…',
  sending: '送信中…',
};

export const TABLE_INFO_COPY = {
  fieldWind: '場風:',
  round: '局:',
  honba: '本場:',
  deposit: '供託:',
  doraActual: 'ドラ（実ドラ）:',
  kanDoraActual: '槓ドラ（実ドラ）:',
  uraDora: '裏ドラ（実ドラ）:',
  kanUraDora: '槓裏ドラ（実ドラ）:',
  restTiles: '山残り:',
  restSuffix: '枚',
  ryuukyokuHands: '流局・テンパイの手牌（確認）:',
};

export const ROUND_END_LOG = {
  scoreChangesPrefix: '点数移動:',
  noneIndicator: '（なし）',
  ryuukyokuHeader: (reason) => `【流局】${reason ?? ''}`,
  tenpai: (players) => `テンパイ: ${players.join('・')}`,
  noten: (players) => `ノーテン: ${players.join('・')}`,
  chomboHeader: (player) => `【チョンボ】${player ?? ''}`,
  nagashiMultiHeader: '【流し満貫（複数）】',
  agariHeader: (player) => `【アガリ】${player ?? '?'}`,
  yaku: (yaku) => `役: ${yaku.join('・')}`,
  hanFu: (han, fu) => `${han}翻${fu ?? 0}符`,
  roundEndUnknown: (outcome) => `【局終了】${outcome ?? 'unknown'}`,
  doraLabel: 'ドラ',
  kanDoraLabel: '槓ドラ',
  uraDoraLabel: '裏ドラ',
  kanUraDoraLabel: '槓裏ドラ',
};

export const MELD_LABELS = {
  callType: {
    [CALL_TYPE.CHI]: 'チー',
    [CALL_TYPE.PON]: 'ポン',
    [CALL_TYPE.DAIMINKAN]: '大明槓',
    [CALL_TYPE.KAKAN]: '加槓',
    [CALL_TYPE.ANKAN]: '暗槓',
  },
  chiPosition: {
    [CHI_TILE_POSITION.LEFT]: '左端',
    [CHI_TILE_POSITION.MIDDLE]: '中央',
    [CHI_TILE_POSITION.RIGHT]: '右端',
  },
  calledFrom: (user) => `鳴き元: ${user}`,
};
