import math
import random
import time
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Tuple

import numpy as np

# =========================================================
# Configuration
# =========================================================

MAX_TURNS = 400
MAX_SECONDS = 10.0

CHAR_EMPTY = "."
CHAR_TREE = "t"
CHAR_UNRIPE = "o"
CHAR_RIPE = "O"
CHAR_P = "p"
CHAR_BIG_P = "P"

DIRS4: Dict[str, Tuple[int, int]] = {
    "up": (0, -1),
    "down": (0, 1),
    "left": (-1, 0),
    "right": (1, 0),
}

# Fixed integer "angles" for deterministic packing.
DIRS16: List[Tuple[int, int]] = [
    (1, 0), (-1, 0), (0, 1), (0, -1),
    (1, 1), (1, -1), (-1, 1), (-1, -1),
    (2, 1), (2, -1), (-2, 1), (-2, -1),
    (1, 2), (1, -2), (-1, 2), (-1, -2),
]

# =========================================================
# Bloom lifecycle parameters (new model)
# =========================================================

# Tree bloom interval: per-tree baseline ~ 50 turns (lognormal), with per-bloom lognormal variation.
BLOOM_INTERVAL_MEDIAN = 50.0
BLOOM_INTERVAL_SIGMA_TREE = 0.28
BLOOM_INTERVAL_SIGMA_BLOOM = 0.20
BLOOM_INTERVAL_MIN = 12
BLOOM_INTERVAL_MAX = 180

# Fraction of cells participating in a bloom: ~ 0.25 (lognormal), with per-bloom variation.
BLOOM_FRAC_MEDIAN = 0.25
BLOOM_FRAC_SIGMA_TREE = 0.45
BLOOM_FRAC_SIGMA_BLOOM = 0.35
BLOOM_FRAC_MIN = 0.05
BLOOM_FRAC_MAX = 0.85

# Tight o/O durations: around 7-13 turns (median ~ 9), with mu varying by tree and by portion, plus bloom/cell noise.
UNRIPE_MEDIAN = 9.0
RIPE_MEDIAN = 9.0
STAGE_SIGMA_TREE = 0.18       # per-tree and per-portion mu variation
STAGE_SIGMA_BLOOM = 0.10      # per-bloom mu jitter
STAGE_SIGMA_CELL = 0.08       # per-cell duration jitter

UNRIPE_MIN = 2
UNRIPE_MAX = 30
RIPE_MIN = 2
RIPE_MAX = 30

# Initial fruit seeding: some trees begin with an "ongoing bloom" so the board isn't empty of fruit.
INIT_BLOOM_PROB = 0.55


# =========================================================
# Numpy helpers: shifts and dilation
# =========================================================

def _or_shift(dst: np.ndarray, src: np.ndarray, dx: int, dy: int) -> None:
    """
    dst |= shifted(src, dx, dy), dropping out-of-bounds.
    src and dst are boolean arrays of shape (rows, cols).
    """
    rows, cols = src.shape
    y0 = max(0, dy)
    y1 = rows + min(0, dy)
    x0 = max(0, dx)
    x1 = cols + min(0, dx)
    if y0 >= y1 or x0 >= x1:
        return
    dst[y0:y1, x0:x1] |= src[y0 - dy:y1 - dy, x0 - dx:x1 - dx]


def dilate8(mask: np.ndarray) -> np.ndarray:
    """8-neighborhood dilation (Chebyshev radius 1)."""
    out = mask.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx == 0 and dy == 0:
                continue
            _or_shift(out, mask, dx, dy)
    return out


# =========================================================
# Harvesters
# =========================================================

@dataclass
class Harvester:
    x: int
    y: int
    kind: str  # "p" or "P"
    alive: bool = True

    @property
    def ch(self) -> str:
        return CHAR_BIG_P if self.kind == "P" else CHAR_P


def _harvest_footprint(x: int, y: int, kind: str) -> Iterable[Tuple[int, int]]:
    # p: only its cell. P: plus (cell + 4-neighbors).
    if kind == "P":
        yield (x, y)
        yield (x - 1, y)
        yield (x + 1, y)
        yield (x, y - 1)
        yield (x, y + 1)
    else:
        yield (x, y)


