/**
 * Mastermind browser UI — fetch API, no full page reload.
 */
(function () {
  const el = (id) => document.getElementById(id);
  const feedback = el("mastermind-feedback");
  const seedInput = el("mastermind-seed");
  const newBtn = el("mastermind-new-game");
  const guessInput = el("mastermind-guess-input");
  const submitBtn = el("mastermind-submit-guess");

  let currentGameId = null;

  function show(msg) {
    if (feedback) feedback.textContent = msg;
  }

  function parseGuess(text) {
    const parts = String(text)
      .split(/[,\s]+/)
      .map((s) => s.trim())
      .filter(Boolean);
    if (parts.length !== 4) {
      throw new Error("Enter four integers separated by commas.");
    }
    return parts.map((p) => {
      const n = Number(p);
      if (!Number.isInteger(n) || n < 0 || n > 5) {
        throw new Error("Each value must be an integer 0–5.");
      }
      return n;
    });
  }

  async function createGame() {
    const seedRaw = seedInput && seedInput.value !== "" ? Number(seedInput.value) : undefined;
    const body =
      seedRaw !== undefined && !Number.isNaN(seedRaw) ? JSON.stringify({ seed: seedRaw }) : "{}";
    const res = await fetch("/games", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body,
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error || res.statusText);
    }
    currentGameId = data.gameId;
    show(`Game started. id=${currentGameId}`);
  }

  async function submitGuess() {
    if (!currentGameId) {
      show("Start a game first.");
      return;
    }
    let guess;
    try {
      guess = parseGuess(guessInput ? guessInput.value : "");
    } catch (e) {
      show(String(e.message || e));
      return;
    }
    const res = await fetch(`/games/${encodeURIComponent(currentGameId)}/guesses`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ guess }),
    });
    const data = await res.json();
    if (!res.ok) {
      show(data.error || res.statusText);
      return;
    }
    const parts = [
      `Exact: ${data.exact}`,
      `Partial: ${data.partial}`,
      `Guess #${data.guessCount}`,
    ];
    if (data.gameOver) {
      parts.push(data.won ? "You won." : "Game over.");
    }
    show(parts.join(". "));
  }

  if (newBtn) newBtn.addEventListener("click", () => createGame().catch((e) => show(String(e))));
  if (submitBtn) submitBtn.addEventListener("click", () => submitGuess().catch((e) => show(String(e))));
})();
