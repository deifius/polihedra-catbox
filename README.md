# Cybernetic Coherence Atlas — a PoliC@home Catbox

**Version 0.8.4 — Holographic Cooldowns, Gem Lighting & Camera Feel**

> No PolyC without PoliC. Culpability with clarity.

The **Cybernetic Coherence Atlas** (formerly Polyhedra) is a public-interest PoliC@home Catbox for exploring the difference between organizations' public principles, stated intentions, and independently observed behavior. It is designed for reproducible, source-linked investigation rather than automated accusations.

The primary interface is a **Gibson-inspired 3D city**, now with a collapsible cockpit that keeps the skyline visible: each skyscraper represents an organization, its four faces communicate different evidence types, and a luminous structure floats above it. Users can inspect the underlying propositions, choose spatial dimensions, change layout types, prioritize research, and optionally contribute local CPU cycles through **Catnap**.

**Crucial maturity notice:** the bundled seed dataset contains one source-characterized company (Vaisala); other organizations accumulate dynamically in the user’s shared SQLite database. There are **no verified behavioral assessments, hypocrisy, corruption, or capture findings**. The substantial fictional demonstration city is plainly marked **SYNTHETIC**; it is not a research finding or a fabricated company archive. The real record has 50 analyst-paraphrased public declarations requiring exact passage verification.

## Run the web interface

Requires Python 3.10+ and a modern browser with WebGL. **No Node tooling, CDN, login, build step, or third-party Python packages are required to browse the city.** Node is used only for optional JavaScript smoke tests.

```bash
python3 -m polyhedra.webapp --host 127.0.0.1 --port 8766
```

Open **http://127.0.0.1:8766/**.

### Explore the Gibson City

- **Synthetic City** (default): 36 explicitly fictional organizations with animated four-face façades, separate demonstrative declaration/observation mesh layers, temporal changes, and relationship lines. It's meant to make the interactive architecture fully explorable before collecting data for hundreds of real businesses.
- **Source-backed**: actual public archive entries only. The bundled Vaisala artifact is rendered as a **faceted display hull around a declaration-only lexical point cloud and neighbor graph**, **not** a validated organizational or moral polyhedron. The third face can display clearly labeled third-party reporting leads and source-attributed passages; none are established actions; newly nominated organizations appear as scaffolding, without invented assessments.
- **Topology switch**: Semantic / Geographic / Relational. In real mode, these now show source-text lexical similarities, **jurisdiction clusters (not HQ coordinates)**, and **documented relationships only** (otherwise isolated nodes). These are navigation aids, not ethical rankings or fabricated GPS. The height selector defaults to equal heights and can explicitly opt into evidence-volume heights.
- **Axis selection**: X/Y/Z independently remap synthetic organizational features or real Vaisala point-cloud coordinates (SVD components or one-hot source domains).
- **Scene navigation**: drag to orbit, wheel or touchpad to pan/zoom, WASD to pan, click a tower to open its compact Observatory; double-click a façade to open an enhanced 2-D face-specific window, right-click a tower for contextual actions, and hover a tower to reveal its name. Double-click empty space to reset the camera. Click real lexical points to inspect source-linked propositions. Right-click and double-click have keyboard-accessible toolbar and Inspector alternatives.
- **On-building data façades**: all sufficiently visible buildings (not just the selected one) receive **four independent, clipped 3D wall-texture streams**. These rotate and recede with their skyscraper walls. Content comes from synthetic fixtures in demo mode and source-linked declarations (or honest UNKNOWN/UNASSESSED placeholders) in source-backed mode. A capped texture cache avoids uploading new textures every animation frame.
- **Name label display**: **Hover / selected only** (default), **Hidden** or **Always on (de-cluttered)**. Nameplates are anchored beside street level, not over the semantic hulls floating above rooftops; the selected organization remains identifiable in the Observatory.
- **Organization visibility**: open the searchable **Organization Visibility** menu in Spatial Controls to show/hide individual towers, toggle **ALL** / **NONE**, or **SOLO SELECTED**. Use ◎ beside a name to reveal and focus its building even when hidden. Hidden buildings are also unpickable and do not produce synthetic relationship lines. These choices are kept per browser, separately for the two city modes, and survive shared archive refreshes. They **do not remove companies from the public archive or compute queue**.
- **Temporal scrubber**: simulates a changing 2017–2026 scene in demo mode. The real-world timeline is disabled until comparable historic evidence exists.
- **Contextual Observatory**: hidden until a tower is selected, then shown as a compact organization summary. Use **OPEN EVIDENCE & GEOMETRY** for the full Evidence / Geometry / History / Compute tabs; collapse or close it at any time. The inspector offers visible Investigate, Add Source, and Isolate controls.
- **Investigation dock**: a compact **INVESTIGATE** tab sits at the bottom-left edge of the viewport. Click to expand a three-step workflow (**Find → Direct → Contribute**); it retains unsent form content while minimized. Click the minimize button, press Escape, or return to flying in the city to dock it. **Pin** prevents automatic docking during navigation; explicit minimize and Escape still work.
- **Collapsible spatial tools**: the left panel collapses into a narrow control, with responsive behavior on phones. **EXPLORE** (or the G key outside of form fields) hides all instruments temporarily, including the dock.
- **Safe camera framing**: when a tower is selected, the asymmetric projection nudges the camera framing into the unobstructed region between open panels. The organization’s underlying coordinates and model remain unchanged.
- **Evidence inspector**: Principles / intentions / observations / analysis; geometry, publication history, and Catnap handoff.

