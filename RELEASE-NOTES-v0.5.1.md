# Cybernetic Coherence Atlas v0.5.1 — Gibson Cockpit UX

## Key changes

- **Investigation dock**: compact `INVESTIGATE` tab near the bottom-left of the city. Open it to reveal the staged **Find / Direct / Contribute** workflow. Minimize, press Escape, or return to navigating the city to dock without losing the current form values. Pinning preserves the expanded panel while navigating.
- **Spatial Controls**: collapsible left-side toolbar. Original topology, axis mapping, visibility, name labels and scene-layer controls remain unchanged.
- **Contextual Observatory**: right panel is absent until an organization is selected; it appears as a summary, with `OPEN EVIDENCE & GEOMETRY` to expand full tabs. `INVESTIGATE`, `ADD SOURCE`, and `ISOLATE` are available as visible, keyboard-focusable buttons.
- **Explore mode**: `◇ EXPLORE` button or `G` (outside inputs) hides the instrument panels for an unobstructed view. Click `EXIT EXPLORE` or press Escape to return.
- **City interactions**: click a tower for compact summary; double-click for full Inspector; right-click for a contextual action menu. Double-click empty space to open the investigation workflow. Organization Visibility remains an accessible non-spatial alternative.
- **Camera framing**: selected towers are projected toward the widest unobstructed horizontal area; source vectors, city coordinates, and organizational models are unchanged.

## Compatibility and safety

- Shared SQLite archive, evidence review, append-only publication history, multiuser refresh, and explicit Catnap consent are preserved. No schema migration or new Python dependency is required.
- v0.5.0 browser view preferences are migrated by reading the former key when the new key is missing. The new UI defaults to an initially minimized investigation panel; on narrow screens Spatial Controls default to collapsed.
- Real companies remain **unassessed** in the absence of independently checked behavioral evidence. An organization nomination creates a construction-state entry and does not automatically ingest public web content.
- The real underlying 3D display hull is only a faceted rendering of lexical projection points, not a hypocrisy or corruption verdict.

## Run and validate

```bash
python -m polyhedra.webapp --host 127.0.0.1 --port 8766 --db /path/to/your/existing/commons.sqlite3
python -m unittest discover -s tests -p 'test_*.py' -q
node tests/webgl-scene-smoke.mjs
node tests/app-shared-smoke.mjs
```

Use the same `--db` path as your existing deployment to preserve published organizations. A real browser/GPU visual acceptance test is still recommended: full Chromium navigation was blocked by the testing environment. Static HTML/CSS layout was rendered and inspected separately.
