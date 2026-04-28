const boardEl = document.querySelector('[data-testid="board"]');
const movesEl = document.getElementById("moves");
const scoreEl = document.getElementById("score");
const timerEl = document.getElementById("timer");
const statusEl = document.getElementById("status");

const state = {
  round: null,
  tiles: [],
  selectedId: null,
  moves: 0,
  score: 0,
  timer: 90,
  locked: false,
  timerHandle: null,
};

function isSolved() {
  return state.tiles.every(
    (tile) => tile.currentRow === tile.solvedRow && tile.currentCol === tile.solvedCol,
  );
}

function tileUrl(tile) {
  return `/generated/round/${tile.id}.png`;
}

function setStatus(message) {
  statusEl.textContent = message;
}

function updateStats() {
  movesEl.textContent = String(state.moves);
  scoreEl.textContent = String(state.score);
  timerEl.textContent = String(state.timer);
}

function orderTiles(tiles) {
  return tiles
    .slice()
    .sort((left, right) => (left.currentRow - right.currentRow) || (left.currentCol - right.currentCol));
}

function freezeBoard(message) {
  state.locked = true;
  window.clearInterval(state.timerHandle);
  state.timerHandle = null;
  setStatus(message);
  renderBoard();
}

function renderBoard() {
  boardEl.replaceChildren();

  orderTiles(state.tiles).forEach((tile) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "tile";
    button.dataset.tileId = tile.id;
    button.dataset.slot = `${tile.currentRow}-${tile.currentCol}`;
    button.disabled = state.locked;
    if (tile.id === state.selectedId) {
      button.classList.add("selected");
    }

    const image = document.createElement("img");
    image.src = tileUrl(tile);
    image.alt = `${tile.id} puzzle tile`;
    image.draggable = false;
    button.appendChild(image);

    button.addEventListener("click", () => {
      if (state.locked) {
        return;
      }

      if (state.selectedId === tile.id) {
        state.selectedId = null;
        renderBoard();
        return;
      }

      if (!state.selectedId) {
        state.selectedId = tile.id;
        renderBoard();
        return;
      }

      const first = state.tiles.find((entry) => entry.id === state.selectedId);
      const firstRow = first.currentRow;
      const firstCol = first.currentCol;
      first.currentRow = tile.currentRow;
      first.currentCol = tile.currentCol;
      tile.currentRow = firstRow;
      tile.currentCol = firstCol;

      state.selectedId = null;
      state.moves += 1;
      state.score = Math.max(0, state.score - 25);
      updateStats();

      if (isSolved()) {
        freezeBoard("Solved Aurora Archive");
        return;
      }

      if (state.moves >= state.round.movesLimit) {
        freezeBoard("Move limit reached");
        return;
      }

      renderBoard();
    });

    boardEl.appendChild(button);
  });
}

function startTimer() {
  window.clearInterval(state.timerHandle);
  state.timerHandle = window.setInterval(() => {
    if (state.locked) {
      return;
    }

    if (state.timer === 0) {
      freezeBoard("Time expired");
      return;
    }

    state.timer -= 1;
    updateStats();
  }, 1000);
}

async function loadRound() {
  const response = await fetch("/api/round");
  state.round = await response.json();
  state.tiles = state.round.tiles.map((tile) => ({ ...tile }));
  state.selectedId = null;
  state.moves = 0;
  state.score = state.round.startingScore;
  state.timer = 90;
  state.locked = false;
  updateStats();
  setStatus("Swap tiles to restore the poster.");
  renderBoard();
  startTimer();
}

loadRound().catch((error) => {
  console.error(error);
  setStatus("Round failed to load.");
});
