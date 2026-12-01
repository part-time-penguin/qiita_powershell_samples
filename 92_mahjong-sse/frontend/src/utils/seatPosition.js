import { SEAT_ORDER } from '../constants/tiles';
import { RELATIVE_SEAT } from '../constants/game';

export function getRelativePosition(mySeat, otherSeat) {
  const myIdx = SEAT_ORDER.indexOf(mySeat);
  const otherIdx = SEAT_ORDER.indexOf(otherSeat);
  if (myIdx < 0 || otherIdx < 0) return null;
  const diff = (otherIdx - myIdx + 4) % 4;
  if (diff === 1) return RELATIVE_SEAT.SHIMOCHA;
  if (diff === 2) return RELATIVE_SEAT.TOIMEN;
  if (diff === 3) return RELATIVE_SEAT.KAMICHA;
  return null;
}

export function buildOtherPlayersByRelative(display) {
  const out = {};
  if (!display?.me?.seat || !display?.users?.length) return out;
  for (const user of display.users) {
    const relative = getRelativePosition(display.me.seat, user.seat);
    if (relative) out[relative] = user;
  }
  return out;
}
