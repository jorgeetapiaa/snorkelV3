import {
  chooseCook,
  chooseOven,
  choosePrepStation,
  rushTickets,
} from "./strategy.mjs";
import { stationDistance } from "./kitchen.mjs";

function round2(value) {
  return Math.round(value * 100) / 100;
}

function makeCookLoads(cooks) {
  return new Map(cooks.map((cook) => [cook.id, 0]));
}

function playRush(cfg, rush, strategy) {
  const menuById = new Map(cfg.menu.map((item) => [item.id, item]));
  const ordered = rushTickets(cfg, rush, strategy);
  const cookLoads = makeCookLoads(cfg.cooks);
  const prepLoads = new Map();
  const ovenLoads = new Map();
  const assignments = [];
  const batchSize = Math.max(1, Number(strategy.oven_batch_size) || 1);
  let score = 0;
  let plated = 0;
  let rushOnTime = 0;
  let travelTotal = 0;
  let prepCongestionEvents = 0;
  let ovenWaitEvents = 0;
  let spoilageEvents = 0;
  let lateEvents = 0;

  ordered.forEach((ticket, index) => {
    const item = menuById.get(ticket.menu_item_id);
    const cook = chooseCook(cfg.cooks, ticket, item, cookLoads, strategy);
    const prep = choosePrepStation(cfg.prep_stations, item, cook, strategy);
    const oven = chooseOven(cfg.ovens, item, strategy);
    const slot = Math.floor(index / Math.max(1, Math.min(batchSize, cfg.cooks.length)));
    const prepKey = `${slot}:${prep.id}`;
    const ovenKey = oven ? `${slot}:${oven.id}` : null;
    const prepLoad = (prepLoads.get(prepKey) ?? 0) + ticket.quantity;
    const ovenLoad = ovenKey ? (ovenLoads.get(ovenKey) ?? 0) + ticket.quantity : 0;
    prepLoads.set(prepKey, prepLoad);
    if (ovenKey) ovenLoads.set(ovenKey, ovenLoad);
    const prepCongestion = Math.max(0, prepLoad - prep.throughput);
    const ovenCongestion = oven ? Math.max(0, ovenLoad - oven.capacity) : 0;
    const travel = stationDistance(cook, prep) + (oven ? stationDistance(prep, oven) : 0) + stationDistance(oven ?? prep, cfg.expedite);
    const prepDoneSlot = slot + item.prep_slots - 1;
    const ovenStartSlot = slot + prepCongestion + (item.needs_oven ? ovenCongestion : 0);
    const holdSlots = Math.max(0, ovenStartSlot - prepDoneSlot);
    const spoiled = holdSlots > item.spoilage_slots ? 1 : 0;
    const deliverySlot = ovenStartSlot + (item.needs_oven ? item.oven_slots : 0);
    const late = ticket.rush && deliverySlot > ticket.due_slot ? 1 : 0;
    const orderScore = (
      ticket.quantity * cfg.scoring.dish_bonus
      + (ticket.rush && !late ? cfg.scoring.rush_bonus : 0)
      + (ticket.channel === "delivery" && !late ? cfg.scoring.delivery_bonus : 0)
      + cfg.scoring.plating_bonus
      - travel * cfg.scoring.travel_cost
      - prepCongestion * cfg.scoring.prep_congestion_penalty
      - ovenCongestion * cfg.scoring.oven_wait_penalty
      - spoiled * cfg.scoring.spoilage_penalty
      - late * cfg.scoring.late_penalty
    );
    score += orderScore;
    plated += ticket.quantity;
    rushOnTime += ticket.rush && !late ? 1 : 0;
    travelTotal += travel;
    prepCongestionEvents += prepCongestion;
    ovenWaitEvents += ovenCongestion;
    spoilageEvents += spoiled;
    lateEvents += late;
    cookLoads.set(cook.id, (cookLoads.get(cook.id) ?? 0) + ticket.quantity);
    assignments.push({
      ticket_id: ticket.id,
      sku: ticket.sku,
      cook_id: cook.id,
      prep_id: prep.id,
      oven_id: oven?.id ?? null,
      line: ticket.line,
      quantity: ticket.quantity,
      travel,
      prep_congestion: prepCongestion,
      oven_wait: ovenCongestion,
      spoiled: !!spoiled,
      late: !!late,
      score: Math.round(orderScore),
    });
  });

  const cleared = lateEvents === 0 && spoilageEvents === 0 && ordered.length > 0;
  if (cleared) score += cfg.scoring.rush_clear_bonus;
  return {
    rush: rush.rush,
    cleared,
    tickets: ordered.length,
    plated,
    rush_on_time: rushOnTime,
    travel: travelTotal,
    prep_congestion_events: prepCongestionEvents,
    oven_wait_events: ovenWaitEvents,
    spoilage_events: spoilageEvents,
    late_events: lateEvents,
    score: Math.round(score),
    assignments,
  };
}

export function evaluateStrategy(cfg, strategy) {
  const rushes = cfg.delivery_rushes.map((rush) => playRush(cfg, rush, strategy));
  const cleared = rushes.filter((rush) => rush.cleared).length;
  const score = rushes.reduce((sum, rush) => sum + rush.score, 0);
  const plated = rushes.reduce((sum, rush) => sum + rush.plated, 0);
  const travel = rushes.reduce((sum, rush) => sum + rush.travel, 0);
  const prepCongestionEvents = rushes.reduce((sum, rush) => sum + rush.prep_congestion_events, 0);
  const ovenWaitEvents = rushes.reduce((sum, rush) => sum + rush.oven_wait_events, 0);
  const spoilageEvents = rushes.reduce((sum, rush) => sum + rush.spoilage_events, 0);
  return {
    status: "complete",
    end_reason: "submitted_strategy",
    score,
    cleared,
    failed: rushes.length - cleared,
    tickets_plated: plated,
    average_travel: round2(travel / Math.max(1, rushes.length)),
    prep_congestion_events: prepCongestionEvents,
    oven_wait_events: ovenWaitEvents,
    spoilage_events: spoilageEvents,
    rushes,
  };
}