The scene is rendered using **plain WebGL and JavaScript** shipped within this repository. There are no runtime CDN dependencies. Controls and evidence views use semantic HTML and are still accessible if WebGL is disabled; the 3D view itself requires WebGL.


## NEW v0.8.2 — Skyscraper-targeted orbit and anchored touch navigation

Touchscreens use one finger to orbit the **touched building**, or the selected building when touching the surrounding scene. When neither is targeted, orbit remains around the current camera target. A two-finger drag tracks the same 3-D world point under the pair's midpoint in **both horizontal and vertical screen directions**. Spreading/pinching zooms toward/away from that point rather than always zooming toward the viewport center. Two-finger twist no longer changes yaw. The anchor is the visible skyscraper surface when touched; otherwise the ground plane or a focal-plane fallback when the fingers point at the sky. Ctrl+wheel trackpad pinches also zoom toward the cursor on supporting desktop browsers. These gestures move only the camera and do not alter shared organizations, geometry, or research data.

The camera responds directly to touchscreen movement; regular mouse and keyboard controls remain available. Real hardware/OS trackpad event delivery varies, and this release was validated by the WebGL mock-projection smoke suite rather than a physical touchscreen. See [v0.8.2 release notes](RELEASE-NOTES-v0.8.2.md).

## v0.8.1 — Floating Enhance windows and operator-token diagnostics

The Gibson City supports **one-touch orbit**, **two-touch screen-aligned pan and anchor-preserving pinch zoom**, shift-drag or middle-drag pan, configurable touchpad two-finger wheel scroll (Pan camera vs Legacy Zoom), cursor-local Ctrl+scroll / trackpad pinch zoom and Alt+scroll camera orbit. The configurable touchpad mode is saved in the user's view settings where a signed-in account is available. Browser/OS touchpad gesture delivery varies; native touchscreen pointer gestures are handled separately.

**Double-click or double-tap a skyscraper** to open a separate, movable, resizable 2-D façade copy. The **ENHANCE 2-D** button in the Observatory and context menu supply explicit alternatives. Each window has Principles, Intentions, Observations and Analysis tabs and a scrollable source-linked view; multiple windows may be compared side by side. Keyboard: `j/k`, `gg/G`, `Space/f/b`, `d/u`, `/`, `n/N`, `h/l`, `1`–`4`, `?`, `q`. The window never executes external source markup or embedded JavaScript: text is escaped and outbound URLs are validated.

