# v0.8.0 — Research Operations and Identity

- New My Atlas & Operations tab with storage analytics for SQLite, WAL, acquisition and observation blobs, unique documents, extraction yield, rolling 14-day history, and server-side outbound requests per minute.
- New optional Google OpenID Connect sign-in with state/nonce/PKCE and verified ID tokens. Signed-in users can save private city views and persistent research queues. No Google API content or refresh tokens are retrieved or retained.
- Account-specific telemetry uses pseudonymous account IDs; the public endpoint supplies aggregate request counts without user IDs. The separate administrator bearer-token endpoint can inspect per-account request aggregates.
- Startup rejects an empty `--db` path, prints the canonical database path and organization count, and offers `--require-existing-db` for safe in-place upgrades. This specifically prevents the empty-shell-variable temporary-database failure encountered during migration.
- Existing v0.7.2 acquisition, reviewed publication, geometry, and Catnap logic remains unchanged. Existing SQLite files are migrated in place with additive tables.

## Testing / limitations

- The Google flow is tested using controlled verified-token fixtures. Real Google Cloud credentials and public HTTPS callback behavior must be tested in the operator's environment.
- Server outbound metrics do not include browser egress, and measurement begins with this release. Rates reflect bounded source-fetch attempts, not comprehensive network accounting.
- Public production deployment still needs an independent security review, authentication abuse protections, and reverse-proxy policy.

See `docs/TELEMETRY-IDENTITY.md` for setup, privacy, and upgrade safeguards.
