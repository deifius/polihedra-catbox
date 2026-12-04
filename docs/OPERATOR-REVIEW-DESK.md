# Operator Review Desk — v0.6.1

## Setup and authorized access

Start the v0.6.1 service with the *same persistent SQLite database* used in v0.6.0, back it up first, and supply a random admin bearer token (at least 24 characters). For example:

```bash
umask 077
python -c "import secrets; print(secrets.token_urlsafe(48))" > ~/.cca-admin-token
export CCA_CONTACT_EMAIL='your-real-contact@example.org'
python -m polyhedra.webapp --host 127.0.0.1 --port 8766 \
  --db ./data/commons.sqlite3 --admin-token-file ~/.cca-admin-token
```

Use a genuine contact address rather than the placeholder. Open http://127.0.0.1:8766, choose **OPERATOR DESK**, enter the token, and select **UNLOCK DESK**. For remote access, require HTTPS and a controlled reverse proxy (the browser blocks remote non-TLS operator unlock). Lock/clear the Desk when done. Credentials are not stored between visits, in URL parameters, or in localStorage. Review activity is attributed to an operator token only, not individually accountable reviewer identities; this is not full PPIP.

## Five-stage review workflow

1. **Acquired Sources** — See each acquisition job's state/summary and every stored source's kind, public URL, fetched timestamp, size, SHA-256, and number of candidate excerpts. SEC `application/json` index records may have zero excerpts by design. Clicking the source link opens the original independently; the app does not trust it as a company declaration merely because it was fetched.
2. **Excerpts** — Inspect verbatim candidate text and check its full source. Set an explicit domain/modality and forward to **Evidence** if relevant; or reject it with a 10–1500 character rationale. Both decisions are recorded in the local hash-linked ledger. A forwarded excerpt remains **pending evidence review**, not published.
3. **Evidence** — Review each source-attributed statement against the original document, supply a 10–1500 character rationale, and approve for a potential proposal or reject. Approved suggestions still are **not public propositions**.
4. **Identity** — For the selected organization, independently establish legal name, ticker/CIK if available, jurisdiction, and the relationship to sourced documents. Record a rationale of 20–1500 characters; operator verification is not independent certification.
5. **Publication** — Enter a unique version and 30–3000 character declaration-only synopsis, create a proposal, review that proposal with a separate rationale, and only then use **Publish Reviewed Snapshot** with an explicit confirmation. The server checks the source digest at both approval and publication and rejects stale or previously published versions. Public facades update after archive synchronization, but **no behavior or misconduct score is inferred**.

## Microsoft MSFT zero-excerpt result

Your observed status — **2 public sources fetched, 0 candidate excerpts, 10-K above the acquisition size limit** — means the coordinator stored SEC metadata indexes successfully but did not obtain a parsable filing body. The Desk now makes those exact facts visible under **Acquired Sources**. There is nothing in **Excerpts** or **Evidence** to approve from that job. The correct next research action is to queue a new **specific, smaller, operator-allowed public HTML/text source** from Gibson City → Investigate → Direct, or later extend the acquisition adapter to handle SEC annual filings in bounded chunks. Do **not** waive the size restriction or publish the index JSON as a statement of principles.

## Technical contracts and limitations

- API: `GET /api/admin/session`; `GET /api/admin/acquisition/sources`; `GET /api/admin/acquisition/excerpts`; `POST /api/admin/acquisition/forward`; `POST /api/admin/acquisition/reject` (requires `excerpt_id` and 10–1500 character `note`). All use `Authorization: Bearer …`.
- Existing private research endpoints (`/api/admin/research/suggestions`, `/api/admin/research/evidence-review`, `/api/admin/company/verify`, `/api/admin/research/propose`, `/api/admin/research/proposals`, `/api/admin/research/review`, `/api/admin/research/publish`) remain unchanged.
- Source document bytes remain SHA-256-addressed under `acquisition-blobs` adjacent to the database; no direct untrusted HTML rendering is exposed by the Desk. Originals are linked by HTTPS and opened with `noopener noreferrer`.
- All API responses are explicitly no-store; the browser script renders untrusted text as escaped text and clears its private results on locking/pagehide. Authorization and publication are enforced by the server, not merely by disabled buttons.
- Review Desk lists are bounded (250 source metadata items, 100 excerpts, 150 suggestions, 100 proposals, 60 jobs), not exhaustive pagination. Production installations need searchable, paginated reviewer queues and per-reviewer auditable identity/session management.
- The local SQLite hash chain is **not independently witnessed or signed**. Publication approval here is an operator decision, not a scientifically validated ethical finding.


## v0.6.2 automatic provisional layer

Public, robot-policy-compliant source excerpts extracted by server acquisition are visible in the **provisional** city tier before an operator acts. They remain labeled **unreviewed / unclassified** with original source links. Rejection or a reviewed evidence rejection removes them from the active provisional view, but not the append-only source/model history. A separate, always-running geometry coordinator computes source-text lexical geometry for both provisional material and reviewed declarations; publication is no longer a prerequisite for the city to develop a provisional form. Reviewer identity verification, evidence attribution and explicitly approved publications still control the **reviewed** tier. The local chain is not independently witnessed PPIP, and neither tier is a behavioral corruption or hypocrisy verdict.