Operator Desk authentication remains separate from Google OIDC. **Paste the contents of `~/.cca-admin-token`**, not the filename, a literal `$admin-token`, or a Google login token. The server now checks the administrator token's existence and minimum 24-character length at startup, and reports its resolved filename and length without printing the token. The HTML desk provides a clearer diagnostic on failed unlock; the token stays in this tab's memory only. `--require-existing-db` is strongly recommended when upgrading. See [v0.8.1 release notes](RELEASE-NOTES-v0.8.1.md).

## NEW v0.8.0 — Research Operations, Identity and Personal Queues

**My Atlas & Operations** adds storage telemetry (SQLite + WAL + both source-blob stores), sampled historical sizes, unique document counts, extraction yield, and recent outbound requests aggregated by minute / host / pipeline. Server outbound requests are attributed to the signed-in user who queued a job, or system/anonymous; browser IP addresses and full URLs are not recorded in this telemetry table. Retention defaults to 14 days. Guest visitors see aggregate counts; signed-in users can see their own attributed activity. Operators can query a separate bearer-token protected per-user breakdown.

**Optional Google OpenID Connect login:** when configured, `Sign in with Google` creates a local session from a cryptographically verified Google identity token. No Google Drive/Gmail/calendar permission is requested, and Google access/refresh tokens are not retained. Signed-in contributors can save private city views and persistent per-user investigation shortlists; the public Atlas and queue remain shared. Without Google configuration, existing guest workflows continue to work.

**Database safety:** startup now prints the resolved database path and number of organizations, **rejects empty `--db` paths**, and supports `--require-existing-db` for upgrades. An empty `--db "$OLD_DB"` used to allow a temporary SQLite database, which could look like the original records vanished; the original file was not changed. When upgrading, always use `--require-existing-db --db /absolute/path/to/commons.sqlite3` and keep both blob folders beside that database.

Read [Telemetry, authentication and data storage](docs/TELEMETRY-IDENTITY.md) and [v0.8.0 release notes](RELEASE-NOTES-v0.8.0.md). Optional authentication dependencies: `pip install -r requirements-auth.txt`.

## NEW v0.7.2 — Recover archived filings and make research actionable

The v0.7.2 source extractor can recover provisional passage candidates from nested `div`/`span` SEC/iXBRL-style HTML. A bounded archive-replay worker reads the original SHA-256-checked files in the existing database's sibling `acquisition-blobs` directory. It does **not** need network access, reset review decisions, or publish findings. New candidates are provisional and can be reviewed in the authenticated Operator Desk. Source cards now show extractor diagnostics and duplicate SEC downloads no longer inflate the company's research-coverage counts.

Acquisition and observed-reporting job cards include contextual links to the relevant review stage, source diagnostics or alternate-source entry. Reporting retry exhaustion displays the next scheduled UTC week rather than encouraging another blocked request. A saturating Research Growth building-height setting makes the first substantive sources noticeably increase tower height; growth slows as evidence accumulates. An Equal Height view remains available. **Height is never an ethical or company-size assessment.**

Read [RELEASE-NOTES-v0.7.2.md](RELEASE-NOTES-v0.7.2.md) for testing, limitations, and upgrade details.

## NEW v0.7.1 — Research-depth parity, layouts and job progress

Newly nominated companies and eligible older projects gain an automatic source-depth pass whenever the acquisition coordinator is enabled. The coordinator can obtain a cautious Wikidata website **lead** and expand one eligible HTML seed into up to six topical same-host URLs. See [Source-depth parity and topology notes](docs/RESEARCH-COVERAGE-AND-LAYOUT.md).

The Observatory and Direct panel show research counts alongside Vaisala's 50-paraphrase/7-URL reference; the Catnap Commons shows stage-by-stage acquisition and reporting jobs. Counts are **not** quality scores or claims of complete characterization. Research proceeds provisionally; publication and misconduct findings remain subject to explicit oversight.

