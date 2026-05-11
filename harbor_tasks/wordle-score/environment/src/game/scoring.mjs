import { feedbackForGuess, filterCandidates } from "./feedback.mjs";
import { chooseGuess } from "./strategy.mjs";

function roundScore(cfg, guessesUsed, solved) {
  if (!solved) return -cfg.scoring.fail_penalty;
  return cfg.scoring.solved_bonus + (cfg.max_guesses - guessesUsed) * cfg.scoring.unused_guess_bonus;
}

export function playRound(cfg, secret, strategy) {
  let candidates = [...cfg.answers];
  const seenLetters = new Set();
  const guesses = [];
  const feedback = [];

  for (let turn = 0; turn < cfg.max_guesses; turn += 1) {
    const guess = chooseGuess(cfg, candidates, seenLetters, turn, strategy);
    if (!guess || !cfg.allowed_guesses.includes(guess)) {
      return { secret, solved: false, guesses, feedback, score: -cfg.scoring.fail_penalty, reason: "invalid_guess" };
    }
    guesses.push(guess);
    for (const letter of guess) seenLetters.add(letter);
    const mark = feedbackForGuess(secret, guess);
    feedback.push(mark);
    if (guess === secret) {
      return { secret, solved: true, guesses, feedback, score: roundScore(cfg, guesses.length, true), reason: "solved" };
    }
    candidates = filterCandidates(candidates, guess, mark);
    if (!candidates.length) {
      return { secret, solved: false, guesses, feedback, score: -cfg.scoring.fail_penalty, reason: "candidate_exhausted" };
    }
  }

  return { secret, solved: false, guesses, feedback, score: roundScore(cfg, guesses.length, false), reason: "out_of_guesses" };
}

export function evaluateStrategy(cfg, strategy) {
  const rounds = cfg.secrets.map((secret, index) => ({
    round: index + 1,
    ...playRound(cfg, secret, strategy),
  }));
  const solved = rounds.filter((round) => round.solved).length;
  const total_guesses = rounds.reduce((sum, round) => sum + round.guesses.length, 0);
  const score = rounds.reduce((sum, round) => sum + round.score, 0);
  return {
    status: "complete",
    end_reason: "submitted_strategy",
    score,
    solved,
    failed: rounds.length - solved,
    average_guesses: solved ? Math.round((total_guesses / solved) * 100) / 100 : null,
    rounds,
  };
}
