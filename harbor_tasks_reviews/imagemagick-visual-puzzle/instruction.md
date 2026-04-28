The prototype in /app drifted. I need the Aurora Archive tile-swap puzzle working again, and I need the generated art deterministic enough that I can diff runs without guessing whether a visual change is real.

For the round builder, running

```bash
npm run build:round -- --output-dir <absolute-path>
```

should use ImageMagick against /app/art/aurora-poster.svg, write preview.png, tile-01.png through tile-09.png, and save round.json beside them. Use the fixed layout in /app/docs/round-layout.json.

round.json must use top-level keys in this order:

- seed
- title
- boardSize
- tileSize
- previewPath
- movesLimit
- startingScore
- tiles

Use seed = "aurora-1984", title = "Aurora Archive", boardSize = 3, tileSize = 120, movesLimit = 12, and startingScore = 500. Each tile entry must include id, solvedRow, solvedCol, currentRow, currentCol, and assetPath. Tile ids are tile-01 through tile-09 in row-major solved order. previewPath and every assetPath must be absolute paths inside the chosen output directory. Re-running the builder should replace the same files without changing ids or layout.

The preview image must be a stripped 360x360 PNG produced by this ImageMagick step, in this order:

```bash
convert /app/art/aurora-poster.svg -resize 360x360! -strip <preview-path>
```

Each tile image must be a stripped 128x128 PNG built from the solved 120x120 crop of that preview with this operation order:

```bash
convert <preview-path> \
  -crop 120x120+<x>+<y> \
  +repage \
  -bordercolor '#f6eedb' \
  -border 4 \
  -background '#10131a' \
  -gravity center \
  -extent 128x128 \
  -strip \
  <tile-path>
```

Use x = solvedCol * 120 and y = solvedRow * 120. Given the same source art and layout, reruns should reproduce byte-identical preview and tile PNGs.

For the live puzzle, running

```bash
npm run start -- --port <port>
```

should keep GET /healthz returning { ok: true }, rebuild /app/generated/round if round.json or any tile asset is missing, serve GET /api/round as the current generated round.json object itself with no wrapper key, and serve / as a playable board.

The page needs data-testid="board", elements with ids moves, score, status, and timer, and one button per tile. Every tile button must carry the CSS class tile, a data-tile-id attribute, and data-slot="<row>-<col>". Each tile button should render the real generated PNG for that tile by using an img src of /generated/round/<tile-id>.png.

The board starts from the generated layout, swapping two tiles counts as one move, score starts at 500 and drops by 25 per swap, and the timer starts at 90 and counts down once per second. Solving the board before the timer or move limit expires should show Solved Aurora Archive and freeze further swaps. Reaching the 12-move limit without solving the board should switch the status to Move limit reached and freeze further swaps there too. When play is frozen, the tile buttons should use the disabled attribute so the lock is visible to the browser as well as the player.