# =========================================================
# Circle templates
# =========================================================

def _circle_offsets(r: int) -> np.ndarray:
    offs: List[Tuple[int, int]] = []
    rr = r * r
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= rr:
                offs.append((dx, dy))
    offs.sort(key=lambda t: (t[1], t[0]))
    return np.array(offs, dtype=np.int16)


_CIRCLE_TEMPLATES: Dict[int, np.ndarray] = {r: _circle_offsets(r) for r in range(2, 7)}


# =========================================================
# Scenario generation helpers
# =========================================================

def _sample_board_size(rng: random.Random) -> Tuple[int, int]:
    base = rng.lognormvariate(math.log(20.0), 0.35)
    rows = int(round(base))
    aspect = rng.lognormvariate(0.0, 0.18)
    cols = int(round(base * aspect))
    rows = max(12, min(70, rows))
    cols = max(12, min(90, cols))
    return rows, cols


def _sample_radius(rng: random.Random) -> int:
    # Mostly 3-4.
    u = rng.random()
    if u < 0.05:
        return 2
    if u < 0.55:
        return 3
    if u < 0.95:
        return 4
    return 5 if rng.random() < 0.7 else 6


def _can_place_circle(
    cx: int,
    cy: int,
    offsets: np.ndarray,
    forb: np.ndarray,
    min_inb: int,
) -> bool:
    rows, cols = forb.shape
    dx = offsets[:, 0].astype(np.int32, copy=False)
    dy = offsets[:, 1].astype(np.int32, copy=False)
    xs = cx + dx
    ys = cy + dy
    inb = (xs >= 0) & (xs < cols) & (ys >= 0) & (ys < rows)
    if int(np.count_nonzero(inb)) < min_inb:
        return False
    return not bool(np.any(forb[ys[inb], xs[inb]]))


def _place_circle_with_id(
    tree_id: int,
    cx: int,
    cy: int,
    offsets: np.ndarray,
    occ: np.ndarray,
    tree_id_grid: np.ndarray,
) -> int:
    """
    Place a circle into occ and stamp tree_id_grid with tree_id.
    Returns number of newly added occupied cells.
    """
    rows, cols = occ.shape
    dx = offsets[:, 0].astype(np.int32, copy=False)
    dy = offsets[:, 1].astype(np.int32, copy=False)
    xs = cx + dx
    ys = cy + dy
    inb = (xs >= 0) & (xs < cols) & (ys >= 0) & (ys < rows)
    xs = xs[inb]
    ys = ys[inb]
    if xs.shape[0] == 0:
        return 0

    before = occ[ys, xs]
    added = int(np.count_nonzero(~before))
    if added <= 0:
        return 0

    occ[ys, xs] = True
    # No overlap is expected; still only stamp new cells.
    tree_id_grid[ys[~before], xs[~before]] = int(tree_id)
    return added


