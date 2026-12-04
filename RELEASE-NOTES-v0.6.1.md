# Cybernetic Coherence Atlas v0.6.1 — Operator Review Desk

- New **OPERATOR DESK** navigation, with a temporary, in-memory bearer-token unlock and a Lock/Clear control.
- Five distinct review stages: Acquired Sources, Excerpts, Evidence, Identity, Publication.
- Authenticated `/api/admin/acquisition/sources` displays original URLs, SHA-256, sizes, kinds, excerpt counts, and source-fetch diagnostics, including valid zero-candidate acquisitions.
- Authenticated excerpt rejection (`/api/admin/acquisition/reject`) with required rationale and local ledger event; forward-to-review remains a separate queue, never an automatic publication.
- Existing evidence and proposal approval/publication APIs now have a usable HTML interface. Source-digest/identity and explicit publication confirmation gates are preserved.
- New documentation: `docs/OPERATOR-REVIEW-DESK.md`; Python integration and JS DOM smoke tests.

## Upgrade

Keep your v0.6.0 SQLite database (including `acquisition-blobs`), back it up, install v0.6.1, and restart with `--db` pointing at the same location. Provide the operator token via `--admin-token-file` or `CCA_ADMIN_TOKEN`. Existing jobs, files, and reviewed archive records are retained. No new network privileges or Catnap authorization are needed for the desk.

## Important limitations

A job with zero extracted excerpts **cannot be approved into evidence**. Microsoft's current two-source, zero-excerpt job needs a smaller approved source URL or future bounded filing-parsing support. The Desk does not lift the 4 MB response limit, convert PDF documents, or independently substantiate corporate behavior. Review credentials are a single operator secret, not individual accounts; production deployment requires TLS and security hardening.
