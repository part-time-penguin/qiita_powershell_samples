import { SCREEN_COPY } from '../../constants/messages';

const copy = SCREEN_COPY.gameEnd;

export function GameEndScreen({ gameEnd }) {
  const ranking = gameEnd?.ranking ?? [];

  return (
    <div className="game-area">
        <h2>{copy.title}</h2>
        <ol className="ranking">
          {ranking.map((r) => (
            <li key={r.player}>
              {copy.rankLine(r.rank, r.player, r.score)}
            </li>
          ))}
        </ol>
    </div>
  );
}
