import { tileToEmoji } from '../utils/tileEmoji';

export function Tile({ code, className = '', title }) {
  const tooltip = typeof title === 'string' && title.length > 0 ? title : code;
  return (
    <span className={`tile ${className}`.trim()} title={tooltip}>
      {tileToEmoji(code)}
    </span>
  );
}
