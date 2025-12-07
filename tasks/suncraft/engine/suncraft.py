"""
suncraft_engine.py

Clean, debuggable Suncraft engine + scenario generator.

This module is intended for use by test harnesses and tooling, not by
contest agents directly. It provides:

- ScenarioGenerator: reproducible random maps and parameters.
- SuncraftGame: full simulation of the Suncraft rules.

Logging
-------
Uses the standard `logging` module. By default, a NullHandler is attached so
importing this module does not configure global logging. Test harnesses or
tools may configure logging handlers and levels as needed to debug crashes.

Typical usage:

    import logging
    from suncraft_engine import ScenarioGenerator, SuncraftGame

    logging.basicConfig(level=logging.INFO)
    gen = ScenarioGenerator(seed=42)
    scen = gen.generate(0)
    game = SuncraftGame(scen)
    ...

"""

from __future__ import annotations

import logging
import math
import random
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple, Optional

import numpy as np

# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------
logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())
# logger.setLevel(logging.WARNING)  # or INFO if you want a bit more noise

# ---------------------------------------------------------------------------
# Scenario Generator
# ---------------------------------------------------------------------------

class ScenarioGenerator:
    """
    Generates diverse Suncraft scenarios with controllable randomness.

    Each scenario dict has keys:
      - "idx": scenario index
      - "params": game parameter dict
      - "hidden_map": np.ndarray[int32] of shape (height, width)
      - "initial_base": dict with base fields
      - "initial_agents": list of initial agents (usually empty)

    All numeric parameters are within reasonable ranges, and map dimensions
    always match `map_width`/`map_height`.
    """

    def __init__(self, seed: int) -> None:
        self._rng = np.random.default_rng(seed)

    def generate(self, idx: int) -> Dict[str, Any]:
        rng = self._rng

        # Map dimensions
        width = int(rng.integers(20, 60))
        height = int(rng.integers(20, 60))
        grid = np.zeros((height, width), dtype=np.int32)

        # Economic and game parameters
        extraction_rate = float(rng.uniform(0.02, 0.10))
        agent_capacity = int(rng.integers(50, 100))
        agent_cost = int(rng.integers(15, 40))
        base_cost = int(rng.integers(60, 130))
        build_time = int(rng.integers(3, 10))
        max_turns = int(rng.integers(100, 400))
        vision_radius = float(rng.uniform(3.0, 7.0))

        params: Dict[str, Any] = {
            "map_width": width,
            "map_height": height,
            "vision_radius": vision_radius,
            "agent_capacity": agent_capacity,
            "agent_cost": agent_cost,
            "base_cost": base_cost,
            "build_time": build_time,
            "max_turns": max_turns,
            "extraction_rate": extraction_rate,
        }

        # Resource generation: alternate between discrete hotspots and continuous blobs
        mode = idx % 2

        if mode == 0:
            self._fill_discrete_hotspots(grid)
        else:
            self._fill_continuous_blobs(grid)

        # Initial base near center, but jittered
        cx = width // 2
        cy = height // 2
        bx = int(np.clip(cx + rng.integers(-3, 4), 0, width - 1))
        by = int(np.clip(cy + rng.integers(-3, 4), 0, height - 1))
        # One initial operational base with zero inventory
        initial_base = {
            "id": 0,
            "position": (bx, by),
            "inventory": 100,
            "time_until_operational": 0,
        }

        # One initial agent at the same position, also with 100 inventory.
        # Use a distinct id (1) so agent ids and base ids never collide.
        initial_agents = [
            {
                "id": 1,
                "position": (bx, by),
                "inventory": 0,
            }
        ]

        scenario = {
            "idx": idx,
            "params": params,
            "hidden_map": grid,
            "initial_base": initial_base,
            "initial_agents": initial_agents,
        }

        logger.debug("Generated scenario %d: %s", idx, self._scenario_summary(scenario))
        return scenario

    # ----- internal helpers -----

    def _fill_discrete_hotspots(self, grid: np.ndarray) -> None:
        rng = self._rng
        height, width = grid.shape
        total_cells = width * height

        base_density = float(rng.uniform(0.05, 0.10))
        num_deposits = max(1, int(total_cells * base_density))

        num_hotspots = int(rng.integers(4, 8))
        centers = np.column_stack(
            [
                rng.integers(0, width, size=num_hotspots),
                rng.integers(0, height, size=num_hotspots),
            ]
        )

        values = rng.lognormal(mean=math.log(25.0), sigma=0.5, size=num_deposits)
        values = np.clip(values, 5.0, 100.0).astype(np.int32)

        for val in values:
            cx, cy = centers[rng.integers(0, num_hotspots)]
            x = int(round(rng.normal(cx, width * 0.1)))
            y = int(round(rng.normal(cy, height * 0.1)))
            x = max(0, min(width - 1, x))
            y = max(0, min(height - 1, y))
            before = grid[y, x]
            grid[y, x] = min(100, before + int(val))

        logger.debug(
            "Filled discrete hotspots: total_resources=%d",
            int(grid.sum()),
        )

    def _fill_continuous_blobs(self, grid: np.ndarray) -> None:
        rng = self._rng
        height, width = grid.shape
        num_blobs = int(rng.integers(4, 9))

        for _ in range(num_blobs):
            cx = int(rng.integers(0, width))
            cy = int(rng.integers(0, height))
            radius = int(rng.integers(3, 8))
            center_val = int(rng.integers(60, 140))

            min_x = max(0, cx - radius)
            max_x = min(width - 1, cx + radius)
            min_y = max(0, cy - radius)
            max_y = min(height - 1, cy + radius)

            for y in range(min_y, max_y + 1):
                dy = y - cy
                dy2 = dy * dy
                for x in range(min_x, max_x + 1):
                    dx = x - cx
                    dist2 = dx * dx + dy2
                    if dist2 <= radius * radius:
                        dist = math.sqrt(dist2)
                        decay = (radius - dist) / radius if radius > 0 else 0.0
                        if decay <= 0.0:
                            continue
                        val = int(center_val * decay)
                        if val > 0:
                            before = grid[y, x]
                            grid[y, x] = min(100, before + val)

        logger.debug(
            "Filled continuous blobs: total_resources=%d",
            int(grid.sum()),
        )

    @staticmethod
    def _scenario_summary(scenario: Dict[str, Any]) -> str:
        params = scenario["params"]
        grid = scenario["hidden_map"]
        base = scenario["initial_base"]
        return (
            f"map=({params['map_width']}x{params['map_height']}), "
            f"resources={int(grid.sum())}, "
            f"base_pos={base['position']}, "
            f"base_inv={base['inventory']}, "
            f"extract_rate={params['extraction_rate']:.3f}"
        )