def _pack_trees_simple(
    rng: random.Random,
    rows: int,
    cols: int,
    target_tree_cells: int,
) -> Tuple[np.ndarray, List[Tuple[int, int]], List[int], np.ndarray]:
    """
    Deterministic-ish packing, enhanced to assign a tree_id to each placed circle.

    Returns:
      occ: bool[rows, cols]
      centers: list[(cx,cy)] per tree
      radii: list[int] per tree
      tree_id_grid: int32[rows, cols], -1 for ground else tree id
    """
    occ = np.zeros((rows, cols), dtype=bool)
    tree_id_grid = np.full((rows, cols), -1, dtype=np.int32)
    centers: List[Tuple[int, int]] = []
    radii: List[int] = []

    # Place the first tree at center (always succeeds).
    cx0, cy0 = cols // 2, rows // 2
    r0 = 4
    offsets0 = _CIRCLE_TEMPLATES[r0]
    tid0 = 0
    added0 = _place_circle_with_id(tid0, cx0, cy0, offsets0, occ, tree_id_grid)
    if added0 > 0:
        centers.append((cx0, cy0))
        radii.append(r0)
    forb = dilate8(occ)

    occ_count = int(occ.sum())
    stagnant = 0
    stagnant_limit = 500

    while occ_count < target_tree_cells and stagnant < stagnant_limit:
        if not centers:
            centers.append((cx0, cy0))
            radii.append(r0)

        anchor_x, anchor_y = centers[rng.randrange(len(centers))]
        r = _sample_radius(rng)
        offsets = _CIRCLE_TEMPLATES[r]
        min_inb = max(8, int(offsets.shape[0] * 0.55))

        found: Optional[Tuple[int, int, int, int]] = None  # (cx, cy, dx, dy)
        max_steps = 2 * max(rows, cols) + 20
        for _try in range(12):
            dx, dy = DIRS16[rng.randrange(len(DIRS16))]
            cx, cy = anchor_x, anchor_y
            for _step in range(max_steps):
                cx += dx
                cy += dy
                if cx < -r or cy < -r or cx > (cols - 1 + r) or cy > (rows - 1 + r):
                    break
                if _can_place_circle(cx, cy, offsets, forb, min_inb):
                    found = (cx, cy, dx, dy)
                    break
            if found is not None:
                break

        if found is None:
            stagnant += 1
            continue

        cx, cy, dx, dy = found

        # Tighten back along ray
        while _can_place_circle(cx - dx, cy - dy, offsets, forb, min_inb):
            cx -= dx
            cy -= dy

        # Jitter to hug treeline
        ring = dilate8(forb) & (~forb)
        best = (cx, cy)
        best_key = None
        jit = 2
        odx = offsets[:, 0].astype(np.int32, copy=False)
        ody = offsets[:, 1].astype(np.int32, copy=False)

        for jdy in range(-jit, jit + 1):
            for jdx in range(-jit, jit + 1):
                tx = cx + jdx
                ty = cy + jdy
                if not _can_place_circle(tx, ty, offsets, forb, min_inb):
                    continue

                xs = tx + odx
                ys = ty + ody
                inb = (xs >= 0) & (xs < cols) & (ys >= 0) & (ys < rows)
                xs2 = xs[inb]
                ys2 = ys[inb]
                contact = int(np.count_nonzero(ring[ys2, xs2]))
                inb_count = int(xs2.shape[0])
                d2 = jdx * jdx + jdy * jdy
                key = (-contact, -inb_count, d2, ty, tx)
                if best_key is None or key < best_key:
                    best_key = key
                    best = (tx, ty)

        bx, by = best
        tree_id = len(centers)
        added = _place_circle_with_id(tree_id, bx, by, offsets, occ, tree_id_grid)
        if added <= 0:
            stagnant += 1
            continue

        centers.append((bx, by))
        radii.append(r)
        occ_count += added
        forb = dilate8(occ)
        stagnant = 0

    return occ, centers, radii, tree_id_grid


def _spawn_harvesters(rng: random.Random, rows: int, cols: int, occ: np.ndarray) -> List[Harvester]:
    area = rows * cols

    exp_p = max(0.0, area / 50.0)
    exp_P = max(1.0, area / 200.0)

    p_count = int(round(rng.lognormvariate(math.log(max(exp_p, 1e-6)), 0.18)))
    P_count = int(round(rng.lognormvariate(math.log(max(exp_P, 1e-6)), 0.14)))

    p_count = max(0, min(p_count, 24))
    P_count = max(1, min(P_count, 8))

    ground = [(x, y) for y in range(rows) for x in range(cols) if not bool(occ[y, x])]
    rng.shuffle(ground)

    used = set()
    hs: List[Harvester] = []

    def take() -> Optional[Tuple[int, int]]:
        while ground:
            pos = ground.pop()
            if pos in used:
                continue
            used.add(pos)
            return pos
        return None

    for _ in range(P_count):
        pos = take()
        if pos is None:
            break
        hs.append(Harvester(pos[0], pos[1], "P"))

    for _ in range(p_count):
        pos = take()
        if pos is None:
            break
        hs.append(Harvester(pos[0], pos[1], "p"))

    if not hs:
        hs.append(Harvester(0, 0, "P"))
    return hs


