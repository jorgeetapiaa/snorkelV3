import { simulateDuel } from "./src/arena/duel-core.mjs";
import {
  BASE_RUNES,
  BASE_RUNE_IDS,
  MOD_RUNE_IDS,
} from "./src/arena/rune-catalog.mjs";
import { validateScenario } from "./src/arena/gauntlet-replay.mjs";

function enumerateSpells() {
  const spells = [];
  for (const base of BASE_RUNE_IDS) {
    spells.push({ base, mods: [] });
    for (let first = 0; first < MOD_RUNE_IDS.length; first += 1) {
      spells.push({ base, mods: [MOD_RUNE_IDS[first]] });
      for (let second = first + 1; second < MOD_RUNE_IDS.length; second += 1) {
        spells.push({ base, mods: [MOD_RUNE_IDS[first], MOD_RUNE_IDS[second]] });
      }
    }
  }
  return spells;
}

function* orderedSelections(items, size, prefix = []) {
  if (prefix.length === size) {
    yield prefix;
    return;
  }
  for (let index = 0; index < items.length; index += 1) {
    const remaining = items.slice(0, index).concat(items.slice(index + 1));
    yield* orderedSelections(remaining, size, [...prefix, items[index]]);
  }
}

function outcomeOrder(left, right) {
  return (
    Number(right.outcome.won) - Number(left.outcome.won) ||
    right.outcome.mage_hp - left.outcome.mage_hp ||
    left.outcome.rounds - right.outcome.rounds ||
    left.key.localeCompare(right.key)
  );
}

function bestBooksFor(challenger, scenario, spellPool) {
  const solo = spellPool
    .map((spell) => {
      const book = [spell];
      return {
        spell,
        outcome: simulateDuel(scenario.mage.hp_max, challenger, book, scenario),
        key: JSON.stringify(book),
      };
    })
    .sort(outcomeOrder);

  const ranked = solo.slice(0, 14).map((entry) => entry.spell);
  const short = ranked.slice(0, 8);
  const compact = ranked.slice(0, 7);
  const books = solo.map((entry) => ({
    book: [entry.spell],
    outcome: entry.outcome,
    key: entry.key,
  }));

  for (const [pool, size] of [
    [ranked, 2],
    [short, 3],
    [compact, 4],
  ]) {
    for (const book of orderedSelections(pool, size)) {
      books.push({
        book,
        outcome: simulateDuel(scenario.mage.hp_max, challenger, book, scenario),
        key: JSON.stringify(book),
      });
    }
  }

  const unique = new Map();
  for (const candidate of books.sort(outcomeOrder)) {
    if (!candidate.outcome.won || unique.has(candidate.key)) continue;
    unique.set(candidate.key, candidate.book);
    if (unique.size === 6) break;
  }

  const bestByElement = new Map();
  for (const entry of solo) {
    const element = BASE_RUNES[entry.spell.base].element;
    if (!bestByElement.has(element)) bestByElement.set(element, entry.spell);
  }
  const reactive = ["fire", "frost", "storm"].map((element) => bestByElement.get(element));
  for (const book of orderedSelections(reactive, reactive.length)) {
    unique.set(JSON.stringify(book), book);
  }
  const allElements = [...reactive, bestByElement.get("force")];
  for (let shift = 0; shift < allElements.length; shift += 1) {
    const book = allElements.slice(shift).concat(allElements.slice(0, shift));
    unique.set(JSON.stringify(book), book);
  }
  return [...unique.values()];
}

function campaignCandidates(scenario) {
  const spellPool = enumerateSpells();
  const books = new Map();
  for (const challenger of scenario.roster) {
    for (const book of bestBooksFor(challenger, scenario, spellPool)) {
      books.set(JSON.stringify(book), book);
    }
  }
  if (books.size === 0) throw new Error("no winning spellbook candidates found");
  return [...books.values()];
}

function planCampaign(scenario) {
  const candidates = campaignCandidates(scenario);
  const recovery = Math.floor(scenario.mage.hp_max * scenario.recover_fraction);
  let states = [{ hp: scenario.mage.hp_max, book: -1, forges: 0, choices: [] }];

  for (let bout = 0; bout < scenario.roster.length; bout += 1) {
    const survivors = new Map();
    for (const state of states) {
      const options = [];
      if (state.book >= 0) options.push({ book: state.book, forges: state.forges, changed: false });
      if (state.forges < scenario.forge_rules.forge_limit) {
        for (let book = 0; book < candidates.length; book += 1) {
          if (book !== state.book) {
            options.push({ book, forges: state.forges + 1, changed: true });
          }
        }
      }

      for (const option of options) {
        const outcome = simulateDuel(
          state.hp,
          scenario.roster[bout],
          candidates[option.book],
          scenario,
        );
        if (!outcome.won) continue;
        const hp =
          bout + 1 === scenario.roster.length
            ? outcome.mage_hp
            : Math.min(scenario.mage.hp_max, outcome.mage_hp + recovery);
        const candidate = {
          hp,
          book: option.book,
          forges: option.forges,
          choices: [...state.choices, option.changed ? option.book : null],
        };
        const key = `${candidate.book}:${candidate.forges}`;
        const previous = survivors.get(key);
        if (!previous || candidate.hp > previous.hp) survivors.set(key, candidate);
      }
    }
    states = [...survivors.values()];
    if (states.length === 0) throw new Error(`no complete plan survives bout ${bout + 1}`);
  }

  states.sort((left, right) => right.hp - left.hp || left.forges - right.forges);
  return states[0].choices.map((book, index) => ({
    bout: index + 1,
    book: book === null ? null : candidates[book],
  }));
}

async function main() {
  let raw = "";
  for await (const chunk of process.stdin) raw += chunk;
  const scenario = validateScenario(JSON.parse(raw));
  const schedule = planCampaign(scenario);
  process.stdout.write(`${JSON.stringify({ scenario_id: scenario.scenario_id, schedule })}\n`);
}

main().catch((error) => {
  process.stderr.write(`${error.message}\n`);
  process.exitCode = 1;
});
