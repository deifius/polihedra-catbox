# Source acquisition coordinator · declarations (v0.6.3 onward)

For the new independent **reported coverage** pipeline in v0.7, see [OBSERVED-ACTIONS.md](OBSERVED-ACTIONS.md). This file describes the older declarations acquisition workflow.

**Scope:** One shared Atlas instance. A server-owned, persistent SQLite research queue fetches public, permitted primary sources independently of Catnap or a connected browser. It does **not** automatically validate corporate identity, label actions, score hypocrisy/corruption/capture, or publish propositions.

## Quickstart

1. Back up your existing `data/commons.sqlite3` and its WAL/SHM files (or stop the service and make a SQLite online backup) before upgrading.
2. Use the same persistent SQLite path as v0.5.1. New acquisition tables are added idempotently on startup; existing archive data is retained.
3. Start with an **actual** contact email, required for SEC Fair Access identification:

```bash
export CCA_CONTACT_EMAIL='operator@your-actual-domain.org'
python -m polyhedra.webapp --host 127.0.0.1 --port 8766 \
  --db ./data/commons.sqlite3
```

Use genuine values in place of the examples. In the default `public` host mode, eligible publicly routed HTTPS hosts do not need explicit startup allowlisting. To enforce an exact-host allowlist, pass `--source-host-policy restricted` and repeat `--allowed-source-host` for each chosen extra host; SEC hosts are always included in restricted mode. Without a contact email, the coordinator **does not run network acquisition**; the UI will show queued-but-not-processing tasks. Add `--disable-acquisition` for an explicit offline instance.

A background daemon thread runs in the Python server process. It survives browser disconnects, not server shutdown. Restarting the server picks up queued work and expired leases. Run only **one** webapp acquisition coordinator per shared SQLite instance; multi-instance coordination/deployment needs further work.

## Visitor flow

1. Navigate to **Gibson City → Investigate → Find**. Search the shared archive.
2. Nominate a new company if absent; this creates a construction-state building and automatically queues the default acquisition focus. Alternatively select an existing company.
3. In **Direct**, optionally set a source URL, focus and priority; click **START RESEARCH ACQUISITION**.
4. The public job status view shows whether the coordinator is running and displays `queued`, `running`, `awaiting_review` or `failed` and counts of acquired documents/candidate excerpts.
5. Closing the tab does not revoke a server-owned acquisition job. Catnap is a separate voluntary local compute contribution which is never started by acquisition.

## Supported sources and deliberately incomplete capabilities

- **SEC EDGAR:** fetch the official SEC company ticker index; accept only a unique exact ticker match or a conservatively normalized *exact* corporate-name match. Then retrieve one JSON submissions record and try a recent 10-K / 20-F / 40-F filing. SEC matches remain **unverified identity leads** and are not attributed as formally verified by this feature.
- **Public source URL:** fetch one explicitly supplied HTTPS URL if its hostname is publicly routable, its robots rules permit retrieval, and size/type limits are met. The optional restricted mode adds a host allowlist. This is not general web search; supplied pages are not presumed authoritative.
- **Content:** HTML, plain text, and JSON up to 4 MB/document. The HTML parser collects bounded paragraph/heading/li text containing obvious declaration keywords, preserving normalized verbatim text and original source URLs. This is candidate extraction **only**, not a proposition classifier. Machine-extracted candidate text can include misleading contexts and must be checked against original source bytes by a reviewer.
- **Not supported yet:** external search providers, PDF extraction, exhaustive 10-K processing, multipart filings, recursive crawling, action validation, historical enrichment, NLP/LLM extraction, independently witnessed ledgers, or automatic public facades from unreviewed sources.

## Operator source review (Web UI + API)

Use **OPERATOR DESK** in the application to review all stages without `curl`. The tab unlocks using the existing admin token, never saves the token to localStorage, and keeps source acquisition separate from publication. Start the server with `--admin-token-file` or `CCA_ADMIN_TOKEN` and maintain HTTPS when remotely accessed. The Desk includes a dedicated source inventory for zero-excerpt jobs and a separate excerpt rejection workflow. See `docs/OPERATOR-REVIEW-DESK.md` for the complete walkthrough.