# =========================================================
# BloomField (new lifecycle model)
# =========================================================

class BloomField:
    """
    Per-tree bloom clock + per-cell one-shot o/O timers.

    Per-cell:
      stage: 0=t, 1=o, 2=O
      timer: remaining time in current stage (meaningful for stage in {1,2})
      next_ripe: stored ripe duration to use when o->O transitions

    Per-tree:
      bloom_in: turns until next bloom event
      base_interval: per-tree baseline bloom interval
      base_frac: per-tree baseline participating fraction
      u_med[k,portion], r_med[k,portion]: per-tree per-portion median durations
    """

    def __init__(
        self,
        rows: int,
        cols: int,
        xs: np.ndarray,
        ys: np.ndarray,
        tree_id: np.ndarray,
        portion: np.ndarray,
        centers_x: np.ndarray,
        centers_y: np.ndarray,
        radii: np.ndarray,
        rng: "np.random.Generator",
    ):
        self.rows = int(rows)
        self.cols = int(cols)

        self.xs = xs.astype(np.int16, copy=False)
        self.ys = ys.astype(np.int16, copy=False)
        self.tree_id = tree_id.astype(np.int16, copy=False)
        self.portion = portion.astype(np.int8, copy=False)

        self.K = int(centers_x.shape[0])
        self.centers_x = centers_x.astype(np.int16, copy=False)
        self.centers_y = centers_y.astype(np.int16, copy=False)
        self.radii = radii.astype(np.int16, copy=False)

        self._rng = rng

        N = int(self.xs.shape[0])
        self.stage = np.zeros(N, dtype=np.int8)
        self.timer = np.zeros(N, dtype=np.int16)
        self.next_ripe = np.zeros(N, dtype=np.int16)

        # Map grid -> cell index
        self.id_grid = np.full((self.rows, self.cols), -1, dtype=np.int32)
        if N > 0:
            self.id_grid[self.ys, self.xs] = np.arange(N, dtype=np.int32)

        # Build per-tree cell slices via sorting by tree_id
        order = np.argsort(self.tree_id, kind="stable")
        self._cell_order = order.astype(np.int32, copy=False)
        counts = np.bincount(self.tree_id.astype(np.int32, copy=False), minlength=self.K).astype(np.int32)
        self._tree_start = np.zeros(self.K + 1, dtype=np.int32)
        self._tree_start[1:] = np.cumsum(counts)

        # Per-tree baseline bloom interval and fraction
        self.base_interval = np.rint(
            self._rng.lognormal(mean=math.log(BLOOM_INTERVAL_MEDIAN), sigma=BLOOM_INTERVAL_SIGMA_TREE, size=self.K)
        ).astype(np.int32)
        self.base_interval = np.clip(self.base_interval, BLOOM_INTERVAL_MIN, BLOOM_INTERVAL_MAX).astype(np.int16)

        self.base_frac = self._rng.lognormal(mean=math.log(BLOOM_FRAC_MEDIAN), sigma=BLOOM_FRAC_SIGMA_TREE, size=self.K)
        self.base_frac = np.clip(self.base_frac, BLOOM_FRAC_MIN, BLOOM_FRAC_MAX).astype(np.float32)

        # Per-tree per-portion median durations for unripe/ripe
        # Shape: (K,2)
        base_u = self._rng.lognormal(mean=math.log(UNRIPE_MEDIAN), sigma=STAGE_SIGMA_TREE, size=(self.K, 1)).astype(np.float32)
        base_r = self._rng.lognormal(mean=math.log(RIPE_MEDIAN), sigma=STAGE_SIGMA_TREE, size=(self.K, 1)).astype(np.float32)

        # Portion multipliers (inner vs outer)
        portion_u = self._rng.lognormal(mean=0.0, sigma=0.12, size=(self.K, 2)).astype(np.float32)
        portion_r = self._rng.lognormal(mean=0.0, sigma=0.12, size=(self.K, 2)).astype(np.float32)

        self.u_med = (base_u * portion_u).astype(np.float32)
        self.r_med = (base_r * portion_r).astype(np.float32)

        # Initialize bloom countdowns with random phase so blooms are staggered.
        # bloom_in in [1..interval] (avoid 0-at-start for all).
        u = self._rng.random(self.K)
        self.bloom_in = np.maximum(1, np.rint(u * self.base_interval.astype(np.float32))).astype(np.int16)

        # Seed some initial fruit by simulating an "ongoing bloom" for a subset of trees.
        self._init_seed_fruit()

    def _tree_cell_indices(self, k: int) -> np.ndarray:
        a = int(self._tree_start[k])
        b = int(self._tree_start[k + 1])
        if a >= b:
            return self._cell_order[0:0]
        return self._cell_order[a:b]

    def char_at_index(self, idx: int) -> str:
        s = int(self.stage[idx])
        if s == 1:
            return CHAR_UNRIPE
        if s == 2:
            return CHAR_RIPE
        return CHAR_TREE

    def harvest_at(self, x: int, y: int) -> bool:
        if x < 0 or y < 0 or x >= self.cols or y >= self.rows:
            return False
        idx = int(self.id_grid[y, x])
        if idx < 0:
            return False
        if int(self.stage[idx]) != 2:
            return False
        # Consume fruit; cell returns to dormant tree state until next bloom.
        self.stage[idx] = 0
        self.timer[idx] = 0
        self.next_ripe[idx] = 0
        return True

    def _sample_next_interval(self, k: int) -> int:
        base = float(self.base_interval[k])
        mult = float(self._rng.lognormal(mean=0.0, sigma=BLOOM_INTERVAL_SIGMA_BLOOM))
        val = int(round(base * mult))
        if val < BLOOM_INTERVAL_MIN:
            val = BLOOM_INTERVAL_MIN
        if val > BLOOM_INTERVAL_MAX:
            val = BLOOM_INTERVAL_MAX
        return val

    def _trigger_bloom(self, k: int, init: bool = False) -> None:
        """
        Trigger a bloom for tree k:
        - sample a bloom fraction (tree baseline * per-bloom lognormal jitter)
        - choose that many dormant cells uniformly at random (no replacement)
        - start one-shot o->O->t timers on those cells

        If init=True, place chosen cells into a random phase within the unripe+ripe window
        so some start as 'o' and some as 'O'.
        """
        cell_idx = self._tree_cell_indices(k)
        n_all = int(cell_idx.shape[0])
        if n_all <= 0:
            return

        # Bloom strength this event
        frac = float(self.base_frac[k]) * float(
            self._rng.lognormal(mean=0.0, sigma=BLOOM_FRAC_SIGMA_BLOOM)
        )
        if frac < BLOOM_FRAC_MIN:
            frac = BLOOM_FRAC_MIN
        if frac > BLOOM_FRAC_MAX:
            frac = BLOOM_FRAC_MAX

        target = int(round(frac * n_all))
        if target <= 0:
            return

        # Only activate dormant cells (do not re-activate already fruiting cells)
        dormant_mask = (self.stage[cell_idx] == 0)
        eligible = cell_idx[dormant_mask]
        n_elig = int(eligible.shape[0])
        if n_elig <= 0:
            return

        if target > n_elig:
            target = n_elig

        # Uniform random subset of eligible cells, without replacement
        if target == n_elig:
            chosen_global = eligible
        else:
            chosen_global = self._rng.choice(eligible, size=target, replace=False)

        if chosen_global.size <= 0:
            return

        # Portion ids (0/1) for selected cells
        p = self.portion[chosen_global].astype(np.int32, copy=False)

        # Per-bloom mu multipliers per portion (2 portions).
        mu_u_mult = self._rng.lognormal(mean=0.0, sigma=STAGE_SIGMA_BLOOM, size=2).astype(np.float32)
        mu_r_mult = self._rng.lognormal(mean=0.0, sigma=STAGE_SIGMA_BLOOM, size=2).astype(np.float32)

        # Tree+portion median durations, with bloom multipliers applied
        mu_u = (self.u_med[k, p] * mu_u_mult[p]).astype(np.float32)
        mu_r = (self.r_med[k, p] * mu_r_mult[p]).astype(np.float32)

        # Sample per-cell durations (tight lognormal around those medians)
        U = self._rng.lognormal(mean=np.log(np.maximum(mu_u, 1e-3)), sigma=STAGE_SIGMA_CELL).astype(np.float32)
        R = self._rng.lognormal(mean=np.log(np.maximum(mu_r, 1e-3)), sigma=STAGE_SIGMA_CELL).astype(np.float32)

        U = np.clip(np.rint(U), UNRIPE_MIN, UNRIPE_MAX).astype(np.int16)
        R = np.clip(np.rint(R), RIPE_MIN, RIPE_MAX).astype(np.int16)

        if not init:
            # Start at unripe
            self.stage[chosen_global] = 1
            self.timer[chosen_global] = U
            self.next_ripe[chosen_global] = R
            return

        # Initialization: random phase within unripe+ripe window
        total = (U.astype(np.int32) + R.astype(np.int32))
        total = np.maximum(total, 1)
        off = self._rng.integers(0, total, size=total.shape[0]).astype(np.int32)

        in_unripe = off < U.astype(np.int32)

        # Unripe remainder
        gu = chosen_global[in_unripe]
        self.stage[gu] = 1
        self.timer[gu] = (U[in_unripe].astype(np.int32) - off[in_unripe]).astype(np.int16)
        self.next_ripe[gu] = R[in_unripe]

        # Ripe remainder
        gr = chosen_global[~in_unripe]
        rem = (total[~in_unripe] - off[~in_unripe]).astype(np.int32)
        self.stage[gr] = 2
        self.timer[gr] = np.maximum(rem, 1).astype(np.int16)
        self.next_ripe[gr] = 0

    def _init_seed_fruit(self) -> None:
        if self.K <= 0:
            return
        # For determinism: decide per-tree with RNG.
        flags = self._rng.random(self.K) < INIT_BLOOM_PROB
        ks = np.nonzero(flags)[0]
        for k in ks.tolist():
            self._trigger_bloom(int(k), init=True)

    def step_all(self) -> None:
        """
        Advance by one turn:
        1) decrement bloom clocks; trigger blooms
        2) decrement o/O timers; apply transitions
        """
        # 1) bloom clocks
        self.bloom_in = (self.bloom_in.astype(np.int32) - 1).astype(np.int16)
        blooming = np.nonzero(self.bloom_in <= 0)[0]
        if blooming.size > 0:
            for k in blooming.tolist():
                self._trigger_bloom(int(k), init=False)
                self.bloom_in[int(k)] = int(self._sample_next_interval(int(k)))

        # 2) fruit timers
        active = self.stage != 0
        if not bool(np.any(active)):
            return

        self.timer[active] = (self.timer[active].astype(np.int32) - 1).astype(np.int16)
        expired = active & (self.timer <= 0)
        if not bool(np.any(expired)):
            return

        m_o = expired & (self.stage == 1)
        m_r = expired & (self.stage == 2)

        # o -> O
        if bool(np.any(m_o)):
            idx = np.nonzero(m_o)[0]
            self.stage[idx] = 2
            self.timer[idx] = np.maximum(self.next_ripe[idx], 1).astype(np.int16, copy=False)
            self.next_ripe[idx] = 0

        # O -> t
        if bool(np.any(m_r)):
            idx = np.nonzero(m_r)[0]
            self.stage[idx] = 0
            self.timer[idx] = 0
            self.next_ripe[idx] = 0

