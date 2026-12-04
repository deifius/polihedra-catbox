# Cybernetic Coherence Atlas v0.8.3 — Inspector Focus & Geometry HUD

This is a *front-end-only* update built on v0.8.2. It does not alter database schemas, provenance records, source blobs, operator identity, acquisition, or Google sign-in.

## Inspection behavior

- One click/tap selects a skyscraper and smoothly frames its actual base, roof and **enabled** floating geometric tiers. Camera distance and target are fitted together to the visible viewport instead of forcing the same distance for all building heights. The framing anticipates the final animated building height so its polyhedron does not get clipped as research growth completes.
- All other buildings, wall textures, edges and their geometric overlays render with reduced alpha. The selected structure stays emphasized. Hover labels still provide visual navigation.
- Clicking a floating hull selects **geometry focus** independently of tower focus. The Geometry HUD offers Free, X, Y, Z, XY, XZ and YZ viewing directions; a model-tier selector; and hull opacity. A dedicated 2D model-info window exposes the mathematical projection axes, point/facet counts and the evidence tier without claiming to infer ethical dimensions. Source records remain labeled as reviewed/provisional/publisher-reported.
- The Geometry HUD occupies the side cockpit region on larger displays, leaving the main geometry in the unobstructed center. Its Close/Return-to-Tower controls restore the whole-tower framing.

## Input equivalence

- One finger or left-mouse drag: orbit around the touched/selected skyscraper or focused polyhedron.
- Two-finger drag or right/middle/Shift+left mouse drag: pan horizontally and vertically.
- Pinch/spread or wheel/Ctrl+touchpad pinch: zoom at the gesture midpoint or mouse cursor, preserving the world anchor. Mouse-wheel two-finger trackpad scrolling remains configurable (pan/zoom) in Spatial Controls.
- Tap/click: select and frame. Double-tap/double-click a façade: expand the **hit-tested face** into Enhance. Double-tap/double-click the geometry: inspect the model in 2D. Double-click empty space resets the camera.
- The first click's original face/quad is kept during the double-click interval even if camera motion has already begun; a small move threshold avoids interpreting a drag as a click.

## Enhance: façade → 2D

- Lift the actual projected façade polygon into a rectangular, scrollable, movable and resizable window. Face-specific cyan/blue/amber/violet colors and clipped terminal typography echo the original wall panels. The opening uses a short stepped 1990s-style scale/clip morph.
- Clicking or tapping anywhere outside all active Enhance windows dismisses the topmost window without clicking through the 3D scene. Close/`q`/Escape are also supported.
- Close uses a directional stepped wipe and retracts toward the captured face when possible, falling back to a directional dissolve for non-face windows. Motion-reduction settings disable the animation.
- All sourced information remains escaped HTML with only validated http(s) source links; no acquired HTML, JavaScript, or event handlers execute inside Enhance.

## Validation and limitations

- Python tests: 73 passing, including 13 subtests.
- JavaScript smoke suites: five passing, with new assertions for tower framing, mouse pan, geometry hit tests/view axes, animated hull position tracking, façade hit origin, controlled face-to-window morph, source escaping, and dismissal.
- Automated WebGL browser navigation was blocked by the environment; physical multi-touch, exact GPU transparency, animation aesthetics and browser-specific right-click timing **still require manual verification on SearchSnake**.
- The axis HUD orients the camera along the displayed model's **mathematical world axes**. It does not fit a new model to semantic concepts and does not calculate organizational misconduct, ethical rankings, or independently verified observed behavior.

## Run with the user's restored persistent archive

From this release directory:

```bash
python3 -m polyhedra.webapp \
  --host 127.0.0.1 --port 8766 \
  --db "$HOME/apps/policathome-data/commons.sqlite3" \
  --require-existing-db \
  --admin-token-file "$HOME/.cca-admin-token" \
  --disable-acquisition --disable-observations
```

The disabled acquisition flags match the currently verified restoration state; remove them only when you intentionally resume public-source acquisition and reporting discovery. Keep `$HOME/apps/policathome-recovery/eight-orgs` and `five-orgs` intact until the independent evidence histories are reconciled.
