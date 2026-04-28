The prototype in /app drifted. I need the Aurora Archive tile-swap puzzle working again, and I need the generated art deterministic enough that I can diff runs.

Round builder restores:

```bash
npm run build:round -- --output-dir <absolute-path>
```

The command should use ImageMagick to generate preview.png, tile-01.png through tile-09.png, and the exact round.json manifest described in the main prompt.

The preview output must be a stripped 360x360 PNG produced with:

```bash
convert /app/art/aurora-poster.svg -resize 360x360! -strip <preview-path>
```

Each tile PNG must be a stripped 128x128 file built by taking the solved 120x120 crop from that preview, then applying the following ImageMagick operations in this order:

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

Use x = solvedCol * 120 and y = solvedRow * 120. Re-runs with the same source art and layout should reproduce the same image bytes.
