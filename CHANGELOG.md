## v0.8.4 — Holographic cooldowns, low-albedo gem facets and tuned input
- Per-skyscraper ~1-second dim/reveal with stable procedural flicker, wipe and mosaic treatments; no abrupt global alpha switch.
- Face-normal lighting and restrained specular response for the research polyhedra, plus highlighted vertices under the pointer.
- Reduced two-finger pan/pinch and mouse orbit/wheel sensitivity, local-coordinate gesture anchoring and polyhedron-plane pan.
- One finger / left drag alone orbits; two-finger drag remains pan-only (no twist rotation).
- Geometry focus zoom floor prevents extreme close-ups; new persisted Precise/Balanced/Responsive navigation feel setting.
- Front-end only. See `RELEASE-NOTES-v0.8.4.md`.

## v0.8.3 — Cinematic tower focus, polyhedron views and stepped Enhance morph
- Auto-fit selected tower with anticipated polyhedron crest and ground-level base framing; alpha-dim unselected structures.
- Geometry-focused hit testing, math-axis HUD, tier/opacity controls, and 2D model metadata.
- Mouse/right/middle/Shift-drag and touch gesture parity, gesture-local zoom, face-specific double-click and outside-click dismissal.
- Retro stepped polygon-to-window morph and directional close wipe, with source HTML escaping and reduced-motion fallback.
- Keeps 3D hulls attached to moving/growing towers and preserves double-click face hits through camera animation.

## v0.8.2 — Skyscraper-centered orbit / world-anchored pan and pinch
- One-finger drag orbits the touched tower or existing selection; no required scene-center pivot.
- Two-finger translation tracks a stable world anchor horizontally and vertically, with direct visual feedback.
- Pinch zoom preserves the finger midpoint's world anchor on visible tower surfaces, ground, or a focal-plane fallback. Two-finger twist no longer changes yaw.
- Ctrl+wheel / trackpad pinch zooms around the cursor rather than the scene center, including off-axis Inspector framing.
- Camera changes only; no database schema, research data, identity or acquisition changes.

## v0.8.1 — Gibson Enhance / camera gestures / operator-token diagnostics
- Touchscreen orbit, two-point pan/pinch/twist, configurable touchpad wheel behavior.
- Modeless readable 2-D façade windows with four tabs, safe source links, search, and less/vim-like shortcuts.
- Operator token startup validation and clearer authentication errors; no token material logged or browser-persisted.
- No database schema changes; preserve the existing SQLite and blob archives.

## 0.7.1 — Source-depth parity, honest topology and transparent queues
- Documented Vaisala's 50 analyst-paraphrased statements from seven original source URLs and introduced per-company coverage diagnostics.
- Bounded topical website expansion, optional unambiguous Wikidata website leads, automatic source queue bootstrap and one-time deeper reruns of legacy completed acquisition jobs.
- Cross-company semantic text layout, categorical jurisdiction clustering and verified-relationship-only layout; neutral equal-height buildings by default.
- Running-stage summaries for source and reporting coordinators, a shared pipeline board and a smaller bounded reporting per-job workload.
- No invented observations, values, verified geography or ethical scores.

## 0.7.0 — Observed Actions discovery, source attribution and oversight

- New isolated observed-reporting queue, GDELT news discovery, original publisher acquisition and contextual Wikipedia/Wikidata identity leads.
- Third building façade, Observatory REPORTS tab and amber provisional reporting geometry. Clear separation between publisher claims and verified actions.
- Operator Desk stage 06 verifies *report attribution only* and rejects misleading/unsupported reporting with provenance-preserving event history.
- Periodic weekly deduplication per company, anti-syndication title grouping, private original-source hashes, source dates and URL provenance.
- No automated misconduct scores or claims of independent behavioral verification.

# Changelog

## 0.6.3 — Legible skyline and public HTTPS acquisition
- Moved on-screen organization nameplates from rooftop geometry into collision-aware, street-level callouts.
- Permitted eligible public HTTPS source URLs by default without per-host CLI allowlisting; kept host/IP validation, pinned TLS, robots policy, response limits, and denial of redirects.
- Added an optional restricted-host policy for sensitive deployments, plus a documented roadmap for independent behavioral news and reference data.

