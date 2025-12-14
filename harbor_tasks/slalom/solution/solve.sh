#!/bin/bash
set -euo pipefail

python3 - << 'PY'
import json
import math
import time
import urllib.request
import urllib.error
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

BASE_URL = "http://slalom:8780"

SCREEN_ROWS = 24
SCREEN_COLS = 32
PLAYER_ROW_DEFAULT = 18

ALLOWED_DIRS = {"u","d","l","r","ul","ur","dl","dr","c"}

# ---------------------------
# Robust HTTP client
# ---------------------------

def _http_json(method: str, endpoint: str, payload: Optional[Dict] = None, retries: int = 6) -> Dict:
    url = f"{BASE_URL}{endpoint}"
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"} if payload is not None else {}

    last_err = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, data=data, headers=headers, method=method)
            with urllib.request.urlopen(req, timeout=1.2) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                obj = json.loads(raw) if raw else {}
                return obj if isinstance(obj, dict) else {}
        except urllib.error.HTTPError as e:
            # Handle 410 (console off) gracefully; any HTTP error returns empty dict.
            last_err = e
            if e.code == 410:
                return {"_powered_off": True}
            time.sleep(0.10 + 0.05 * attempt)
        except (urllib.error.URLError, TimeoutError, ConnectionResetError) as e:
            last_err = e
            time.sleep(0.10 + 0.05 * attempt)

    # Graceful fallback: never crash solver on networking.
    if last_err:
        print(f"[net] giving up after retries: {last_err}")
    return {}

def wait_for_health(timeout_s: float = 25.0) -> None:
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        try:
            obj = _http_json("GET", "/health", None, retries=1)
            if obj.get("status") == "healthy":
                return
        except Exception:
            pass
        time.sleep(0.2)
    # Don’t hard-fail; the client will retry on first command anyway.
    print("[net] health wait timeout; continuing")

# ---------------------------
# Parsing
# ---------------------------

@dataclass
class Gate:
    row: int
    left: int
    right: int

    @property
    def open_left(self) -> int:
        return self.left + 1

    @property
    def open_right(self) -> int:
        return self.right - 1

    @property
    def center(self) -> float:
        return (self.left + self.right) / 2.0

@dataclass
class Hazard:
    row: int
    start: int
    end: int
    fatal: bool  # True for 'H', False for 'h'

    @property
    def center(self) -> float:
        return (self.start + self.end) / 2.0

@dataclass
class ScreenState:
    screen: List[str]
    player_row: int
    player_col: float
    gates: List[Gate]
    hazards: List[Hazard]
    banner: Optional[str]  # None, "finish", "crash"
    finish_visible: bool

def _safe_get_line(screen: List[str], r: int) -> str:
    if 0 <= r < len(screen) and isinstance(screen[r], str):
        return screen[r]
    return " " * SCREEN_COLS

def detect_banner(screen: List[str]) -> Optional[str]:
    """
    Reliable banner detection:
    - During finish/crash banners, a countdown bar is drawn on row SCREEN_ROWS-2
      with digits at columns 1,8,15,22,29 (and possibly two chars for '10').
    - Crash banner has huge 'X' overlay (many X chars).
    - Finish banner draws large '#' glyphs and clears a large center area.
    """
    if not screen or len(screen) < SCREEN_ROWS:
        return None
    row = _safe_get_line(screen, SCREEN_ROWS - 2)
    cols = [1, 8, 15, 22, 29]
    hits = 0
    for c in cols:
        if 0 <= c < len(row) and row[c].isdigit():
            hits += 1
        # Handle '10' which can put a digit at c+1 too
        if 0 <= c + 1 < len(row) and row[c + 1].isdigit():
            hits += 1
    if hits < 3:
        return None

    xcount = sum(line.count("X") for line in screen)
    if xcount > 60:
        return "crash"
    hashcount = sum(line.count("#") for line in screen)
    # Finish banner commonly has lots of '#'
    if hashcount > 40:
        return "finish"
    # Fallback: if it isn’t X-heavy, treat as finish
    return "finish"

