export type GridCellProps = {
  row: number;
  col: number;
  /** One of: "." water, "O" miss, "X" hit (sink shows as "X"). */
  symbol: string;
  onActivate?: () => void;
};

/**
 * One cell in the 10x10 target grid. The parent passes symbol:
 * "." = water (unfired), "O" = miss, "X" = hit.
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
