import { feedbackForGuess } from "./feedback.mjs";

function uniqueLetters(word) {
  return new Set(word).size;
}

function newLetterCount(word, seen) {
  let count = 0;
  for (const letter of new Set(word)) {
    if (!seen.has(letter)) count += 1;
  }
  return count;
}

function partitionStats(guess, candidates) {
  const buckets = new Map();
  for (const secret of candidates) {
    const key = feedbackForGuess(secret, guess);
    buckets.set(key, (buckets.get(key) || 0) + 1);
  }
  let expectedRemaining = 0;
  let largestBucket = 0;
  for (const size of buckets.values()) {
    expectedRemaining += (size * size) / candidates.length;
    largestBucket = Math.max(largestBucket, size);
  }
  return { expectedRemaining, largestBucket };
}

function consistentGuesses(allowedGuesses, candidates, hardMode) {
  if (!hardMode) return allowedGuesses;
  const candidateSet = new Set(candidates);
  return allowedGuesses.filter((word) => candidateSet.has(word));
}

export function chooseGuess(state, candidates, seenLetters, turnIndex, strategy) {
  const openers = Array.isArray(strategy.opening_guesses) ? strategy.opening_guesses : [];
  const opener = openers[turnIndex];
  const hardMode = strategy.hard_mode !== false;
  if (opener && state.allowed_guesses.includes(opener) && (!hardMode || candidates.includes(opener))) {
    return opener;
  }

  const weights = strategy.weights || {};
  const expectedWeight = Number(weights.expected_remaining ?? 100);
  const bucketWeight = Number(weights.largest_bucket ?? 4);
  const candidateWeight = Number(weights.candidate_bonus ?? 18);
  const newLetterWeight = Number(weights.new_letter_bonus ?? 4);
  const uniqueWeight = Number(weights.unique_letter_bonus ?? 1);
  const guessPool = consistentGuesses(state.allowed_guesses, candidates, hardMode);
  const candidateSet = new Set(candidates);

  let best = guessPool[0];
  let bestScore = -Infinity;
  for (const guess of guessPool) {
    const stats = partitionStats(guess, candidates);
    const score =
      -stats.expectedRemaining * expectedWeight
      - stats.largestBucket * bucketWeight
      + (candidateSet.has(guess) ? candidateWeight : 0)
      + newLetterCount(guess, seenLetters) * newLetterWeight
      + uniqueLetters(guess) * uniqueWeight;
    if (score > bestScore || (score === bestScore && guess < best)) {
      best = guess;
      bestScore = score;
    }
  }
  return best;
}