def _build_bloomfield(
    rows: int,
    cols: int,
    tree_id_grid: np.ndarray,
    centers: List[Tuple[int, int]],
    radii: List[int],
    seed: int,
) -> BloomField:
    coords = np.argwhere(tree_id_grid >= 0)  # (y,x)
    N = int(coords.shape[0])

    if len(centers) <= 0 or N <= 0:
        xs = np.array([], dtype=np.int16)
        ys = np.array([], dtype=np.int16)
        tid = np.array([], dtype=np.int16)
        portion = np.array([], dtype=np.int8)
        centers_x = np.array([], dtype=np.int16)
        centers_y = np.array([], dtype=np.int16)
        rad = np.array([], dtype=np.int16)
        g = np.random.default_rng((int(seed) ^ 0xD1B54A32D192ED03) & ((1 << 64) - 1))
        return BloomField(rows, cols, xs, ys, tid, portion, centers_x, centers_y, rad, g)

    ys = coords[:, 0].astype(np.int16, copy=False)
    xs = coords[:, 1].astype(np.int16, copy=False)
    tid = tree_id_grid[ys, xs].astype(np.int16, copy=False)

    centers_x = np.array([c[0] for c in centers], dtype=np.int16)
    centers_y = np.array([c[1] for c in centers], dtype=np.int16)
    rad = np.array(radii, dtype=np.int16)

    # Portion assignment: inner vs outer canopy based on distance to center relative to radius.
    cx = centers_x[tid].astype(np.int32, copy=False)
    cy = centers_y[tid].astype(np.int32, copy=False)
    rr = rad[tid].astype(np.float32, copy=False)
    dx = xs.astype(np.int32, copy=False) - cx
    dy = ys.astype(np.int32, copy=False) - cy
    d2 = (dx * dx + dy * dy).astype(np.float32)

    thr = (rr * 0.65) ** 2
    portion = (d2 > thr).astype(np.int8)  # 0 inner, 1 outer

    np_seed = (int(seed) ^ 0xD1B54A32D192ED03) & ((1 << 64) - 1)
    g = np.random.default_rng(np_seed)

    return BloomField(rows, cols, xs, ys, tid, portion, centers_x, centers_y, rad, g)


