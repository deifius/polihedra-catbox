# Cybernetic Coherence Atlas v0.8.4 — Holographic cooldown & gesture feel

This is a **front-end-only** follow-up to v0.8.3, informed by the supplied November 30 touchscreen screencast. It makes no SQLite migrations and changes no acquisition, authentication, provenance, or research records.

## Visual focus

- Background towers, their outlines, facade textures and polyhedra now dim through approximately **one second** of per-object animation. Each object has a stable hash-seeded procedural style, including short flickers, vertical wipes, and tessellated/diagonal mosaic fades. Selection clearing fades them back in; reducing motion turns off transitional effects.
- Real hull triangles receive subtle low-albedo face-normal diffuse shading, a restrained view-angle/specular highlight, and stronger vertex crosses under pointer focus. This is a purely visual material effect, not an organizational assessment or new semantic score.
- Selected polyhedron stays a focal target during one-finger or left-mouse orbit. Geometry mode enforces a practical zoom floor to reduce accidental clipping from large wheel/pinch events.

## Input changes

- **One finger / left-mouse drag**: orbit. No two-finger rotation was added (the user retracted that request). Cursor displacement now has reduced sensitivity and a short easing tail.
- **Two fingers / right-, middle-, or Shift+left-mouse drag**: screen-axis pan, with restrained and consistent input gain. Touchscreen midpoints are converted from client coordinates into *canvas-local* coordinates, correcting an off-axis drift bug when the canvas is below the page header.
- **Pinch / wheel**: zoom toward the gesture midpoint or cursor with gentler response. While hovering focused polyhedron geometry, the anchor is derived from the floating shape's focal plane instead of the distant ground. Two-finger twist still does not rotate.
- The Spatial Controls panel now has a saved **Navigation Feel** preset: Precise, Balanced (default), or Responsive.

## Validation

- 73 Python tests plus 13 subtests passed.
- Five JavaScript smoke suites passed. Scene assertions cover one-second dim/restore, weakened pan/pinch, zoom minimum, client-to-canvas coordinate conversion, and navigation sensitivity presets.
- Browser-level Chromium WebGL verification could not be completed in this hosted environment (`net::ERR_BLOCKED_BY_ADMINISTRATOR` on the local preview URL). Physical touchscreen, shader look, and perceived mouse haptics still require inspection on SearchSnake.

## Start with the recovered archive

Use an existing release-like directory; no DB file ships in the ZIP:

```bash
python3 -m polyhedra.webapp \
  --host 127.0.0.1 --port 8766 \
  --db "$HOME/apps/policathome-data/commons.sqlite3" \
  --require-existing-db \
  --admin-token-file "$HOME/.cca-admin-token" \
  --disable-acquisition --disable-observations
```

Remove `--disable-acquisition` and `--disable-observations` only when deliberately resuming external research. The separate `~/apps/policathome-recovery/five-orgs` history remains available for a future provenance-preserving merge; this release neither moves nor reconciles it.
