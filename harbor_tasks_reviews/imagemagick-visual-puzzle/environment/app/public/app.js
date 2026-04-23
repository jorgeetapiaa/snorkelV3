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
  timer: 60,
  locked: false,
  timerHandle: null,
};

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

function renderBoard() {
  boardEl.replaceChildren();

  state.tiles
    .slice()
    .sort((left, right) => (left.currentRow - right.currentRow) || (left.currentCol - right.currentCol))
    .forEach((tile) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "tile";
      button.dataset.tileId = tile.id;
      button.dataset.slot = `${tile.currentCol}-${tile.currentRow}`;
      button.disabled = state.locked;
      button.textContent = tile.id;
      if (tile.id === state.selectedId) {
        button.classList.add("selected");
      }

      button.addEventListener("click", () => {
        if (state.locked) {
          return;
        }

        if (!state.selectedId) {
          state.selectedId = tile.id;
          renderBoard();
          return;
        }

        const first = state.tiles.find((entry) => entry.id === state.selectedId);
        first.currentRow = tile.currentRow;
        tile.currentRow = first.currentRow;

        state.selectedId = null;
        state.moves += 2;
        state.score = Math.max(0, state.score - 50);
        updateStats();
        renderBoard();
      });

      boardEl.appendChild(button);
    });
}

function startTimer() {
  if (state.timerHandle) {
    clearInterval(state.timerHandle);
  }

  state.timerHandle = window.setInterval(() => {
    if (state.locked) {
      return;
    }
    state.timer = Math.max(0, state.timer - 1);
    updateStats();
  }, 1000);
}

async function loadRound() {
  const response = await fetch("/api/round");
  const payload = await response.json();
  state.round = payload.round ?? payload;
  state.tiles = state.round.tiles.map((tile) => ({ ...tile }));
  state.score = state.round.startingScore ?? 0;
  state.timer = 60;
  updateStats();
  setStatus("Swap tiles to restore the poster.");
  renderBoard();
  startTimer();
}

loadRound().catch((error) => {
  console.error(error);
  setStatus("Round failed to load.");
});
