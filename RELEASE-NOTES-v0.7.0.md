# Cybernetic Coherence Atlas 0.7.0 — Observed Actions Engine

This release makes reporting research a **separate** data stream from organization-declared principles. It discovers public reporting with GDELT DOC 2.0, fetches limited original publisher passages using existing SafeFetcher network protections, records Wikidata/Wikipedia contextual leads, and projects qualifying *reported coverage* in amber. Reports and discovery leads never become verified action or misconduct findings automatically.

## Where to find it

1. Restart with `CCA_CONTACT_EMAIL` set. Old organizations are queued automatically for a bounded news search once per ISO week, or manually from **Gibson City → Investigate → Direct → DISCOVER REPORTED ACTIONS**.
2. Watch the observed-discovery job status alongside declaration acquisition. A job may finish with news leads but **zero** fetched passages if publishers block access or no strong extractable text exists.
3. In **Source-backed**, select a tower. The *third face* now lists provisional publisher reports/lead titles. Open **Observatory → REPORTS** for sources and epistemic status. Amber geometry requires at least three original-publisher passages.
4. Authorized operators may use **Operator Desk → 06 / REPORTED ACTIONS** to check source attribution or reject reports. Attribution review is not proof that an action took place.

## Upgrade

Back up your v0.6.3 SQLite database and adjacent `acquisition-blobs` folder while the server is stopped. Extract into a separate directory; start 0.7.0 with `--db /absolute/path/to/existing/commons.sqlite3` and the same `--admin-token-file` and `CCA_CONTACT_EMAIL`. Existing declaration and geometry tables remain intact; only new observed-reporting tables are initialized. The new `observation-blobs` folder will be created alongside the existing DB as publisher pages are acquired. For a clean rollback, keep the backup rather than sharing the modified database with old application versions.

The network/browser automation is validated with deterministic mocked public-source fixtures; live GDELT/Wikipedia/publisher retrieval has not been verified here, and no pixel-perfect GPU/browser test was available. Third-party quotas, robots/publisher conditions, security-hardening and source-credibility policies need review before a public rollout.
