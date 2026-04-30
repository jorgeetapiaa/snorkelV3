export function applyArrivalBonuses(cats, arrivalOrder) {
  const bonuses = [];
  for (let index = 0; index < arrivalOrder.length; index += 1) {
    const catId = arrivalOrder[index];
    const cat = cats.find((entry) => entry.id === catId);
    if (!cat) continue;
    if (index === 0) {
      const before = cat.power;
      cat.power += 2000;
      bonuses.push({ cat_id: catId, kind: "first", before, after: cat.power, addend: 2000 });
    } else if (index === 1) {
      const before = cat.power;
      cat.power *= 3;
      bonuses.push({ cat_id: catId, kind: "second", before, after: cat.power, multiplier: 3 });
    } else if (index === 2) {
      const before = cat.power;
      cat.power *= 5;
      bonuses.push({ cat_id: catId, kind: "third", before, after: cat.power, multiplier: 5 });
    }
  }
  return bonuses;
}