### API equivalents

Set `CCA_ADMIN_TOKEN` (a random 24+ character token) or use `--admin-token-file` as in the existing v0.4 workflow. Keep the token secret and use an HTTPS reverse proxy before remote access.

```bash
# Public acquisition status; no authorization required
curl 'http://127.0.0.1:8766/api/acquisition/jobs?company_id=YOUR_COMPANY_ID'

# Operator-only candidate inbox: exact text, original URL, content SHA-256
curl -H "Authorization: Bearer $CCA_ADMIN_TOKEN" \
  'http://127.0.0.1:8766/api/admin/acquisition/excerpts'

# After independently checking the source, choose an explicit domain/modality.
# This queues the excerpt into the EXISTING separate evidence-suggestion review inbox.
curl -X POST 'http://127.0.0.1:8766/api/admin/acquisition/forward' \
  -H "Authorization: Bearer $CCA_ADMIN_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"excerpt_id":1,"domain":"Environment","modality":"commitment"}'
```

The forwarded excerpt is still `pending_review`, **not** a public proposition. The pre-existing `/api/admin/research/evidence-review`, `/api/admin/company/verify`, `/api/admin/research/propose`, `/api/admin/research/review`, and `/api/admin/research/publish` operator steps must run to produce reviewed source-backed snapshots. Read `docs/SHARED-COMMONS.md` for those procedures. No adverse conclusion is produced by this workflow.

## Network and provenance controls

- Only `https://` URLs and publicly routed hostnames (optionally allowlisted in restricted mode), no userinfo, fragments, nonstandard ports, IP literals, or non-public resolved addresses. TLS verifies the hostname while connecting to a validated/pinned IP; DNS rebinding to local/private IP is not allowed. No proxies used.
- robots.txt is fetched and parsed before content; uncertain/unreachable robots status fails closed. Redirects fail closed and need a canonical URL vetted by the operator; this avoids bypassing robots/hostname policy. One worker serializes requests at no faster than about one request every 1.5 seconds, under SEC's published fair-access maximum, with an identifiable User-Agent.
- Responses are size-limited and stored as content-addressed SHA-256 blobs in `data/acquisition-blobs/` beside the configured database. Source URL, content hash, size and timestamp are recorded in the database. Operator excerpt review refers to original source bytes, not an inferred paraphrase.
- Local `events` ledger records acquisition requests, source fetches, completions and excerpt forwarding with hash links. These are **not** independently witnessed or signed PPIP events.
- Public users see aggregate acquisition progress, not the unreviewed content of the private operator inbox. No compensation/compute credits are conferred by fetching a source.

### Future work

A production multi-server coordinator needs per-lease ownership and completed-job retry controls, individual reviewer accounts/2FA, richer source adapters (including verified PDF extraction and permitted search indexes), independent PPIP witnesses, and a stronger authentication/rate-limiting layer.


## v0.6.2 automatic provisional layer

Public, robot-policy-compliant source excerpts extracted by server acquisition are visible in the **provisional** city tier before an operator acts. They remain labeled **unreviewed / unclassified** with original source links. Rejection or a reviewed evidence rejection removes them from the active provisional view, but not the append-only source/model history. A separate, always-running geometry coordinator computes source-text lexical geometry for both provisional material and reviewed declarations; publication is no longer a prerequisite for the city to develop a provisional form. Reviewer identity verification, evidence attribution and explicitly approved publications still control the **reviewed** tier. The local chain is not independently witnessed PPIP, and neither tier is a behavioral corruption or hypocrisy verdict.

## Planned: independent observed-action sourcing (not implemented in 0.6.3)

Wikidata/Wikipedia can assist with entity resolution and discovering the primary references behind historical claims. News indexes (GDELT, Media Cloud) can supply dated discovery leads; original publisher records and authoritative public records should be checked separately. The job queue in this release does not automatically query these indexes or characterize company actions. A future action corpus must keep **event time** separate from **report publication time**, deduplicate syndicated coverage, preserve author/source provenance, and distinguish allegations, documented acts, and formal findings. The first- and third-party corpora must never be merged into a purported hypocrisy score without evidence-based review.