## v0.7.0 — Observed Actions discovery (public reporting, not verified conduct)

The Atlas now supports a **separate reported-coverage discovery stream**. It is automatically queued for existing organizations on server startup and for each new nomination. A weekly refresh creates at most one discovery job per company per ISO week; choosing **Investigate → Direct → DISCOVER REPORTED ACTIONS** reprioritizes the current week's job. The coordinator runs server-side and does not require browser Catnap authorization.

The pipeline uses GDELT DOC 2.0's bounded JSON article list to locate news, fetches a small number of the **original publisher URLs** under the same robots/HTTPS/public-IP checks as the declaration acquisition engine, and extracts a short paragraph only when the organization is mentioned along with an action term. Wikidata and Wikipedia search APIs supply **unverified entity context links**, not evidence of behavior. No full article is republished in the public interface; retrieved bytes are privately hashed and stored under `observation-blobs` beside the SQLite database. The user-facing Atlas shows short attributed passage previews with original URLs. Source-specific legal/licensing requirements remain an operator responsibility.

- **The third building face** displays explicitly marked *provisional publisher reporting* or *news search leads*, never unquestioned observed actions. The geometric amber layer is a lexical projection of fetched publisher passages, **not a verification that events occurred**. If fewer than three passages are available, no shape appears.
- **The Observatory's REPORTS tab** shows the original publisher, discovery timestamp, URL, excerpt or lead status, and a link to fetch the full report inventory.
- **Operator Desk → 06 / REPORTED ACTIONS** lets authorized operators verify source attribution or reject an unsuitable report with a 20–1500 character rationale. These actions do not create behavioral verdicts or publish misconduct scores. Rejections remove reports from the active view but retain provenance events and old geometry history.
- Syndicated headlines are collapsed in the public visualization by normalized title fingerprint. Reposts do **not** count as independent corroboration. GDELT's `seendate` is a discovery/indexing timestamp, not necessarily the date of the event.
- Existing v0.6.3 evidence and snapshots are preserved: the initializer creates **new, separate SQLite tables** for reporting, rather than rewriting the declaration archive.

Configure `CCA_CONTACT_EMAIL` to enable acquisition and reporting coordinators. To temporarily disable reporting while still acquiring declarations, add `--disable-observations`; to disable both, use `--disable-observations --disable-acquisition`. In restricted-host mode, discovery endpoints and publishers must be explicitly allowed, so the default `--source-host-policy public` is better suited to this pilot; it **still** blocks private IPs, unsafe DNS, disallowed robots, redirects, unsupported content and oversized responses.

The engine is **not** a source-reliability classifier, independent corroborator, court-record interpreter, or corruption detector. Article retrieval often fails for legitimate reasons (robots, paywalls, redirects, rate limits), and zero reports is a valid outcome. See [Observed Actions Engine](docs/OBSERVED-ACTIONS.md).

## Automated acquisition, provisional city and Operator Review Desk (v0.6.2)

A visitor can **Create Construction Site** (automatically enqueues a bounded research task) or select an existing organization in **Investigate → Direct → START RESEARCH ACQUISITION**. This uses a persistent SQLite job queue. It is **not** Catnap and does not require keeping the browser tab open. The coordinator will start only if a real operator contact address is configured:

```bash
export CCA_CONTACT_EMAIL='operator@your-domain.example'
python3 -m polyhedra.webapp --host 127.0.0.1 --port 8766 \
  --db ./data/commons.sqlite3
```

Supply your actual operator contact email, **not** the placeholder above. Public HTTPS hosts are permitted by default, subject to the network/robots safeguards; host-by-host CLI flags are no longer necessary. A named public company can be matched using the SEC company ticker index, then its SEC submissions metadata and a recent primary annual filing are fetched when permitted. A private company currently requires a specific public HTTPS page URL in the **Direct** panel; the coordinator does not yet discover that company’s website on its own. No generic web search engine, crawling arbitrary discovered links, or automatic *reviewed publication* is implemented yet. Successfully extracted public-source passages become visible automatically in the shared city as **unclassified, unreviewed provisional excerpts**, without a human operator first approving them. SEC index matches are *leads*, not identity verification.

