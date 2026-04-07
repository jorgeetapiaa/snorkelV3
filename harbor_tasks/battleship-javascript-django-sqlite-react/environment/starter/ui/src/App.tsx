import { Board } from "./components/Board";

export type { GridCellProps } from "./components/GridCell";

const API_BASE_URL =
  typeof import.meta.env.VITE_API_BASE_URL === "string" &&
  import.meta.env.VITE_API_BASE_URL !== ""
    ? import.meta.env.VITE_API_BASE_URL
    : "http://127.0.0.1:5000";

function App(): JSX.Element {
  return (
    <main className="app">
      <h1>Battleship</h1>
      <p>
        Use GridCell for each cell (see Board). Cells: period for water, O for
        miss, X for hit. Wire the board to the Django API and build output to
        /app/ui/dist/.
      </p>
      <button type="button" data-testid="run-demo">
        Run demo (implement)
      </button>
      <Board apiBaseUrl={API_BASE_URL} />
    </main>
  );
}

export default App;