# ---------------------------------------------------------------------------
# Suncraft Game Engine
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class _Agent:
    id: int
    x: int
    y: int
    inventory: int = 0
    on_base_last_turn: bool = False
    base_pos_last: Optional[Tuple[int, int]] = None


@dataclass(slots=True)
class _Base:
    id: int
    x: int
    y: int
    inventory: int
    time_until_operational: int


class SuncraftGame:
    """
    Clean Suncraft engine implementation.

    Core invariants:
    - hidden_map and visible_map shapes match (height, width).
    - params["map_width"/"map_height"] agree with map dimensions.
    - Agent and base positions always lie within map bounds.
    - Inventories never go negative; base_cost and agent_cost are enforced.
    """

    def __init__(self, scenario: Dict[str, Any]) -> None:
        # ---- parameters ----
        params = dict(scenario["params"])
        self.params = params

        self.width = int(params["map_width"])
        self.height = int(params["map_height"])
        self.vision_radius = float(params["vision_radius"])
        self.agent_capacity = int(params["agent_capacity"])
        self.agent_cost = int(params["agent_cost"])
        self.base_cost = int(params["base_cost"])
        self.build_time = int(params["build_time"])
        self.max_turns = int(params["max_turns"])
        self.extraction_rate = float(params["extraction_rate"])

        # ---- maps ----
        hidden_map = scenario["hidden_map"]
        if hidden_map.shape != (self.height, self.width):
            raise ValueError(
                f"Hidden map shape {hidden_map.shape} does not match "
                f"params (height={self.height}, width={self.width})"
            )
        self.hidden_map = hidden_map.astype(np.int32, copy=True)
        self.visible_map = np.full_like(self.hidden_map, fill_value=-1)

        # ---- entities ----
        self.agents: Dict[int, _Agent] = {}
        self.bases: Dict[int, _Base] = {}

        init_base = scenario["initial_base"]
        b0 = _Base(
            id=int(init_base["id"]),
            x=int(init_base["position"][0]),
            y=int(init_base["position"][1]),
            inventory=int(init_base["inventory"]),
            time_until_operational=int(init_base["time_until_operational"]),
        )
        self._ensure_in_bounds(b0.x, b0.y, context="initial_base")
        self.bases[b0.id] = b0

        for a in scenario.get("initial_agents", []):
            ag = _Agent(
                id=int(a["id"]),
                x=int(a["position"][0]),
                y=int(a["position"][1]),
                inventory=int(a.get("inventory", 0)),
            )
            self._ensure_in_bounds(ag.x, ag.y, context="initial_agent")
            self.agents[ag.id] = ag

        self.next_agent_id = max(self.agents.keys(), default=-1) + 1
        self.next_base_id = max(self.bases.keys(), default=-1) + 1

        self.current_turn: int = 1
        # Use deterministic RNG per scenario for full reproducibility
        self._rng = random.Random(10_000 + int(scenario.get("idx", 0)))

        # ---- precompute vision offsets ----
        self._vision_offsets: List[Tuple[int, int]] = self._compute_vision_offsets()

        # Initial visibility
        self._update_vision()

        logger.debug("Initialized SuncraftGame: %s", self._state_summary())

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_state(self, time_remaining: float) -> Dict[str, Any]:
        """Return the game_state dict to be passed to an external agent."""
        agents_list = [
            {"id": a.id, "position": (a.x, a.y), "inventory": int(a.inventory)}
            for a in self.agents.values()
        ]
        bases_list = [
            {
                "id": b.id,
                "position": (b.x, b.y),
                "inventory": int(b.inventory),
                "time_until_operational": int(b.time_until_operational),
            }
            for b in self.bases.values()
        ]
        return {
            "params": dict(self.params),
            "map": self.visible_map.tolist(),
            "agents": agents_list,
            "bases": bases_list,
            "current_turn": int(self.current_turn),
            "time_remaining": float(max(0.0, time_remaining)),
        }

    def step(self, actions: Optional[Dict[int, str]]) -> None:
        """
        Advance the simulation by one turn.

        Any exception raised during this method will log a rich snapshot of
        the game state and the offending actions to help diagnose bugs.
        """
        try:
            self._step_impl(actions or {})
        except Exception as e:
            logger.error(
                "Engine crash on turn %d: %s\nState snapshot: %s\nActions: %r",
                self.current_turn,
                e,
                self._state_summary(detailed=True),
                actions,
            )
            raise

    def compute_score(self) -> float:
        """Total resources stored in operational bases at the end of the game."""
        score = 0.0
        for b in self.bases.values():
            if b.time_until_operational == 0:
                score += float(b.inventory)
        return score

    def is_done(self) -> bool:
        return self.current_turn > self.max_turns

    # ------------------------------------------------------------------
    # Internal core logic
    # ------------------------------------------------------------------

    def _step_impl(self, actions: Dict[int, str]) -> None:
        # Normalize actions into separate maps
        agent_cmds: Dict[int, str] = {}
        base_cmds: Dict[int, str] = {}

        for eid, cmd in actions.items():
            if not isinstance(cmd, str):
                logger.debug("Ignoring non-string command for entity %s: %r", eid, cmd)
                continue
            if eid in self.agents:
                agent_cmds[eid] = cmd
            elif eid in self.bases:
                base_cmds[eid] = cmd
            else:
                logger.debug("Ignoring command for unknown entity %s: %r", eid, cmd)

        # Normalize agent commands: default to 'U', restrict to valid set
        for aid in list(self.agents.keys()):
            c = agent_cmds.get(aid, "U")
            if c not in ("N", "E", "S", "W", "U", "C"):
                logger.debug("Invalid agent command %r for %s; using 'U'", c, aid)
                c = "U"
            agent_cmds[aid] = c

        # Normalize base commands (only 'S' is meaningful)
        for bid in list(base_cmds.keys()):
            if base_cmds[bid] != "S":
                logger.debug("Invalid base command %r for %s; ignoring", base_cmds[bid], bid)
                base_cmds[bid] = ""

        # ----- Phase 1: Movement -----
        for aid, ag in list(self.agents.items()):
            cmd = agent_cmds.get(aid, "U")
            dx = dy = 0
            if cmd == "N":
                dy = -1
            elif cmd == "S":
                dy = 1
            elif cmd == "E":
                dx = 1
            elif cmd == "W":
                dx = -1

            if dx != 0 or dy != 0:
                nx = ag.x + dx
                ny = ag.y + dy
                if self._in_bounds(nx, ny):
                    ag.x, ag.y = nx, ny
                else:
                    logger.debug(
                        "Agent %d attempted out-of-bounds move %s from (%d,%d)",
                        aid, cmd, ag.x, ag.y
                    )

        # ----- Phase 2: Conversions ('C') -----
        to_delete: List[int] = []
        for aid, ag in list(self.agents.items()):
            if agent_cmds.get(aid, "U") != "C":
                continue
            self._handle_conversion(aid, ag, to_delete)

        for aid in to_delete:
            self.agents.pop(aid, None)

        # ----- Phase 3: Spawning ('S') -----
        for bid, cmd in base_cmds.items():
            if cmd != "S":
                continue
            base = self.bases.get(bid)
            if base is None:
                continue
            if base.time_until_operational != 0:
                logger.debug("Base %d not operational; cannot spawn", bid)
                continue
            if base.inventory < self.agent_cost:
                logger.debug(
                    "Base %d has insufficient inventory (%d) to spawn",
                    bid, base.inventory
                )
                continue

            base.inventory -= self.agent_cost
            new_id = self.next_agent_id
            self.next_agent_id += 1
            ag = _Agent(id=new_id, x=base.x, y=base.y, inventory=0)
            self.agents[new_id] = ag
            logger.debug("Spawned new agent %d at base %d", new_id, bid)

        # ----- Phase 4: Mining & Deposits -----
        for aid, ag in self.agents.items():
            cmd = agent_cmds.get(aid, "U")  # FIX: use .get with default 'U'
            x, y = ag.x, ag.y

            self._ensure_in_bounds(x, y, context=f"agent_{aid}_step4")

            # Find operational base underneath agent, if any
            base_here = None
            for b in self.bases.values():
                if b.x == x and b.y == y and b.time_until_operational == 0:
                    base_here = b
                    break

            if cmd == "U":
                # Deposits on first stationary turn at base
                if base_here is not None:
                    if (not ag.on_base_last_turn) or (ag.base_pos_last != (x, y)):
                        if ag.inventory > 0:
                            logger.debug(
                                "Agent %d depositing %d at base %d",
                                aid, ag.inventory, base_here.id
                            )
                            base_here.inventory += ag.inventory
                            ag.inventory = 0
                    ag.on_base_last_turn = True
                    ag.base_pos_last = (x, y)
                else:
                    ag.on_base_last_turn = False
                    ag.base_pos_last = None

                    # Mining on resource cell
                    remaining = int(self.hidden_map[y, x])
                    if remaining > 0 and ag.inventory < self.agent_capacity:
                        mean_val = self.extraction_rate * remaining
                        raw = int(mean_val + self._rng.random())
                        if raw < 1:
                            raw = 1
                        extract = min(raw, remaining)
                        capacity_left = self.agent_capacity - ag.inventory
                        extract = min(extract, capacity_left)
                        if extract > 0:
                            logger.debug(
                                "Agent %d mining %d at (%d,%d) [remaining=%d]",
                                aid, extract, x, y, remaining
                            )
                            ag.inventory += extract
                            new_remaining = remaining - extract
                            self.hidden_map[y, x] = new_remaining
                            if self.visible_map[y, x] != -1:
                                self.visible_map[y, x] = new_remaining
            else:
                ag.on_base_last_turn = False
                ag.base_pos_last = None

        # ----- Phase 5: Base build timers -----
        for b in self.bases.values():
            if b.time_until_operational > 0:
                b.time_until_operational -= 1
                if b.time_until_operational < 0:
                    b.time_until_operational = 0

        # ----- Phase 6: Vision -----
        self._update_vision()

        # ----- Phase 7: Time -----
        self.current_turn += 1
        logger.debug("End of turn %d: %s", self.current_turn - 1, self._state_summary())
        
    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _handle_conversion(self, aid: int, ag: _Agent, to_delete: List[int]) -> None:
        """Handle conversion of agent -> base, with robust accounting."""
        total_available = ag.inventory + sum(b.inventory for b in self.bases.values())
        if total_available < self.base_cost:
            logger.debug(
                "Agent %d attempted conversion but total_available=%d < base_cost=%d",
                aid, total_available, self.base_cost
            )
            return

        needed = self.base_cost
        # First: from agent
        from_agent = min(ag.inventory, needed)
        ag.inventory -= from_agent
        needed -= from_agent

        # Then: from bases, one unit at a time at random among bases with inventory > 0
        while needed > 0:
            candidates = [b for b in self.bases.values() if b.inventory > 0]
            if not candidates:
                # This should not occur since total_available was sufficient, but guard anyway.
                logger.error(
                    "Conversion accounting error: candidates empty with needed=%d", needed
                )
                break
            b = self._rng.choice(candidates)
            b.inventory -= 1
            needed -= 1

        if needed > 0:
            # Partial failure (should be extremely rare); treat as failed conversion.
            logger.error(
                "Conversion for agent %d failed after partial payments; "
                "inventory states may be inconsistent.", aid
            )
            return

        # Successful conversion: agent's remaining inventory goes to new base
        new_id = self.next_base_id
        self.next_base_id += 1
        new_base = _Base(
            id=new_id,
            x=ag.x,
            y=ag.y,
            inventory=ag.inventory,
            time_until_operational=self.build_time,
        )
        self.bases[new_id] = new_base
        to_delete.append(aid)
        logger.debug(
            "Agent %d converted to base %d at (%d,%d), base_inv=%d",
            aid, new_id, ag.x, ag.y, ag.inventory
        )

    def _compute_vision_offsets(self) -> List[Tuple[int, int]]:
        """Precompute integer offsets within the circular vision radius."""
        r = max(0.0, self.vision_radius)
        r2 = r * r
        ir = int(math.ceil(r))
        offsets: List[Tuple[int, int]] = []
        for dy in range(-ir, ir + 1):
            dy2 = dy * dy
            for dx in range(-ir, ir + 1):
                if dx * dx + dy2 <= r2:
                    offsets.append((dx, dy))
        logger.debug("Computed %d vision offsets for radius=%.2f", len(offsets), r)
        return offsets

    def _update_vision(self) -> None:
        """Reveal cells within vision_radius of any agent or operational base."""
        sources: List[Tuple[int, int]] = []
        for b in self.bases.values():
            if b.time_until_operational == 0:
                sources.append((b.x, b.y))
        for a in self.agents.values():
            sources.append((a.x, a.y))

        H, W = self.height, self.width
        hm = self.hidden_map
        vm = self.visible_map

        for sx, sy in sources:
            for dx, dy in self._vision_offsets:
                nx = sx + dx
                ny = sy + dy
                if 0 <= nx < W and 0 <= ny < H:
                    vm[ny, nx] = int(hm[ny, nx])

    def _in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height

    def _ensure_in_bounds(self, x: int, y: int, context: str = "") -> None:
        if not self._in_bounds(x, y):
            msg = f"Position ({x},{y}) out of bounds for map {self.width}x{self.height}"
            if context:
                msg += f" [context={context}]"
            logger.error(msg)
            raise ValueError(msg)

    def _state_summary(self, detailed: bool = False) -> str:
        """Return a compact textual summary of the game state for logging."""
        num_agents = len(self.agents)
        num_bases = len(self.bases)
        total_agent_inv = sum(a.inventory for a in self.agents.values())
        total_base_inv = sum(b.inventory for b in self.bases.values())
        total_resources = int(self.hidden_map.sum()) + total_agent_inv + total_base_inv
        base_info = ", ".join(
            f"{b.id}@({b.x},{b.y}) inv={b.inventory} t={b.time_until_operational}"
            for b in self.bases.values()
        )
        agent_info = ", ".join(
            f"{a.id}@({a.x},{a.y}) inv={a.inventory}"
            for a in self.agents.values()
        )

        summary = (
            f"turn={self.current_turn}, "
            f"agents={num_agents}, bases={num_bases}, "
            f"agent_inv={total_agent_inv}, base_inv={total_base_inv}, "
            f"hidden_resources={int(self.hidden_map.sum())}, total_resources={total_resources}"
        )
        if detailed:
            summary += f", bases=[{base_info}], agents=[{agent_info}]"
        return summary