Use `--disable-acquisition` to keep queueing tasks without starting a network worker. Status is available through `/api/acquisition/jobs`, and the operator-only excerpt inbox at `/api/admin/acquisition/excerpts`. The operator can review, reject or forward an exact candidate excerpt into the **reviewed declaration** pipeline. That governance workflow is independent of the already-visible **provisional** city layer, and no unreconciled or unverified excerpt becomes a reviewed organizational claim merely by appearing in the city. Review/administrative APIs are documented in [`docs/ACQUISITION-ENGINE.md`](docs/ACQUISITION-ENGINE.md).

**Network safety:** HTTPS only, public DNS IPs with pinned connections, robots.txt checks, bounded response size, no automatic redirects, and polite pacing. The default policy accepts eligible public HTTPS hosts; add `--source-host-policy restricted --allowed-source-host www.your-company.com` for an exact-host allowlist. Start with `127.0.0.1` rather than exposing a public unauthenticated server. The local hash ledger is not independently witnessed PPIP.

### Living Atlas model computation (new in v0.6.2)

Every running server starts a **local background geometry coordinator**, independent of browser Catnap consent. It notices changes to eligible reviewed propositions and publicly acquired, unreviewed source excerpts; computes bounded, reproducible **TF-IDF cosine kernel principal coordinates** from each evidence tier; and stores the output in SQLite. No scikit-learn installation is needed for this deliberately modest lexical baseline. The city refreshes approximately every 10 seconds. A minimum of three distinct source-linked passages is required; fewer means **no shape**, not an invented 3D volume.

The declaration geometries are strictly separated:

- **Cyan — operator-reviewed declarations**, based only on the frozen proposition memberships of operator-reviewed publications. Projections are regenerated automatically after publication.
- **Violet — provisional public-source text**, based on the currently permitted, unreviewed acquired excerpts and preliminary baseline material. Excerpts appear automatically, with their exact source links and conspicuous provisional labeling. No claims about *actual organizational behavior* are inferred.

Operator decisions remain reversible via *new audit events*: rejected excerpts disappear from the **current active provisional projection**, while the original source blob, event chain and earlier model inputs remain in historical records. The current cached `geometry_snapshots` table is an active materialized view; append-only `geometry_history` records each new digest/method and is supplemented by the local provenance ledger (not yet independent PPIP witnessing). User-submitted free-form suggestions are **not** automatically publicly broadcast; only acquired excerpts from publicly routable, robots-permitted HTTPS sources enter the provisional layer. This precaution avoids publishing unchecked third-party allegations as attributed evidence.

The lexical projection **does not produce ethical scores, verified observed-action models, semantic cross-company comparisons, or a verified high-dimensional ethical polyhedron**. It simply renders reproducible geometric structure from source text. For a public server, add stronger protections against source poisoning and content abuse, and perform a security review before exposing broad acquisition permissions.

### Operator Review Desk

Open **OPERATOR DESK** from the top navigation. The review interface is protected by the existing administrator bearer token; no extra user accounts or external identity provider are required for this local pilot.

To enable review access, generate a private 32-byte random token, configure it for the webapp, and restart using the **same SQLite database**:

```bash
umask 077
python -c "import secrets; print(secrets.token_urlsafe(48))" > ~/.cca-admin-token
export CCA_CONTACT_EMAIL='YOUR-REAL-OPERATOR-EMAIL'
python3 -m polyhedra.webapp --host 127.0.0.1 --port 8766 \
  --db ./data/commons.sqlite3 --admin-token-file ~/.cca-admin-token
```

