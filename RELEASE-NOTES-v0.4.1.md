# Cybernetic Coherence Atlas v0.4.1 — Architectural Façades & Visibility

This is a drop-in revision of v0.4.0 Shared Gibson Commons. It preserves the research archive, operator-reviewed publication pipeline, Catnap consent and shared task leases, PPIP pilot ledger, and existing single-server SQLite storage model.

## Gibson City improvements

- **True on-building text streams:** near/in-view buildings (not only the selected tower) receive four colored, scrollable WebGL textures correctly mapped to their exterior faces. Text is clipped and hard-wrapped to face width. A distance/visual-size level-of-detail test with a 40-tower cache keeps far skyscrapers on the original luminous window shader. Motion pause freezes the scrolling.
- **Source-backed façades:** the server supplies a small set of existing source-linked public declarations for the first two faces; no independently ingested actions or normative scores are invented on the last two faces. The fictional city retains its clearly marked synthetic test data.
- **Quieter nameplates:** default `Hover / selected only` replaces always-visible labels. `Hidden` removes nameplates entirely; `Always on` uses overlap suppression. Names remain available via the Observatory and searchable organization list.
- **Organization visibility dropdown:** filter by organization name/ticker, show/hide a tower, show all, hide all, solo the selected tower, or reveal/focus one via ◎. Hidden towers cannot be picked or generate synthetic relational lines; their locations remain stable.
- **Browser-private controls:** label display and hidden-company sets are saved separately for fictional and source-backed cities in localStorage. None of these display choices changes the shared research archive, research queue, source evidence, or other visitors' views.

## Getting started

```bash
python -m polyhedra.webapp --host 127.0.0.1 --port 8766
```

Navigate to `http://127.0.0.1:8766/`, then choose **ORGANIZATION VISIBILITY** in the left Spatial Controls panel. The **ORGANIZATION NAMES** dropdown appears under Display Layers. All scene controls remain compatible with v0.4.0.

To update an existing instance, preserve the existing SQLite DB and external secrets, deploy the new source tree, and restart the service. If the browser shows the previous version, reload the page. **Do not overwrite your persistent database with an empty ZIP extraction directory.**

## Tests and caveats

- `python -m pytest -q` — 32 Python tests passed.
- `node tests/webgl-scene-smoke.mjs` — WebGL mock-render and texture/visibility test passed.
- `node tests/app-shared-smoke.mjs` — DOM/API integration, visibility, focus, consent baseline and refresh behavior passed.
- Full Chromium visual/screenshot validation could not run in the packaging environment because browser navigation to localhost is blocked by administrator policy; verify wall text legibility and hover on a real GPU/browser before exposing publicly.

The existing source-backed Atlas is still a preliminary declaration-only pilot with a single characterized company (Vaisala). Nothing in this release is a validated assessment of hypocrisy, corruption, or capture. A single hosted server is shared among its visitors, but independent servers do not yet federate.
