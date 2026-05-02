function App(): JSX.Element {
  function handleNewGame(): void {
    throw new Error("not implemented");
  }

  function handleToggleFlagMode(): void {
    throw new Error("not implemented");
  }

  return (
    <main className="app">
      <h1>Minesweeper</h1>
      <div className="toolbar">
        <button data-testid="new-game" type="button" onClick={handleNewGame}>
          New Game
        </button>
        <button
          data-testid="toggle-flag-mode"
          type="button"
          onClick={handleToggleFlagMode}
        >
          Toggle Flag Mode
        </button>
      </div>
      <div data-testid="board" className="board">
        {/* Render a 16x16 grid of buttons here. Each cell button must carry
            data-testid="cell-{row}-{col}" with row and col zero-indexed.
            Cell text rendering and click handlers are part of milestone 3. */}
      </div>
    </main>
  );
}

export default App;