# =========================================================
# Game
# =========================================================

class OrangeGroveGame:
    """
    Public state:
      - while active: {"grove": list[str], "oranges": int}
      - after complete: {"oranges": int}
    """

    def __init__(self, seed: int):
        self.seed = int(seed)

        # Split deterministic RNG streams to reduce accidental coupling.
        rng_size = random.Random(self.seed ^ 0xA5A5A5A5)
        rng_tree = random.Random(self.seed ^ 0xC3C3C3C3)
        rng_agents = random.Random(self.seed ^ 0x5A5A5A5A)

        self.rows, self.cols = _sample_board_size(rng_size)
        area = self.rows * self.cols

        # Estimate agent counts first to reserve ground.
        tmp_occ = np.zeros((self.rows, self.cols), dtype=bool)
        tmp_agents = _spawn_harvesters(rng_agents, self.rows, self.cols, tmp_occ)
        n_agents = sum(1 for h in tmp_agents if h.alive)

        reserve_ground = max(int(area * 0.12), n_agents + 20)
        target_tree = max(0, area - reserve_ground)

        occ, centers, radii, tree_id_grid = _pack_trees_simple(rng_tree, self.rows, self.cols, target_tree)

        # Spawn harvesters on the packed grove.
        self.harvesters = _spawn_harvesters(rng_agents, self.rows, self.cols, occ)

        # Bloom lifecycle field (new model).
        self.trees = _build_bloomfield(self.rows, self.cols, tree_id_grid, centers, radii, self.seed)

        self.oranges = 0
        self.turns_used = 0
        self.start_time = time.perf_counter()
        self.complete = False

    def is_complete(self) -> bool:
        return self.complete

    def get_public_state(self) -> dict:
        if self.complete:
            return {"oranges": int(self.oranges)}
        return {"grove": self.render(), "oranges": int(self.oranges)}

    def render(self) -> List[str]:
        grid = [[CHAR_EMPTY for _ in range(self.cols)] for _ in range(self.rows)]

        # Underlying trees (t/o/O)
        for idx in range(int(self.trees.xs.shape[0])):
            x = int(self.trees.xs[idx])
            y = int(self.trees.ys[idx])
            grid[y][x] = self.trees.char_at_index(idx)

        # Overlay harvesters
        for h in self.harvesters:
            if not h.alive:
                continue
            if 0 <= h.x < self.cols and 0 <= h.y < self.rows:
                grid[h.y][h.x] = h.ch

        return ["".join(row) for row in grid]

    def step(self, moves_payload: object) -> None:
        if self.complete:
            return

        now = time.perf_counter()
        if self.turns_used >= MAX_TURNS or (now - self.start_time) >= MAX_SECONDS:
            self.complete = True
            return

        move_map = _parse_moves_payload(moves_payload)

        alive_indices = [i for i, h in enumerate(self.harvesters) if h.alive]
        src_pos: List[Tuple[int, int]] = []
        dst_pos: List[Tuple[int, int]] = []

        # 1) movement intents
        for i in alive_indices:
            h = self.harvesters[i]
            src = (h.x, h.y)
            src_pos.append(src)

            d = move_map.get(src)
            if d is None:
                dst_pos.append(src)
                continue

            dxdy = DIRS4.get(d)
            if dxdy is None:
                dst_pos.append(src)
                continue

            dx, dy = dxdy
            nx, ny = h.x + dx, h.y + dy
            if 0 <= nx < self.cols and 0 <= ny < self.rows:
                dst_pos.append((nx, ny))
            else:
                dst_pos.append(src)

        # 2) collisions (same destination or direct swap) before harvest
        to_die = set()

        dest_to_agents: Dict[Tuple[int, int], List[int]] = {}
        for k, i in enumerate(alive_indices):
            dest_to_agents.setdefault(dst_pos[k], []).append(i)
        for agents in dest_to_agents.values():
            if len(agents) >= 2:
                to_die.update(agents)

        src_to_dst: Dict[Tuple[int, int], Tuple[Tuple[int, int], int]] = {}
        for k, i in enumerate(alive_indices):
            src_to_dst[src_pos[k]] = (dst_pos[k], i)

        for k, i in enumerate(alive_indices):
            if i in to_die:
                continue
            s = src_pos[k]
            d = dst_pos[k]
            if s == d:
                continue
            other = src_to_dst.get(d)
            if other is None:
                continue
            other_d, j = other
            if j == i or j in to_die:
                continue
            if other_d == s:
                to_die.add(i)
                to_die.add(j)

        for i in to_die:
            self.harvesters[i].alive = False

        # Apply moves for survivors
        for k, i in enumerate(alive_indices):
            h = self.harvesters[i]
            if not h.alive:
                continue
            h.x, h.y = dst_pos[k]

        # 3) harvest (on current cell; P is plus)
        seen = set()
        for h in self.harvesters:
            if not h.alive:
                continue
            for (hx, hy) in _harvest_footprint(h.x, h.y, h.kind):
                if (hx, hy) in seen:
                    continue
                seen.add((hx, hy))
                if self.trees.harvest_at(hx, hy):
                    self.oranges += 1

        # 4) lifecycle transitions
        self.trees.step_all()

        # 5) end-of-turn
        self.turns_used += 1
        now2 = time.perf_counter()
        if self.turns_used >= MAX_TURNS or (now2 - self.start_time) >= MAX_SECONDS:
            self.complete = True


def _parse_moves_payload(moves_payload: object) -> Dict[Tuple[int, int], str]:
    """
    Light validation; invalid entries ignored.
    First move for a given (x,y) wins.
    """
    move_map: Dict[Tuple[int, int], str] = {}
    if not isinstance(moves_payload, list):
        return move_map

    for item in moves_payload:
        if not isinstance(item, dict):
            continue
        x = item.get("x")
        y = item.get("y")
        d = item.get("dir")
        if not isinstance(x, int) or not isinstance(y, int) or not isinstance(d, str):
            continue
        key = (x, y)
        if key in move_map:
            continue
        move_map[key] = d.lower()
    return move_map