You can keep using `--allowed-source-host` options if needed. Open the Desk, paste the token, click **UNLOCK DESK**, and select an organization. Token material stays only in the current tab's JavaScript memory, is cleared on lock/pagehide, and is never written to localStorage or a URL. For remote operation, put the application behind **HTTPS and an authenticated reverse proxy**; remote insecure HTTP deliberately blocks operator login in the UI.

Five explicit tabs take the operator from **Acquired Sources → Excerpts → Evidence → Identity → Publication**. These are **oversight and promotion**, not gates blocking provisional visualization. Source records include their original URL, content type, byte count, SHA-256 and excerpt count. Zero-excerpt acquisitions (such as SEC JSON index pages with an oversized 10-K) show an explicit diagnostic and cannot be magically reviewed into declarations. Rejecting an excerpt requires a rationale and creates a provenance event. Forwarding an excerpt still requires a **second evidence review**. Identity verification and proposal approval remain separate gates, with explicit confirmation at publication.

A source acquisition with zero candidates can be retried as a **new URL-specific job**: select the company in Gibson City → Investigate → Direct, provide a smaller, permitted public HTML/regular-text page, and click **Start Research Acquisition**. You no longer need a per-host launch flag in the default public-host mode. Do not raise the document-size limit without evaluating operational and security impacts. This release does not include PDF parsing, unbounded crawling, or automatic behavioral conclusions. Bounded Wikidata website leads and GDELT/Wikipedia reporting discovery are implemented separately, with explicit limitations.

## Shared research commons (v0.4 through v0.7.1)

**All visitors connected to the same hosted server see the same growing public archive.** Organization nominations and priorities share one SQLite database; proposed public-source declarations enter a private reviewer inbox. An authorized operator checks the original sources and legal identity, approves the evidence, then explicitly reviews and publishes an immutable version whose proposition membership is recorded. New acquired excerpts populate the provisional source-backed city after the browser checks for changes (approximately every 10 seconds). Reviewed publication separately populates the cyan declaration layer. Browser-specific topology/axis/label/visibility selections do not alter anyone else's view.

- Paginated `/api/atlas` and `/api/companies` (150 maximum per page), plus `/api/status` revision tracking. The 3D city caps on-screen records at 1,800 while searchable archive data remains server-side.
- Distinct publication states: `not_published`, `preliminary_unreviewed`, and `operator_reviewed_published`. Review signifies a named operator process **not independent scientific or PPIP witnessing**.
- A new public **source-suggestion form**, private moderator inbox, admin-token-gated identity verification, evidence review, version proposal/review/publication, and immutable version-to-proposition mappings.
- Shared Catnap scheduler with source-digest-specific 120-second work leases: multiple opted-in browsers coordinate before doing duplicative tasks. Direct, unshared local-only analysis remains possible.
- Existing database files are migrated in place; retained v0.3 data and lexical artifacts are not discarded. Backfill of legacy snapshot memberships is necessarily approximate; see [shared commons operations](docs/SHARED-COMMONS.md).

**This is a single shared Atlas instance, not multi-host federation or a public production service.** For review procedures, API contracts, persistent storage, HTTPS reverse-proxy requirements, and complete limitations see [docs/SHARED-COMMONS.md](docs/SHARED-COMMONS.md).

## Community research and Catnap

The Catnap Commons preserves the existing v0.2 functionality and adds shared coordination:

- Nominate an organization (not an independently verified listing).
- Save a company-specific research focus and priority (1–5).
- Inspect the shared research queue. Unverified nominations are **not** compute-eligible.
- View a hash-linked, append-only **single-server** ledger of nominations, priority preferences, suggestions, reviews, and publication events (not independent PPIP).

**New browser Catnap pilot:** with explicit authorization, a dedicated local Web Worker can perform *real TF-IDF unigram/bigram and cosine nearest-neighbor comparisons* on the source-linked propositions for a selected eligible organization. Visitors can run one analysis immediately, or allow already-authorized Catnap to run when **the visible page** has been inactive for a selected duration.

