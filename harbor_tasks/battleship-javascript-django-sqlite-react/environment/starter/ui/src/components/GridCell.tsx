export type GridCellProps = {
  row: number;
  col: number;
  symbol: string;
  onActivate?: () => void;
};

/**
 * One cell in the 10x10 target grid. Parent maps board state into symbol:
 * "." unknown, "X" hit/sink, "O" miss.
 */
export function GridCell({
  row,
  col,
  symbol,
  onActivate
}: GridCellProps): JSX.Element {
  return (
    <button
      type="button"
      className="grid-cell"
      data-testid={`cell-${row}-${col}`}
      onClick={() => onActivate?.()}
    >
      {symbol}
    </button>
  );
}
