# Gibson City — implementation and scientific semantics

## The primary metaphor

The interface is one navigable skyline, not three isolated dashboards. A tower maps to a **legal organization record**, not an undefined corporate brand. The user can navigate from city to building to floating projection to a proposition to a public source. The first implementation retains the archive's original proposition IDs and links. The canonical future route is:

`organization → entity identity → evidence facets → abstract vectors → projection → source and version → independent review`.

### Exterior faces

| Face | Color | Permissible evidence | When no data exists |
|---|---|---|---|
| 1. Principles | Turquoise | Values, obligations, prohibitions | Unknown |
| 2. Intentions | Blue | Aspirations, goals, targets, strategies | Unknown |
| 3. Observations | Amber | Independently corroborated actions/outcomes | UNOBSERVED |
| 4. Analysis | Violet | Reviewed, evidence-supported comparisons | UNASSESSED |

All four faces scroll as clipped textures mapped to the actual 3D walls of nearby, visible buildings. Distant towers use the architectural window shader, while up to 40 nearer towers receive individually cached text textures. This is a level-of-detail limit, not a filtering of research.

### Floating structures

- **Synthetic city**: a deterministic, visibly simulated geometric test fixture with cyan declarations and amber observed meshes. It has no factual interpretation.
- **Source-backed Vaisala**: a real lexical **3D point cloud, faceted visual hull, and nearest-neighbor graph** from the shipped `tfidf_bigram_svd_3d_lexical_baseline` artifact. No independently observed cloud exists, so no amber mesh is drawn.
- **Uncharacterized nominees**: no points and no normative score, only an incomplete scaffold.

Changing axis selectors for the real point cloud uses the actual projected SVD components or one-hot proposition domain dimensions; changing the controls changes the actual point positions. The SVD variance share is displayed explicitly. The WebGL renderer creates a triangulated visual hull around projected lexical points where the projection has sufficient rank, solely as a legibility aid. It does not reconstruct full-dimensional semantics or imply a scientifically validated organizational shape; flattened and uncertain projections remain explicitly limited.

### City topology

`Semantic`: with comparable, versioned embeddings, position organizations in one cross-company feature space; never concatenate incomparable model versions. `Geographic`: place organizations by vetted coordinates and retain a jurisdiction-only state until locations are known. `Relational`: use verified ownership, commercial and governance edges and their provenance, distinguish factual links from analytic hypotheses. **In this release only synthetic mode has positions for all three types; real records use a holding grid.**

Do not encode morality as building height, color saturation, distance or beauty. At production scale, legend and uncertainty must be first-class UI elements.

### Longitudinal semantics

Two clocks are required:

- `event_at` — when the described action allegedly occurred;
- `known_at` — when the Atlas had sufficiently sourced knowledge of it.

Also retain source publication time, retrieval time, methodology version, and research publication time. Timeline playback must not leak future-known facts into earlier reconstructions. The present demo timeline is explicitly synthetic. The source-backed timeline is disabled.

### Interaction model

1. Orbit with pointer drag, zoom with wheel, pan with WASD. Clicking a tower focuses camera and Observatory.
2. Inspector tabs display evidence, geometry, immutable publication history, or compute-eligibility.
3. Click a real lexical projection point to resolve its proposition ID, full paraphrase, modality, domain, provenance and source URL.
4. Change city topology and XYZ independently of camera rotation. The tower façades are generated from the same stored evidence categories as the inspector.
5. Enter Catnap Commons and set company + focus. Priority submission never authorizes compute. Compute requires a second checkbox and explicit authorization. Tab-hidden and activity events preempt the local worker.

### Compute sovereignty and limitations

The browser pilot's bounded TF-IDF+cosine worker is useful to validate the compute lifecycle, not adequate to produce high-dimensional organizational cybernetics. Actual distributed Catnap must bring: signed workload manifests and content hashes, CPU/GPU caps, thermal constraints, independent verification, scarcity/fairness policy, policy and resource declarations, PPIP event witnessing, contributor entitlement records, dispute and settlement support. No such functionality is implied by the current browser example. WebGL renders visualization; Web Workers run lexical tasks; future WebGPU may support bounded compute on compatible hardware, but must remain independently consented.

