# Cybernetic Coherence Atlas v0.8.1 — Gibson Enhance & Camera Gestures

Incremental follow-up to v0.8.0. **No research schema changes; existing shared archive and provenance are preserved.** This release does not recover missing historical organizations and does not replace database-recovery diagnostics.

## Gibson camera controls

- Touchscreen: one-finger drag orbits; two-finger movement pans, pinch zooms, and twist rotates around the scene. Touch double-tap a skyscraper to Enhance.
- Mouse: primary drag orbits; shift-drag or middle drag pans; wheel zooms when the touchpad preference is set to legacy Zoom.
- Trackpad: under Spatial Controls, choose **Pan camera** or **Zoom camera** for ordinary two-finger scroll. Ctrl+scroll (often emitted by browser trackpad pinch) zooms; Alt+scroll orbits. Trackpad hardware and browser settings may alter which events are exposed; native rotation gestures are not universally available on desktop browsers.
- Keyboard `W/A/S/D` and arrow keys still move around the city; the Reset Camera button remains available.

## ENHANCE: readable floating façades

- Double-click the tower or choose **ENHANCE 2-D** in the Observatory or right-click menu.
- Multiple draggable/resizable windows can be opened; up to five remain open at once to conserve resources. A maximized mode is available. Each window is independent of the 3-D city and has four tabs: Principles, Intentions, Observations, and Analysis.
- The window displays source-linked, reviewed and provisional passages with status disclaimers; publication content is escaped and links are constrained to HTTP(S). No publisher HTML or scripts are executed inside an Enhance window.
- Less-inspired navigation: `j/k` lines, `Space/f/b` pages, `d/u` half pages, `gg/G` ends, `/` search, `n/N` search results, `h/l` tabs, `1`–`4` direct tabs, `?` help, `q` close. Pointer scrolling and scrollbar also work.

## Operator bearer token diagnostics

- Browser unlock requires the raw contents of `~/.cca-admin-token`, not the filename, shell variable name, Google login, or `Bearer` prefix.
- Administrator token must have at least 24 characters; invalid or missing configured credentials fail explicitly before initializing a new database.
- Startup prints the token file path and token length but never its contents. Password material stays in the Operator Desk tab's volatile memory; no URL or browser storage contains it.
- To diagnose against the running server, send a local `Authorization: Bearer <contents-of-file>` request to `/api/admin/session`. A 200 with `operator_authorized:true` proves the server accepts the credential. A 401 indicates mismatch or disabled operator API. A token file changed after server startup requires restart.

## Tests and limitations

- Python test suite: **73 passed, 13 subtests**.
- Five Node.js smoke suites pass, including touch gestures, touchpad preference, source-text injection escaping and independent tab structure.
- Local operator API request verified to return HTTP 200 with a valid test token.
- **A complete live GPU-browser visual test is not verified in this environment:** automated headless Chromium navigation is denied by the runtime's administrator policy. Confirm actual gestures on your touchscreen/trackpad and window placement after upgrading.

## Upgrade without losing data

Stop the old server cleanly. Confirm the exact database path by inspecting `companies` in SQLite, back up the database and both sibling blob directories, extract the new release separately, and then start with `--db /verified/absolute/commons.sqlite3 --require-existing-db --admin-token-file ~/.cca-admin-token`. Do **not** use placeholder path strings. No database files are shipped in this ZIP.

**Outstanding user-data issue:** the previously-used `/home/dafe/Downloads/polyhedra-catbox-v0.6.1-operator-review-desk/polyhedra-catbox/data/commons.sqlite3` was verified to contain only Vaisala, even though the user earlier saw eight organizations. The three pinned recovery checks are a full file search under `/home/dafe /tmp /var/tmp`, inspection of SQLite WAL/backups in the v0.6.1 data directory, and a running-server/process audit. Do not overwrite the original file until recovery is resolved.
