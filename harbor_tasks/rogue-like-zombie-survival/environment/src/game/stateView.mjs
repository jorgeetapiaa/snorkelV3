import { playerEffective } from "./sim.mjs";

export function publicState(game, serverInfo) {
  const wave = game.wave;
  const effectiveWave = Math.max(1, wave + (game.status === "complete" ? 0 : 1));
  const stats = playerEffective(game.config, game.player, effectiveWave);
  return {
    level: game.level,
    seed: game.seed,
    arena_name: game.config.name,
    arena_radius: game.config.arena_radius,
    tick_seconds: game.config.tick_seconds,
    wave_count: game.config.wave_count,
    wave: game.wave,
    status: game.status,
    end_reason: game.end_reason,
    score: game.score,
    minimum_score: game.config.minimum_score,
    base_player: game.config.player,
    base_enemy: game.config.enemy,
    player_scale: game.config.player_scale,
    enemy_scale: game.config.enemy_scale,
    waves: game.config.waves,
    scoring: game.config.scoring,
    player: {
      max_hp: Math.round(game.player.max_hp * 1000) / 1000,
      hp: Math.round(game.player.hp * 1000) / 1000,
      bonus_dmg: game.player.bonus_dmg,
      bonus_aps: game.player.bonus_aps,
      bonus_range: game.player.bonus_range,
      abilities: { ...game.player.abilities },
      next_wave_stats: stats,
    },
    pending_offers: game.offerDetails ? game.offerDetails() : null,
    last_wave: game.last_wave,
    augments_taken: game.augments_taken,
    server_info: serverInfo(),
  };
}