### Release-test matrix

- `python -m unittest discover -s tests -v` — existing + new backend tests.
- `node --check web/{app,scene,catnap-worker}.js` — syntax parsing (run each file separately).
- On a real browser: test Chromium and Firefox, high-DPI zoom/pan, source-backed lexical geometry, mobile control fallback, severe GPU capability differences, pause/revoke Catnap behavior, and screenshot compare at 1440px+ and 390px.
- In production: WebGL fallback, frame-rate budgeting, instancing, raycaster picking for dense scenes, reduced-motion preference, keyboard navigation and screen-reader alternative archive views.

### Security boundaries

Backend: Python HTTP service, SQLite, fixed-path static routing, read-only lexical-artifact metadata, basic input validation and no external job execution. Local ledger: SHA-256 chain over nomination/priority/accepted-result events; not an independent witness. Public deployment is explicitly not supported without an authenticated coordinator, session/CSRF protections, rate limits, security review, and signed artifacts.

## v0.4.1: tower text and visibility

Each visible tower is textured using four 256×512 RGBA graphics pinned to its own exterior wall surfaces. The data tracks are clipped to the physical inset of each vertical face, not drawn in camera-facing HTML overlays. A time-dependent UV offset scrolls text without repeated GPU uploads; the face cache is bounded to 40 prioritized towers per frame and released when no longer near/in view. The name overlay is a separate, selectable layer (hover/selected, always/de-cluttered, or off); selection still exposes the name in the Observatory.

The organization dropdown is deliberately local state: `hiddenDemo`, `hiddenReal` and `nameLabels` are saved under the existing view preference key. Hidden companies stay in the source archive and Catnap work queue, keep their original positions, cannot be picked, and do not generate demonstration relationship lines. Hiding a selected building clears the inspector selection. Showing or focusing a company never changes another visitor's preferences.

The real city façade data is derived only from stored public proposition text, classified by proposition modality; a source-absent face or behavioral category explicitly states its unavailable status. Building faces are **not** synthetic evidence of wrongdoing. Rendering is capped for performance; distant towers retain the architectural window shader rather than unreadable text textures.

## v0.5.1: Gibson Cockpit interaction architecture

The city is the primary surface. Controls are intentionally peripheral and stateful:

- The **investigation form** is initially hidden behind a compact bottom-left dock; its three steps are Find, Direct and Contribute. Pinning prevents automatic docking during camera interaction, while explicit minimize or Escape still docks the form. Nomination and source suggestion requests continue to use the same v0.4 HTTP endpoints and operator review gates.
- **Spatial Controls** collapse into a narrow toolbar. The **Observatory** appears only on selection, first as a concise summary, expanding to full tabs on request. Closing it clears the selection.
- **Explore** mode hides all instruments temporarily and restores them without overwriting user research preferences or Catnap consent state. No interaction with the city silently enables compute.
- **Context actions** can be invoked by right-click or by accessible Inspector controls. Double-click expands evidence for a selected building; an empty double-click opens investigation without fabricating a new company.
- **Panel-aware camera framing** uses an asymmetric WebGL projection after detecting the unobstructed horizontal interval near the target. No model coordinates, organization embeddings, or scientific quantities change when a panel opens or closes.
- Browser preferences from v0.5.0 are read through a compatibility fallback and written to the v0.5.1 view-settings key. Existing archive SQLite data requires no migration for this UI release.

### Known limits

The camera occlusion heuristic is a horizontal free-space estimator rather than a full 2D visibility solver. Contextual selection in dense skylines still uses bounding-box picking rather than raycasting. The WebGL runtime needs a real GPU/browser visual acceptance test before wide public deployment. The Catnap Web Worker remains consented CPU-only lexical analysis, not automatic source harvesting or a generalized organizational assessment engine.


## v0.6: Research source acquisition

An in-city Direct action starts a server-side source acquisition job, independent of the Catnap browser worker. A new construction-state nomination also queues a job. The coordinator fetches eligible public HTTPS sources under public-host or optional restricted-host policy and conservatively matched SEC records. Source bytes and excerpt candidates are private until reviewed; city facades still reflect only previously published evidence. See [Acquisition Engine](ACQUISITION-ENGINE.md).
