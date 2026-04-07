import { GridCell } from "./GridCell";
import { BOARD_SIZE, SYMBOL_WATER } from "../constants";

export type BoardProps = {
  /** Base URL for API calls once demo wiring exists. */
  apiBaseUrl: string;
};

/** Renders the 10x10 target grid; cells use "." water, "O" miss, "X" hit. */
export function Board({ apiBaseUrl }: BoardProps): JSX.Element {
  void apiBaseUrl;
  const cells = Array.from({ length: BOARD_SIZE * BOARD_SIZE }, (_, i) => {
    const r = Math.floor(i / BOARD_SIZE);
    const c = i % BOARD_SIZE;
    return (
      <GridCell key={`${r}-${c}`} row={r} col={c} symbol={SYMBOL_WATER} />
    );
  });

  return (
    <div data-testid="board" className="board">
      {cells}
    </div>
  );
}
