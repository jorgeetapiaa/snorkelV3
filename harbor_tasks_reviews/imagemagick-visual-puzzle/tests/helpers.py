import hashlib
import json
import os
import shutil
import signal
import subprocess
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from pathlib import Path


APP_DIR = Path("/app")
ART_PATH = APP_DIR / "art" / "aurora-poster.svg"
LAYOUT_PATH = APP_DIR / "docs" / "round-layout.json"
GENERATED_DIR = APP_DIR / "generated" / "round"
SEED = "aurora-1984"
TITLE = "Aurora Archive"
BOARD_SIZE = 3
TILE_SIZE = 120
TILE_FRAME = 128
MOVES_LIMIT = 12
STARTING_SCORE = 500
MANIFEST_TOP_LEVEL_KEYS = [
    "seed",
    "title",
    "boardSize",
    "tileSize",
    "previewPath",
    "movesLimit",
    "startingScore",
    "tiles",
]


def run_builder(output_dir: Path) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        ["npm", "run", "build:round", "--", "--output-dir", str(output_dir)],
        cwd=str(APP_DIR),
        capture_output=True,
        text=True,
        check=True,
    )
    payload = result.stdout[result.stdout.find("{") :]
    return json.loads(payload)


def fetch_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=5) as response:
        return json.loads(response.read().decode("utf-8"))


def read_layout() -> dict:
    return json.loads(LAYOUT_PATH.read_text(encoding="utf-8"))


def solved_tiles() -> list[dict]:
    tiles = []
    next_id = 1
    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            tiles.append(
                {
                    "id": f"tile-{next_id:02d}",
                    "solvedRow": row,
                    "solvedCol": col,
                }
            )
            next_id += 1
    return tiles


def expected_manifest(output_dir: Path) -> dict:
    output_dir = output_dir.resolve()
    layout = {entry["id"]: entry for entry in read_layout()["tiles"]}
    tiles = []
    for tile in solved_tiles():
        position = layout[tile["id"]]
        tiles.append(
            {
                **tile,
                "currentRow": position["currentRow"],
                "currentCol": position["currentCol"],
                "assetPath": str((output_dir / f"{tile['id']}.png").resolve()),
            }
        )
    return {
        "seed": SEED,
        "title": TITLE,
        "boardSize": BOARD_SIZE,
        "tileSize": TILE_SIZE,
        "previewPath": str((output_dir / "preview.png").resolve()),
        "movesLimit": MOVES_LIMIT,
        "startingScore": STARTING_SCORE,
        "tiles": tiles,
    }


def manifest_key_order(path: Path) -> list[str]:
    return list(json.loads(path.read_text(encoding="utf-8")).keys())


def round_file_names() -> set[str]:
    return {"round.json", "preview.png", *{f"tile-{index:02d}.png" for index in range(1, 10)}}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def identify_size(path: Path) -> tuple[int, int]:
    result = subprocess.run(
        ["identify", "-format", "%w,%h", str(path)],
        capture_output=True,
        text=True,
        check=True,
    )
    width, height = result.stdout.strip().split(",")
    return int(width), int(height)


def render_reference_preview(output_path: Path) -> None:
    subprocess.run(
        [
          "convert",
          str(ART_PATH),
          "-resize",
          f"{BOARD_SIZE * TILE_SIZE}x{BOARD_SIZE * TILE_SIZE}!",
          "-strip",
          str(output_path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )


def render_reference_tile(preview_path: Path, solved_row: int, solved_col: int, output_path: Path) -> None:
    subprocess.run(
        [
            "convert",
            str(preview_path),
            "-crop",
            f"{TILE_SIZE}x{TILE_SIZE}+{solved_col * TILE_SIZE}+{solved_row * TILE_SIZE}",
            "+repage",
            "-bordercolor",
            "#f6eedb",
            "-border",
            "4",
            "-background",
            "#10131a",
            "-gravity",
            "center",
            "-extent",
            f"{TILE_FRAME}x{TILE_FRAME}",
            "-strip",
            str(output_path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )


def reset_generated_round() -> None:
    shutil.rmtree(GENERATED_DIR, ignore_errors=True)
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)


@contextmanager
def start_server(port: int):
    log_path = Path(f"/tmp/imagemagick-visual-puzzle-{port}.log")
    handle = log_path.open("w", encoding="utf-8")
    process = subprocess.Popen(
        ["npm", "run", "start", "--", "--port", str(port)],
        cwd=str(APP_DIR),
        stdout=handle,
        stderr=subprocess.STDOUT,
        text=True,
        start_new_session=True,
    )

    try:
        deadline = time.time() + 30
        while time.time() < deadline:
            if process.poll() is not None:
                raise AssertionError(log_path.read_text(encoding="utf-8"))
            try:
                ready = fetch_json(f"http://127.0.0.1:{port}/healthz") == {"ok": True}
            except (urllib.error.URLError, json.JSONDecodeError):
                time.sleep(0.25)
                continue
            if ready:
                yield process
                return
        raise AssertionError("server did not become ready in time")
    finally:
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait(timeout=5)
        handle.close()
