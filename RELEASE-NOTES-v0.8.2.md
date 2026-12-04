# Cybernetic Coherence Atlas v0.8.2 — Anchored Gibson Camera

## Gesture behavior

- **One finger on a building:** orbit around that building's current 3-D center. **One finger on empty space:** orbit around the currently selected tower when available, otherwise the current view target. Tap selection and double-tap Enhance still work.
- **Two fingers moving together:** screen-space 2-D tracking of a fixed world point, including horizontal and vertical motion. Moving two fingers no longer changes yaw.
- **Pinching or spreading:** decreases/increases distance around the world point under the fingers' midpoint. The original point continues to project beneath that midpoint after camera updates.
- **Reference point:** choose the visible tower surface when it intersects the screen ray; otherwise intersect the ground, falling back to the camera's focus plane for the sky. No company coordinates are invented.
- **Trackpad pinch** (`Ctrl` + wheel as reported by compatible browsers): zoom toward the cursor. Ordinary two-finger trackpad scrolling continues to follow the existing Pan/Zoom preference. Native trackpad rotation gestures are browser-dependent and intentionally not required.
- **Inspector framing:** gesture rays account for the shifted projection used to keep a selected tower beside open panels.

## Scope and verification

Only `web/scene.js`, on-screen gesture instructions, version metadata, tests and documentation were changed. The ZIP contains **no live SQLite databases or blob stores**. The browser's `touch-action:none` rule remains in place to avoid native touch scroll competing with camera control.

The WebGL mock-render test checks touched-tower orbit, off-center pinch anchoring, horizontal/vertical two-finger tracking, no accidental twist rotation, cursor-local Ctrl+wheel, and off-axis selection. All existing Node and Python suites are run before packaging. This is not a full physical touchscreen or browser GPU test; verify on your actual hardware.

## Upgrade against the recovered eight-organization archive

Keep your recovered archive at `/home/dafe/apps/policathome-data/`. Stop v0.8.1 cleanly, back up that entire data directory, then start v0.8.2 with:

```bash
python3 -m polyhedra.webapp \
  --host 127.0.0.1 --port 8766 \
  --db "$HOME/apps/policathome-data/commons.sqlite3" \
  --require-existing-db --admin-token-file "$HOME/.cca-admin-token" \
  --disable-acquisition --disable-observations
```

Acquisition and observed-reporting can remain paused while the separate five-organization research branch is reconciled with the active archive. Do not replace the active database by moving a versioned repository folder.
