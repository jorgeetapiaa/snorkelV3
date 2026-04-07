import { GridCell } from "./components/GridCell";

const BOARD_SIZE = 10;

function App(): JSX.Element {
  const cells = Array.from({ length: BOARD_SIZE * BOARD_SIZE }, (_, i) => {
    const r = Math.floor(i / BOARD_SIZE);
    const c = i % BOARD_SIZE;
    return <GridCell key={`${r}-${c}`} row={r} col={c} symbol="." />;
  });

  return (
    <main className="app">
      <h1>Battleship</h1>
      <p>
        Use GridCell for each cell. Wire the board to the Django API and build
        output to /app/ui/dist/.
      </p>
      <button type="button" data-testid="run-demo">
        Run demo (implement)
      </button>
      <div data-testid="board" className="board">
        {cells}
      </div>
    </main>
  );
}

export default App;
