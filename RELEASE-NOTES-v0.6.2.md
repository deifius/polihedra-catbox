# Cybernetic Coherence Atlas v0.6.2 — Living Research Atlas

## What changed

- The Gibson City now displays source-attributed, auto-acquired **provisional excerpts** without waiting for an operator to approve or publish a company. Each passage is labeled unreviewed and cannot masquerade as reviewed behavioral evidence.
- The server automatically computes **separate, reproducible lexical shapes** for reviewed declarations (cyan) and provisional source text (violet). Catnap is not required to produce these displays. Three input passages are required for a projection; deficient inputs remain without a hull.
- Operator rejection removes rejected source excerpts from the current provisional view while retaining historical source hashes, reviewed decision events, and geometry history.
- Once verified declarations are published, their geometric projection is computed automatically. The old publication records and proposition membership remain immutable.
- Acquisition results with zero excerpts have a public display state of `needs_sources` rather than misleading `awaiting_review`, without modifying old database constraint fields.

## Upgrade

Back up the existing database **and** adjacent `acquisition-blobs/` directory. Extract the new repository into a separate directory; restart with the **existing absolute database path**, administrator-token file and `CCA_CONTACT_EMAIL` configuration. The new `geometry_history` and `geometry_snapshots` tables initialize automatically; source records and signed/hashed local events are preserved. No additional Python dependencies are required for the baseline geometry coordinator. Visit Gibson City → Source-backed; the results will appear after the server catches up and the browser refreshes.

## Boundaries

This is not an autonomous web search engine, a verified semantic corporate polyhedron, or a behavioral finding. The operator-allowlist, robots policy, document-size bounds and explicit reviewed-publication gates remain. User-submitted assertions do not become public without review. Independent witnessing and contributor signatures are not implemented.

## Tests

Run `python -m unittest discover -s tests -v`, `node tests/webgl-scene-smoke.mjs`, `node tests/app-shared-smoke.mjs`, and `node tests/review-desk-smoke.mjs`.