## 0.6.2 — Living Research Atlas: automated source visibility and geometry
- Automatically reveal bounded operator-allowlisted, machine-extracted public excerpts in the shared city as **provisional**, explicitly not reviewed, without waiting for Identity, Evidence or Publication actions.
- Compute separate reviewed/cyan and provisional/violet lexical projections automatically on a background server coordinator; Catnap is never required for this baseline.
- Use pure Python TF-IDF/cosine kernel PCA, rank-aware geometric presentation and independent model digests; keep materialized live state and append-only geometry history and provenance events.
- Operator rejection removes excerpts from the active provisional model; approved publication promotes separate reviewed declarations and triggers automatic geometry recomputation without retroactively rewriting earlier models.
- Distinguish acquisitions with no excerpts using a `needs_sources` display status; retain unchanged underlying queue state for backward compatibility.
- Preserve admin-token-gated publication, no automatic adverse findings or assessed behavior, and independent opt-in Catnap workflows.

## 0.6.1 — Authenticated Operator Review Desk
- Added review navigation, temporary operator unlock/lock and five governance stages: source inventory, excerpt disposition, evidence review, identity verification and staged publication.
- Added authenticated source-inventory and session endpoints, auditable excerpt rejection, and clear diagnostics for completed acquisition jobs that yielded zero candidate excerpts.
- Retained separate explicit gates for verified identity, reviewed source statements, approved proposals, and versioned publication; no automatic misconduct assessments.
- Added Python HTTP lifecycle integration tests and JavaScript Review Desk DOM/API/security smoke tests.

## 0.6.0 — Bounded research acquisition engine
- Persistent deduplicated server-side acquisition jobs, separate from opt-in Catnap.
- SEC company ticker/CIK matching and annual-filing discovery; explicit operator-approved HTTPS source acquisition.
- Pin-validated HTTPS source retrieval, robots checks, rate pacing, content size bounds, immutable SHA-256 source blobs, and provenance events.
- Candidate exact-source excerpts are unreviewed and require an operator to forward into the existing source-review and publication workflow.
- Added in-city Start Research button, live shared job status, and automatic queued discovery after new organization nomination.

## 0.5.1 — Gibson Cockpit UX

- Minimized the investigation workflow to a bottom-edge dock by default; optional pinning preserves the open panel while orbiting, and Escape / explicit minimize return it to the dock without clearing inputs.
- Split investigations into Find, Direct and Contribute steps without changing the shared backend publication, review, and Catnap authorization gates.
- Made the spatial panel collapsible and the Observatory selection-triggered with compact and expanded states, contextual actions and source handoff.
- Added an Explore mode (button or G shortcut), right-click per-organization actions and double-click inspection, with accessible clickable alternatives.
- Adapted the selected-tower camera frustum to unobstructed screen regions; this does not alter evidence models or semantic coordinates.
- Preserved v0.5.0 browser view settings using a compatibility read path, and preserved all existing SQLite schemas and shared-data workflows.

## 0.5.0 — Investigate workflow and readable lexical hulls
- Added an in-city investigation workflow: search, select, prioritize, nominate, and seed source suggestions without leaving the Gibson City view.
- Added construction-state real structures for newly nominated organizations and a direct handoff into Catnap Commons.
- Improved source-backed geometry rendering with readable faceted lexical hulls, translucent envelopes, bounding guides, and clearer point selection.

## 0.4.1 — Façade fitting and personal organization filters