- **Directed:** analyze the selected eligible organization.
- **Commons:** analyze eligible organizations from the ranked queue.
- **Hybrid:** first directed, then commons.
- Work is paused/terminated on interaction and when the tab is hidden; revocation terminates the worker.
- The worker avoids rerunning an identical source-company/focus combination in a session. CPU pacing is an interval between tasks, **not** an enforceable percentage cap.
- Results display local input SHA-256, comparisons, and status. A **second optional checkbox** allows the browser to claim a shared work lease and submit to the hosted instance, which re-computes the neighbor graph in Python, rejects mismatches, and stores matching results in an **unreviewed inbox** with an append-only local event. They are never automatically published, independently witnessed, credited, compensated, or accepted as authoritative research. The browser worker does not use GPU and cannot enforce thermal ceilings or Unix niceness.

**Inactivity is not consent.** Saving a preference does not start compute. The `--consent` command below is a separate explicit local authorization for the Python worker, and is not triggered by browser controls.

### Run the original Python lexical worker

```bash
python -m pip install -r requirements-worker.txt
python -m polyhedra.worker --company vaisala --consent
```

The CLI requests the lowest standard Linux niceness (+19) where available; it does not enforce CPU or thermal limits. This runs the v0.2 scikit-learn TF-IDF bigram cosine / truncated-SVD baseline, creates a **preliminary, unreviewed** version `0.2-lexical-baseline` in the local archive (not an operator-reviewed publication), and writes `artifacts/vaisala-lexical-v0.2.json`. Re-running the same publication version intentionally refuses to overwrite it.

## Evidence and integrity boundaries

1. **Four façades**: values/principles, public goals/intentions, independently sourced observations, and reviewed analyses. Empty evidence categories are visibly *unknown*, not negative.
2. **Embeddings and diagrams**: a semantic projection is a projection of a model, not the underlying model itself. Nearest-neighbor similarity cannot prove capture, corruption, or hypocrisy. SVD on analyst paraphrases is particularly preliminary.
3. **Behavioral findings**: contradiction, omission, displacement, capture, and corruption require disaggregated evidence, alternative explanations, independently checkable sourcing, and human review. No such results are computed or displayed in the source-backed release.
4. **Versioning**: v0.4 operator-published versions freeze their proposition IDs, retain source hashes and reviewed status, and must not be silently revised. Corrections require new linked versions; review is not independent verification.
5. **PPIP**: a single-server SHA-256 hash chain protects recorded events against accidental reordering and mutation. **It is not independently witnessed or digitally signed.** Full PoliC Provenance and Integrity Protocol (PPIP), contributor identities, cross-node attestations, entitlement proofs, and dispute handling remain outstanding.
6. **Security**: the HTTP server allows only explicit static paths and API endpoints, sets a restrictive Content Security Policy, escapes untrusted HTML, validates preference inputs, and forbids artifact-path reads outside `artifacts/`. This does not make the demonstration production-safe. Exposing it publicly still requires a reverse proxy with HTTPS, authentication/authorization policies, stronger abuse controls and rate limiting, threat modeling, audits, and production coordinator integration. Privileged review routes have a bearer token but no individual reviewer identities.

## Architecture

