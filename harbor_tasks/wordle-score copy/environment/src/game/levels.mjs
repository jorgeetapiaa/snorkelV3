import { clone } from "../util/clone.mjs";
import { shuffle } from "../util/rng.mjs";
import { WORDS_4, WORDS_5, WORDS_6 } from "./words.mjs";

const LEVELS = {
  1: {
    level: 1,
    name: "Short List Sprint",
    word_length: 4,
    max_guesses: 5,
    rounds: 14,
    answer_count: 36,
    decoy_count: 18,
    minimum_score: 3500,
    words: WORDS_4,
    scoring: { solved_bonus: 120, unused_guess_bonus: 55, fail_penalty: 80 },
  },
  2: {
    level: 2,
    name: "Daily Board",
    word_length: 5,
    max_guesses: 6,
    rounds: 18,
    answer_count: 52,
    decoy_count: 32,
    minimum_score: 6200,
    words: WORDS_5,
    scoring: { solved_bonus: 140, unused_guess_bonus: 60, fail_penalty: 120 },
  },
  3: {
    level: 3,
    name: "Long Word League",
    word_length: 6,
    max_guesses: 6,
    rounds: 22,
    answer_count: 64,
    decoy_count: 26,
    minimum_score: 7600,
    words: WORDS_6,
    scoring: { solved_bonus: 160, unused_guess_bonus: 65, fail_penalty: 150 },
  },
};

export function levelConfig(level, seed = 0) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Wordle Score level ${level}`);
  const cfg = clone(base);
  const shuffled = shuffle(cfg.words, Number(seed) + cfg.level * 7919);
  cfg.answers = shuffled.slice(0, cfg.answer_count).sort();
  const decoys = shuffled.slice(cfg.answer_count, cfg.answer_count + cfg.decoy_count);
  cfg.allowed_guesses = [...new Set([...cfg.answers, ...decoys])].sort();
  cfg.secrets = shuffle(cfg.answers, Number(seed) * 31 + cfg.level * 104729).slice(0, cfg.rounds);
  delete cfg.words;
  delete cfg.answer_count;
  delete cfg.decoy_count;
  return cfg;
}
