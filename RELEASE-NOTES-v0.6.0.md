# Cybernetic Coherence Atlas v0.6.0 — Research Acquisition Engine

## Now implemented

- Server-side research queue that persists after a visitor closes the browser. New nominations enqueue an acquisition job; existing organizations may explicitly start another by focus and approved public URL.
- Deduplication by organization, research focus, and optional source URL.
- Official SEC company index lookup (unique exact ticker or normalized name) and retrieval of a submissions record and one annual filing when accessible under rate and safety policies.
- Optional exact HTTPS source URL acquisition, restricted to operator-approved hosts.
- Storage of source bytes by SHA-256 and extraction of paragraph-sized *unreviewed* candidate public statements. Quotes preserve source URLs and hashes. No automatic domain/ethical/behavioral labels are attached.
- Authenticated operator excerpt inbox and forwarding into the pre-existing, separate source-review pipeline.
- Dedicated status view in the Direct investigation step. Catnap remains optional and separate.

## Deliberate limits

- Configure a genuine `CCA_CONTACT_EMAIL` to enable the worker. Without it, jobs queue but do not fetch.
- SEC matching can fail, especially for private organizations; the coordinator does not fabricate matches.
- No search engine integration, PDF text extraction, recursively following links, model inference, or automatic publication. Only allowlisted HTML/text/JSON sources are supported; large or redirected documents can fail safely.
- The provenance ledger is local SHA-256 linked, not independently witnessed PPIP.

See `docs/ACQUISITION-ENGINE.md` for setup, endpoints and review process.