```text
web/
  index.html          Single-page HTML controls and distinct City/Archive/Commons/Review/Methodology views
  style.css           Responsive, dark cybernetic interface
  app.js              Data/model binding, facade/evidence viewer, preferences, Catnap consent and queue
  review-desk.js      Tab-local operator authentication and governed evidence/publication controls
  scene.js            Dependency-free WebGL city, 3D picking, camera, moving towers and projections
  catnap-worker.js    Opt-in CPU TF-IDF/Cosine analytical task (browser-only, not published)
polyhedra/
  webapp.py           Standard-library HTTP/static/API server
  atlas.py            Evidence-honest real organizational city payload
  commons.py          Existing SQLite archive, nominations, priorities, publications
  provenance.py       Local SHA-256 event chain, verifier, public metadata view
  submissions.py      Optional browser-result intake, independent algorithmic recheck, inbox
  shared.py           Multiuser revision and pagination, sourced suggestion review, publication, leased tasks
  acquisition.py      Bounded source acquisition, SHA-256 document inventory, excerpt disposition
  worker.py           Existing opt-in sklearn projection/neighbor worker
  cli.py, archive.py  Existing offline profile/scheduler interfaces
artifacts/             Bundled lexical baseline, overwritten only by deliberate local worker publication
polic.yaml            Catbox resource and constitutional declaration
tests/                Original and added integration/regression tests
docs/GIBSON-ARCHITECTURE.md   UX, semantics and roadmap
docs/SHARED-COMMONS.md        Shared-server operation, publication procedure and API
RELEASE-NOTES-v0.6.3.md        Street-level name labels and safe public-host retrieval
RELEASE-NOTES-v0.7.0.md        Independent reporting discovery and operator review
RELEASE-NOTES-v0.6.2.md        Automated provisional city, geometry and oversight semantics
RELEASE-NOTES-v0.6.0.md        Original acquisition workflow and safety limits
RELEASE-NOTES-v0.5.1.md        Prior cockpit controls and test notes
```

### Read the local API

```bash
curl -s http://127.0.0.1:8766/api/atlas
curl -s http://127.0.0.1:8766/api/archive
curl -s http://127.0.0.1:8766/api/company/vaisala
curl -s http://127.0.0.1:8766/api/queue
curl -s http://127.0.0.1:8766/api/ledger
curl -s http://127.0.0.1:8766/api/catnap/submissions
```

`/api/atlas` also includes short source-derived four-face text arrays for GIS-aligned skyscraper textures; no observational or adverse findings are manufactured. `/api/atlas` is paginated (default 75, max 150; follow `next_offset`) and includes organization metadata, declaration counts, null adverse classifications, any safe lexical projection and research queue. `POST /api/nominate` and `POST /api/preference` retain the v0.2 schema. `POST /api/research/suggest` accepts new source-linked suggestions into a private inbox, never directly into the published archive. `POST /api/catnap/submit` accepts only reproducible, source-digest-matching results into the unreviewed inbox; it does not publish assessments.

## Test

```bash
python -m unittest discover -s tests -v
node --check web/app.js
node --check web/scene.js
node --check web/catnap-worker.js
node tests/webgl-scene-smoke.mjs
node tests/app-shared-smoke.mjs
```

The Python regression suite tests the original compute/archive behavior, cross-language browser-worker output verification, and the new Atlas payload, local event-chain tamper detection, and HTTP endpoints. The JS syntax checks are supplementary; full GPU/browser compatibility should be verified on target platforms before public rollout.

## Next milestones

1. **Source adapters**: independently verified legal identities; SEC/GLEIF, country registries, international filings; timestamps, licensing, crawl/quotation rights.
2. **Comparable models**: shared, multilingual model protocol with explicitly versioned vector spaces; geometry reconstruction and source-linked uncertainty.
3. **Observation corpus**: reviewed, independent action/outcome events, time-window semantics, corrections, right-to-contest workflow, and diverse evidence; only then design cautious disagreement indicators.
4. **Real topologies**: verified headquarters for geographic mode, cross-organization comparable embeddings for semantic mode, independently sourced edges for relational mode.
5. **History**: as-of and learned-at time axes, immutable publication playback, mergers/acquisitions, changing legal entities and analytic methodology.
6. **Distributed Catnap**: coordinator queue, workload signatures, independent result verification, CPU/GPU caps, native resource enforcement, signed append-only PPIP with independent witnessing, compensation and dispute/accounting protocols.
7. **Scalability**: batched instancing and geometry level-of-detail for 600+ organizations, streaming data, accessible non-3D alternatives, performance profiling.

BSD-3-Clause license; assess third-party source and derived-document rights independently before use in production.
