---
name: ui-cinematography
description: Create or revise cinematic UI trailers and product showcase videos from apps, screenshots or screen recordings. Use for tilted camera moves, selective focus and polished interaction demos. Skip routine in-app animation changes.
---

# UI Cinematography

Default to a silent 10–12 second, 1080p50 MP4. Follow the user's references and delivery format. When revising, preserve approved shots, timing and audio. Save a new version.

## Direct the edit

- Pick three or four moments that show a choice, its response and the result. Start on the product. Let the final action register before fading to black. Skip logos and captions unless requested.
- Keep the product’s typography and palette. Remove unrelated chrome, cursors and private data. Capture real behavior when possible. With screenshots, describe the result as a still-based showcase.
- Use one hero or two related cards. Fix tilt and lens per shot. Move in one direction, ease out and cut while still gliding. Change direction only between shots. Keep the active control sharp.
- Slide paired cards gently in opposite directions along their tilted side edges. Lock horizontal positions in the UI plane to preserve the gap. Reduce drift first if movement competes with the interaction.

## Render

Resolve scripts relative to this file. Work in a separate folder. Use uv for isolated dependencies, or Python 3.10+ with the packages listed atop each script.

Pass [render.py](scripts/render.py) tightly cropped images, screen recordings or numbered PNG folders. Each becomes a three-second shot. Use a fresh output name.

```sh
uv run scripts/render.py home.png edit.mp4 result.png -o trailer.mp4 --review
```

For custom timing or pairs, pass `shots.json` instead. Paths are relative to the JSON file.

```json
[
  {"panels":["choice.mp4"], "seconds":2.5, "zoom":1.1},
  {"panels":["edit"], "seconds":3, "tilt":0.8},
  {"panels":["before.png","after.png"], "seconds":3.5, "gap":0.055, "drift":0.028}
]
```

- Supply enough footage. Set `start` in seconds to continue from a later point. Match folder fps to render fps. For portrait use `--size 1080x1920` and favor one component per shot.
- Cards fit automatically. Zoom above 1 can crop edges. Pan alternates by default. Change `tilt` between shots for different angles (0 is flat, 1.1 is steep). Set `gap` and `drift` in card heights, `radius` in fractions of the shorter edge, or `pan` as [x,y] in camera-width units. Lower `iris` toward 0 for sharper text.
- Source audio is muted. For music use a licensed local track long enough for the cut with `--music track.mp3 --music-start 12`. Choose an offset that lands an accent on a reveal. Use `--audio-from previous.mp4` to preserve an approved AAC mix of matching length.

## Optional browser capture

Use [capture.py](scripts/capture.py) on a local demo with safe data and authorized interactions. Target a stable component. Use installed Chrome or omit the channel after installing Chromium with `uv run --with playwright python -m playwright install chromium`.

```sh
uv run scripts/capture.py http://localhost:3000 ".editor" edit --channel chrome --fill 0.3 "input" "June" --click 1.2 ".apply"
```

This writes a new PNG folder. Actions use seconds and CSS selectors. Adjust `--seconds`, `--fps` or `--viewport 1440x960` as needed. For native apps or trusted gestures use a screen recording.

## Review

Inspect the JPG from `--review` and the exported movie. Check readability, feedback, spacing and the fade. Track a static edge before each cut to catch pauses or reversals. Fix issues, deliver the MP4 and keep the shot list or command for revisions.
