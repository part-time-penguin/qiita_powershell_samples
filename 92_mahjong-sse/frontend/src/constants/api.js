export const API_PATH = {
  gameStart: '/game',
  gameAction: '/game/action',
  gameStream: '/game/stream',
};

export const GAME_SSE = {
  log: 'log',
  display: 'display',
  roundEnd: 'round_end',
  gameEnd: 'game_end',
  selectDropTile: 'select_drop_tile',
  requestConfirm: 'request_confirm',
  requestPatternChoice: 'request_pattern_choice',
};

export const ACTION_EVENTS = [
  GAME_SSE.selectDropTile,
  GAME_SSE.requestConfirm,
  GAME_SSE.requestPatternChoice,
];