- Render independently textured, scrolling data streams on all sufficiently visible tower faces, aligned to world-space walls rather than floating over the screen. Four color-coded faces for values, intentions, observations, and assessments; texture uploads are cached and capped for large cities.
- Source-backed city façades now display a bounded sample of the organization's existing published/source-linked declared propositions; unknown observations and assessments are explicitly unassessed. Nominations remain empty placeholders.
- Switch name labels among hover/selection-only (default), always-on with overlap suppression, or fully hidden; pointer hover and building picking ignore locally hidden structures.
- Searchable organization visibility dropdown with per-company checkboxes, reveal/focus, all/none, and solo selected; visibility and name mode persist in per-browser settings for real and demo datasets separately.
- No changes to shared publication, evidence review, task priority, or Catnap permissions. Visibility is local to one browser and cannot erase public research.
- Expanded renderer, browser interaction, and real-façade source-safety regression tests.

## 0.4.0 — Shared Gibson Commons / collaborative publication

### Implemented

- Shared single-instance SQLite archive, public revision counters and ten-second browser refresh without replacing each visitor's view preferences.
- Paginated server-side company/Atlas queries (max 150/request), on-demand server search beyond the 1,800-building WebGL cap, and publication status filtering.
- Public source suggestion form with **private** pending-review evidence inbox; operator verification and approval; explicitly reviewed, digest-locked declaration-only publications. Unapproved evidence never appears in the public company model.
- Frozen version-to-proposition memberships, preserving evidence scope for every new version and conservatively backfilling legacy v0.3 metadata.
- Exclusive, expiring Catnap task leases by organization/focus/source digest/algorithm, with release and independent recomputation on submission; unreviewed compute remains strictly separate from publication.
- Bearer-token-gated admin endpoints, local operator review rationale hashes, POST input limits and best-effort per-IP rate limits.
- Multi-connection, concurrent claim, multiuser HTTP, publication, stale-source and new client data-flow regression tests.

### Limitations

- Shared state applies to **one coordinator** only; there is no federated/mirrored sync, production identity system, signed PPIP witnesses, credits, or worker compensation.
- Operator review is neither external fact-checking nor independent corroboration; no behavioral, hypocrisy, corruption, or capture metrics are generated.
- Real GPU/browser visual testing is outstanding due to managed Chromium navigation restrictions in the build environment. Node mock smoke tests and Python HTTP integration tests pass.

See [docs/SHARED-COMMONS.md](docs/SHARED-COMMONS.md) for security, review workflows and migration behavior.

## 0.3.0 — Gibson City / Cybernetic Coherence Atlas

### Added

- Browser-native, CDN-free WebGL skyline with orbit/zoom/pan/picking, motion toggle, timeline and responsive overlays.
- Explicit synthetic 36-organization city; selectable semantic/geographic/relational layouts and XYZ axes.
- Source-backed holding-grid mode and real lexical proposition cloud for the bundled Vaisala declaration baseline.
- Four differentiated building faces, animated scrolling selected-facade text, geometry point-to-source inspection.
- Observatory, archive, Catnap Commons, methodology and provisional provenance ledger views.
- Local CPU Catnap Web Worker with explicit authorization, idle gating, manual tasks, activity interruption and revocation.
- Optional explicitly consented result submission with independent Python recomputation, digest checking and unreviewed inbox.
- Local SHA-256 event chain for nominations, priority preferences and accepted compute submissions.
- REST endpoints `/api/atlas`, `/api/ledger`, `/api/catnap/submissions`, and `/api/catnap/submit`.
- Regression and HTTP tests, cross-language worker verification, WebGL mock-render smoke test, UX/architecture documentation.

### Preserved

- Original nominations, queue, publication metadata and Python TF-IDF / truncated-SVD baseline worker.
- Source-linked proposition IDs and published archive version semantics.
- Unknown adverse findings as `null` rather than invented scores.

### Important limitations

- The real archive has one characterized organization, Vaisala, and no independent behavior dataset.
- Real-world positions, entity relationships, observed polyhedra, normative scoring and longitudinal comparisons remain unavailable.
- Synthetic city features and temporal changes are design fixtures, not facts.
- Browser contributions are CPU lexical tasks; optional intake accepts **unreviewed** algorithmic results only.
- The local hash chain has no independent witness, digital identity, compensation or dispute protocol; it is **not** production PPIP.
- No production security hardening, coordinator integration, source adapters, or real browser/GPU screenshot qualification yet.
