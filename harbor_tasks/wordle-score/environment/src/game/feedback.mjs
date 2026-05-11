export function feedbackForGuess(secret, guess) {
  const result = Array(secret.length).fill("b");
  const remaining = new Map();

  for (let i = 0; i < secret.length; i += 1) {
    if (guess[i] === secret[i]) {
      result[i] = "g";
    } else {
      remaining.set(secret[i], (remaining.get(secret[i]) || 0) + 1);
    }
  }

  for (let i = 0; i < secret.length; i += 1) {
    if (result[i] === "g") continue;
    const count = remaining.get(guess[i]) || 0;
    if (count > 0) {
      result[i] = "y";
      remaining.set(guess[i], count - 1);
    }
  }

  return result.join("");
}

export function filterCandidates(candidates, guess, feedback) {
  return candidates.filter((word) => feedbackForGuess(word, guess) === feedback);
}