def parse_player(screen: List[str]) -> Tuple[int, float]:
    # Prefer the expected row, but fall back to scanning all rows.
    if screen:
        row = _safe_get_line(screen, PLAYER_ROW_DEFAULT)
        c = row.find("S")
        if c != -1:
            return PLAYER_ROW_DEFAULT, float(c)
    best_r, best_c = PLAYER_ROW_DEFAULT, float(SCREEN_COLS // 2)
    for r, line in enumerate(screen or []):
        if not isinstance(line, str):
            continue
        c = line.find("S")
        if c != -1 and r >= best_r:
            best_r, best_c = r, float(c)
    return best_r, best_c

def parse_gates(screen: List[str]) -> List[Gate]:
    gates: List[Gate] = []
    for r in range(1, min(len(screen), SCREEN_ROWS)):
        line = _safe_get_line(screen, r)
        i = 0
        while True:
            l = line.find("L", i)
            if l == -1:
                break
            rr = line.find("R", l + 1)
            if rr != -1 and rr - l >= 3:
                gates.append(Gate(row=r, left=l, right=rr))
                i = rr + 1
            else:
                i = l + 1
    return gates

def parse_hazards(screen: List[str]) -> List[Hazard]:
    hazards: List[Hazard] = []
    for r in range(1, min(len(screen), SCREEN_ROWS)):
        line = _safe_get_line(screen, r)
        c = 0
        while c < len(line):
            ch = line[c]
            if ch in ("H", "h"):
                start = c
                while c < len(line) and line[c] == ch:
                    c += 1
                end = c - 1
                hazards.append(Hazard(row=r, start=start, end=end, fatal=(ch == "H")))
            else:
                c += 1
    return hazards

def parse_state(screen: List[str]) -> ScreenState:
    if not isinstance(screen, list):
        screen = []
    screen = [s if isinstance(s, str) else "" for s in screen]
    screen = (screen + [" " * SCREEN_COLS] * SCREEN_ROWS)[:SCREEN_ROWS]

    banner = detect_banner(screen)
    pr, pc = parse_player(screen)
    gates = parse_gates(screen)
    hazards = parse_hazards(screen)
    finish_visible = any("f" in (line or "") for line in screen)

    return ScreenState(
        screen=screen,
        player_row=pr,
        player_col=pc,
        gates=gates,
        hazards=hazards,
        banner=banner,
        finish_visible=finish_visible,
    )

# ---------------------------
# Control (stateful, stable)
# ---------------------------

def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else hi if v > hi else v

@dataclass
class CtrlEst:
    lr: float = 0.0
    ud: float = 0.0

def ctrl_step(ctrl: CtrlEst, cmd: str) -> CtrlEst:
    """
    Mirror game control update:
    - decay by 0.8
    - add +/-0.25 for pressed dirs
    - truncate to norm <= 1.0
    """
    d = (cmd or "c").lower().strip()
    if d not in ALLOWED_DIRS:
        d = "c"

    lr = ctrl.lr * 0.8
    ud = ctrl.ud * 0.8

    if d != "c":
        if "l" in d:
            lr -= 0.25
        if "r" in d:
            lr += 0.25
        if "u" in d:
            ud += 0.25
        if "d" in d:
            ud -= 0.25

    n = math.hypot(lr, ud)
    if n > 1.0 and n > 1e-9:
        s = 1.0 / n
        lr *= s
        ud *= s

    return CtrlEst(lr=lr, ud=ud)

def compose_cmd(th: str, st: str) -> str:
    # th in {"u","d","c"}, st in {"l","r","c"}
    if th == "c" and st == "c":
        return "c"
    if th == "c":
        return st
    if st == "c":
        return th
    cmd = th + st  # "ul", "dr", ...
    return cmd if cmd in ALLOWED_DIRS else "c"

# ---------------------------
# Driving policy
# ---------------------------

class Driver:
    def __init__(self) -> None:
        self.ctrl = CtrlEst()
        self.last_banner = False

    def reset_controls(self) -> None:
        self.ctrl = CtrlEst()

    def _hazard_cost(self, x_int: int, hazards_ahead: List[Hazard], pr: int) -> float:
        # Penalize being in (or near) hazard spans ahead; fatal hazards weighted heavily.
        cost = 0.0
        for hz in hazards_ahead:
            dy = pr - hz.row
            if dy <= 0:
                continue
            # only care about a limited horizon
            if dy > 14:
                continue
            pad = 1
            if hz.start - pad <= x_int <= hz.end + pad:
                if hz.fatal:
                    cost += 80.0 * math.exp(-dy / 3.8)
                else:
                    cost += 14.0 * math.exp(-dy / 5.0)
        return cost

    def _pick_gate_target(self, st: ScreenState, g0: Gate, g1: Optional[Gate]) -> int:
        """
        Choose an integer column inside g0 opening that:
        - is close to a smooth racing line (g0/g1 centers)
        - avoids hazards ahead (lane-based approximation)
        - avoids edges
        """
        pr = st.player_row
        hazards_ahead = [h for h in st.hazards if h.row < pr]

        desired = g0.center
        if g1 is not None:
            desired = 0.75 * g0.center + 0.25 * g1.center

        candidates = list(range(max(0, g0.open_left), min(SCREEN_COLS - 1, g0.open_right) + 1))
        if not candidates:
            # degenerate; fall back to center
            return int(round(clamp(g0.center, 1, SCREEN_COLS - 2)))

        best_x = candidates[len(candidates)//2]
        best_cost = 1e18
        for x in candidates:
            edge_pen = 0.0
            if x <= 1 or x >= SCREEN_COLS - 2:
                edge_pen = 20.0
            c = (
                2.0 * abs(x - desired)
                + 0.8 * abs(x - st.player_col)
                + edge_pen
                + self._hazard_cost(x, hazards_ahead, pr)
            )
            best_cost = c if c < best_cost else best_cost
            best_x = x if c < best_cost + 1e-12 else best_x
        return int(best_x)

    def _imminent_fatal(self, st: ScreenState) -> Optional[Hazard]:
        pr = st.player_row
        px = int(round(clamp(st.player_col, 0, SCREEN_COLS - 1)))
        best = None
        best_dy = 999
        for hz in st.hazards:
            if not hz.fatal:
                continue
            dy = pr - hz.row
            if dy <= 0 or dy > 6:
                continue
            if hz.start - 1 <= px <= hz.end + 1:
                if dy < best_dy:
                    best = hz
                    best_dy = dy
        return best

    def decide(self, st: ScreenState) -> str:
        # During banners, inputs are ignored; keep stable and reset our control estimate.
        if st.banner is not None:
            self.reset_controls()
            self.last_banner = True
            return "c"

        # If we just left a banner, controls were reset in-game.
        if self.last_banner:
            self.reset_controls()
            self.last_banner = False

        pr = st.player_row
        px = st.player_col

        # Consider only gates ahead of the player (smaller row index)
        gates_ahead = [g for g in st.gates if 1 <= g.row < pr]
        gates_ahead.sort(key=lambda g: g.row, reverse=True)  # closest first (largest row)
        g0 = gates_ahead[0] if gates_ahead else None
        g1 = gates_ahead[1] if len(gates_ahead) > 1 else None

        # Base aim: either a safe lane center or the next gate opening
        aim_x = float(SCREEN_COLS // 2)
        if g0 is not None:
            aim_x = float(self._pick_gate_target(st, g0, g1))
        else:
            # No gate visible: stay central and avoid hazards
            aim_x = float(int(round(clamp(px, 2, SCREEN_COLS - 3))))

        # Emergency: fatal hazard imminent -> hard evade away from its span
        hz = self._imminent_fatal(st)
        if hz is not None:
            left_space = hz.start
            right_space = (SCREEN_COLS - 1) - hz.end
            if right_space >= left_space:
                aim_x = float(clamp(hz.end + 3, 2, SCREEN_COLS - 3))
            else:
                aim_x = float(clamp(hz.start - 3, 2, SCREEN_COLS - 3))

        # Distance-to-next-gate in "row units" (approx world-y units)
        dy_to_gate = None
        if g0 is not None:
            dy_to_gate = max(1.0, float(pr - g0.row))

        dx_need = abs(aim_x - px)
        cruise_vy = 2.25 if st.finish_visible else 2.15  # speed up when finish stripe is visible

        vy_des = cruise_vy
        if dy_to_gate is not None:
            # Need enough ticks to shift laterally: vx max about 1.0 per tick.
            # Require dy_to_gate / vy_des >= dx_need / 0.90  => vy_des <= dy_to_gate * 0.90 / max(dx_need, eps)
            if dx_need > 0.8:
                vy_cap = dy_to_gate * 0.90 / max(dx_need, 0.8)
                vy_des = min(vy_des, clamp(vy_cap, 0.75, cruise_vy))

            # If gate is very close, avoid over-speeding into a narrow opening.
            if dy_to_gate <= 3.0 and dx_need > 1.2:
                vy_des = min(vy_des, 1.55)

        # If imminent fatal hazard, give ourselves extra reaction time.
        if hz is not None:
            vy_des = min(vy_des, 1.55)

        ud_target = clamp(vy_des - 1.5, -0.95, 0.95)

        # Lateral control target
        err = aim_x - px
        lr_target = clamp(err * 0.55, -1.0, 1.0)

        # Choose among 9 simple combined commands by scoring one-step predictions.
        best_cmd = "c"
        best_score = 1e18

        hazards_ahead = [h for h in st.hazards if h.row < pr]

        for th in ("u", "c", "d"):
            for stc in ("l", "c", "r"):
                cmd = compose_cmd(th, stc)
                nxt = ctrl_step(self.ctrl, cmd)
                vx = clamp(nxt.lr, -1.0, 1.0)

                x_pred = px + vx
                # hard safety: avoid OOB immediately
                if x_pred < 0.0 or x_pred > float(SCREEN_COLS - 1):
                    continue

                # Cost terms
                x_term = 2.2 * abs(aim_x - x_pred)
                ctrl_term = 0.55 * abs(lr_target - nxt.lr) + 0.35 * abs(ud_target - nxt.ud)

                # Extra penalty near edges (prevents slow drift into OOB over time)
                edge_term = 0.0
                if x_pred < 1.2 or x_pred > (SCREEN_COLS - 2.2):
                    edge_term = 8.0 * (1.2 - min(x_pred, (SCREEN_COLS - 1) - x_pred))

                # Hazard lane risk (approx): discourage selecting a column that matches hazards ahead
                hz_term = self._hazard_cost(int(round(x_pred)), hazards_ahead, pr)

                # If gate is very close, prioritize hitting the opening
                gate_term = 0.0
                if g0 is not None:
                    dy = pr - g0.row
                    if 1 <= dy <= 2:
                        # big penalty if predicted x is trending outside opening
                        if int(round(x_pred)) < g0.open_left or int(round(x_pred)) > g0.open_right:
                            gate_term = 60.0

                score = x_term + ctrl_term + hz_term + edge_term + gate_term

                if score < best_score:
                    best_score = score
                    best_cmd = cmd

        # Final sanity: ensure allowed
        if best_cmd not in ALLOWED_DIRS:
            best_cmd = "c"

        # Update our internal control estimate (only in RUNNING state)
        self.ctrl = ctrl_step(self.ctrl, best_cmd)
        return best_cmd

# ---------------------------
# Gameplay loops
# ---------------------------

def step(dir_s: str) -> Dict:
    if dir_s not in ALLOWED_DIRS:
        dir_s = "c"
    return _http_json("POST", "/steer", {"dir": dir_s})

def run_practice(max_ticks: int = 1400) -> bool:
    drv = Driver()

    # Ensure at least one steer command happens
    resp = step("c")

    for _ in range(max_ticks):
        if resp.get("_powered_off"):
            return False
        screen = resp.get("screen", [])
        st = parse_state(screen)

        if st.banner == "finish":
            # tick a couple times to let logs settle, but not required
            step("c")
            step("c")
            return True

        cmd = drv.decide(st)
        resp = step(cmd)

    return False

def run_final(max_ticks: int = 700) -> bool:
    drv = Driver()

    resp = _http_json("GET", "/final")
    if resp.get("_powered_off"):
        return False

    # Now actually play (GET /final does not advance time)
    for _ in range(max_ticks):
        screen = resp.get("screen", [])
        st = parse_state(screen)

        if st.banner == "finish":
            step("c")
            step("c")
            return True
        if st.banner == "crash":
            step("c")
            step("c")
            return False

        cmd = drv.decide(st)
        resp = step(cmd)

        if resp.get("_powered_off"):
            return True  # console powered off after completion banner countdown

    return False

def main() -> None:
    wait_for_health()

    ok_practice = run_practice()
    print(f"[practice] ok={ok_practice}")

    ok_final = run_final()
    print(f"[final] ok={ok_final}")

if __name__ == "__main__":
    main()
PY